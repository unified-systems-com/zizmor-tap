"""The seeded schedule, and the staleness guard that keeps a run honest.

req-zizmor-trigger (`specs/spec-zizmor-v0.md`).

Two independent things are asserted here, and they fail for different reasons.

The **bundle** is a declaration: a schedule node targeting this collector's run configuration, at
a cadence somebody chose. Its one hard requirement is that the `SCHEDULED_TARGET` edge resolves to
the one not_configurable configuration this plugin seeds, whose `CONFIGURES` edge names the
collector by natural key (req-tap-cares-runconfig-selection-1, req-tap-cares-runconfig-seed-guard).
A target that drifts dangles, and boot preflight then refuses every fresh spawn.

The **guard** is behaviour: a fire that lands while github_core is still writing must skip and
create no run node at all. Not a run with `outcome="skipped"` — no run. A run node asserts that a
scan happened, and one that never started must not leave a record claiming coverage it does not
have. That distinction is the whole point of `req-zizmor-trigger-3`, and it is the kind that gets
quietly collapsed by a later refactor, so it is pinned here.
"""

from __future__ import annotations

import json
import uuid
from pathlib import Path

import pytest
from django.utils import timezone
from tap_plugin.zizmor.collectors.zizmor_collector.collector import WORKFLOWS_SCOPE, ZizmorCollector
from tap_plugin.zizmor.models.run import ZizmorRun
from tap_plugin.zizmor.tests.run_context_support import scratch_context

from tap_cares.collectors.config import CollectorConfig
from tap_cares.models import CollectionJob
from tap_cares.registry import NAMESPACE_COLLECTOR
from tap_cares.run_context import CollectionContext
from tap_grid.models import Edge, Entity
from tap_grid.services import create_node

BUNDLE = Path(__file__).resolve().parent.parent / "grift" / "schedule.grift.json"
RUN_CONFIGURATION_BUNDLE = Path(__file__).resolve().parent.parent / "grift" / "run-configuration.grift.json"
UPSTREAM_KEY = "github_core:github_core"


def _bundle() -> dict:
    return json.loads(BUNDLE.read_text(encoding="utf-8"))


def test_the_schedule_targets_this_collectors_run_configuration() -> None:
    """A schedule targets a run configuration, never the collector (req-tap-cares-runconfig-selection-1)."""
    edges = _bundle()["batches"][0]["edges"]
    target = next(e["edge"]["to_entity_id"] for e in edges if e["edge"]["edge_type"] == "SCHEDULED_TARGET")

    config_batch = json.loads(RUN_CONFIGURATION_BUNDLE.read_text(encoding="utf-8"))["batches"][0]
    (config,) = config_batch["nodes"]
    assert config["entity"]["entity_type"] == "run_configuration"
    assert config["node"]["configurability"] == "not_configurable"
    assert target == config["entity"]["entity_id"]
    (configures,) = config_batch["edges"]
    assert configures["edge"]["edge_type"] == "CONFIGURES"
    assert configures["edge"]["from_entity_id"] == target
    assert configures["edge"]["to_key"] == {"entity_type": "collector", "key": {"collector_registry": "zizmor:zizmor"}}


def test_the_seeded_configurations_pass_core_seed_guard() -> None:
    """The check boot preflight runs over a profile's seeds (req-tap-cares-runconfig-seed-guard)."""
    from django.apps import apps

    from tap_cares.seed_guard import seed_problems

    assert seed_problems([apps.get_app_config("zizmor")]) == []


def test_the_schedule_node_is_enabled_and_carries_a_cron() -> None:
    node = _bundle()["batches"][0]["nodes"][0]

    assert node["entity"]["entity_type"] == "schedule"
    assert node["node"]["enabled"] is True
    assert node["node"]["cron_expression"] == "23 */6 * * *"
    # Off the hour deliberately, so this does not pile onto the top-of-hour scheduler tick.
    assert not node["node"]["cron_expression"].startswith("0 ")


def test_the_schedule_edge_points_from_the_schedule_node() -> None:
    """The declared edge must actually leave the node this bundle seeds."""
    batch = _bundle()["batches"][0]
    node_id = batch["nodes"][0]["entity"]["entity_id"]
    edge = next(e for e in batch["edges"] if e["edge"]["edge_type"] == "SCHEDULED_TARGET")

    assert edge["edge"]["from_entity_id"] == node_id
    assert edge["entity"]["entity_type"] == "edge"


def _seed_upstream_job(status: str, *, task_started: bool = True) -> str:
    """One github_core collection job in the given state, linked to its collector.

    A `running` job with `task_started=False` is one still queued (req-tap-cares-run-collection-job).
    """
    collector_uuid = uuid.uuid5(NAMESPACE_COLLECTOR, UPSTREAM_KEY)
    Entity.objects.get_or_create(
        id=collector_uuid,
        defaults={"entity_type": "collector", "name": "GitHub Core Collector", "dimensions": {}},
    )
    job_entity = Entity.objects.create(
        id=uuid.uuid7(), entity_type="collection_job", name=f"github_core collection ({status})", dimensions={}
    )
    CollectionJob.objects.create(
        entity=job_entity,
        name=f"github_core collection ({status})",
        status=status,
        conclusion="complete" if status == "complete" else "",
        started_at=timezone.now(),
        task_started_at=timezone.now() if task_started else None,
        finished_at=timezone.now() if status == "complete" else None,
    )
    Edge.objects.create(
        entity=Entity.objects.create(id=uuid.uuid7(), entity_type="edge", name="HAS_COLLECTION_JOB", dimensions={}),
        from_entity_id=collector_uuid,
        to_entity_id=job_entity.id,
        edge_type="HAS_COLLECTION_JOB",
        properties={},
    )
    return str(job_entity.id)


