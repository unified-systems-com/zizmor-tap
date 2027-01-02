# Changelog

## [0.5.1](https://github.com/unified-systems-com/zizmor-tap/compare/v0.5.0...v0.5.1) (2027-01-02)


### Bug Fixes

* require tap 0.10.0 ([e5d56b5](https://github.com/unified-systems-com/zizmor-tap/commit/e5d56b5651b44ada3966c42a282802b37d92bae0))
* require tap 0.10.1 ([0773bfd](https://github.com/unified-systems-com/zizmor-tap/commit/0773bfddb9197c4e9797cbb0bb1039f83390b4f2))
* require tap 0.10.1 ([9126bec](https://github.com/unified-systems-com/zizmor-tap/commit/9126bec255c4c87364253f98f3f3535b736721ca))

## [0.5.0](https://github.com/unified-systems-com/zizmor-tap/compare/v0.4.1...v0.5.0) (2027-01-01)


### ⚠ BREAKING CHANGES

* needs tap 0.10.0-rc.2 or later and a fresh grid.

### Bug Fixes

* run on tap 0.10 ([5fe88f8](https://github.com/unified-systems-com/zizmor-tap/commit/5fe88f8d27f69070407186078e8c4b1881fe8682))

## [0.4.1](https://github.com/unified-systems-com/zizmor-tap/compare/v0.4.0...v0.4.1) (2026-12-08)


### Bug Fixes

* **grift:** seeded CARES nodes inherit their dimension from core ([c250e98](https://github.com/unified-systems-com/zizmor-tap/commit/c250e98a52a8f79a65c744a85307063d5ca43eeb))
* **grift:** seeded CARES nodes inherit their dimension from core ([f528ccf](https://github.com/unified-systems-com/zizmor-tap/commit/f528ccf7dfca4467863bc1fccfe3cbea0fcad811))
* raise the tap floor to v0.7.1 (tap[#1760](https://github.com/unified-systems-com/zizmor-tap/issues/1760)); github_core v0.15.5; zizmor runs in the run's scratch ([0975ea1](https://github.com/unified-systems-com/zizmor-tap/commit/0975ea197af1366a689a4f2995870b7ad33a74c8))
* raise the tap floor to v0.7.1 (tap[#1760](https://github.com/unified-systems-com/zizmor-tap/issues/1760)); github_core v0.15.5; zizmor runs in the run's scratch ([a9f65ec](https://github.com/unified-systems-com/zizmor-tap/commit/a9f65ec9d2b1287a47376e70bacbcbc223f8038e))
* zizmor's environment takes only the five scratch variables ([#96](https://github.com/unified-systems-com/zizmor-tap/issues/96) review) ([c247676](https://github.com/unified-systems-com/zizmor-tap/commit/c247676473aebfdecf842b27c0b4c439927eade4))

## [0.4.0](https://github.com/unified-systems-com/zizmor-tap/compare/v0.3.0...v0.4.0) (2026-12-03)


### ⚠ BREAKING CHANGES

* **boot:** the ci record installs github_core v0.15.3, whose github_core:collector envelope holds only the token or App id/key, app_slug and api_base_url; owner, repos and initial_run_limit move to a run configuration and an envelope still carrying them is refused. A grid that ran github_core 0.15.x boots this record only from a fresh volume until tap#1502 lets boot delete the old not-configurable seeds. Requires tap 0.6.4.

### Features

* **boot:** repin the ci record to configurable github_core v0.15.3 ([78fea23](https://github.com/unified-systems-com/zizmor-tap/commit/78fea23b318c992e198687e4d40b58d1e68de512))

## [0.3.0](https://github.com/unified-systems-com/zizmor-tap/compare/v0.2.3...v0.3.0) (2026-12-03)


### ⚠ BREAKING CHANGES

* requires tap 0.6.4; a database migrated on the pre-0.6 chain must be reloaded.
* requires tap 0.6.4 and github_core 0.15.2. The pre-0.6 migration chain is replaced by 0001_baseline, so a database migrated on the old chain must be reloaded.

### Features

* cut over the zizmor collector to the run report (tap[#1447](https://github.com/unified-systems-com/zizmor-tap/issues/1447)) ([2971e23](https://github.com/unified-systems-com/zizmor-tap/commit/2971e23fb287b198f3661c2578303650885e9850))
* cut over to tap v0.6.4 (0.6 baseline reset, run configuration) ([8c96b7a](https://github.com/unified-systems-com/zizmor-tap/commit/8c96b7a5bbb2ae54c25d092e3b44cbc76136c131))
* ship 0001_baseline and refresh the ci record digest ([6f3e819](https://github.com/unified-systems-com/zizmor-tap/commit/6f3e8190d592d92a7cf3b3ca6d002a65dec98a89))

## [0.2.3](https://github.com/unified-systems-com/zizmor-tap/compare/v0.2.2...v0.2.3) (2026-11-25)


### Bug Fixes

* ship the history event-time migration on the tap v0.5.0 floor ([a56d55c](https://github.com/unified-systems-com/zizmor-tap/commit/a56d55cca6040499af2d88118cee4b0f08b22c3b))
* ship the history event-time migration on the tap v0.5.0 floor ([1975bc4](https://github.com/unified-systems-com/zizmor-tap/commit/1975bc4a3998a7f6d264229fee00691fd23bebc6))

## [0.2.2](https://github.com/unified-systems-com/zizmor-tap/compare/v0.2.1...v0.2.2) (2026-11-25)


### Bug Fixes

* **grift:** the collector writes core's format "1" header instead of "0" ([7648ce5](https://github.com/unified-systems-com/zizmor-tap/commit/7648ce529959bc22899ca32f749bef7f1e5c6a87))
* **grift:** the collector writes core's format "1" header instead of "0" ([235262b](https://github.com/unified-systems-com/zizmor-tap/commit/235262bda4979f2f495337e897dcb4b7d1282ccb))

## [0.2.1](https://github.com/unified-systems-com/zizmor-tap/compare/v0.2.0...v0.2.1) (2026-11-24)


### Features

* declare event time for every model (tap v0.4.7) ([3d416db](https://github.com/unified-systems-com/zizmor-tap/commit/3d416dbc80752c49399a33ae340e1f1b3d356432))
* declare event time for every model (tap v0.4.7) ([ca76684](https://github.com/unified-systems-com/zizmor-tap/commit/ca76684658ec6be568a4f964538ca193fb46d806))
* tap v0.4.9 — spine copies migration, format "1" documents ([5c94b3b](https://github.com/unified-systems-com/zizmor-tap/commit/5c94b3bd37a7de1af28ccdafefd4d8cff6bca3f7))
* tap v0.4.9 — spine copies migration, format "1" documents ([071dd2a](https://github.com/unified-systems-com/zizmor-tap/commit/071dd2a91716368fdeecd9a38c7e738ec3e60a31))

## [0.2.0](https://github.com/unified-systems-com/zizmor-tap/compare/v0.1.1...v0.2.0) (2026-11-16)


### ⚠ BREAKING CHANGES

* zizmor's findings, runs and edges carry git.host where they carried github.platform. A filter on the old key matches nothing.

### Bug Fixes

* **ci-record:** pin the dependency releases that carry their Dimension seeds ([26eb785](https://github.com/unified-systems-com/zizmor-tap/commit/26eb785ad17c136aac213e645e7256e0e3ee87a9))
* **ci-record:** pin the dependency releases that carry their Dimension seeds ([94aa66f](https://github.com/unified-systems-com/zizmor-tap/commit/94aa66fbe5951143a93c355837a3ab00d44ef92b))
* scope zizmor's rows by git.host; declare zizmor.scanner_version ([291dfd3](https://github.com/unified-systems-com/zizmor-tap/commit/291dfd3599247fa3f83b5d5ca243df54b969078e))
* the rename migration reverses for real; say why batch rows are not touched ([984701b](https://github.com/unified-systems-com/zizmor-tap/commit/984701b6ce09b49b62aef7f4e0189771e6c6753c))

## [0.1.1](https://github.com/unified-systems-com/zizmor-tap/compare/v0.1.0...v0.1.1) (2026-11-05)


### Bug Fixes

* **deps:** depend on github-core-tap and track the current cores ([7009960](https://github.com/unified-systems-com/zizmor-tap/commit/70099603ba2246f899e2e69fb9fdecc722082f22))
* **deps:** depend on github-core-tap and track the current cores ([2556919](https://github.com/unified-systems-com/zizmor-tap/commit/2556919a188c31dea5d1be33a5688eb94a521f9b))
* **manifest:** raise the core floor to 0.3.0 ([2379f96](https://github.com/unified-systems-com/zizmor-tap/commit/2379f96e7bded4881f74fbfa09c0c90dbd866506))
