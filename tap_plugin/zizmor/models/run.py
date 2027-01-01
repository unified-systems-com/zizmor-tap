"""zizmor run — one execution of the collector, and the thing that makes absence honest.

A workflow with no `SCANNED` edge from the current run renders as *not observed by this scanner*
in every consumer; the run records what it scanned and with what outcome, which github_core
collection it read, and the counts its findings must add up to (req-zizmor-run).
"""

from typing import Any, ClassVar

from django.core.exceptions import ValidationError
from django.db import models
from tap_cares.runs import RunMinted
from tap_grid.event_time import NO_EVENT_TIME, NoEventTime
from tap_grid.models import BaseModel

from tap_plugin.zizmor.models.finding import PERSONAS

OUTCOMES: tuple[str, ...] = ("running", "ok", "partial", "failed", "skipped")
# Outcomes that assert a scan happened. An `ok` run with no coverage, no source and no audit set
# would be a successful execution that did no recorded work — the precise lie this model exists to
# make impossible (req-zizmor-run: "counts match", "not scanned is visible").
COMPLETED_OUTCOMES: tuple[str, ...] = ("ok", "partial")
_COUNTS_SCHEMA: dict[str, Any] = {"type": "object", "additionalProperties": {"type": "integer", "minimum": 0}}


class ZizmorRun(RunMinted, BaseModel):
    """One collector execution: version, persona, source collection, coverage, counts.

    A run's own result, so the type is run-minted (tap's req-tap-cares-run-id): core stamps each
    node with the run's id as `tap_run_id`, which is the whole natural key, one node per run. The
    collector sends no `tap_run_id`; it still sends the node's entity id, derived from the same
    collection job (`identity.run_id`), because the run's edges name it as their source. A writer
    outside a collector run (a fixture, a standalone import) supplies `tap_run_id` itself.

    Spec: specs/spec-zizmor-v0.md (req-zizmor-run)
    """

    ENTITY_TYPE: ClassVar[str] = "zizmor__run"
    ENTITY_NAME: ClassVar[str] = "zizmor Run"
    ENTITY_DESCRIPTION: ClassVar[str] = (
        "One execution of the zizmor collector: the scanner version and persona it ran with, the "
        "github_core collection it read, which workflows it evaluated (and which it could not), and "
        "the finding counts its PRODUCED edges must add up to."
    )
    ENTITY_ICON: ClassVar[str] = "zizmor-run"
    NATURAL_KEY: ClassVar[tuple[str, ...]] = ("tap_run_id",)
    # Event time (req-grid-entity-event-time): none. A run is one execution of this collector, and
    # started_at / finished_at are its own clock (datetime.now in the collector): collection time,
    # never declared (rule 13). Both stay typed fields (rule 14).
    EVENT_TIME: ClassVar[NoEventTime] = NO_EVENT_TIME
    DEFAULT_DIMENSIONS: ClassVar[dict[str, str]] = {
        "git.host": "github.com",
        "github.surface": "actions",
        "github.observation": "declaration",
    }
    DEFAULT_DISPLAY: ClassVar[dict[str, Any]] = {
        "tap_viz": {
            "shape": "round-rectangle",
            "colors": {"fill": "#FFFFFF", "border": "#6E7781", "label": "#1F2328"},
        }
    }

    FIELD_CRUD_SCHEMA: ClassVar[dict[str, Any]] = {
        "scanner_version": {"type": "string", "minLength": 1},
        "persona": {"type": "string", "enum": list(PERSONAS)},
        "audit_set": {"type": "array", "items": {"type": "string"}},
        "skipped_audits": {"type": "array", "items": {"type": "string"}},
        "outcome": {"type": "string", "enum": list(OUTCOMES)},
        "source_collection_job": {"type": ["string", "null"]},
        "started_at": {"type": ["string", "null"]},
        "finished_at": {"type": ["string", "null"]},
        "repositories_scanned": {"type": "integer", "minimum": 0},
        "workflows_evaluated": {"type": "integer", "minimum": 0},
        "workflows_parse_failed": {"type": "integer", "minimum": 0},
        "workflows_skipped": {"type": "integer", "minimum": 0},
        "workflows_no_yaml": {"type": "integer", "minimum": 0},
        "counts_by_audit": _COUNTS_SCHEMA,
        "counts_by_severity": _COUNTS_SCHEMA,
        "tags": {"type": "object"},
    }
    FIELD_VALIDATION_SCHEMA: ClassVar[dict[str, Any]] = {
        "scanner_version": {"validation": "jsonschema", "schema": {"type": "string", "minLength": 1}},
        "persona": {"validation": "jsonschema", "schema": {"type": "string", "enum": list(PERSONAS)}},
        "audit_set": {"validation": "jsonschema", "schema": {"type": "array", "items": {"type": "string"}}},
        "skipped_audits": {"validation": "jsonschema", "schema": {"type": "array", "items": {"type": "string"}}},
        "outcome": {"validation": "jsonschema", "schema": {"type": "string", "enum": list(OUTCOMES)}},
        "source_collection_job": {"validation": "jsonschema", "schema": {"type": ["string", "null"]}},
        "repositories_scanned": {"validation": "jsonschema", "schema": {"type": "integer", "minimum": 0}},
        "workflows_evaluated": {"validation": "jsonschema", "schema": {"type": "integer", "minimum": 0}},
        "workflows_parse_failed": {"validation": "jsonschema", "schema": {"type": "integer", "minimum": 0}},
        "workflows_skipped": {"validation": "jsonschema", "schema": {"type": "integer", "minimum": 0}},
        "workflows_no_yaml": {"validation": "jsonschema", "schema": {"type": "integer", "minimum": 0}},
        "counts_by_audit": {"validation": "jsonschema", "schema": _COUNTS_SCHEMA},
        "counts_by_severity": {"validation": "jsonschema", "schema": _COUNTS_SCHEMA},
        "tags": {"validation": "jsonschema", "schema": {"type": "object"}},
        # Datetime fields are typed Django DateTimeFields — their own validation applies.
    }
    CREATE_REQUIRED: ClassVar[list[str]] = ["scanner_version", "persona"]

    scanner_version = models.CharField(max_length=64, blank=True, default="", db_index=True)
    persona = models.CharField(max_length=16, blank=True, default="Auditor")
    audit_set = models.JSONField(default=list, blank=True)
    # The audits zizmor refused to run, and why — DERIVED per run from the binary's own `-vv`
    # registry diagnostics, never a list authored here. *Observed* 2026-09-10 on 1.30.0: five, not
    # the four the prior-art survey guessed (`impostor-commit`, `ref-confusion`,
    # `known-vulnerable-actions`, `stale-action-refs`, `ref-version-mismatch`).
    skipped_audits = models.JSONField(default=list, blank=True)
    outcome = models.CharField(max_length=16, blank=True, default="running", db_index=True)
    # The github_core collection job (entity id) whose rows this run read — provenance, not timing.
    source_collection_job = models.CharField(max_length=64, blank=True, default="")
    started_at = models.DateTimeField(null=True, blank=True, db_index=True)
    finished_at = models.DateTimeField(null=True, blank=True)
    repositories_scanned = models.IntegerField(default=0)
    workflows_evaluated = models.IntegerField(default=0)
    workflows_parse_failed = models.IntegerField(default=0)
    workflows_skipped = models.IntegerField(default=0)
    # First light (2026-09-02): 39 of 89 collected workflows carried no raw_yaml. Those are the
    # not-observed rows the spec insists on, and they get their own count rather than folding into
    # "skipped".
    workflows_no_yaml = models.IntegerField(default=0)
    counts_by_audit = models.JSONField(default=dict, blank=True)
    counts_by_severity = models.JSONField(default=dict, blank=True)
    tags = models.JSONField(default=dict, blank=True)

    class Meta(BaseModel.Meta):
        db_table = "zizmor__run"

    def validate(self) -> None:
        """Cross-field invariants: a completed outcome must carry evidence of the scan.

        `ok` / `partial` require the source collection it read, the audit set it ran, start and
        finish times, and at least one workflow accounted for (evaluated, parse-failed, skipped or
        no-yaml). Any outcome other than `running` requires `started_at`.
        """
        errors: dict[str, list[str]] = {}
        if self.outcome != "running" and self.started_at is None:
            errors["started_at"] = [f"outcome '{self.outcome}' asserts an execution happened; started_at is required."]
        if self.outcome in COMPLETED_OUTCOMES:
            if not self.source_collection_job:
                errors["source_collection_job"] = ["a completed run must name the github_core collection job it read."]
            if not self.audit_set:
                errors["audit_set"] = ["a completed run must record the audit set it ran."]
            if self.finished_at is None:
                errors["finished_at"] = ["a completed run must record when it finished."]
            accounted = (
                self.workflows_evaluated + self.workflows_parse_failed + self.workflows_skipped + self.workflows_no_yaml
            )
            if accounted <= 0:
                errors["workflows_evaluated"] = [
                    "a completed run must account for at least one workflow (evaluated, parse-failed, skipped or no-yaml)."
                ]
        if errors:
            raise ValidationError(errors)

    def get_name(self) -> str:
        when = self.started_at.strftime("%Y-%m-%d %H:%M") if self.started_at else "unstarted"
        return f"zizmor {self.scanner_version} ({self.persona.lower()}) {when}".strip()

    def __str__(self) -> str:
        return self.get_name()
