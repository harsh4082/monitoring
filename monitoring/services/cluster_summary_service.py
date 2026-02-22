from .node_summary_service import NodeSummaryService
from .workload_service import WorkloadService
from .operator_service import OperatorService
from .certificate_service import CertificateService
from django.core.cache import cache
import logging


logger = logging.getLogger(__name__)


class ClusterSummaryService:

    CACHE_KEY = "cluster_summary"
    CACHE_TIMEOUT = 15  # seconds

    def __init__(self):
        self.node_service = NodeSummaryService()
        self.workload_service = WorkloadService()
        self.operator_service = OperatorService()
        self.certificate_service = CertificateService()

    def build_cluster_summary(self):

        logger.warning("============== CLUSTER SUMMARY START ==============")

        # =====================================================
        # DISABLE CACHE FOR DEBUG (IMPORTANT)
        # =====================================================
        # cached_data = cache.get(self.CACHE_KEY)
        # if cached_data:
        #     logger.warning("Returning cached cluster summary")
        #     return cached_data

        # =====================================================
        # NODE DATA (FULL DEBUG)
        # =====================================================
        nodes = self.node_service.build_node_summary()

        logger.warning("---------- NODE DEBUG ----------")
        logger.warning(f"Type of nodes object: {type(nodes)}")
        logger.warning(f"Raw node summary: {nodes}")

        if not nodes:
            logger.warning("Node summary returned EMPTY")

        if not isinstance(nodes, dict):
            logger.warning("Node summary is NOT a dict!")

        total_nodes = len(nodes.keys()) if isinstance(nodes, dict) else 0

        logger.warning(f"Total nodes detected: {total_nodes}")

        healthy = 0
        warning = 0
        critical = 0
        not_ready_nodes = 0

        if isinstance(nodes, dict):
            for node_name, data in nodes.items():

                logger.warning(f"Processing node: {node_name}")
                logger.warning(f"Node data: {data}")

                ready_status = data.get("ready_status", "Unknown")
                overall_status = data.get("overall_status", "Unknown")

                logger.warning(f"Ready status: {ready_status}")
                logger.warning(f"Overall status: {overall_status}")

                if ready_status != "Ready":
                    not_ready_nodes += 1
                    critical += 1
                    continue

                if overall_status == "critical":
                    critical += 1
                elif overall_status == "warning":
                    warning += 1
                else:
                    healthy += 1

        logger.warning(f"Healthy nodes: {healthy}")
        logger.warning(f"Warning nodes: {warning}")
        logger.warning(f"Critical nodes: {critical}")
        logger.warning(f"Not ready nodes: {not_ready_nodes}")
        logger.warning("---------- END NODE DEBUG ----------")

        # =====================================================
        # POD DATA
        # =====================================================
        pod_data = self.workload_service.get_pod_summary() or {
            "total_pods": 0,
            "running": 0,
            "failed": 0,
            "pending": 0,
            "succeeded": 0,
            "crashloop": 0
        }

        logger.warning(f"Pod summary: {pod_data}")

        pod_critical = (
            pod_data.get("failed", 0) > 0 or
            pod_data.get("crashloop", 0) > 0
        )

        pod_warning = pod_data.get("pending", 0) > 0

        # =====================================================
        # NAMESPACE DATA
        # =====================================================
        namespace_data = self.workload_service.get_namespace_summary() or {
            "total_namespaces": 0,
            "active": 0,
            "terminating": 0
        }

        logger.warning(f"Namespace summary: {namespace_data}")

        # =====================================================
        # OPERATOR DATA
        # =====================================================
        operator_data = self.operator_service.get_operator_summary() or {
            "total_operators": 0,
            "available": 0,
            "degraded": 0
        }

        logger.warning(f"Operator summary: {operator_data}")

        operator_critical = operator_data.get("degraded", 0) > 0

        # =====================================================
        # CERTIFICATE DATA
        # =====================================================
        cert_data = self.certificate_service.get_certificate_summary() or {
            "overall_status": "healthy",
            "total_certificates": 0,
            "expired": 0,
            "critical": 0,
            "warning": 0
        }

        logger.warning(f"Certificate summary: {cert_data}")

        cert_expired = cert_data.get("expired", 0) > 0
        cert_critical = cert_data.get("critical", 0) > 0
        cert_warning = cert_data.get("warning", 0) > 0

        # =====================================================
        # FINAL CLUSTER STATUS LOGIC
        # =====================================================
        if total_nodes > 0 and not_ready_nodes == total_nodes:
            cluster_status = "down"
        elif cert_expired:
            cluster_status = "down"
        elif (
            critical > 0
            or pod_critical
            or operator_critical
            or cert_critical
        ):
            cluster_status = "critical"
        elif (
            warning > 0
            or pod_warning
            or cert_warning
        ):
            cluster_status = "warning"
        else:
            cluster_status = "healthy"

        logger.warning(f"Final cluster status: {cluster_status}")

        # =====================================================
        # BUILD RESULT
        # =====================================================
        result = {
            "cluster_status": cluster_status,
            "total_nodes": total_nodes,
            "healthy_nodes": healthy,
            "warning_nodes": warning,
            "critical_nodes": critical,
            "not_ready_nodes": not_ready_nodes,
            "pods": pod_data,
            "namespaces": namespace_data,
            "operators": operator_data,
            "certificates": cert_data
        }

        logger.warning("============== CLUSTER SUMMARY END ==============")

        # =====================================================
        # ENABLE CACHE AGAIN AFTER DEBUG
        # =====================================================
        # cache.set(self.CACHE_KEY, result, timeout=self.CACHE_TIMEOUT)

        return result