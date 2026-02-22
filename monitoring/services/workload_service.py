from .kubernetes_service import KubernetesService


class WorkloadService:

    def __init__(self):
        self.k8s = KubernetesService()

    # -------------------------------------------------
    # POD SUMMARY
    # -------------------------------------------------
    def get_pod_summary(self):

        pods = self.k8s.get_all_pods()

        total = 0
        running = 0
        failed = 0
        pending = 0
        succeeded = 0
        crashloop = 0

        for pod in pods:
            total += 1

            phase = pod.status.phase

            if phase == "Running":
                running += 1
            elif phase == "Failed":
                failed += 1
            elif phase == "Pending":
                pending += 1
            elif phase == "Succeeded":
                succeeded += 1

            # Check container states for CrashLoopBackOff
            if pod.status.container_statuses:
                for container in pod.status.container_statuses:
                    state = container.state
                    if state.waiting and state.waiting.reason == "CrashLoopBackOff":
                        crashloop += 1

        return {
            "total_pods": total,
            "running": running,
            "failed": failed,
            "pending": pending,
            "succeeded": succeeded,
            "crashloop": crashloop
        }

    # -------------------------------------------------
    # NAMESPACE SUMMARY
    # -------------------------------------------------
    def get_namespace_summary(self):

        namespaces = self.k8s.get_namespaces()

        total = len(namespaces)
        active = 0
        terminating = 0

        for ns in namespaces:
            if ns.status.phase == "Active":
                active += 1
            else:
                terminating += 1

        return {
            "total_namespaces": total,
            "active": active,
            "terminating": terminating
        }


    def get_all_pods(self, namespace=None):

        if namespace:
            pod_list = self.k8s.core_v1.list_namespaced_pod(namespace=namespace)
        else:
            pod_list = self.k8s.core_v1.list_pod_for_all_namespaces()

        pods = []

        for pod in pod_list.items:

            phase = pod.status.phase

            crashloop = False
            if pod.status.container_statuses:
                for c in pod.status.container_statuses:
                    if c.state.waiting and c.state.waiting.reason == "CrashLoopBackOff":
                        crashloop = True

            pods.append({
                "name": pod.metadata.name,
                "namespace": pod.metadata.namespace,
                "phase": phase,
                "node": pod.spec.node_name,
                "crashloop": crashloop
            })

        return pods


    # -------------------------------------------------
    # GET POD LOGS
    # -------------------------------------------------
    def get_pod_logs(self, namespace, pod_name, tail_lines=200):

        try:
            logs = self.k8s.core_v1.read_namespaced_pod_log(
                name=pod_name,
                namespace=namespace,
                tail_lines=tail_lines
            )
            return logs
        except Exception as e:
            return f"Error fetching logs: {str(e)}"