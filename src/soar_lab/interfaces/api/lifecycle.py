"""Back-compat shim — lifecycle wiring moved to ``soar_lab.bootstrap``.

HEX-C1: canonical location is ``soar_lab.bootstrap.lifecycle``.
"""

from soar_lab.bootstrap.lifecycle import (  # noqa: F401
    register_cleanup_task,
    register_kpi_alert_task,
    register_stale_exec_gc,
    register_test_job_engine,
    register_worker_lifecycle,
)

__all__ = [
    "register_cleanup_task",
    "register_kpi_alert_task",
    "register_stale_exec_gc",
    "register_test_job_engine",
    "register_worker_lifecycle",
]
