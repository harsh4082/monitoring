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

        cpu = self.prom.get_cpu_usage()
        mem_total = self.prom.get_memory_total()
        mem_available = self.prom.get_memory_available()
        disk_total = self.prom.get_disk_total()
        disk_available = self.prom.get_disk_available()
        buffer = self.prom.get_buffer_usage()
        cache = self.prom.get_cache_usage()

        nodes = {}

        # -------------------------
        # CPU %
        # -------------------------
        for item in cpu["data"]["result"]:
            instance = item["metric"]["instance"]
            nodes[instance] = {
                "instance": instance,
                "ip": instance.split(":")[0],
                "cpu_percent": round(float(item["value"][1]), 2)
            }

        # -------------------------
        # MEMORY TOTAL
        # -------------------------
        for item in mem_total["data"]["result"]:
            instance = item["metric"]["instance"]
            nodes.setdefault(instance, {})
            nodes[instance]["memory_total_gb"] = self.prom.bytes_to_gb(item["value"][1])

        # -------------------------
        # MEMORY AVAILABLE
        # -------------------------
        for item in mem_available["data"]["result"]:
            instance = item["metric"]["instance"]

            available = self.prom.bytes_to_gb(item["value"][1])
            total = nodes[instance]["memory_total_gb"]
            used = round(total - available, 2)

            nodes[instance]["memory_used_gb"] = used
            nodes[instance]["memory_available_gb"] = available
            nodes[instance]["memory_percent"] = round((used / total) * 100, 2)

        # -------------------------
        # DISK TOTAL
        # -------------------------
        for item in disk_total["data"]["result"]:
            instance = item["metric"]["instance"]
            nodes.setdefault(instance, {})
            nodes[instance]["disk_total_gb"] = self.prom.bytes_to_gb(item["value"][1])

        # -------------------------
        # DISK AVAILABLE
        # -------------------------
        for item in disk_available["data"]["result"]:
            instance = item["metric"]["instance"]

            available = self.prom.bytes_to_gb(item["value"][1])
            total = nodes[instance]["disk_total_gb"]
            used = round(total - available, 2)

            nodes[instance]["disk_used_gb"] = used
            nodes[instance]["disk_available_gb"] = available
            nodes[instance]["disk_percent"] = round((used / total) * 100, 2)

        # -------------------------
        # BUFFER
        # -------------------------
        for item in buffer["data"]["result"]:
            instance = item["metric"]["instance"]
            nodes.setdefault(instance, {})
            nodes[instance]["buffer_gb"] = self.prom.bytes_to_gb(item["value"][1])

        # -------------------------
        # CACHE
        # -------------------------
        for item in cache["data"]["result"]:
            instance = item["metric"]["instance"]
            nodes.setdefault(instance, {})
            nodes[instance]["cache_gb"] = self.prom.bytes_to_gb(item["value"][1])

        # -------------------------
        # APPLY HEALTH ENGINE
        # -------------------------
        for instance in nodes:
            nodes[instance] = self.health.evaluate_node(nodes[instance])

        # -------------------------
        # MAP WITH KUBERNETES
        # -------------------------
        return self.map_with_kubernetes(nodes)

    # ==========================================================
    # MAP PROMETHEUS INSTANCE → KUBERNETES NODE
    # ==========================================================
    def map_with_kubernetes(self, prom_nodes):

        k8s_nodes = self.k8s.get_nodes()

        ip_to_node = {}
        fallback_counter = {
            "master": 1,
            "worker": 1
        }

        # --------------------------------------
        # BUILD IP → NODE METADATA MAP
        # --------------------------------------
        for node in k8s_nodes:
            name = node.metadata.name
            labels = node.metadata.labels or {}

            # Extract ALL roles
            roles = []
            for key in labels:
                if key.startswith("node-role.kubernetes.io/"):
                    role_name = key.split("/")[-1]
                    roles.append(role_name)

            if not roles:
                roles.append("worker")

            # Extract Internal IP
            internal_ip = None
            for addr in node.status.addresses:
                if addr.type == "InternalIP":
                    internal_ip = addr.address

            ip_to_node[internal_ip] = {
                "node_name": name,
                "roles": roles,
                "os_image": node.status.node_info.os_image,
                "kubelet_version": node.status.node_info.kubelet_version,
                "container_runtime": node.status.node_info.container_runtime_version,
                "architecture": node.status.node_info.architecture,
                "kernel_version": node.status.node_info.kernel_version,
                "conditions": node.status.conditions
            }

        final_nodes = {}

        # --------------------------------------
        # MERGE PROM DATA + K8S DATA
        # --------------------------------------
        for instance, data in prom_nodes.items():

            ip = data["ip"]
            k8s_info = ip_to_node.get(ip)

            # ==============================
            # IF FOUND IN K8S
            # ==============================
            if k8s_info:
                node_name = k8s_info["node_name"]
                roles = k8s_info["roles"]

                # Determine Ready status
                ready_status = "Unknown"
                for cond in k8s_info["conditions"]:
                    if cond.type == "Ready":
                        ready_status = "Ready" if cond.status == "True" else "NotReady"

                data.update({
                    "node_name": node_name,
                    "roles": roles,
                    "ready_status": ready_status,
                    "os_image": k8s_info["os_image"],
                    "kubelet_version": k8s_info["kubelet_version"],
                    "container_runtime": k8s_info["container_runtime"],
                    "architecture": k8s_info["architecture"],
                    "kernel_version": k8s_info["kernel_version"]
                })

                # If NotReady → force critical
                if ready_status != "Ready":
                    data["overall_status"] = "critical"

                final_nodes[node_name] = data

            # ==============================
            # FALLBACK CASE
            # ==============================
            else:
                role = "worker"
                generated_name = f"{role}-{fallback_counter[role]}"
                fallback_counter[role] += 1

                data.update({
                    "node_name": generated_name,
                    "roles": [role],
                    "ready_status": "Unknown",
                    "os_image": "Unknown",
                    "kubelet_version": "Unknown",
                    "container_runtime": "Unknown",
                    "architecture": "Unknown",
                    "kernel_version": "Unknown"
                })

                final_nodes[generated_name] = data

        return final_nodes
