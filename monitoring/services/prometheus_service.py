import requests


class PrometheusService:

    def __init__(self):
        self.base_url = "prometheus server url here"  # 🔴 Update this to your Prometheus server URL

    def query(self, promql):
        response = requests.get(
            f"{self.base_url}/api/v1/query",
            params={"query": promql}
        )
        return response.json()

    # -------------------------
    # CPU Usage %
    # -------------------------
    def get_cpu_usage(self):
        query = '100 - (avg by(instance)(irate(node_cpu_seconds_total{mode="idle"}[5m])) * 100)'
        return self.query(query)

    # -------------------------
    # Memory Usage %
    # -------------------------
    def get_memory_usage(self):
        query = '(1 - (node_memory_MemAvailable_bytes / node_memory_MemTotal_bytes)) * 100'
        return self.query(query)

    # -------------------------
    # Disk Usage %
    # -------------------------
    def get_disk_usage(self):
        query = '(1 - (node_filesystem_avail_bytes{mountpoint="/"} / node_filesystem_size_bytes{mountpoint="/"})) * 100'
        return self.query(query)

    # -------------------------
    # Buffer
    # -------------------------
    def get_buffer_usage(self):
        query = 'node_memory_Buffers_bytes'
        return self.query(query)

    # =====================================================
    # ADDITIONAL METRICS (Extended)
    # =====================================================

    # -------------------------
    # Memory Total (Bytes)
    # -------------------------
    def get_memory_total(self):
        query = 'node_memory_MemTotal_bytes'
        return self.query(query)

    # -------------------------
    # Memory Available (Bytes)
    # -------------------------
    def get_memory_available(self):
        query = 'node_memory_MemAvailable_bytes'
        return self.query(query)

    # -------------------------
    # Memory Cached
    # -------------------------
    def get_cache_usage(self):
        query = 'node_memory_Cached_bytes'
        return self.query(query)

    # -------------------------
    # Disk Total (Bytes)
    # -------------------------
    def get_disk_total(self):
        query = 'node_filesystem_size_bytes{mountpoint="/"}'
        return self.query(query)

    # -------------------------
    # Disk Available (Bytes)
    # -------------------------
    def get_disk_available(self):
        query = 'node_filesystem_avail_bytes{mountpoint="/"}'
        return self.query(query)

    # =====================================================
    # Utility Functions
    # =====================================================

    # Convert bytes to GB
    def bytes_to_gb(self, value):
        return round(float(value) / (1024 ** 3), 2)

    # Convert bytes to MB
    def bytes_to_mb(self, value):
        return round(float(value) / (1024 ** 2), 2)
