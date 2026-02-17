class HealthService:

    CPU_THRESHOLD = 80
    MEMORY_THRESHOLD = 85
    DISK_THRESHOLD = 90

    def evaluate_metric(self, value, threshold):
        if value >= threshold:
            return "critical"
        elif value >= threshold - 10:
            return "warning"
        return "healthy"

    def evaluate_node(self, node_data):

        cpu_status = self.evaluate_metric(
            node_data["cpu_percent"],
            self.CPU_THRESHOLD
        )

        memory_status = self.evaluate_metric(
            node_data["memory_percent"],
            self.MEMORY_THRESHOLD
        )

        disk_status = self.evaluate_metric(
            node_data["disk_percent"],
            self.DISK_THRESHOLD
        )

        statuses = [cpu_status, memory_status, disk_status]

        if "critical" in statuses:
            overall = "critical"
        elif "warning" in statuses:
            overall = "warning"
        else:
            overall = "healthy"

        node_data["cpu_status"] = cpu_status
        node_data["memory_status"] = memory_status
        node_data["disk_status"] = disk_status
        node_data["overall_status"] = overall

        return node_data
