from .kubernetes_service import KubernetesService


class OperatorService:

    def __init__(self):
        self.k8s = KubernetesService()

    def get_operator_summary(self):

        operators = self.k8s.get_cluster_operators()

        if not operators:
            return None

        degraded = 0
        available = 0

        for op in operators["items"]:
            for cond in op["status"]["conditions"]:
                if cond["type"] == "Available" and cond["status"] == "True":
                    available += 1
                if cond["type"] == "Degraded" and cond["status"] == "True":
                    degraded += 1

        return {
            "total_operators": len(operators["items"]),
            "available": available,
            "degraded": degraded
        }

    def get_all_operators(self):

        operators = []

        operator_list = self.k8s.custom_api.list_cluster_custom_object(
            group="config.openshift.io",
            version="v1",
            plural="clusteroperators"
        )

        for item in operator_list.get("items", []):

            name = item["metadata"]["name"]

            conditions = item.get("status", {}).get("conditions", [])

            available = False
            progressing = False
            degraded = False

            for cond in conditions:
                if cond["type"] == "Available" and cond["status"] == "True":
                    available = True
                if cond["type"] == "Progressing" and cond["status"] == "True":
                    progressing = True
                if cond["type"] == "Degraded" and cond["status"] == "True":
                    degraded = True

            operators.append({
                "name": name,
                "available": available,
                "progressing": progressing,
                "degraded": degraded
            })

        return operators
