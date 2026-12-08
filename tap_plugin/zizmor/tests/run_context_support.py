"""The run context the collector's tests hand it: core's own `CollectionContext`, with a run's scratch behind it.

A context built bare (`run=None`, tap#1737) has no run behind it, so core refuses it scratch (`ScratchUnavailable`),
and the collector then aborts rather than fall back to the system temporary directory (req-zizmor-collector-3).
Inside a real run `ctx.scratch_dir()` is a private directory core made for that run, and `ctx.scratch_env()` is
HOME, TMPDIR and the XDG homes inside it (tap's req-tap-plugin-datadir-scratch / -scratch-env). `ScratchContext`
does the same over a test's directory, laying the environment out with core's own `scratch_env`, and counts how
often each is asked.
"""

from __future__ import annotations

import uuid
from pathlib import Path

from tap_plugin.zizmor.collectors.zizmor_collector.collector import ZizmorCollector

from tap_cares.collectors.config import CollectorConfig
from tap_cares.run_context import CollectionContext
from tap_plugins.datadir import scratch_env as core_scratch_env


def collector() -> ZizmorCollector:
    """A collector with a fresh, not-configurable run configuration, as the seeded schedule fires it."""
    return ZizmorCollector(
        CollectorConfig(
            collector_entity_id=uuid.uuid7(),
            collection_job_entity_id=uuid.uuid7(),
            run_configuration_entity_id=uuid.uuid7(),
            run_configuration_history_id=1,
            run_configuration_version=1,
            settings={},
            secret_ref="",
        )
    )


def bare_context(zizmor: ZizmorCollector) -> CollectionContext:
    """The context with no run behind it (`run=None`): it reports, but core gives it no scratch."""
    return CollectionContext(zizmor.config, collector_class=ZizmorCollector, registry_key="zizmor:zizmor", run=None)


class ScratchContext(CollectionContext):
    """A collection context whose run scratch is `run_dir`."""

    def __init__(self, zizmor: ZizmorCollector, run_dir: Path) -> None:
        super().__init__(zizmor.config, collector_class=ZizmorCollector, registry_key="zizmor:zizmor", run=None)
        self.run_dir = run_dir
        self.scratch_dir_calls = 0
        self.scratch_env_calls = 0

    def scratch_dir(self) -> Path:
        self.scratch_dir_calls += 1
        return self.run_dir

    def scratch_env(self) -> dict[str, str]:
        self.scratch_env_calls += 1
        return core_scratch_env(self.run_dir)


def scratch_context(zizmor: ZizmorCollector, tmp_path: Path) -> ScratchContext:
    """A `ScratchContext` over a fresh private `run` directory under the test's `tmp_path`."""
    run_dir = tmp_path / "run"
    run_dir.mkdir(mode=0o700)
    return ScratchContext(zizmor, run_dir)
