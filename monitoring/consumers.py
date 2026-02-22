import threading
import time
from channels.generic.websocket import WebsocketConsumer
from kubernetes.stream import stream
from .services.kubernetes_service import KubernetesService


class TerminalConsumer(WebsocketConsumer):

    def connect(self):
        self.namespace = self.scope["url_route"]["kwargs"]["namespace"]
        self.pod = self.scope["url_route"]["kwargs"]["pod"]

        self.accept()

        self.k8s = KubernetesService()

        # Start exec session
        self.exec_stream = stream(
            self.k8s.core_v1.connect_get_namespaced_pod_exec,
            name=self.pod,
            namespace=self.namespace,
            command=["/bin/sh"],
            stderr=True,
            stdin=True,
            stdout=True,
            tty=True,
            _preload_content=False,
        )

        # Start background thread
        self.thread = threading.Thread(target=self.read_output)
        self.thread.daemon = True
        self.thread.start()

        # Force shell to print prompt
        time.sleep(0.3)
        self.exec_stream.write_stdin("\n")

    def receive(self, text_data):
        if self.exec_stream.is_open():
            self.exec_stream.write_stdin(text_data)

    def read_output(self):
        while self.exec_stream.is_open():
            self.exec_stream.update(timeout=1)

            if self.exec_stream.peek_stdout():
                output = self.exec_stream.read_stdout()
                self.send(output)

            if self.exec_stream.peek_stderr():
                error = self.exec_stream.read_stderr()
                self.send(error)

    def disconnect(self, close_code):
        if self.exec_stream:
            self.exec_stream.close()