from kubernetes import client
from kubernetes.client.rest import ApiException


class KubernetesService:

    def __init__(self):
        # -----------------------------
        # Manual Configuration
        # -----------------------------
        self.configuration = client.Configuration()

        # 🔴 API Server URL
        self.configuration.host = "https://127.0.0.1:50725"

        # ⚠️ Use False only for local testing
        self.configuration.verify_ssl = False

        # 🔴 Bearer Token
        self.configuration.api_key = {
            "authorization": "eyJhbGciOiJSUzI1NiIsImtpZCI6IkhvZmRWa3drN29HbFBXTE5fa2QyYzVWUHk3aTRwTGxfUnBCUzZoY2poVGsifQ.eyJpc3MiOiJrdWJlcm5ldGVzL3NlcnZpY2VhY2NvdW50Iiwia3ViZXJuZXRlcy5pby9zZXJ2aWNlYWNjb3VudC9uYW1lc3BhY2UiOiJtb25pdG9yaW5nIiwia3ViZXJuZXRlcy5pby9zZXJ2aWNlYWNjb3VudC9zZWNyZXQubmFtZSI6Im1vbml0b3JpbmctYWRtaW4tdG9rZW4iLCJrdWJlcm5ldGVzLmlvL3NlcnZpY2VhY2NvdW50L3NlcnZpY2UtYWNjb3VudC5uYW1lIjoibW9uaXRvcmluZy1hZG1pbiIsImt1YmVybmV0ZXMuaW8vc2VydmljZWFjY291bnQvc2VydmljZS1hY2NvdW50LnVpZCI6ImUzYWE2MWM1LTVhNTgtNDBlMS1hNjAyLTVjM2VmMzEzZWU0NSIsInN1YiI6InN5c3RlbTpzZXJ2aWNlYWNjb3VudDptb25pdG9yaW5nOm1vbml0b3JpbmctYWRtaW4ifQ.UZCgLEveUpcdxsbqp1p--qZOvrWhNBC22LdxlOmjEM5xKAK7f2CZHLhWT5yltfLk9D6Vbyi8OG2RBau1Nhrv8LN6liL2dK6pQG6LFTY0geLQPaqx5XtFgzeUwtaDoeT-nlUtEOx4wAs8xu4sa3Ir-Vv2s3S2TJowoBK1m9UdWD-U55BHSeadLVQIOlwqsTTLsd7yGYdcstiKaMk7TyLZp_MWAyM3SgecobCOtiz0TCP3r8U55LpefUhV6eDiZESnmKgR7GZOYozTsk3A6_8Qijz_3HdRmNyCu5FnhkEzoFhL2DMRtLAPUdu7Uw3SeIGgxQ7hFZd_iMLM1xWuEDELhg"
        }

        self.configuration.api_key_prefix = {
            "authorization": "Bearer"
        }

        # Create API client
        self.api_client = client.ApiClient(self.configuration)

        # APIs
        self.core_v1 = client.CoreV1Api(self.api_client)
        self.apps_v1 = client.AppsV1Api(self.api_client)
        self.custom_api = client.CustomObjectsApi(self.api_client)

    # --------------------------------------------------
    # Nodes
    # --------------------------------------------------
    def get_nodes(self):
        try:
            return self.core_v1.list_node().items
        except ApiException:
            return []

    # --------------------------------------------------
    # Pods
    # --------------------------------------------------
    def get_all_pods(self):
        try:
            return self.core_v1.list_pod_for_all_namespaces().items
        except ApiException:
            return []

    def get_namespace_pods(self, namespace):
        try:
            return self.core_v1.list_namespaced_pod(namespace).items
        except ApiException:
            return []

    # --------------------------------------------------
    # Namespaces
    # --------------------------------------------------
    def get_namespaces(self):
        try:
            return self.core_v1.list_namespace().items
        except ApiException:
            return []

    # --------------------------------------------------
    # Node Metrics (K8s + OpenShift)
    # --------------------------------------------------
    def get_node_metrics(self):
        try:
            return self.custom_api.list_cluster_custom_object(
                group="metrics.k8s.io",
                version="v1beta1",
                plural="nodes"
            )
        except ApiException:
            return {"items": []}

    # --------------------------------------------------
    # OpenShift Cluster Operators
    # SAFE FOR BOTH K8S + OPENSHIFT
    # --------------------------------------------------
    def get_cluster_operators(self):
        """
        Always returns:
            {
                "items": []
            }
        So Django will never crash.
        """

        try:
            return self.custom_api.list_cluster_custom_object(
                group="config.openshift.io",
                version="v1",
                plural="clusteroperators"
            )

        except ApiException as e:
            # If not OpenShift or no permission
            if e.status in [403, 404]:
                return {"items": []}

            # Any other unexpected error
            return {"items": []}

    # --------------------------------------------------
    # OpenShift Routes (Safe)
    # --------------------------------------------------
    def get_routes(self, namespace):
        try:
            return self.custom_api.list_namespaced_custom_object(
                group="route.openshift.io",
                version="v1",
                namespace=namespace,
                plural="routes"
            )

        except ApiException as e:
            if e.status in [403, 404]:
                return {"items": []}

            return {"items": []}