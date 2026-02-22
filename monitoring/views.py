from rest_framework.decorators import api_view
from rest_framework.response import Response
from .services.kubernetes_service import KubernetesService
from .services.metrics_service import MetricsService
from .services.prometheus_service import PrometheusService
from .services.prometheus_service import PrometheusService
from .services.node_summary_service import NodeSummaryService
from .services.cluster_summary_service import ClusterSummaryService
from .services.certificate_service import CertificateService
from django.shortcuts import render
from .services.cluster_summary_service import ClusterSummaryService


@api_view(["GET"])
def test_cluster_connection(request):
    service = KubernetesService()
    nodes = service.get_nodes()

    if isinstance(nodes, dict) and "error" in nodes:
        return Response({"status": "error", "message": nodes["error"]})

    return Response({
        "status": "success",
        "total_nodes": len(nodes)
    })




@api_view(["GET"])
def node_metrics(request):
    service = MetricsService()
    data = service.get_node_metrics_summary()
    return Response(data)




@api_view(["GET"])
def prometheus_test(request):
    prom = PrometheusService()
    cpu = prom.get_cpu_usage()
    memory = prom.get_memory_usage()
    disk = prom.get_disk_usage()

    return Response({
        "cpu": cpu,
        "memory": memory,
        "disk": disk
    })



@api_view(["GET"])
def node_summary(request):
    service = NodeSummaryService()
    data = service.build_node_summary()
    return Response(data)




@api_view(["GET"])
def cluster_summary(request):
    service = ClusterSummaryService()
    data = service.build_cluster_summary()
    return Response(data)




@api_view(["GET"])
def certificate_summary(request):
    service = CertificateService()
    data = service.get_certificate_summary()
    return Response(data)


def cluster_dashboard(request):
    service = ClusterSummaryService()
    data = service.build_cluster_summary()

    return render(request, "dashboard/cluster.html", {"data": data})


def nodes_dashboard(request):
    service = NodeSummaryService()
    nodes = service.build_node_summary()

    return render(request, "dashboard/nodes.html", {
        "nodes": nodes
    })

def namespaces_dashboard(request):
    service = ClusterSummaryService()
    data = service.build_cluster_summary()
    return render(request, "dashboard/namespaces.html", {"data": data})


def node_detail_dashboard(request, node_name):
    service = NodeSummaryService()
    nodes = service.build_node_summary()

    node = nodes.get(node_name)

    return render(
        request,
        "dashboard/node_detail.html",
        {"node": node, "node_name": node_name}
    )



def cluster_objects_dashboard(request):
    service = ClusterSummaryService()
    data = service.build_cluster_summary()

    return render(
        request,
        "dashboard/cluster_objects.html",
        {"data": data}
    )

from .services.workload_service import WorkloadService


def pods_dashboard(request):

    namespace = request.GET.get("namespace")  # optional filter

    service = WorkloadService()
    pods = service.get_all_pods(namespace=namespace)

    grouped = {
        "Running": [],
        "Pending": [],
        "Failed": [],
        "Succeeded": [],
        "CrashLoopBackOff": []
    }

    for pod in pods:
        phase = pod.get("phase")

        if pod.get("crashloop"):
            grouped["CrashLoopBackOff"].append(pod)
        elif phase in grouped:
            grouped[phase].append(pod)
        else:
            grouped.setdefault(phase, []).append(pod)

    return render(
        request,
        "dashboard/pods.html",
        {
            "grouped": grouped,
            "namespace": namespace
        }
    )




def namespaces_dashboard(request):

    k8s = KubernetesService()
    workload = WorkloadService()

    namespace_list = k8s.core_v1.list_namespace()

    namespaces = []

    for ns in namespace_list.items:
        name = ns.metadata.name

        pods = workload.get_all_pods(namespace=name)

        running = 0
        pending = 0
        failed = 0

        for pod in pods:
            if pod["crashloop"]:
                failed += 1
            elif pod["phase"] == "Running":
                running += 1
            elif pod["phase"] == "Pending":
                pending += 1
            elif pod["phase"] == "Failed":
                failed += 1

        namespaces.append({
            "name": name,
            "running": running,
            "pending": pending,
            "failed": failed,
            "total": len(pods),
            "pods": pods
        })

    return render(
        request,
        "dashboard/namespaces.html",
        {"namespaces": namespaces}
    )


from .services.certificate_service import CertificateService


def certificates_dashboard(request):

    service = CertificateService()
    data = service.get_certificate_summary()

    certificates = data.get("certificates", [])

    # Optional: sort by remaining days ascending
    certificates = sorted(certificates, key=lambda x: x["remaining_days"])

    return render(
        request,
        "dashboard/certificates.html",
        {"certificates": certificates}
    )

from .services.operator_service import OperatorService


def operators_dashboard(request):

    service = OperatorService()
    operators = service.get_all_operators()

    return render(
        request,
        "dashboard/operators.html",
        {"operators": operators}
    )


from django.http import JsonResponse, HttpResponse
from .services.workload_service import WorkloadService


def get_pod_logs(request):

    namespace = request.GET.get("namespace")
    pod = request.GET.get("pod")

    workload = WorkloadService()
    logs = workload.get_pod_logs(namespace, pod)

    return JsonResponse({"logs": logs})


def download_pod_logs(request):

    namespace = request.GET.get("namespace")
    pod = request.GET.get("pod")

    workload = WorkloadService()
    logs = workload.get_pod_logs(namespace, pod)

    response = HttpResponse(logs, content_type="text/plain")
    response["Content-Disposition"] = f'attachment; filename="{pod}.txt"'
    return response