from __future__ import annotations
from pathlib import Path
from dev_command_center.utils.markdown import write_doc
from dev_command_center.utils.paths import today_file

class ObservabilityAgent:
    def review_template(self) -> Path:
        path = today_file("reports/daily")
        write_doc(path, "Observability Review Template", {
            "Span Quality": "Check span names, parent/child relationships, attributes, errors, and status codes.",
            "Trace/Log Correlation": "Verify trace_id and span_id are present in logs and searchable in Grafana/Datadog.",
            "Cardinality": "Keep high-cardinality values out of metric labels. Prefer traces/logs for request-specific fields.",
            "Business Context": "Confirm fields like product_family, order_type, resource_type, circuit_id, and operation_type are attached at the correct signal level.",
            "Dashboard Ideas": "Request rate, error rate, P95 latency, dropped telemetry, missing correlation IDs, failed orders by product_family."
        })
        return path
