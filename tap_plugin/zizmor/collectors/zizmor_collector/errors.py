"""The collector's own exception type.

Raised (never swallowed) after an error diagnostic is recorded on the run report, so core closes
the run `failed` and keeps the report — see req-tap-cares-collector-failure-mode and
req-tap-cares-run-report-3.
"""

from __future__ import annotations


class ZizmorCollectorError(Exception):
    """An unrecoverable condition in a zizmor collection run."""
