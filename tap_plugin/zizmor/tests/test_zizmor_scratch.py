"""The scanner's files live in the run's own scratch, and nowhere else.

req-zizmor-collector-3 (`specs/spec-zizmor-v0.md`); tap's req-tap-plugin-datadir-scratch and
req-tap-plugin-datadir-scratch-env (v0.7.1, owner ruling PS3).

The materialized workflow tree goes in `ctx.scratch_dir()`. The scanner's working directory, `HOME`,
`TMPDIR` and XDG homes come from `ctx.scratch_env()`. Core makes that directory for the run alone and
removes it when the run ends, so the collector makes no temporary directory and removes nothing. A
context with no run behind it, or a scratch environment missing a variable, aborts the run before
anything is materialized: there is never a fallback to the system temporary directory.

The real binary runs here behind a thin wrapper that records what the process was actually given (its
working directory and environment) and touches its `HOME` and `TMPDIR`, then hands over to the
pinned zizmor. So these tests watch the child process itself, not the collector's intentions.
"""

from __future__ import annotations

import os
import stat
import tempfile
from pathlib import Path

import pytest
from tap.pytest_harness import isolated_registry
from tap_auth.actors import BOOTLOADER, acting_as, get_builtin_actor
from tap_cares.models import Collector
from tap_cares.registry import (
    collector_registry,
    reconcile_collector_nodes,
    register_collector,
)
from tap_cares.services import run_collection
from tap_plugins.datadir._scratch import SCRATCH_ENV_DIRS
from tap_plugins.seeding import resolve_tap_plugin, seed_plugin

from tap_plugin.zizmor.collectors.zizmor_collector import binary, identity
from tap_plugin.zizmor.collectors.zizmor_collector.collector import ZizmorCollector
from tap_plugin.zizmor.collectors.zizmor_collector.errors import ZizmorCollectorError
from tap_plugin.zizmor.models.run import ZizmorRun
from tap_plugin.zizmor.tests.run_context_support import (
    ScratchContext,
    bare_context,
    collector,
    scratch_context,
)
from tap_plugin.zizmor.tests.test_zizmor_corpus import (
    CORPUS_REPO,
    _seed_upstream_collection,
    _seed_workflow,
)

WORKFLOW_PATH = ".github/workflows/ci.yml"
WORKFLOW_YAML = (
    "name: ci\non: push\npermissions: {}\njobs:\n  b:\n    runs-on: ubuntu-latest\n    steps:\n"
    "      - run: echo hello\n"
)
SEEN_KEYS = ("cwd", *binary.SCRATCH_ENV_VARS, "GH_TOKEN", "ZIZMOR_OFFLINE")


