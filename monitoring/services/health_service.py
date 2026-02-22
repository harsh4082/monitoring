class HealthService:

    CPU_THRESHOLD = 80
    MEMORY_THRESHOLD = 85
    DISK_THRESHOLD = 90

    def evaluate_metric(self, value, threshold):
        """
        Evaluate a single metric against its threshold.
        Handles None safely.
        """
        if value is None:
            return "unknown"

        if value >= threshold:
            return "critical"
        elif value >= threshold - 10:
            return "warning"
        return "healthy"

    def evaluate_node(self, node_data):
        """
        Evaluate CPU, Memory, and Disk health for a node.
        Safely handles missing keys.
        """

        # Safely get values (no KeyError)
        cpu_percent = node_data.get("cpu_percent", 0)
        memory_percent = node_data.get("memory_percent", 0)
        disk_percent = node_data.get("disk_percent", 0)

        # Evaluate each metric
        cpu_status = self.evaluate_metric(cpu_percent, self.CPU_THRESHOLD)
        memory_status = self.evaluate_metric(memory_percent, self.MEMORY_THRESHOLD)
        disk_status = self.evaluate_metric(disk_percent, self.DISK_THRESHOLD)

        statuses = [cpu_status, memory_status, disk_status]

        # Determine overall status
        if "critical" in statuses:
            overall = "critical"
        elif "warning" in statuses:
            overall = "warning"
        elif "unknown" in statuses:
            overall = "unknown"
        else:
            overall = "healthy"

        # Attach evaluation results
        node_data.update({
            "cpu_percent": cpu_percent,
            "memory_percent": memory_percent,
            "disk_percent": disk_percent,
            "cpu_status": cpu_status,
            "memory_status": memory_status,
            "disk_status": disk_status,
            "overall_status": overall
        })

        return node_data