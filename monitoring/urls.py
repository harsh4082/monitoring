from django.urls import path
from . import views

urlpatterns = [
    path("test/", views.test_cluster_connection),
    path("node-metrics/", views.node_metrics),
    path("prom-test/", views.prometheus_test),
    path("node-summary/", views.node_summary),
    path("cluster-summary/", views.cluster_summary),
    path("certificates/", views.certificate_summary),

    path("dashboard/cluster/", views.cluster_dashboard, name="cluster_dashboard"),
    path("dashboard/nodes/", views.nodes_dashboard, name="nodes_dashboard"),
    path("dashboard/namespaces/", views.namespaces_dashboard, name="namespaces_dashboard"),

    path("dashboard/node/<str:node_name>/", views.node_detail_dashboard, name="node_detail"),
    path("dashboard/cluster-objects/", views.cluster_objects_dashboard, name="cluster_objects_dashboard"),
    path("dashboard/pods/", views.pods_dashboard, name="pods_dashboard"),
    path("dashboard/certificates/", views.certificates_dashboard, name="certificates_dashboard"),
    path("dashboard/operators/", views.operators_dashboard, name="operators_dashboard"),

    # ✅ Fixed
    path("pod-logs/", views.get_pod_logs, name="get_pod_logs"),
    path("download-pod-logs/", views.download_pod_logs, name="download_pod_logs"),
]