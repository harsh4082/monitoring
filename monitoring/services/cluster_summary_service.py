from .node_summary_service import NodeSummaryService
from .workload_service import WorkloadService
from .operator_service import OperatorService
from .certificate_service import CertificateService
from django.core.cache import cache


class ClusterSummaryService:

    CACHE_KEY = "cluster_summary"
    CACHE_TIMEOUT = 15  # seconds

    def __init__(self):
        self.node_service = NodeSummaryService()
        self.workload_service = WorkloadService()
        self.operator_service = OperatorService()
        self.certificate_service = CertificateService()

    def build_cluster_summary(self):

        # =====================================================
        # CHECK CACHE FIRST
        # =====================================================
        cached_data = cache.get(self.CACHE_KEY)
        if cached_data:
            return cached_data

        # =====================================================
        # NODE DATA
        # =====================================================
        nodes = self.node_service.build_node_summary()

        total_nodes = len(nodes)
        healthy = 0
        warning = 0
        critical = 0
        not_ready_nodes = 0

        for node_name, data in nodes.items():

            if data.get("ready_status") != "Ready":
                not_ready_nodes += 1
                critical += 1
                continue

            status = data.get("overall_status")

            if status == "critical":
                critical += 1
            elif status == "warning":
                warning += 1
            else:
                healthy += 1

        # =====================================================
        # POD DATA
        # =====================================================
        pod_data = self.workload_service.get_pod_summary()

        pod_critical = (
            pod_data["failed"] > 0 or
            pod_data["crashloop"] > 0
        )

        pod_warning = (
            pod_data["pending"] > 0
        )

        # =====================================================
        # NAMESPACE DATA
        # =====================================================
        namespace_data = self.workload_service.get_namespace_summary()

        # =====================================================
        # OPERATOR DATA
        # =====================================================
        operator_data = self.operator_service.get_operator_summary()

        operator_critical = False
        if operator_data and operator_data.get("degraded", 0) > 0:
            operator_critical = True

        # =====================================================
        # CERTIFICATE SUMMARY (COUNTS ONLY)
        # =====================================================
        cert_data = self.certificate_service.get_certificate_summary()

        cert_expired = cert_data["expired"] > 0
        cert_critical = cert_data["critical"] > 0
        cert_warning = cert_data["warning"] > 0

        # =====================================================
        # FINAL CLUSTER STATUS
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

        # =====================================================
        # BUILD RESULT
        # =====================================================
        result = {
            "cluster_status": cluster_status,

            # Node Summary
            "total_nodes": total_nodes,
            "healthy_nodes": healthy,
            "warning_nodes": warning,
            "critical_nodes": critical,
            "not_ready_nodes": not_ready_nodes,

            # Pod Summary
            "pods": pod_data,

            # Namespace Summary
            "namespaces": namespace_data,

            # Operator Summary
            "operators": operator_data,

            # Certificate Summary (Counts Only)
            "certificates": {
                "overall_status": cert_data["overall_status"],
                "total_certificates": cert_data["total_certificates"],
                "expired": cert_data["expired"],
                "critical": cert_data["critical"],
                "warning": cert_data["warning"]
            }
        }

        # =====================================================
        # STORE IN CACHE
        # =====================================================
        cache.set(self.CACHE_KEY, result, timeout=self.CACHE_TIMEOUT)

        return result
