import base64
from datetime import datetime, timezone
from cryptography import x509
from cryptography.hazmat.backends import default_backend
from .kubernetes_service import KubernetesService


class CertificateService:

    WARNING_DAYS = 30
    CRITICAL_DAYS = 7

    def __init__(self):
        self.k8s = KubernetesService()

    # ----------------------------------------------------
    # Extract certificate expiration details
    # ----------------------------------------------------
    def parse_certificate(self, cert_base64):

        cert_bytes = base64.b64decode(cert_base64)
        cert = x509.load_pem_x509_certificate(cert_bytes, default_backend())

        not_before = cert.not_valid_before_utc
        not_after = cert.not_valid_after_utc


        # Convert to UTC-aware if naive
        if not_before.tzinfo is None:
            not_before = not_before.replace(tzinfo=timezone.utc)

        if not_after.tzinfo is None:
            not_after = not_after.replace(tzinfo=timezone.utc)

        now = datetime.now(timezone.utc)

        remaining_days = (not_after - now).days

        if remaining_days < 0:
            status = "expired"
        elif remaining_days <= self.CRITICAL_DAYS:
            status = "critical"
        elif remaining_days <= self.WARNING_DAYS:
            status = "warning"
        else:
            status = "healthy"

        return {
            "not_before": not_before.isoformat(),
            "not_after": not_after.isoformat(),
            "remaining_days": remaining_days,
            "status": status
        }

    # ----------------------------------------------------
    # Scan all TLS secrets in cluster
    # ----------------------------------------------------
    def get_tls_certificates(self):

        secrets = self.k8s.core_v1.list_secret_for_all_namespaces(
            field_selector="type=kubernetes.io/tls"
        )

        certs = []

        for secret in secrets.items:

            if secret.type == "kubernetes.io/tls":
                if "tls.crt" in secret.data:

                    cert_info = self.parse_certificate(secret.data["tls.crt"])

                    certs.append({
                        "name": secret.metadata.name,
                        "namespace": secret.metadata.namespace,
                        "expiration_date": cert_info["not_after"],
                        "remaining_days": cert_info["remaining_days"],
                        "status": cert_info["status"]
                    })

        return certs

    # ----------------------------------------------------
    # Summary
    # ----------------------------------------------------
    def get_certificate_summary(self):

        certs = self.get_tls_certificates()

        total = len(certs)
        expired = sum(1 for c in certs if c["status"] == "expired")
        critical = sum(1 for c in certs if c["status"] == "critical")
        warning = sum(1 for c in certs if c["status"] == "warning")

        if expired > 0:
            overall = "expired"
        elif critical > 0:
            overall = "critical"
        elif warning > 0:
            overall = "warning"
        else:
            overall = "healthy"

        return {
            "overall_status": overall,
            "total_certificates": total,
            "expired": expired,
            "critical": critical,
            "warning": warning,
            "certificates": certs
        }