@pytest.fixture
def system_tmp(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """The system temporary directory, redirected to a watched empty directory for the test."""
    path = tmp_path / "system-tmp"
    path.mkdir()
    monkeypatch.setenv("TMPDIR", str(path))
    monkeypatch.setattr(tempfile, "tempdir", str(path))
    return path


@pytest.fixture
def wrapped_zizmor(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """The pinned zizmor behind a wrapper that records each scan's cwd and environment to `tmp_path/seen`.

    `--version` passes straight through, so the collector's version gate still holds the real binary
    to the pin. A scan writes into `$HOME` and `$TMPDIR` first, as a tool keeping a cache would.
    """
    real = binary.locate()
    wrapper = tmp_path / "zizmor-wrapper"
    seen = tmp_path / "seen"
    wrapper.write_text(
        "#!/bin/sh\n"
        f'if [ "$1" = "--version" ]; then exec "{real}" --version; fi\n'
        f'printf "%s\\n" "$(pwd)" "$HOME" "$TMPDIR" "$XDG_CACHE_HOME" "$XDG_DATA_HOME" "$XDG_STATE_HOME" '
        f'"${{GH_TOKEN:-}}" "${{ZIZMOR_OFFLINE:-}}" > "{seen}"\n'
        'mkdir -p "$HOME/.cache/zizmor" && touch "$HOME/.cache/zizmor/state" "$TMPDIR/zizmor-work"\n'
        f'exec "{real}" "$@"\n'
    )
    wrapper.chmod(wrapper.stat().st_mode | stat.S_IXUSR)
    monkeypatch.setattr(binary, "locate", lambda: wrapper)
    return seen


def _seed_one_workflow() -> None:
    _seed_upstream_collection()
    _seed_workflow(path=WORKFLOW_PATH, raw_yaml=WORKFLOW_YAML, workflow_id=777_001)


def _seen(path: Path) -> dict[str, str]:
    return dict(zip(SEEN_KEYS, path.read_text(encoding="utf-8").splitlines(), strict=True))


def test_the_scanners_cwd_home_tmpdir_and_xdg_homes_are_the_runs_scratch(
    db: None, tmp_path: Path, system_tmp: Path, wrapped_zizmor: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("GH_TOKEN", "never-reaches-the-scanner")
    _seed_one_workflow()
    zizmor = collector()
    ctx = scratch_context(zizmor, tmp_path)

    zizmor.run(ctx)

    assert ctx.report.error_count() == 0, ctx.report.entries("error")
    assert ZizmorRun.objects.count() == 1
    seen = _seen(wrapped_zizmor)
    env = ctx.scratch_env()
    assert {name: seen[name] for name in binary.SCRATCH_ENV_VARS} == env
    assert Path(seen["cwd"]).resolve() == Path(env["HOME"]).resolve(), "the scanner runs in its scratch home"
    for name in binary.SCRATCH_ENV_VARS:
        assert Path(seen[name]).is_dir() and Path(seen[name]).resolve().is_relative_to(ctx.run_dir.resolve())
    assert seen["GH_TOKEN"] == "" and seen["ZIZMOR_OFFLINE"] == "1"


def test_one_run_node_per_run_keyed_on_cores_run_id(
    db: None, tmp_path: Path, system_tmp: Path, wrapped_zizmor: Path
) -> None:
    """req-zizmor-run-3: the run node is run-minted, and the same run's batch imported twice is one node.

    The collector sends the node's entity id (derived from the collection job) and no `tap_run_id`. The second
    import in the same job must find the same row by both the id and the key. The stamp here is the test
    context's (`run_context_support`); the next test reads core's own.
    """
    _seed_one_workflow()
    zizmor = collector()
    ctx = scratch_context(zizmor, tmp_path)

    zizmor.run(ctx)
    first = ZizmorRun.objects.get()
    # The same job again, as a re-import of the run's batch: a context reports one run, so it is a new one.
    again_dir = tmp_path / "again"
    again_dir.mkdir(mode=0o700)
    again_ctx = ScratchContext(zizmor, again_dir)
    zizmor.run(again_ctx)

    for each in (ctx, again_ctx):
        assert each.report.error_count() == 0, each.report.entries("error")
    again = ZizmorRun.objects.get()
    assert again.entity_id == first.entity_id == identity.run_id(zizmor.config.collection_job_entity_id)
    assert str(again.tap_run_id) == str(first.tap_run_id) == str(zizmor.config.collection_job_entity_id)


@pytest.mark.django_db(transaction=True, databases=["default", "search_readonly"])
def test_a_real_run_stamps_the_run_node_with_the_jobs_id() -> None:
    """req-zizmor-run-3, through core's `run_collection`: the collector names no run and core fills the stamp."""
    _seed_one_workflow()
    with isolated_registry(collector_registry):
        register_collector(
            key="zizmor", scope="zizmor", cls=ZizmorCollector, name="zizmor", description="fixture"
        )
        reconcile_collector_nodes()
        # A not-configurable collector runs on the configuration its plugin seeds.
        actor = get_builtin_actor(BOOTLOADER)
        with acting_as(actor):
            (seeded,) = seed_plugin(resolve_tap_plugin("zizmor"), actor=actor, bundle_name="run_configuration")
        assert seeded.read_error is None and not seeded.result.errors, seeded
        job = run_collection(Collector.objects.get(collector_registry="zizmor:zizmor"))
    job.refresh_from_db()
    assert (job.status, job.conclusion) == ("complete", "complete"), job.report

    run = ZizmorRun.objects.get()
    assert run.tap_run_id == job.entity_id
    assert run.entity_id == identity.run_id(job.entity_id)


def test_nothing_is_written_outside_the_runs_scratch(
    db: None, tmp_path: Path, system_tmp: Path, wrapped_zizmor: Path
) -> None:
    """The workflow tree, the scanner's home and its temporary files are all inside the run's scratch;
    the system temporary directory stays empty, and the collector leaves nothing it must clean up."""
    _seed_one_workflow()
    zizmor = collector()
    ctx = scratch_context(zizmor, tmp_path)

    zizmor.run(ctx)

    assert ctx.report.error_count() == 0, ctx.report.entries("error")
    assert list(system_tmp.iterdir()) == []
    assert (ctx.run_dir / "workflows" / CORPUS_REPO / WORKFLOW_PATH).read_text(encoding="utf-8") == WORKFLOW_YAML
    assert (ctx.run_dir / "home" / ".cache" / "zizmor" / "state").is_file()
    assert (ctx.run_dir / "tmp" / "zizmor-work").is_file()
    assert sorted(p.name for p in tmp_path.iterdir()) == ["run", "seen", "system-tmp", "zizmor-wrapper"]
    assert ctx.scratch_dir_calls == 1 and ctx.scratch_env_calls == 1, "the scratch is asked of the run once"


def test_a_context_with_no_run_behind_it_aborts_and_never_falls_back(
    db: None, tmp_path: Path, system_tmp: Path, wrapped_zizmor: Path
) -> None:
    """Core gives a context with no run no scratch (`ScratchUnavailable`); the run aborts before scanning."""
    _seed_one_workflow()
    zizmor = collector()
    ctx = bare_context(zizmor)

    with pytest.raises(ZizmorCollectorError, match="scratch"):
        zizmor.run(ctx)

    assert [e["message_code"] for e in ctx.report.entries("error")] == ["SCRATCH_UNAVAILABLE"]
    assert ZizmorRun.objects.count() == 0
    assert not wrapped_zizmor.exists(), "nothing was scanned"
    assert list(system_tmp.iterdir()) == []


@pytest.mark.parametrize("dropped", binary.SCRATCH_ENV_VARS)
def test_a_partial_scratch_environment_aborts_rather_than_run_half_contained(
    db: None, tmp_path: Path, system_tmp: Path, wrapped_zizmor: Path, dropped: str
) -> None:
    class Partial(ScratchContext):
        def scratch_env(self) -> dict[str, str]:
            env = super().scratch_env()
            del env[dropped]
            return env

    _seed_one_workflow()
    zizmor = collector()
    run_dir = tmp_path / "run"
    run_dir.mkdir(mode=0o700)
    ctx = Partial(zizmor, run_dir)

    with pytest.raises(ZizmorCollectorError, match=dropped):
        zizmor.run(ctx)

    assert [e["message_code"] for e in ctx.report.entries("error")] == ["SCRATCH_UNAVAILABLE"]
    assert not wrapped_zizmor.exists(), "nothing was scanned"
    assert not (run_dir / "workflows").exists(), "nothing was materialized"
    assert list(system_tmp.iterdir()) == []


def test_the_required_variables_are_the_ones_core_sets() -> None:
    assert set(binary.SCRATCH_ENV_VARS) == set(SCRATCH_ENV_DIRS)


def test_the_scan_environment_carries_nothing_else_from_the_parent(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GITHUB_TOKEN", "never-reaches-the-scanner")
    scratch = {name: f"/run/scratch/{name.lower()}" for name in binary.SCRATCH_ENV_VARS}

    env = binary.scan_environment(scratch)

    assert env == {"PATH": os.environ.get("PATH", ""), **scratch, "ZIZMOR_OFFLINE": "1"}


def test_the_scan_environment_is_an_allowlist_whatever_the_scratch_env_carries() -> None:
    """Only the five scratch variables are taken from `ctx.scratch_env()`: a key it gained (a token, a proxy)
    never reaches the scanner, and `ZIZMOR_OFFLINE` cannot be overridden (#96 review, Grok)."""
    scratch = {name: f"/run/scratch/{name.lower()}" for name in binary.SCRATCH_ENV_VARS}

    env = binary.scan_environment(
        {**scratch, "GH_TOKEN": "never-reaches-the-scanner", "HTTPS_PROXY": "http://proxy", "ZIZMOR_OFFLINE": "0"}
    )

    assert set(env) == {"PATH", *binary.SCRATCH_ENV_VARS, "ZIZMOR_OFFLINE"}
    assert env["ZIZMOR_OFFLINE"] == "1"
