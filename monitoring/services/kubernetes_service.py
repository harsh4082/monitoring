from kubernetes import client
from kubernetes.client.rest import ApiException


class KubernetesService:

    def __init__(self):
        self.configuration = client.Configuration()
        
        # 🔴 Hardcoded for now
        self.configuration.host = "Your API Server URL Here"
        self.configuration.verify_ssl = False
        
        self.configuration.api_key = {
            "authorization": "Bearer Your Token Here"
        }

        client.Configuration.set_default(self.configuration)

        self.core_v1 = client.CoreV1Api()
        self.custom_api = client.CustomObjectsApi()

    # -------------------------
    # Nodes
    # -------------------------

    def get_nodes(self):
        try:
            nodes = self.core_v1.list_node()
            return nodes.items
        except ApiException as e:
            return {"error": str(e)}

    # -------------------------
    # Pods
    # -------------------------

    def get_all_pods(self):
        try:
            pods = self.core_v1.list_pod_for_all_namespaces()
            return pods.items
        except ApiException as e:
            return {"error": str(e)}

    def get_namespace_pods(self, namespace):
        try:
            pods = self.core_v1.list_namespaced_pod(namespace)
            return pods.items
        except ApiException as e:
            return {"error": str(e)}

    # -------------------------
    # Namespaces
    # -------------------------

    def get_namespaces(self):
        try:
            namespaces = self.core_v1.list_namespace()
            return namespaces.items
        except ApiException as e:
            return {"error": str(e)}

    # -------------------------
    # Node Metrics (metrics-server)
    # -------------------------

    def get_node_metrics(self):
        try:
            metrics = self.custom_api.list_cluster_custom_object(
                group="metrics.k8s.io",
                version="v1beta1",
                plural="nodes"
            )
            return metrics
        except ApiException as e:
            return {"error": str(e)}

    def get_cluster_operators(self):
        try:
            return self.custom_api.list_cluster_custom_object(
                group="config.openshift.io",
                version="v1",
                plural="clusteroperators"
            )
        except Exception:
            return None

