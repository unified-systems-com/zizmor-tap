# zizmor-tap

**TAP zizmor plugin — GitHub Actions workflow audits, consumed offline onto the grid.**

> Status: pre-alpha skeleton (2026-09-02). Nothing collects yet; the spec is the plan.

## What this plugin owns

- A **derived, offline collector** (`zizmor:zizmor`): reads the workflow YAML
  [github_core](https://github.com/unified-systems-com/github-core-tap) has already
  landed on the grid, runs the pinned [zizmor](https://docs.zizmor.sh/) binary over it with
  `--offline`, and lands typed findings attached to the workflow and job they concern. No forge
  access, no credential, no network.
- The finding and run vocabulary (`zizmor__finding`, `zizmor__run`), the edges to github_core's
  workflow and job nodes, and the landing / run / finding pages with their panel types.

## What lives elsewhere

- The GitHub vocabulary (workflows, jobs, rulesets, runs) and the credential that observes an
  organization: **github_core**. This plugin never holds a credential.
- The product that mounts these findings beside rulesets, run history and credentials:
  **git-serious** (`git-serious-tap`, `req-git-serious-workflow-lint-findings`).
- The scanner itself: **zizmor** (zizmorcore, MIT), pinned exactly as a PyPI wheel in
  `pyproject.toml`. This plugin authors no audit.

## Read first

- `specs/spec-zizmor-v0.md` — the plugin specification: identity, philosophy, the binary shape
  (pinning, SBOM, FIPS, alerts), every requirement with acceptance criteria, models, edges, GRIFT.
- The CI/CD security prior art behind the "consume, do not rebuild" verdict:
  `git-serious-tap/docs/doc-git-serious-cicd-security-prior-art.md` §2.4.

## Scope (v0)

| Surface | State |
| --- | --- |
| Models | `zizmor__finding`, `zizmor__run` — planned (`req-zizmor-finding`, `req-zizmor-run`) |
| Edges | `PRODUCED`, `SCANNED`, `FLAGS_WORKFLOW`, `FLAGS_JOB` — planned |
| Collector | offline, derived, persona `auditor` — planned (`req-zizmor-collector`) |
| Trigger | own schedule + boot-record first light — planned (`req-zizmor-trigger`) |
| Pages / panels | `/zizmor`, `/zizmor/runs/<id>`, `/zizmor/findings/<id>` — planned |
| Boot records | corpus-fed in-package record + `ci/nightly.boot.json` — planned (`req-zizmor-record`) |

## Requires

- tap **>= 0.10.1**. tap 0.10 is a breaking release: it boots fresh grids only, requires
  `install.offline` in boot records and `at_most_one_live_per_source` on every edge type, requires
  a collector's run configuration to state `reconcile_authority` and `reconcile_budget`, and serves
  pages under a policy that runs no inline script. During the candidates the floor was rc.2 and not rc.1 because rc.2 was
  the first 0.10 tag in which a re-imported edge is not versioned for its name. The collector keeps the materialized workflow tree in the run's own scratch
  (`ctx.scratch_dir()`) and runs zizmor with its working directory, `HOME`, `TMPDIR` and XDG homes
  from `ctx.scratch_env()` (0.7.1); core removes that scratch when the run ends. The `ci` record
  carries the 0.7.1 boot-record identity block (tap#1759). The collector reports through the run
  context (`run(self, ctx)`, the 0.6.4 run report), declares a run configuration (0.6.0), and the
  plugin ships one `0001_baseline` migration generated against tap v0.6.4 (the 0.6.0 reset). A
  database migrated on the pre-0.6 chain is reloaded, not migrated.
- github_core **>= 0.16.0**, its release on tap 0.10. The `ci` record pins v0.16.0 and
  its dependencies at their tap 0.10 releases. Since github_core 0.15.3 both its collectors are
  configurable: their configurations name the `github_core:collector` credential, so a record that
  collects from GitHub seeds its own GitHub configuration, and the credential-free `ci` record
  seeds none (it does not seed github_core's `run_configuration` bundle, which only deletes 0.15's
  not-configurable seeds). A grid that ran github_core 0.15.2 boots a later release only from a
  fresh volume until tap#1502 lets boot delete those seeds.
- The seeded schedule targets the collector's one run configuration
  (`grift/run-configuration.grift.json`), never the collector itself; zizmor's own collector stays
  not-configurable and credential-free.

## Running it

> **Status:** not installable yet. The two boot records below land with `req-zizmor-record`
> and the collector (`req-zizmor-collector`); this section is the front door they will open.

Two records ship inside the package, and the `--from` pointer fetches either straight from this
repository — the tap clone carries nothing zizmor-specific:

| Record | What it does | Credentials |
| --- | --- | --- |
| `zizmor` | Seeds the **corpus bundle** (known-bad workflows from zizmor's own test data) and fires the collector offline. Sixty seconds from nothing to `/zizmor` showing real findings. Kick the tires; nothing leaves the box. | none |
| `zizmor-live` | Installs github_core, fires its collector against **your** GitHub organization, then fires zizmor over what it collected. | the github_core credential (a read-only GitHub App) |

```bash
mkdir -p ~/tap-sessions
git clone https://github.com/unified-systems-com/tap.git ~/tap-sessions/main
cd ~/tap-sessions/main
scripts/spawn-session.sh zz --from git+https://github.com/unified-systems-com/zizmor-tap@vX.Y.Z#zizmor        # corpus, no credentials
scripts/spawn-session.sh zz --from git+https://github.com/unified-systems-com/zizmor-tap@vX.Y.Z#zizmor-live   # your org
```

You do not need the credential right before running the live record: the record *declares* what it
needs, the boot preflight names exactly what is missing or dead in seconds, and an AI assistant
attached to the session closes the gap — `/provision-secrets` reads the declaration, and
`create-github-app` (shipped by github_core) mints the least-privilege App from the collection
manifest and proves it end to end. The failure output is the setup guide.

**The easier way:** open an AI coding assistant in `~/tap-sessions/main` and say "run zizmor
against my organization". The `/get-started` skill drives the host prep and the spawn; the
provisioning skills drive the credential.

## Developing it

```bash
scripts/spawn-session.sh zz-dev --boot-file <this repo>/tap_plugin/zizmor/boot/zizmor.boot.json --dev-plugins zizmor,github_core
python -m tap_plugins.validate_plugin tap_plugin/zizmor          # structure (Django-free)
python -m tap.preboot --profile <profile>                        # conformance + dependency gates
manage.py plugins                                                # load report + dependency edges
```

Licensed under Apache-2.0 (see `LICENSE`). zizmor is MIT-licensed; the corpus bundle vendors a
subset of its integration test data with attribution (`req-zizmor-record`).
