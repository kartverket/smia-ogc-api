import datetime
import logging
import os
import sys

import json_log_formatter
from opentelemetry import trace
from prometheus_flask_exporter.multiprocess import GunicornPrometheusMetrics

bind = f"{os.environ.get('CONTAINER_HOST', '0.0.0.0')}:{os.environ.get('CONTAINER_PORT', '5000')}"
workers = int(os.environ.get("WSGI_WORKERS", "4"))
worker_class = os.environ.get("WSGI_WORKER_CLASS", "sync")
limit_request_body = int(os.environ.get("MAX_REQUEST_BODY_BYTES", str(512 * 1024)))

accesslog = "-"
errorlog = "-"

control_socket_disable = True


class HealthCheckFilter(logging.Filter):
    def __init__(self, paths=("/health",)):
        super().__init__()
        self.paths = set(paths)

    def filter(self, record: logging.LogRecord) -> bool:
        try:
            return record.args["U"] not in self.paths
        except (AttributeError, KeyError, TypeError):
            return True


class JsonRequestFormatter(json_log_formatter.JSONFormatter):
    def json_record(
        self,
        message: str,
        extra: dict[str, str | int | float],
        record: logging.LogRecord,
    ) -> dict[str, str | int | float]:
        response_time = datetime.datetime.strptime(
            record.args["t"], "[%d/%b/%Y:%H:%M:%S %z]"
        )
        url = record.args["U"]
        if record.args["q"]:
            url += f"?{record.args['q']}"

        return {
            # Uten level og logger havner linjene utenfor filtre på dem i Grafana.
            "level": "ERROR" if int(record.args["s"]) >= 500 else "INFO",
            "logger": record.name,
            "remote_ip": record.args["h"],
            "method": record.args["m"],
            "path": url,
            "status": str(record.args["s"]),
            "time": response_time.isoformat(),
            "user_agent": record.args["a"],
            "referer": record.args["f"],
            "duration_in_ms": record.args["M"],
            "pid": record.args["p"],
        }


class JsonErrorFormatter(json_log_formatter.JSONFormatter):
    def json_record(
        self,
        message: str,
        extra: dict[str, str | int | float],
        record: logging.LogRecord,
    ) -> dict[str, str | int | float]:
        payload: dict[str, str | int | float] = super().json_record(
            message, extra, record
        )
        payload["level"] = record.levelname
        payload["logger"] = record.name
        span_context = trace.get_current_span().get_span_context()
        if span_context.is_valid:
            payload["trace_id"] = format(span_context.trace_id, "032x")
        return payload


logconfig_dict = {
    "version": 1,
    "formatters": {
        "json_request": {
            "()": JsonRequestFormatter,
        },
        "json_error": {
            "()": JsonErrorFormatter,
        },
    },
    "filters": {
        "healthcheck": {
            "()": HealthCheckFilter,
            "paths": ["/health"],
        }
    },
    "handlers": {
        "json_request": {
            "class": "logging.StreamHandler",
            "stream": sys.stdout,
            "formatter": "json_request",
            "filters": ["healthcheck"],
        },
        "json_error": {
            "class": "logging.StreamHandler",
            "stream": sys.stdout,
            "formatter": "json_error",
        },
    },
    "root": {"level": "INFO", "handlers": ["json_error"]},
    "loggers": {
        "gunicorn.access": {
            "level": "INFO",
            "handlers": ["json_request"],
            "propagate": False,
        },
        "gunicorn.error": {
            "level": "INFO",
            "handlers": ["json_error"],
            "propagate": False,
        },
    },
}


def when_ready(server):
    GunicornPrometheusMetrics.start_http_server_when_ready(8181)


def child_exit(server, worker):
    GunicornPrometheusMetrics.mark_process_dead_on_child_exit(worker.pid)
