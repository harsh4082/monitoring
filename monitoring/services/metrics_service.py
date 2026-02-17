from .kubernetes_service import KubernetesService


class MetricsService:

    def __init__(self):
        self.k8s = KubernetesService()

    # -----------------------------
    # Convert CPU nanocores to percentage
    # -----------------------------
    def convert_cpu_to_percentage(self, usage_nano, capacity_cpu):
        usage_cores = int(usage_nano.replace("n", "")) / 1_000_000_000
        capacity_cores = float(capacity_cpu)
        return round((usage_cores / capacity_cores) * 100, 2)

    # -----------------------------
    # Convert Memory Ki to percentage
    # -----------------------------
    def convert_memory_to_percentage(self, usage_ki, capacity_memory):
        usage_kib = int(usage_ki.replace("Ki", ""))
        capacity_kib = int(capacity_memory.replace("Ki", ""))
        return round((usage_kib / capacity_kib) * 100, 2)

    # -----------------------------
    # Get Clean Node Metrics
    # -----------------------------
    def get_node_metrics_summary(self):

        raw_metrics = self.k8s.get_node_metrics()
        nodes = self.k8s.get_nodes()

        if isinstance(raw_metrics, dict) and "error" in raw_metrics:
            return raw_metrics

        node_capacity_map = {}

        # Extract node capacity
        for node in nodes:
            name = node.metadata.name
            cpu_capacity = node.status.capacity["cpu"]
            memory_capacity = node.status.capacity["memory"]

            node_capacity_map[name] = {
                "cpu": cpu_capacity,
                "memory": memory_capacity
            }

        result = []

        for item in raw_metrics["items"]:
            name = item["metadata"]["name"]
            usage_cpu = item["usage"]["cpu"]
            usage_memory = item["usage"]["memory"]

            cpu_percent = self.convert_cpu_to_percentage(
                usage_cpu,
                node_capacity_map[name]["cpu"]
            )

            memory_percent = self.convert_memory_to_percentage(
                usage_memory,
                node_capacity_map[name]["memory"]
            )

            result.append({
                "node": name,
                "cpu_percent": cpu_percent,
                "memory_percent": memory_percent
            })

        return result