def _collector() -> ZizmorCollector:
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


def _context(collector: ZizmorCollector) -> CollectionContext:
    """The run context core would hand the collector (req-tap-cares-run-report), with no run behind it.

    Enough for a fire that skips before any work: it asks for no scratch. A run that scans needs the
    run's scratch (`run_context_support.scratch_context`).
    """
    return CollectionContext(
        collector.config, collector_class=ZizmorCollector, registry_key="zizmor:zizmor", run=None
    )


@pytest.mark.parametrize("task_started", [True, False])
def test_a_fire_while_github_core_is_writing_creates_no_run_node(db: None, task_started: bool) -> None:
    """req-zizmor-trigger-3: skipped means NO run, not a run recorded as skipped.

    A queued job counts as in flight: the job row exists and its task is queued, so rows may begin
    landing at any moment.
    """
    active = _seed_upstream_job("running", task_started=task_started)

    collector = _collector()
    ctx = _context(collector)
    collector.run(ctx)

    assert ZizmorRun.objects.count() == 0, "a skipped fire must leave no run node claiming coverage"
    assert active in ctx.report.summary
    codes = {entry["message_code"] for entry in ctx.report.entries("info")}
    assert "UPSTREAM_COLLECTION_ACTIVE" in codes
    assert not ctx.report.entries("error"), "skipping is not an error"
    assert ctx.report.declared == "none", "a skip is asked to do nothing, and says so"


def test_the_skip_names_the_job_that_caused_it(db: None) -> None:
    """An unexplained skip is a coverage gap nobody can act on."""
    active = _seed_upstream_job("running")

    collector = _collector()
    ctx = _context(collector)
    collector.run(ctx)

    recorded = [e for e in ctx.report.entries("info") if e["message_code"] == "UPSTREAM_COLLECTION_ACTIVE"]
    assert recorded, "the skip must be recorded, not silent"
    assert recorded[0]["message_data"]["github_core_collection_job"] == active


def test_a_completed_upstream_collection_does_not_block_a_run(db: None) -> None:
    """The guard asks 'is a collection writing now', not 'how old is the last one'.

    A stale-but-quiet grid is safe to audit; blocking on age would stop the collector forever on an
    instance whose github_core collection has finished for good.
    """
    _seed_upstream_job("complete")

    collector = _collector()
    assert collector._active_upstream_job() is None


def test_a_run_that_proceeds_names_the_collection_it_read(db: None) -> None:
    """req-zizmor-trigger-4, asserted rather than assumed: the model refuses a completed run whose
    `source_collection_job` is empty, so this proves the collector populates it."""
    job = _seed_upstream_job("complete")

    assert ZizmorCollector._latest_upstream_job() == job


def test_an_upstream_collection_that_starts_mid_run_discards_the_scan(db: None, tmp_path: Path) -> None:
    """The check/use race the first guard cannot close, closed at the other end.

    The guard at the top of `run()` proves only that no collection was in flight when the audit
    STARTED. One can begin while rows are being read, and the findings would then describe a grid
    being rewritten underneath them. Re-checking before landing is what makes the published coverage
    number one the run can stand behind; discarding a completed offline pass is the cheap side of
    that trade.
    """
    _seed_upstream_job("complete")  # lets the run start
    # A workflow with real YAML, so the run gets past collection and all the way to landing —
    # which is the only place the race can be observed.
    created = create_node(
        "github_core__github_workflow",
        {
            "name": "ci",
            "full_name": "acme/repo",
            "workflow_id": 4242,
            "path": ".github/workflows/ci.yml",
            "state": "active",
            "configuration": {"raw_yaml": "name: ci\non: push\njobs:\n  b:\n    runs-on: ubuntu-latest\n    steps:\n      - uses: actions/checkout@main\n"},
        },
    )
    assert created.success, created.errors
    collector = _collector()

    real_check = collector._active_upstream_job
    calls: list[int] = []

    def _racing() -> str | None:
        calls.append(1)
        # Clear on the way in; a collection appears by the time we are ready to land.
        return None if len(calls) == 1 else _seed_upstream_job("running")

    collector._active_upstream_job = _racing  # type: ignore[method-assign]
    ctx = scratch_context(collector, tmp_path)  # the scan runs, so the run needs its scratch
    collector.run(ctx)

    assert ZizmorRun.objects.count() == 0, "a raced run must land nothing at all"
    codes = {e["message_code"] for e in ctx.report.entries("info")}
    assert "UPSTREAM_COLLECTION_RACED" in codes
    assert not ctx.report.entries("error"), "losing a race is not an error"
    assert ctx.report.declared_scopes() == [WORKFLOWS_SCOPE], "the audit it began is declared, then not attempted"
    assert real_check is not None
