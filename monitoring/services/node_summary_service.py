from .prometheus_service import PrometheusService
from .health_service import HealthService
from .kubernetes_service import KubernetesService


class NodeSummaryService:

    def __init__(self):
        self.prom = PrometheusService()
        self.health = HealthService()
        self.k8s = KubernetesService()

    # ==========================================================
    # MAIN BUILDER
    # ==========================================================
    def build_node_summary(self):

        # ======================================================
        # STEP 1: GET ALL NODES FROM KUBERNETES (SOURCE OF TRUTH)
        # ======================================================
        k8s_nodes = self.k8s.get_nodes()

        nodes = {}

        for node in k8s_nodes:

            node_name = node.metadata.name
            labels = node.metadata.labels or {}

            # -------------------------
            # Extract Roles
            # -------------------------
            roles = [
                key.split("/")[-1]
                for key in labels
                if key.startswith("node-role.kubernetes.io/")
            ]

            if not roles:
                roles = ["worker"]

            # -------------------------
            # Extract Ready Status
            # -------------------------
            ready_status = "Unknown"
            for cond in node.status.conditions:
                if cond.type == "Ready":
                    ready_status = "Ready" if cond.status == "True" else "NotReady"

            # -------------------------
            # Extract Internal IP
            # -------------------------
            internal_ip = None
            for addr in node.status.addresses:
                if addr.type == "InternalIP":
                    internal_ip = addr.address

            # -------------------------
            # Base Node Structure
            # -------------------------
            nodes[node_name] = {
                "node_name": node_name,
                "ip": internal_ip,
                "roles": roles,
                "ready_status": ready_status,
                "os_image": node.status.node_info.os_image,
                "kubelet_version": node.status.node_info.kubelet_version,
                "container_runtime": node.status.node_info.container_runtime_version,
                "architecture": node.status.node_info.architecture,
                "kernel_version": node.status.node_info.kernel_version,

                # Default Metrics
                "cpu_percent": 0,
                "memory_total_gb": 0,
                "memory_used_gb": 0,
                "memory_available_gb": 0,
                "memory_percent": 0,
                "disk_total_gb": 0,
                "disk_used_gb": 0,
                "disk_available_gb": 0,
                "disk_percent": 0,
                "buffer_gb": 0,
                "cache_gb": 0,
                "overall_status": "healthy"
            }

        # ======================================================
        # STEP 2: ENRICH WITH PROMETHEUS METRICS (IF AVAILABLE)
        # ======================================================
        try:
            cpu = self.prom.get_cpu_usage()
            mem_total = self.prom.get_memory_total()
            mem_available = self.prom.get_memory_available()
            disk_total = self.prom.get_disk_total()
            disk_available = self.prom.get_disk_available()
            buffer = self.prom.get_buffer_usage()
            cache = self.prom.get_cache_usage()

            # CPU
            for item in cpu.get("data", {}).get("result", []):
                instance_ip = item["metric"]["instance"].split(":")[0]
                cpu_percent = round(float(item["value"][1]), 2)

                for node_name, data in nodes.items():
                    if data["ip"] == instance_ip:
                        data["cpu_percent"] = cpu_percent

            # Memory Total
            for item in mem_total.get("data", {}).get("result", []):
                instance_ip = item["metric"]["instance"].split(":")[0]
                total = self.prom.bytes_to_gb(item["value"][1])

                for node_name, data in nodes.items():
                    if data["ip"] == instance_ip:
                        data["memory_total_gb"] = total

            # Memory Available
            for item in mem_available.get("data", {}).get("result", []):
                instance_ip = item["metric"]["instance"].split(":")[0]
                available = self.prom.bytes_to_gb(item["value"][1])

                for node_name, data in nodes.items():
                    if data["ip"] == instance_ip:
                        total = data["memory_total_gb"]
                        used = round(total - available, 2)

                        data["memory_available_gb"] = available
                        data["memory_used_gb"] = used
                        data["memory_percent"] = round((used / total) * 100, 2) if total > 0 else 0

            # Disk Total
            for item in disk_total.get("data", {}).get("result", []):
                instance_ip = item["metric"]["instance"].split(":")[0]
                total = self.prom.bytes_to_gb(item["value"][1])

                for node_name, data in nodes.items():
                    if data["ip"] == instance_ip:
                        data["disk_total_gb"] = total

            # Disk Available
            for item in disk_available.get("data", {}).get("result", []):
                instance_ip = item["metric"]["instance"].split(":")[0]
                available = self.prom.bytes_to_gb(item["value"][1])

                for node_name, data in nodes.items():
                    if data["ip"] == instance_ip:
                        total = data["disk_total_gb"]
                        used = round(total - available, 2)

                        data["disk_available_gb"] = available
                        data["disk_used_gb"] = used
                        data["disk_percent"] = round((used / total) * 100, 2) if total > 0 else 0

            # Buffer
            for item in buffer.get("data", {}).get("result", []):
                instance_ip = item["metric"]["instance"].split(":")[0]
                val = self.prom.bytes_to_gb(item["value"][1])

                for node_name, data in nodes.items():
                    if data["ip"] == instance_ip:
                        data["buffer_gb"] = val

            # Cache
            for item in cache.get("data", {}).get("result", []):
                instance_ip = item["metric"]["instance"].split(":")[0]
                val = self.prom.bytes_to_gb(item["value"][1])

                for node_name, data in nodes.items():
                    if data["ip"] == instance_ip:
                        data["cache_gb"] = val

        except Exception:
            # Prometheus unavailable → ignore metrics
            pass

        # ======================================================
        # STEP 3: APPLY HEALTH ENGINE
        # ======================================================
        for node_name in nodes:
            nodes[node_name] = self.health.evaluate_node(nodes[node_name])

            # If Kubernetes says NotReady → force critical
            if nodes[node_name]["ready_status"] != "Ready":
                nodes[node_name]["overall_status"] = "critical"

        return nodes