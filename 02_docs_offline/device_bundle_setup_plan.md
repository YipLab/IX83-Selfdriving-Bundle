# IX83-Automation device bundle setup plan

## Documentation recheck 2026-12-16

The current source checkpoint below supersedes older dated checkout identities.
Stop-and-snap series supports `single` and `opto_split_dual` only; it refuses
`sequential_dual`. Grid-snap and revisit support does not imply series support.
The app lock still selects planner `c0eff86b984c759545d04f1e4c75964232114ea6`;
new hybrid candidate construction belongs to bundle planner `44e6047`, while
the app consumes resolved route JSON. Qualify that producer/consumer boundary
before any separately authorized dependency change; no lock update is required
merely to consume route JSON.

The in-memory package guide now describes reproducible test scope rather than
local validation outcomes. Its exact prior assertions are preserved in the
[private review record](../08_session_logs/20261216T_daily_documentation_review/README.md).
Prioritize bounded retention and cancellation/shutdown tests before wiring the
live producer, then qualify exact-build GUI delivery and physical timing in
separately authorized runs. Static documentation checks add no runtime evidence.

## Documentation recheck 2026-12-15

The committed inspection-dock contracts retain recorded replay only; host
Qt/OpenGL click-through and a live completed-visit producer remain unqualified.
The review-page guide now matches the declared PyQt6-WebEngine dependency and
pre-application import hook. Private rehearsal provenance is retained in the
[parent review record](../08_session_logs/20261215T_daily_documentation_review/README.md),
not in the upstreamable inspection-dock contract. Next qualify embedded review
loading and fallback on the exact installed build, then completed-visit delivery,
cancellation and shutdown before live GUI acceptance.

The 15 December remote monitor records a dependency proposal only; it changes
no local dependency or adoption status. Review subscription, service lifecycle
and metadata compatibility before any separately authorized upgrade.

## Manhattan sample-extent survey live-composition checkpoint 2026-12-16

Follow-up on the same day: app `aa6a820` (on top of `b19bfc6`) fixes
`wire_live_rtaspt`/`wire_planner` so `sig_live_mosaic` reaches both
`ImageView.update_live_mosaic` (main viewer `live-sample-map` layer) and
Coverage Preview; previously only Coverage Preview received live-map snapshots
once that view existed, leaving the running session's main canvas with just the
raw camera layer. App `6896e8c` then fixed the remaining blank Vispy canvas:
the derived app had added `PyQt6-WebEngine` and eagerly imported WebEngine
before `QApplication` and constructed `QWebEngineView` for the saved-snap review
dock at session build, unlike the original Mimir design (which simply calls
`get_qapp()` and creates no WebEngine view). The layer data, thumbnail and
contrast limits were valid; the canvas was black because eager WebEngine/Chromium
OpenGL initialization interfered with the embedded napari canvas. `6896e8c`
keeps shared-context preparation attribute-only and defers `QWebEngineView`
creation to the first review-page load. Local
`feat/device_bundle_composition` is now 12 commits ahead of origin; focused
live/wiring tests report 33 passed and the GUI/WebEngine tests pass. A running
Redsun window must be restarted to pick up both changes. See the
[same session record](../08_session_logs/20261216T_manhattan_extent_survey/README.md).

Follow-up 3 on the same day: app `7cf6b32` adds the operator-facing live-map
controls and related fixes. `Pause live map` / `Resume live map` in Coverage
preview drives `LivePresenter` and `PlannerPresenter`; paused maps stay frozen
while camera acquisition continues, are distinct from registration-loss
`paused`, and resume from the same map. `Copy revisit XY` copies the nearest
mapped revisit target to the clipboard with retry and confirmed feedback, and
is explicitly copy-only (stage motion remains `reclaim_live_mosaic_position`).
The acquisition widget's scan geometry preview now animates a playhead, trail
and active sensor footprint during a running plan, following numeric progress
when available and stepping corner-by-corner otherwise. `collect_gated_flatfield_scan`
now retries progressively relaxed clipped-fraction/intensity gates after an
empty-gate RTASPT failure and records every attempt and the effective gate in
the flatfield provenance. See the [same session record](../08_session_logs/20261216T_manhattan_extent_survey/README.md).

Follow-up 4 on the same day: app `899ce4f` (squashed from app commits
`f14de88`, `daabdc0` and `ae28bbd`) fills the Positioner widget's visible
X/Y go-to target fields from Coverage preview's `Copy revisit XY` (via
`JogPositionerView.set_xy_targets`, skipping the hidden duplicate XY alias);
the operator confirms with each axis Go button and the button never commands
motion. The clipboard copy remains opportunistic. The scan geometry visualizer
gained a local `Play preview animation` / `Stop preview` control that plays the
planned path without running the plan or touching hardware. The extra
`stream_live_mosaic_preview` plan is hidden from the operator plan list (kept
only as an internal helper), and `live_stream` now has a `diskless` option that
keeps live view/Event documents/live map running without capture or disk
writes. Broom capture plans continue to drive their own planner live-map
previews through their existing `mosaic_preview` option; converting the native
broom capture stores themselves to a diskless option remains open. See the
[same session record](../08_session_logs/20261216T_manhattan_extent_survey/README.md).

The application tree is now at `899ce4f`; local
`feat/device_bundle_composition` is fast-forwarded to the same commit (17 ahead
of `origin/feat/device_bundle_composition`, not pushed). The previous
`c0ebf5e` checkpoint and the historic squash remain as recorded below; planner
`44e6047` and RTASPT `2fc56f2` are unchanged. One unrelated local edit to
`docs/in_memory_execution.md` remains uncommitted in the app working tree and
was preserved.

`LivePresenter.run_manhattan_extent_survey` was updated to use the recent
live-composition and real-time GUI stack:

- `stage` is now a required `BroomStageProtocol` device parameter, so the GUI
  offers a stage selector in camera+stage sessions and hides the action in
  no-stage sessions. The plan moves the bounded Manhattan grid around the
  captured anchor, enforces `max_abs_um` before motion, and returns to the anchor
  on success or failure.
- Every captured tile frame is mapped in order by a bounded background
  `TileMosaicWorker` (queue depth 4), overlapping mapping with stage travel and
  capture. Worker errors re-raise on the plan thread and cleanup still returns
  the stage.
- The live map now uses the recent `StripMosaicPreview` options through a shared
  builder: target box/target coverage, border crops, sparse tiled canvas
  (`max_tiles`), mipmap preview bound (`max_preview_dim`), overwrite mode,
  CPU/GPU registration, flatfield/split-mode matching and optional hand-eye
  delivered-pixel-to-stage prediction/residual summary. `snapshot()` bounds
  ordinary UI publication to 200 ms; a forced final snapshot is emitted after
  drain.
- New `presenter/live_mosaic.py` shares `build_live_mosaic_preview`,
  `match_flatfield_to_split_mode`, `parse_pixel_to_stage_matrix`,
  `border_crop_fractions`, `target_box_size_px`, `acquire_2d_frame` and
  `TileMosaicWorker` between the Manhattan extent search, the snap-survey
  `PlannerDocuments` live map, passive/stream preview configuration and the
  stream preview action. The snap survey keeps event/sidecar ordering
  synchronous; stream and extent actions use ordered worker processing.
- `view/geometry_preview.py` now reads the actual Manhattan
  `step_x_um`/`step_y_um`/`radius_x`/`radius_y` parameters and draws the grid
  domain and anchor-centred envelope; `blank_rule` is a GUI dropdown.

Evidence: [extent-survey session record](../08_session_logs/20261216T_manhattan_extent_survey/README.md).
New `tests/test_manhattan_extent_survey.py` has 6 passing tests; the consolidated
live/GUI/plan run recorded 96 passed and 9 skipped, with Ruff check/format and
changed-doc link/fence/whitespace checks clean. These are hardware-free tests
and offscreen page/spec checks; a CUA capability check found no running
Redsun/napari window to observe, and no live GUI/OpenGL, hardware stage motion,
GPU throughput or physical acceptance is claimed.

Limits/next gates: run an authorized host-side IX83 GUI session to verify the
plan page, stage selection, live map responsiveness and cancellation; 2D tile
frames are not passed through TDI/RTASPT tracking; residuals use commanded stage
targets plus a hand-eye matrix rather than exposure-associated poses; camera
footprint overlap is not inferred from step/radius. `stream_live_mosaic_preview`
now uses explicit trigger/read frames for the disk-free path and does not claim
run-document event coverage.

## Survey/revisit modes, hybrid method 8 and in-memory checkpoint 2026-12-15

The current application tree is at app `c0ebf5e` on
`codex/split-detector-astigmatism`; the local `feat/device_bundle_composition`
branch is fast-forwarded to the same commit (9 ahead of
`origin/feat/device_bundle_composition`, which remains `7cc789d`). Before the
two new feature commits, the 40 non-pushed app commits from `7cc789d` to
`1aeec0d` were consolidated into seven larger commits, `aef17bc`…`3f33ff3`,
with a tree identical to `1aeec0d`; local backups are
`backup/pre-squash-20261215` (`1aeec0d`) and
`backup/feat-pre-squash-20261215` (`0cab6b9`). The two new commits are
`c1a7493` (explicit survey/revisit color modes, broom speed brackets and hybrid
method-8 revisit) and `c0ebf5e` (in-memory diskless execution, tracking preview
and inspection dataset). No push was performed.

The planner checkout is committed at `44e6047` on
`feat/presenter-plan-bundle-example` (local commit adding revisit-cycle
scoring and the method-8 hybrid candidate builder/comparison). The app's
`redsun-planner` Git dependency and lock still pin origin revision `c0eff86`
because the app's new Presenter/report code consumes route JSON and does not
import the new planner hybrid APIs; the bundle planner gitlink records
`44e6047`. Reconciling a planner push and an app lock update is a separate
decision. RTASPT remains `2fc56f2`. `03_external/aaopto-aotf` remains an
untracked embedded checkout pending a decision.

Implemented and hardware-free verified:

- The shared `acquisition.survey_modes` resolver validates explicit `single`,
  `sequential_dual` and `opto_split_dual` modes, channel order, frame budgets,
  split calibration encoding/reference/windows and simultaneous-emission
  `CombinedIllumination`; grid-snap survey/series/revisit/timelapse and broom
  survey/treadmill/repeat/coordinated plans record the resolved mode/channel/
  intensity/split provenance and refuse contradictory combinations before
  motion. Broom plans with a per-run speed channel resolve a declared `slow`/
  `fast` method-5/6 speed bracket; native-Ludl coordinated broom, adaptive and
  brake-on-bright plans have no speed channel and refuse or omit it explicitly.
- The method-8 route contract is implemented end-to-end at the planning/report/
  Presenter layer: planner hybrid candidate construction/scoring/comparison,
  offline `m=8` validation and `hybrid_schedule`, and Presenter
  `preview_hybrid_revisit_schedule` / `execute_hybrid_revisit_from_plan` with
  explicit stage-family executor selection and manifests.
- The `acquisition.memory` package proves diskless incremental RTASPT tracking
  and real `bind_snap_scan`/`bind_push_broom_scan`/`run_broom_strip` primitives
  with memory devices, a fail-closed write guard and the real
  `LaneInspectionPresenter` via `open_preview_dataset`/`feed_snapshot`.

Evidence: [implementation round record](../08_session_logs/20261215T_survey_modes_method8/README.md)
and [in-memory evidence record](../08_session_logs/20261215T_in_memory_execution/README.md).
Post-commit app tests were **331 passed, 10 skipped**; planner
**270 passed, 2 skipped**; revisit report **12 tests OK**; in-memory
**13 passed** with zero guarded writes. The 488 offline same-model sweep shows
method 8 can beat either single method on mixed target distributions (for
example 717 peaks / 705.92 peak-hours at 60 s All vs landing-only 667 / 658.18)
while landing-only wins on another limit, so selection is conditional. These
are synthetic/offline software results, not physical acquisition or scientific
acceptance.

Known gaps/gates: live measured-TDI/live-APR presenters, Zarr-backed
`MMCoreBroomCameraPort`, recorded review outputs and `LaneTracking` still write
to disk; the live-presenter in-memory swap is ready but not performed. Color
splitter preview composes only the `488` reference window and claims no
polarization anisotropy; color TDI/RL and color live-APR physical acceptance
are open. Native-Ludl Y-lane method-8 routes need explicit
`treadmill_executor="asi_coordinated_broom"`; the adaptive/brake plans lack a
speed-bracket surface. Method-8 transfer timing is recorded, not enforced as
hard real-time, and its planner geometry is a swath approximation. The
pre-existing `test_plan_defaults` adaptive-plan default failure and
sandbox/PVA managed-camera failures are unrelated to this change. Next gates:
physical color/split and method-8 qualification, live memory presenter wiring
with bounded plane retention, and an explicit push/planner-lock decision.

## Checkpoint recorded 2026-12-14

The local app and RTASPT work accumulated after the 12 December commit is now
committed and pinned: Redsun app HEAD `1aeec0d` (`47863a4` split/live checkpoint
and `PyQt6-WebEngine==6.11.0` dependency; `e75a6bf` read-only RTASPT inspection
dock; `1aeec0d` WebEngine application-order preparation) and RTASPT `2fc56f2`
(`fa28ce1` incremental snapshots/movie-local IDs/parallel mask plus the
GUI-free inspection model). The app's `pyqt` and `all` dependency sets and
`uv.lock` include `PyQt6-WebEngine==6.11.0`; the separately provisioned RTASPT
wheel remains outside the app lock, so a plain `uv sync` would remove it. The
app `.venv` now holds a wheel built from `2fc56f2`
(`tmp/rtaspt-wheel-20261215-inspection/`, SHA-256 `8a01c2d0…a352`).
Planner remains `c0eff86b984c759545d04f1e4c75964232114ea6`, matching the app
lock, with uncommitted revisit-cycle additions; `03_external/aaopto-aotf` stays
an untracked embedded checkout pending a submodule/pin decision. The dated
rechecks below record their earlier states.

The [inspection-dock rehearsal](../08_session_logs/20261214T_rtaspt_inspection_dock/README.md)
replayed the recorded 10-cycle 488 treadmill preview at recorded completion
cadence: 20/20 visits, 8,962 rows, 20/20 registered overlays byte-identical to
the TYX export, dock p95 completion-to-paint 236–251 ms against the 500 ms
target, minimum recorded next-submission margin 2.44 s after update, and 15/15
synthetic fault/interaction checks passed. These are recorded-data software
measurements in offscreen Qt and napari `ViewerModel`; host napari OpenGL
click-through, a live completed-visit producer, acquisition backpressure and
physical acceptance remain open.

## Split processing and source recheck (2026-12-13)

Bundle HEAD is `6ba1182b5ea461eedb846f0567602e7e4f92efb9`. The app checkout
matches gitlink `fef735b26fe682315dcef8df1a0b076d82376d38` with additional local
changes; RTASPT matches gitlink `8b911d6a28e15d1a50978f16913077fa1a054f81`.
Planner remains `c0eff86b984c759545d04f1e4c75964232114ea6`, matching the app
lock, with uncommitted revisit-cycle additions that are not in that locked
revision. Metadata/locks retain Redsun 0.18.5 and Ophyd-async 0.21.5. Source,
lock, installed environment and acceptance remain separate identities.

The app commit adds bounded recorded-frame prefetch, selectable frame providers,
deferred tracking and secondary split-strip composition reusing reference-view
motion. The secondary GPU warp can fall back to CPU on `ImportError`; inspect
`secondary_split_view.warp_backend` and enforce any workflow GPU requirement in
the host. GPU APR filtering in RTASPT leaves correlation and correction scoring
on CPU. These contracts do not imply GPU-only processing or calibrated optics.

Local app additions now include lane-motion offload, concurrent broom preview
and a live dual-split APR presenter. The
[ten-loop record](../08_session_logs/20261212T_ix83_561_split_live_apr_10loop/README.md)
and its JSON report describe finite physical acquisition with concurrent causal
APR, no reported ring loss and near-zero queue waits. They also record 48.240 s
of final drain, including 29.701 s of deferred tracking finalization. This
supersedes blanket claims that concurrent processing is wholly unattempted;
it does not establish indefinite O(1) memory/scaling, exact current-build GUI
acceptance, optical timing, calibrated anisotropy or biological-event fidelity.
The recorded runner and newer GUI presenter are different execution paths.
No images or physical outcomes were independently revalidated in this review.
The [broom preview record](../08_session_logs/20261213T_broom_preview/README.md)
adds mock/synthetic checks only, not representative-route physical timing.

Next: qualify the exact dirty build, installed extras and RTASPT API, including
ring fallback/loss, shared-reader ownership, cancellation, shutdown and final
tracking drain. Keep live-seed/PCC policy and retry reconciliation open. Then
compare split outputs on identical supported pixels with independent optical,
chromatic/G-factor, exposure-pose and dynamic-fidelity criteria. Under separate
software/packaging authorization, clean private source/configuration and cache
inputs and audit fresh artifacts. Missing ix71/checklist recovery stays open.
The latest available remote monitor is still 12 December; no fresh external
status claim, fetch or adoption is made. See the
[review record](../08_session_logs/20261213T_daily_documentation_review/README.md).

## Launcher and upstream diagnostics recheck (2026-12-12)

Source identities and dependency selections remain those of the 11 December
recheck below. No new runtime or physical acceptance evidence was identified.
The public IX83 guide still embedded a machine-specific storage path and a
venv/base-interpreter workaround framed as a response to a volume write failure.
Its exact original is preserved in the
[private review archive](../08_session_logs/20261212T_daily_documentation_review/README.md).
Public guidance now describes explicit writable storage, interpreter selection
and the diagnostic's actual scope. Changing interpreter is not evidence of
repaired permissions or environment qualification.

Static inspection of `scripts/run_session.ps1` and `scripts/launch_app.py`
shows that `-Check` does not forward the requested session or profile to the
application: it checks paths/imports, writes probe/log/cache files and constructs
a local PVA client event base. It does not construct the selected session,
validate its profile or establish managed-service readiness. This review did not
run it. Under separate test authorization, qualify profile refusal/allowlists and
source/lock/install identity independently; do not use launcher success to close
the missing ix71 setup gate or any device/calibration gate.

The [12 December monitor](redsun_external_update_monitor.md#audit-2026-12-12-0806-americanew_york-1306-utc)
records core main `72111e6a801b4b00909719c02640be94e27ab93a`, merged PR #357
head `7347bde74f1258da512df271f82f35a72cb4c6bd`, and open PR #358 head
`352d4a6a4e0da589c7e5fd9ad626841cc9feed57`. Exact identities are attributed to
that monitor. Official [#357](https://github.com/redsun-acquisition/redsun/pull/357)
and [#358](https://github.com/redsun-acquisition/redsun/pull/358) pages, audited
2026-12-12, confirm merged frontend import reporting and an open whole-session
describe/schema proposal respectively. PR #357 can report a failed frontend
while exiting zero: inspect per-record status/reasons as well as exit status.
PR #358 proposes removing the plugin argument and changing report/schema shape.
Before a separately authorized core update, qualify report readers, import
refusals and JSON stdout isolation alongside the existing #354–#356 gates.
Neither change is adopted by this review; the app lock remains Redsun 0.18.5.

Next: exact-build regression and seed-policy/retry reconciliation retain first
priority, followed by independent optical/chromatic/pose and APR-fidelity gates.
Finish separately authorized source/configuration publication cleanup and fresh
artifact/link audits; the unchanged existing archives do not ship today's edits.
Missing ix71/checklist recovery remains open. No architecture boundary changed.

## Live-seeded split survey recheck (2026-12-11)

Bundle HEAD and app gitlink remain `4107e2187926225ef2bddf602e01800d84c0ad59`
and `8b6fde16a622dcdfbf8172e8255ab58177df4e66`. The app checkout advanced to
`0d01c12a49379c96a41cb008ff4e12b7addc5bdb` plus local changes. Planner remains
`c0eff86b984c759545d04f1e4c75964232114ea6`, matching the app lock; RTASPT
remains `a4b6012e1861e121e41566dbc15e0fa151aaac55` plus local changes.
Metadata/lock still select Redsun 0.18.5 and Ophyd-async 0.21.5; installed
identities and current full-suite qualification remain unverified.

Live split-survey binding is implemented: the live plan requires a split file
with the hand-eye record's split calibration ID, and saved review suppresses
automatic crop growth when split provenance is present. Native-view optics,
independent scale and repeated optical targeting remain separate acceptance gates.
The [10 December split survey/revisit record](../08_session_logs/20261210T_ix83_561_split_survey_revisit/README.md)
reports bounded capture and revisits using provisional brightfield split geometry.
Its requested-versus-readback distances are stage agreement, not measured optical
landing error. Its visual assertions were not independently re-reviewed here.

Current snap registration consumes sidecar `live_mosaic.placements_full_px` as
primary GPU ECC seeds when finite pair placements pass a stage-prior plausibility
gate. It skips PCC for those pairs. This diverges from the bundle's required
PCC-seeded integrated-survey policy; GPU availability and a connected graph do
not close that policy/qualification gate. Resolve the policy and implementation
under separately authorized software work before claiming compliance. The
`live_seed_fast_path` API option prunes candidates and suppresses feature fallback
for live-seeded pairs, but the review JSON and Presenter do not expose it.
Current control flow also appends a stage-prior seed for live-seeded pairs despite
comments claiming redundant retry suppression; qualify and reconcile that behavior.

Next: exact-build source/lock/install regression first; then missing/rejected seed,
retry/fallback, connectedness and split crop/mode refusal checks. Compare seeds on
identical candidate pairs and held-out common support before claiming accuracy or
speed. Keep fluorescence flatfield/mode provenance, chromatic split calibration,
operator review, shutter edge timing, exposure-associated pose and APR fidelity
open. The latest available remote monitor entry is still 10 December; no fresh
remote status, fetch or adoption was attempted. Publication cleanup and missing
ix71/checklist recovery remain open. See the [review record](../08_session_logs/20261211T_daily_documentation_review/README.md).

## Source, live-map and publication recheck (2026-12-10)

Bundle HEAD is `4107e2187926225ef2bddf602e01800d84c0ad59`. Its app gitlink
is now `8b6fde16a622dcdfbf8172e8255ab58177df4e66`; the app checkout is
`f138ae6603b84c9ad96dc26b2585ae1761714fc4` plus local changes. These supersede
the 8–9 December source snapshots below. Planner remains
`c0eff86b984c759545d04f1e4c75964232114ea6`, matching the app lock; RTASPT
remains `a4b6012e1861e121e41566dbc15e0fa151aaac55` plus local changes.
The app still selects Redsun 0.18.5 and Ophyd-async 0.21.5. Source, gitlink,
lock and installed identities are distinct; no installed build was qualified here.

The split-detector/astigmatism increments are now ancestors of the current app
checkout, alongside recorded APR tracking and subsequent live-map work. The
earlier temporary-branch description is historical, not a missing-code claim.
Current live-map source has sparse 512 × 512 tiles, a tile-count cap and bounded
mipmap snapshots, optional prior-canvas matching, stage-guided recovery and a
separate reclaim plan. The passive preview does not move devices; reclaim can
issue XY moves when a stage is explicitly supplied. Its finite absolute-target
check is not a calibrated travel envelope or optical landing acceptance.
The [recent replay records](../08_session_logs/README.md) add recorded-data
comparisons, not physical cross-lane, exposure-pose, sustained latency or operator
acceptance. No images were newly reviewed or processing rerun in this recheck.

Further private strip-end fill counts and timings were found in RTASPT's public
fixed changelog. The [exact original and review record](../08_session_logs/20261210T_daily_documentation_review/README.md)
now preserve those historical assertions privately. The public note retains
nearest-covered-strip filling, unchanged ramp weights and `fallback_pixels`;
source/docstring cleanup and fresh artifact audits remain separate work.

The [10 December monitor](redsun_external_update_monitor.md#audit-2026-12-10-0803-americanew_york-1303-utc)
records core PRs #354–#356 merged beyond locked 0.18.5. Official
[354](https://github.com/redsun-acquisition/redsun/pull/354),
[355](https://github.com/redsun-acquisition/redsun/pull/355) and
[356](https://github.com/redsun-acquisition/redsun/pull/356) pages, read on
2026-12-10, confirm describe/check separation, integer `schema_version` and
source-generated file schemas. Exact heads/merges and release status are
attributed to the monitor (main `bf776b8da5efdfbb7f9c6abaefac010510c62b5c`).
Review serialization compatibility, inter-key refusal behavior and reproducible
schema generation before any separately authorized core update. No adoption or
local schema conversion occurred.

Next: qualify the exact source/lock/install first, including live-map cap/refusal,
recovery, reset and worker shutdown behavior. Then review held-out same-grid
cross-lane support/seams and timing under acquisition load. Keep split geometry,
independent optical calibration, APR support/fidelity, publication cleanup and
missing ix71/checklist recovery as separate open gates.

## IX83 brightfield rehearsal profile (2026-12-09)

The [local brightfield profile](../persist/ix83-redsun/ix83-brightfield.yaml)
binds the existing IX83 PVCAM and legacy-ASCII Ludl XY services. Its stage
facades share one native service. Brightfield illumination is set outside Redsun.
The profile retains the recorded 2×2 binning and the provisional local stage
mapping from the [brightfield hand-eye record](../08_session_logs/20261203T_ix83_brightfield_mode_03/README.md).
The saved fit still requires a live binding and camera-mode check before use.
This change provides a profile for rehearsal. Physical launch and mapping
acceptance are open.

The `ix83-native-ludl-ascii` launcher also accepts this profile by its
`session: ix83-brightfield` identity. The Windows storage selection follows
the Redsun AHT launcher at `2cc67a0986f97430c06c0bbd172496fe9de20bbd`,
with the IX83 data volume in place of AHT's default. The interpreter checks
the requested folder before session startup. The brightfield profile lets
Redsun derive its acquisition path from the selected data root.

## APR documentation and publication recheck (2026-12-09)

Source identities and dependency selections remain as recorded in the 8 December
recheck below. No new closing evidence was identified for the exact-build,
optical/budget, exposure-pose or scientific-fidelity gates. The latest available
remote monitor entry is 8 December; this review makes no fresh remote-status
claim and proposes no integration.

The public APR capture-manifest contract still contained a private treadmill's
fallback counts, reference residual and implied recovery acceptance. The exact
original is now preserved in the
[parent-owned review archive](../08_session_logs/20261209T_daily_documentation_review/README.md).
The contract now states the implemented conditional behavior: RTASPT's
`robust_cost` samples each reference surface using integer stage normalization
minus canvas displacement and candidate correction. Missing support or any
non-finite sample in a required correction grid returns `stage_fallback` with
`unsupported_grid_coverage`; disagreement need not affect every frame. A declared
stage-linear placement changes the canvas placement while retaining recorded slit
support. It does not guarantee estimability, signal fidelity or optical acceptance.

Next: on identified corrected-source APR outputs, review placement provenance,
per-reference/window support and fallback reasons before comparing images on
common support. Keep reference contamination, recovered-versus-weighted pixels,
drift and temporal fidelity as separate gates. Existing exact-build qualification
retains priority. Source/configuration privacy cleanup and fresh distribution
build/link audits still require separate authorization; unchanged existing archives
cannot demonstrate that cleaned documentation has shipped. Missing ix71/checklist
records remain unresolved. This recheck adds documentation evidence only.

<a id="current-documentation-and-publication-recheck-2026-12-07"></a>

## Current documentation and publication recheck (2026-12-08)

The source identities, dependency selections and open physical gates in the
6 December recheck below remain unchanged. The app checkout still has local
changes beyond `9267ae9b33631ba7e3f122cb845cdb4d45600f2a`; neither source
inspection nor the unchanged lock qualifies an installed build or resolves the
older saved suite's failure and 16 errors. The later 7 December laser records
below add bounded protocol evidence, but do not close brake-budget applicability,
optical targeting, independent scale,
exposure-associated pose or APR temporal-fidelity gates.

The 7 December review found further private registration, detector and pooled-flat
benchmarks in RTASPT's public changelog, registration guide and module map.
Their exact original passages are preserved in the
[parent-owned review archive](../08_session_logs/20261207T_daily_documentation_review/README.md).
Public text now describes software contracts without those dataset outcomes.
The changelog's claim that PCC and ECC share a sign convention was also wrong:
PCC returns an alignment shift, while ECC returns a template-to-input warp;
negate the PCC translation to construct the ECC seed. This is a coordinate
conversion, unrelated to the stale external ECC script's bug. Full-tile slit
composition is implemented; the earlier changelog's absence claim was stale.
The pooled-flat module map now distinguishes resident, histogram and CPU paths;
the generic library's fallback does not satisfy the integrated survey's
GPU-required policy.

The Redsun parity matrix understated implemented survey/review calibration and
mode/service binding checks, including the broom footprint path. Its changelog
still named core 0.17.0 although metadata/lock select 0.18.5; both statements
are corrected without claiming current runtime parity or physical acceptance.
The shutter's 35 ms declaration is a reference default to qualify, not a measured
travel specification. No component boundary or command authority changed.

The [7 December monitor](redsun_external_update_monitor.md#audit-2026-12-07-0758-americanew_york-1258-utc)
records core PR #351 merged at `a85aaa044114cd504a6656e186aab25d07818d6b`,
head `7bf2310de8615ea654595a36f1a4fe933c37028a`, as a `uv.lock`-only
filelock 4.2.12 to 4.3.0 update outside the locked core 0.18.5 release.
The official [PR page](https://github.com/redsun-acquisition/redsun/pull/351),
read 2026-12-07, confirms the merge and dependency versions; exact identities
and lock-only scope are attributed to the monitor. Keep it deferred for a
separately authorized lock review; no acquisition fix or local adoption follows.

The later [two-laser declaration record](../08_session_logs/20261207T_ix83_two_laser_gui/README.md)
and [Sapphire HP live-service record](../08_session_logs/20261207T_ix83_488_sapphire_hp_dialect/README.md)
supersede the unattempted 488 protocol check for that local profile. The latter
JSON records diode-state changes behind a closed gate and a concurrent shutter
command's host completion, not optical emission, shutter edge timing or
sample-plane power. GUI relaunch/row confirmation remains pending. Its focused
test counts and reported pre-change PVA comparison remain historical claims for
that change set, not a green current full suite or a newly diagnosed PVA cause.
The initial incomplete commissioning draft and the populated two-laser profile
are distinct; qualify the selected profile rather than treating missing values
in the older draft as absent from every profile.

Public laser guidance and changelog passages now retain the implemented dialect
contract while their private head observations, timing and launch incident are
preserved in the [8 December review archive](../08_session_logs/20261208T_daily_documentation_review/README.md).
Per-resource locking avoids the ordinary laser/shutter queue, but a shutter
request following a recorded channel failure acquires that channel's lock for
recovery. Failed-open cleanup can also wait for a channel lock. There is no
unconditional shutter latency guarantee. HP enable confirmation omits measured
power; the shared closed-gate warning branch can still return without confirming
diode-on. Require the actual recorded outcome, not request completion alone.

The [8 December monitor](redsun_external_update_monitor.md#audit-2026-12-08-0758-americanew_york-1258-utc)
adds incoming core PR #352 (workflow tooling, head
`813fd5488591af333fd01b36a7bf15f0069ba9d1`) and #353 (lock proposal, head
`427b4fd09e57cc97130afd66e193e41474ed9a30`); exact heads/scope are attributed
to that monitor. The official [PR #353](https://github.com/redsun-acquisition/redsun/pull/353)
and [Ophyd-async v0.22.0 notes](https://github.com/bluesky/ophyd-async/releases/tag/v0.22.0),
audited 2026-12-08, confirm the proposed 0.21.5 to 0.22.0 update and breaking
motion/flyer lifecycle changes. The release resolves to
`9905b28dc75c308759f1757c000766b1e6426349`. Local `MMAxis`, `BoundedMMAxis`
and headless `FakeAxis` still define `movable_logic`; the bounded logic defines
`stop`. Before any dependency refresh, review the `logic`/`ensure_stopped`
transition, stage-before-prepare and interruption/unstage behavior across device
adapters, fixtures and host-composed plans. This is a concrete compatibility
gate, not a reproduced runtime failure. Both PRs remain deferred; metadata and
lock still select Ophyd-async 0.21.5 and Redsun 0.18.5. No adoption occurred.

Next: exact-build qualification and the existing optical/budget/APR gates retain
priority. Under separate software/packaging authorization, remove private source
docstrings/configuration and development-cache build inputs, then rebuild and
audit distribution contents and standalone links. Existing artifacts are not
proof of the cleaned documentation being shipped. Missing ix71/checklist records
remain recovery blockers. This review adds static documentation evidence only.

<a id="current-source-and-evidence-recheck-2026-12-06"></a>

## Prior source and evidence recheck (2026-12-06)

Bundle HEAD, app gitlink, app checkout, planner and RTASPT revisions remain as
recorded on 5 December below; the app has further uncommitted Ludl adaptive,
braking, placement/series and view changes. Its lock still selects Redsun 0.18.5,
Ophyd-async 0.21.5 and planner `c0eff86b984c759545d04f1e4c75964232114ea6`.
Installed identity and current-tree full-suite qualification remain open. The
5 December remote monitor is the latest available entry; this review makes no
new remote-status assertion or integration proposal.

The [physical Ludl probe record](../08_session_logs/20261205T_ix83_561_ludl_brake_probe_physical/README.md)
now reports 26 completed motion-only probes across ramp and cruise matrices,
with resume/return and profile-restoration records. The saved matrix JSONs
contain 16 and 10 results respectively. This supersedes “first physical budget
unattempted” for those recorded profiles only. It does not qualify illumination,
image-triggered braking, optical targeting or the full adaptive workflow. The
record documents a failed pre-fix halt attempt and a subsequent source change;
keep those attempts distinct. Its reported focused checks are historical to that
local change set, not a replacement for current-build/full-suite evidence.
High-speed rows have runway/endpoint limitations, and reverse-direction coverage
is sparse; do not extrapolate their stop budget to another profile or geometry.

Source inspection found a material binding gap: `execute_ludl_broom_brake_on_bright`
checks only the loaded budget's `mechanism == "ludl-halt"`, not hardware identity,
controller-profile equality, calibration, direction, age or operating-speed
compatibility. The lead calculation adds the recorded stop distance unchanged
to current-speed latency and margin; it does not scale that distance to the
current speed. Leading-band selection also assumes stage-X motion maps onto
image rows with the coded direction. Review budget provenance and mode/axis
geometry before any separately authorized image-triggered lane. Software binding
and refusal coverage for mismatched same-family budgets remain next steps.

The [run-14 record](../08_session_logs/20261205T_ix83_561_treadmill_14/README.md)
now exists and describes corrected-source APR/base-series plans, placement rails,
strip-end support fill and comparisons on a shared canvas. Treat its results as
recorded-data evidence on its identified inputs. Numerical similarity and reported
zero fallbacks do not establish biological-event fidelity or current physical
acceptance. This documentation review did not open images or rerun processing.
Retain the corrected-source run-13 scope, operator/optical target review,
independent scale and exposure-associated pose gates from the prior recheck.

Next: qualify exact source/lock/install and the unresolved suite failures; review
same-family brake-budget binding and runway/direction limitations; then review
run-14 image/support/fidelity evidence and select the base-series drift policy.
The continuous lane reads the live camera buffer; combinational reconstruction
of moving and dwell frames remains planned. Public documentation incident prose
was detached into [this private review](../08_session_logs/20261206T_daily_documentation_review/README.md).
Source/configuration/docstring cleanup, clean distribution provenance and missing
ix71/checklist records remain open. No hardware or runtime acceptance is added.

<a id="current-source-and-evidence-recheck-2026-12-05"></a>

## Prior source and evidence recheck (2026-12-05)

This recheck supersedes the current-state claims of the 4 December section below.
Bundle HEAD/index are unchanged: the app gitlink remains
`7cc789dd84925ec8e8f6f4ab875cb39375567a06`, but the app checkout is now
`9267ae9b33631ba7e3f122cb845cdb4d45600f2a`, with additional uncommitted APR
and lane-placement changes and an untracked pass-source preparation module.
The app metadata uses planner `rev = "c0eff86"`; its lock resolves
`c0eff86b984c759545d04f1e4c75964232114ea6`, now matching the bundle planner
checkout. Redsun 0.18.5 and Ophyd-async 0.21.5 remain selected. RTASPT remains
`a4b6012e1861e121e41566dbc15e0fa151aaac55` with local changes. None of these
source/lock facts proves installed identity; no pin was changed in this review.

The [saved suite](../08_session_logs/20261204T_full_test_run_01/README.md) at
`f25c8fe` records 1,794 passed, 42 skipped, one failure and 16 errors. Its
surviving log confirms the counts and camera child startup errors including
`Gain` readback `3` versus required `3-Sensitivity`. The earlier assertion that
all errors were sandbox artifacts is unsupported. Investigate property
normalization/required-property compatibility and the live-stream stop/completion
failure separately; a framework root cause is not established. This was an older
tree than today's checkout, not a green suite or physical acceptance.

The app now implements stage-family traverse policy, length/step-adjusted coverage
gates, pose-clock rate selection and explicit camera startup properties. These
are software controls, not exposure-associated pose or physical qualification.
APR producer/parser now distinguish full-sensor and delivered binned ROI and
prefer recorded active-support slit intervals, with recomputation for older builds.
Reviewed declarations and exact-support checks remain required; do not rewrite
original sidecars to satisfy the superseded unbinned-only rule. The untracked
pass-source helper and local estimator backend/worker changes need qualification
before becoming a supported handoff. This is not a new device-command authority.

The [run-13 record](../08_session_logs/20261204T_ix83_561_treadmill_13/README.md)
now designates `apr_manifest_v16` / `apr_out_v11` as its corrected-source attempt.
Earlier raw-source APR products are invalid for comparison and listed as deleted;
their estimated-frame percentages and sharpness comparisons do not qualify the
replacement. The record reports seven acquired loops with six used for reconstruction
and a short final lane. Review the designated products, reference contamination,
fallbacks, source identities and temporal fidelity before a scientific claim.
This documentation review did not inspect images or rerun processing. The 4 December
survey's operator/optical target acceptance and independent scale remain open.

The [5 December monitor](redsun_external_update_monitor.md#audit-2026-12-05-0804-americanew_york-1304-utc)
records Mimir PR #68 head `4dccf92a8e3a46029bf37677f10967f6d9134477` as
an incoming lock-only dependency proposal. The official
[PR page](https://github.com/redsun-acquisition/redsun-mimir/pull/68), read
2026-12-05, confirms its open status and six proposed dependency updates; exact
head identity and lock-only scope are attributed to the monitor. Keep it deferred,
outside the adopted Mimir baseline and current app lock. Existing post-0.18.5
CLI/report and deferred web review gates remain unchanged; no integration occurred.

Next: qualify the exact checkout/lock/installed extras and RTASPT provisioning,
resolve the suite failures, then review corrected-source APR and operator/optical
targeting. Detach remaining private source/configuration/docstring content under
separate software authorization, then audit fresh distributions and standalone
links. Existing distributions changed since yesterday: today's wheel has 237
members and sdist 2,096, including `.uv-cache` dependency source trees. The
sdist also has a missing CI-workflow link; neither artifact has qualified build
provenance for today's checkout. Exclude development caches and recheck shipped
content/links during separately authorized packaging work. [Today's review](../08_session_logs/20261205T_daily_documentation_review/README.md)
archives the detached documentation incidents. No runtime or hardware acceptance
is added by these documentation corrections.

<a id="current-source-and-evidence-recheck-2026-12-04"></a>

## Prior source and evidence recheck (2026-12-04)

This recheck supersedes current-state claims in the dated November and
1–3 December audits below; their results remain scoped to their recorded trees.
Bundle HEAD is `bc509d4e460352499ea190f24dd831c15ae1679b`; index and checkout
agree on app `7cc789dd84925ec8e8f6f4ab875cb39375567a06`, RTASPT
`a4b6012e1861e121e41566dbc15e0fa151aaac55` and planner
`c0eff86b984c759545d04f1e4c75964232114ea6`. The app metadata and lock select
Redsun **0.18.5** and Ophyd-async **0.21.5**; its planner Git revision remains
`659996c435f5713f26dcae757a80f24bb9645938`. Local uncommitted software changes
are additional to these identities. November handoff counts do not qualify this
new dependency set, installed builds or working tree. Persistent AAAOTF attachment
is an ix71 software addition; it does not extend IX83's optics composition.

The [3 December calibration](../08_session_logs/20261203T_ix83_brightfield_mode_03/README.md)
passed recorded numerical writer gates for its named mode and binding, with
independent physical scale still open. The
[4 December chain](../08_session_logs/20261204T_ix83_561_chain_01/README.md)
recorded survey acquisition, an in-session checkpoint timeout, offline checkpoint
recovery and a separate-session automatic decision/revisit. Its 0.1033 reported-µm
result is stage-position agreement with one requested target, not optical landing
accuracy. `landing3.json` also reports an image-space diagnostic of 55.9196 µm,
using 15.2446 px/µm derived from native-pixel column norms despite the 2×2 capture.
Review target identity, segmentation, binning and image-placement conventions
before interpreting that diagnostic physically. Operator page review, optical
target verification, repeatability and independent stage scale remain open.
No single-session or operator-reviewed chain acceptance follows from this record.

Prioritize exact-build regression after the core upgrade and local geometry
changes, then the operator catalogue/page check and optical targeting diagnosis.
For recorded APR, supply reviewed geometry/reference/settings declarations and
resolve the chain record's full-sensor/binned-ROI sidecar contract before conversion;
do not repair original evidence or relax the parser as a documentation task.
The portable doctor validates saved inputs only, not live device readiness.

The [4 December monitor](redsun_external_update_monitor.md#audit-2026-12-04-0807-americanew_york-1307-utc)
records post-release main `65124500e06c3dcfa4bac21633bed918d95cf628`:
CLI PR #349 merged at `80ea8a3d99f2430b002ee460b8f48d259747a009`
(head `63708a54c3b5837e704c98529afd86459da097a5`) and report PR #350
merged there at `65124500e06c3dcfa4bac21633bed918d95cf628`
(head `621feeae713adba40d0d9c0e0ad4e8d3a0803386`). Official
[PR #349](https://github.com/redsun-acquisition/redsun/pull/349) and
[PR #350](https://github.com/redsun-acquisition/redsun/pull/350) pages were read
on 2026-12-04 and confirm merged status and the described CLI/report changes;
full identities and audit-time latest-release status remain attributed to the monitor.
These changes are outside locked 0.18.5. Before adoption, qualify argparse option
removals, UTF-8 JSON/stdout isolation, `redsun_version`, `refusals` and component
`notes`, removed report fields, service suggestions and schema refusals against
every report consumer. Do not require an `undecided` report field removed by #350.
Draft web PR #327 head `8687af99a7bf64242683e9684ac978a001ca790e`
remains deferred under existing command, authentication/origin and lifecycle gates.

Publication remains blocked by private source/configuration/docstring content and
stale distributions. The new `camera_geometry.py` docstring includes instrument
measurements; detach them into the private bundle during separately authorized
source cleanup. Existing artifacts predate the current lock and working tree;
inspect fresh wheels/sdists and standalone links only after cleanup. This review
performs documentation checks only and changes no acceptance gate or source pin.

## IX83 detector-noise reference (2026-12-03)

The operator designated `E:/noise/MED_frames_1024.tif` for later detector-noise
subtraction. This host-local reference is a single 1024 × 1024 float32 TIFF,
SHA-256 `7ab3188ee54fbf50bdc7cef7888555e28707970392b9f3b00bc7fcbe1122e7a0`.
Use it as the candidate additive noise map for compatible IX83 processing and
retain the path and digest in processing provenance. Its dimensions match the
2×2 capture recorded on 2026-12-03. On 2026-12-03 the operator confirmed it
was made with the current IX83 camera and matching 2×2 binning, 1024 × 1024
ROI, 10 ms exposure and gain. Retain that operator confirmation in provenance
and recheck the mode and sensor-coordinate alignment before later use.

### Hand-eye sampling belongs to each profile

Redsun's `hand_eye_delivered_pixels_per_micrometre` Presenter setting is an
optional, deployment-owned override; null uses the fitted hand-eye scale. IX83
uses null for the 2026-12-03 2×2 fit. Historical ix71 records cite 5.47 px/µm,
but their owning setup record is missing here; use that override only after
recovering the record and confirming its calibration and camera mode. Do not
copy the ix71 override into IX83. A change from the former global default to
profile-specific configuration requires requalification of existing ix71
workflows.

The latest 2026-12-03 IX83 bright-field 2×2/10 ms repeat produced a 12-pair fit
with 0.721 px RMSE. Its [hand-eye record](../08_session_logs/20261203T_ix83_brightfield_mode_03/hand_eye_calibration.json)
passed the software scan-preflight writer gates for the named camera mode and
stage signal sources, and supersedes the prior 0.364 px fit for this profile.
This is not independent stage-scale or physical revisit acceptance. See the
[run record](../08_session_logs/20261203T_ix83_brightfield_mode_03/README.md).
The 20 counts/reported-µm conversion remains provisional.

### Camera binning and native-pixel placement (2026-12-03)

The hand-eye calibration record's `pixel_to_stage` maps **native sensor pixel
offsets to reported stage micrometres**. Binning is separate metadata, not already
folded into that matrix. For the software-gated IX83 record
`hand-eye-892181a36630752c`, the delivered-pixel matrix is
`pixel_to_stage @ diag(binning)` with 2×2 binning; canvas image placement uses its
negated inverse. This is a coordinate-convention conversion, not the stale ECC
script's historical sign bug.

`prepare_snap_detection_canvas` broke that contract. It inverted
`pixel_to_stage` and used the result directly as a delivered-pixel placement, so
in the 2026-12-03 5×5 survey a 30 µm stage step landed 444 px apart instead of
the measured 232 px (7.73 px/µm from phase correlation against 7.87 px/µm in the
calibration). The defect was a roughly doubled 2× placement in the stage canvas
only: the registration path on the same frames and calibration already placed a
30 µm step at 231–235 px.

The canvas fix has landed in the Redsun app working tree as an uncommitted local
change on `7cc789dd84925ec8e8f6f4ab875cb39375567a06`.
`prepare_snap_detection_canvas` now scales the inverted matrix by the calibration
record's `binning`
([canvas_plans.py](../03_external/redsun-searching-is-imaging/src/redsun_searching_is_imaging/presenter/canvas_plans.py)),
which applies the same binning term as the saved-review checkpoint placement
([review_storage.py](../03_external/redsun-searching-is-imaging/src/redsun_searching_is_imaging/acquisition/review_storage.py)).
The regenerated canvas is 1974×1918 px at 7.87 px/µm. That agreement is a scale
check against the mosaic record, not a physical revisit acceptance.

**Working-tree implementation rechecked 2026-12-04:** the app now contains the
`snap_camera_binning_xy` Presenter parameter, `camera_geometry.py` resolution
helpers and call sites in canvas, saved-review and live snap plans. An explicit
profile declaration takes precedence, a calibration record supplies the fallback,
and disagreement is refused. Live snap preflights compare a declared value with
the camera readback. This supersedes the earlier absent-key observation.
The helper and synthetic test source were inspected, not executed; source
presence does not qualify all plan paths, the installed build or live refusal.
Qualify explicit/fallback/asymmetric binning and profile/calibration/live mismatch
cases before relying on this uncommitted change.

## IX83 and APR software handoff (2026-11-18)

The original handoff recorded the searching/imaging app at
`b14879bf8e61809cbd194207efbaf0bebff99d9a` on
`feat/device_bundle_composition` and RTASPT at
`a774530ba9a7624fc6cf9c5aba24059c9ce002d5` on
`refactor/refactor_core`. Both revisions are available on their respective
remote feature branches. The bundle also pins the planner source checkout at
`c0eff86b984c759545d04f1e4c75964232114ea6`. The app lock independently installs
the planner at `659996c435f5713f26dcae757a80f24bb9645938`, an ancestor of that
checkout. Use the locked dependency when qualifying the app.

The app gitlink was subsequently updated for Redsun 0.18.5 and the persistent AAAOTF service. The app targets Redsun 0.18.5 and Ophyd-async 0.21.5; full regression and physical acceptance remain pending.

The app includes the split planner, camera/stage/storage bindings now targeting Redsun 0.18.5,
PI Z support, recorded temporal APR and the parallel IX83 native Ludl/Sapphire
session. Follow the [IX83 profile guide](../03_external/redsun-searching-is-imaging/docs/ix83_ludl_sapphire.md).
IX83 uses its Sapphire 488 on COM6 at 19,200 baud with the operator-confirmed
20–190 mW command range from `LaserUI.bsh`. The head is a Coherent Sapphire **HP
200 mW** unit with its own firmware (`sapphire_hp` dialect): prompt-off
handshake only, two-line replies, `?L` state reads and no usable measured-power
readback. Its optics service owns the
Arduino shutter. Complete the local shutter port, acknowledgement mode and
protocol/wiring record, Ludl mapping/envelope, camera mode and storage root.
Supply IX83's calibrated unbinned specimen sampling through
`snap_unbinned_pixel_size_um`; preserve sensor pitch, objective/relay
magnification, live ROI/binning and calibration identity with the deployment.
IX71 retains its ASI, VMM-D1 and optional PI composition.
AAAOTF belongs to the separate `ix71-system` profile and is not part of the
IX83 laser and Arduino shutter profile. See the
[ix71 setup-record recovery gate](#missing-ix71-setup-record).

RTASPT owns the experimental array-only APR estimator. The Redsun
[recorded-data host](../03_external/redsun-searching-is-imaging/docs/temporal_apr.md)
owns explicit source/reference identity, support checks, accepted layout and
composition. The plan defaults to disabled and remains experimental.
Use explicit full-frame corrected capture/reference manifests and a fresh
output directory. Compacted slit data cannot supply the estimator's required
image support. These software checks do not qualify temporal biological fidelity.

Handoff verification used Python 3.12.13. RTASPT's venv launcher refers to a
missing ARH Python executable. The existing managed base interpreter with
RTASPT's own site-packages passed all 21 synthetic APR tests, targeted Ruff,
targeted mypy and compilation. The environment was not rebuilt.
Redsun's host runner passed 55 focused tests for APR, the plan catalog and IX83
profile; after adding the real-estimator replay regression, the full APR
module passed 23 tests with no skips. That replay used the real RTASPT
estimator and slit compositor and verified source files remained intact.
Earlier strip-builder checks had eight GPU-backend-unavailable failures that
also reproduced on the pre-feature baseline. GPU processing and IX83 physical
commissioning remain separately unverified by this handoff.

On IX83, check out this bundle revision, initialize the pinned submodules,
and use each package's lock and named environment to install it. Confirm that
`rtaspt.temporal_apr` resolves to the pinned RTASPT source or installed build
before running the host tests. The development checks used an explicit RTASPT
source path; an older installed RTASPT distribution will lack this API.
Re-run the offline profile and APR tests on that host before separately
authorized camera, shutter and bounded stage commissioning.

The 2026-11-18 Windows recheck passed 56 focused Redsun tests, including the
real RTASPT estimator and the mocked IX83 profile, and 21 RTASPT estimator
tests. The app environment was refreshed from its lock after the old planner
installation blocked collection. See the [handoff validation record](../08_session_logs/20261118T_ix83_apr_handoff_preflight/README.md).

### IX83 re-setup preflight

Work from the app's [IX83 session YAML template](../03_external/redsun-searching-is-imaging/docs/examples/ix83_ludl_sapphire.template.yaml)
and [optics JSON template](../03_external/redsun-searching-is-imaging/docs/examples/ix83_488_sapphire.json).
Keep completed deployment files local to the IX83 host.

This checkout has a local commissioning draft in `persist/ix83-redsun/`.
It carries the archived IX83 port map and the 100× TIRF sampling of
0.065 µm/px at 1×1. The native 20 counts/µm command scale is provisional.
The two startup reference counts and travel envelope remain unset, and the
optics flags require instrument-side verification. Offline loading succeeded
with mock declarations, and the actual draft was refused before service startup.

The same directory now also carries a **two-laser native-Ludl GUI profile**
(`ix83-native-ludl-two-laser.yaml` with `ix83-optics-488-561.json`): the
`ix83-native-ludl-ascii` session declares both the 488 and 561 optics channels,
the light widget builds one row per laser, and the profile uses the working
run-14 stage values (COM22 115200, reference counts and a ±1000 µm envelope)
with the 488 and 561 laser entries behind the shared Arduino shutter. Its
offline check confirms both device declarations and both optics channels
without starting a service or Qt window. A live 2026-12-07 check then
identified the 488 head as a Coherent Sapphire **HP 200 mW** unit on its own
firmware: the prompt-off handshake is the only setup line, replies start with a
bare CRLF, `?L` reads 0/1, `?STA` reads 3 standby / 4 laser-on, `?HID` and
`?MAXLP` answer (220 mW) while `?MINLP` is unsupported, and `?P` stays at the
2.4–2.5 mW dark level with the diode on, so it is not an emission readback.
Emission behind the closed shutter reached state 4 and returned to 3; no
sample-plane power measurement was made. The first GUI launch failed on this
firmware difference (`state ''` after the ix71 handshake lines) and on shutter
commands queueing behind laser confirmations; both are fixed and pinned by the
`sapphire_hp` dialect and per-resource serialisation. See the
[Sapphire HP dialect record](../08_session_logs/20261207T_ix83_488_sapphire_hp_dialect/README.md)
and the [two-laser GUI record](../08_session_logs/20261207T_ix83_two_laser_gui/README.md).
The 488 head identity, status and handshake are now verified; a calibrated
sample-plane power measurement, shutter edge timing and physical acceptance
remain open.

| Profile area | Reference | Confirm for the re-setup |
| --- | --- | --- |
| Native Ludl XY | COM22 and 115200 8N2 in the [Ludl baud record](../08_session_logs/20261019T_ludl_baud115200_readonly_verify/README.md) | Installed controller and framing, signed counts-to-µm mapping and reference, startup position and bounded travel envelope. |
| PVCAM and storage | `PVCAM` / `Camera-1` in the session template | Camera identity, selected MMCore adapter, live ROI, binning, exposure and writable local capture root. |
| Specimen sampling | `snap_unbinned_pixel_size_um` in the session template | Calibrated unbinned sampling for the installed sensor, objective and relay, with a calibration ID and mode-matched hand-eye record. |
| Sapphire and Arduino shutter | Historical 488 nm settings in the optics JSON and [IX83 optics record](ix83_laser_shutter_migration.md) | Shutter port and acknowledgement mode, 488 shutter routing, shutter-off state and applicable interlock and cleanup behavior; the 488 head's HP firmware/handshake and state readback are verified from 2026-12-07, a calibrated sample-plane power readback and shutter edge timing are not. |

Use the offline profile regression to check the declared services, available
plans and shutter routing. For recorded APR, start with a full-sensor corrected
`float32` TYX capture and explicit reference manifest. Keep baseline, APR
candidate and rolled control together for review. Physical commissioning starts
with separate authorization and one device at a time alongside mocks. Use the
confirmed calibration and envelope for the first bounded XY check, and keep
Micro-Manager disconnected from devices owned by the Redsun session.

## Documentation recheck (2026-11-18)

The local bundle HEAD is `b6ef4f1f5171c46bae531f62b5f60e9b09b6a5f2`;
its app, planner and RTASPT gitlinks match the handoff revisions above. The
app declares and locks Redsun `0.17.0` and a Git planner dependency at
`659996c435f5713f26dcae757a80f24bb9645938`. The planner checkout/gitlink
`c0eff86b984c759545d04f1e4c75964232114ea6` therefore does not identify the
app's installed planner. The compatibility host still declares a non-editable
local planner path and NumPy `1.26.4`. The handoff's 56 app and 21 RTASPT tests
are focused mock/replay evidence; full-suite, GPU, PVA, physical IX83 and
biological acceptance do not follow from them.

The [18 November remote monitor](redsun_external_update_monitor.md#audit-2026-11-18-0800-americanew_york)
is a discovery record. Its descriptions of these pins as incoming work are
remote-integration dispositions, not a replacement for this local handoff.
The Git planner reference is portable at the source-reference level; independent
package release, standalone installation/CI and reviewed artifact provenance
remain separate gates. Core mainline sharedbox and spawned-pool work remains
deferred; adopting core 0.17 does not adopt later mainline transport changes.

### Documentation follow-up (2026-11-19)

Local HEADs, gitlinks and dependency declarations remain as recorded above.
The [19 November monitor](redsun_external_update_monitor.md#audit-2026-11-19-0802-americanew_york)
reports core v0.18.0 at `e70435faf4a1da3f6e0a0ad5ded525a9450ff058`
and post-release main `7eb314a8233751ee90f7d959566e89e6c1e9e1eb`.
These are discovery identities from that audit, not dependencies adopted here;
the app still locks 0.17.0. Direct release-page retrieval during this review
was unavailable, so no independent remote verification is claimed.
Before considering an upgrade, review dependency floors, sharedbox schema
compatibility and service-exit/reconnect/shutdown behavior, spawned-worker
serialization/crash cleanup, view titles and session/storage/plan error handling.
Require owning-repository software and installed-build evidence before a pin change;
physical acceptance remains separate.

Further private timelapse shutter measurements and broom replay outcomes were
archived in the [19 November documentation review](../08_session_logs/20261119T_daily_documentation_review/README.md)
before detachment from public guides. The public changelog still contains other
local measurements and instrument incidents; complete a contract-only editorial
pass before rebuilding publication artifacts. Source/configuration cleanup and
fresh wheel/sdist audits remain open, as do the missing records below.

### Documentation follow-up (2026-11-20)

The [20 November monitor](redsun_external_update_monitor.md#audit-2026-11-20-0758-americanew_york)
records core v0.18.1 at `9d53caff93f65bd7136c602dcd27c0d651a64261`
and post-release main `b8a399157faf92d50088668151d3dab3cb3a96d5`.
It reports `redsun.qt.StatusBarItem` and view `placement: status_bar`, with
order following declaration. Direct official release-page retrieval was
unavailable during this review; these remain attributed discovery identities.
The app still locks 0.17.0. Review this UI composition API alongside the 0.18
compatibility/lifecycle gates above; status-bar placement needs configuration,
widget order and host UI checks before any parity claim. No upgrade is adopted.

The [20 November private review](../08_session_logs/20261120T_daily_documentation_review/README.md)
preserves further changelog head measurements, survey geometry, camera cadence,
hand-eye outcomes and local launcher incidents before detachment. Remaining
changelog incidents and shipped source/configuration details still block
publication clearance; retain exact source/lock/build identities and inspect
fresh wheel/sdist contents and standalone links after separately scoped cleanup.
No destination, physical or biological acceptance gate changed.

### Documentation follow-up (2026-11-21)

Local handoff HEADs, gitlinks and the app's core 0.17.0 / Git planner lock
remain unchanged. The [21 November monitor](redsun_external_update_monitor.md#audit-2026-11-21-0806-americanew_york)
records open Mimir development-tool PR #65 at
`b60377c28a35eb3dab7fbb30a0409e9ad9eebf13`. Treat it as deferred discovery
until merge and app-specific lock/tool review; it is neither adopted nor
runtime feature evidence. Direct official PR retrieval was unavailable in this
review, so no independent remote verification is claimed.

The [21 November private review](../08_session_logs/20261121T_daily_documentation_review/README.md)
preserves further changelog shutter/stage incidents, reconstruction benchmarks
and sandbox outcomes before detachment. The current strip builder marks
`mode_validated` true for registered mode or slit `band_width_factor >= 3`;
the former changelog's registered-only statement was stale. This internal flag
and its historical note do not qualify a new route, sample or instrument.
Continue source/configuration/docstring and remaining documentation review,
then fresh wheel/sdist and standalone-link audits. Existing archives remain
blocked; destination, physical and biological acceptance gates are unchanged.

### Missing ix71 setup record

`02_docs_offline/ix71_system_bundle_setup_plan.md`, named by the root conventions
and older summaries, is absent from this checkout and its tracked file list.
Recover the owning record and reconcile it with current profiles before using
historical ix71 summaries as commissioning authority. Do not reconstruct an
accepted configuration from those summaries. The [environment inventory](python_environment_inventory.md)
preserves dated observations; the handoff above owns the current IX83 preparation.
The referenced `04_code/aotf_calibration/` module and transfer contract are
also absent, along with several ix71 session/notebook records named in the
README. Recover those inputs before claiming reproducible AOTF preparation or
ix71 acceptance. Historical descriptions below do not establish their presence
in this checkout.

### Publication follow-up

**Rechecked 2026-12-03:** handoff HEADs/gitlinks and the app's core 0.17.0 /
Git planner lock remain unchanged. The [1 December monitor](redsun_external_update_monitor.md#audit-2026-12-01-0759-americanew_york-1259-utc)
supersedes the incoming status recorded below for core PR #338:

- Released v0.18.5 resolves to `97bf06b4e47c9eee9046fc5cb9bfaff333fb5eb9`
  (published 2026-11-30 18:51:51 UTC). The monitor reports keyed
  `BoxDeviceMap`/`BoxDeviceVector` access, shared-box setpoint/readiness changes
  and `AllServed` deprecation for removal in 0.19.0. A scoped app source,
  tests and documentation search found no use of those three names. Review
  service/discovery, readiness, setpoint and shutdown compatibility before
  adopting the new APIs; this search does not qualify transitive core behavior.
- PR #338 is now merged after that release, at
  `c6ec5399e8fb9aaca7e3996bba1f451b9db9d845` (2026-12-01 10:58:17 UTC),
  head `e3d4fe6d6a5de196e446536dcbd9c1f23c03f12a`. Constructor descriptions,
  value checking and `redsun describe` are mainline-only in this audit, outside
  v0.18.5. Review app session-factory introspection, report/schema compatibility,
  describe/check problem ordering and stopped-build/key-path diagnostics.
- PR #345 is also post-release mainline, merge
  `7982265d55e34c70ab00ef31601d311fc9ed06d1` (merged 2026-12-01 12:48:26 UTC).
  The monitor identifies `0240772fd611f7507773f6080ad10034e71b1cb6` as skipping
  unreadable manifest formats. Qualify supported/unsupported manifest versions,
  diagnostics and plugin discovery before relying on this behavior.

The [2 December monitor](redsun_external_update_monitor.md#audit-2026-12-02-0757-americanew_york-1257-utc)
adds post-v0.18.5 manifest work: PR #346 merge
`8c8a910f590836e253c423c658d715c08f6cf5b8` (head
`bb32295b4eea5ba8aa632d28ee341402e2ce938c`) and PR #347 merge/main at that audit
`cae03245c2a4312bd7db96ba4041a8ae2b8336d7` (head
`d247e0eaad282004f9b61ddfc9f7f850aecc1277`). Review manifest descriptions,
service-description exclusion from constructor values, view-title precedence
and suggested-service resolution. Qualify zero/one/multiple service suggestions,
unresolved-device diagnostics and describe/check JSON compatibility on the
identified source/lock/build before adoption; suggestions do not establish
hardware identity or permission to start a service. These merges remain outside
the released v0.18.5 identity above and locked core 0.17.0.

The [3 December monitor](redsun_external_update_monitor.md#audit-2026-12-03-0807-americanew_york-1307-utc)
records post-v0.18.5 session-stop PR #348 merged at
`0b9725fe1b5b7d58bdebaf14bb8433689677450d` (head
`76de5757042e8656976fe5532c695c9a903ad170`, merged 2026-12-02 15:06:25 UTC).
It reports thread-safe `Session.request_stop()`, interrupted-build service cleanup,
Qt modal/menu shutdown handling, shutdown-release failure reporting and
`redsun run --stop-on-stdin-close`. Before adoption, qualify stop requests during
build and active execution, repeated requests, service-release failure visibility,
normal-host Qt exit and stdin/pipe loss on the exact installed build. A shutdown
request or process exit does not establish a completed physical stop or safe
optical state. Core remains locked at 0.17.0; this is discovery, not adoption.
The monitor also records open non-draft argparse CLI PR #349 at
`219027408c5f3aa49a8e9fc49423bcbac92f804c` (2026-12-03 audit), proposing
JSON-only command output and option removals. Keep this incoming work deferred
pending CLI stability and launcher/report compatibility review.
Direct official PR #348/#349 retrieval was unavailable in this review; these
identities and behavior remain attributed to the monitor.

The [3 December private review](../08_session_logs/20261203T_daily_documentation_review/README.md)
corrects slit-compaction documentation against source: mixed sets can finish by
adopting one agreed recorded band when pending frames, axis and advances fit it;
disagreeing recorded bands with pending stores are refused. The all-banded
shortcut reports `already_banded` without checking agreement or re-verifying
pixels. Pixel comparison samples up to `verify_frames` frames (default three),
alongside shape, dtype, band metadata and advance-array shape checks. Per-store
replacement can leave a `partial` report; it is not a set-wide transaction and
does not guarantee recovery after a store/sidecar swap failure. Qualify mixed
and all-banded inputs, sampled verification and interrupted replacement on
disposable recorded copies before relying on this path. Source docstrings still
contain the stale refusal claim and private route measurements; their cleanup
requires a separately authorized software pass. No compaction was performed.

Exact upstream status and behavior above remain attributed to the monitor:
independent official PR #346/#347 retrieval was unavailable in this review. Require
owning-repository software checks and installed-build evidence before adoption.
Draft web PR #327 remains deferred; no dependency or command-authority change.
The [2 December private review](../08_session_logs/20261202T_daily_documentation_review/README.md)
preserves additional warmup, pair-registration, braking and illumination
measurements before detachment from the public changelog. Fixed-map correction
requires an explicit camera-calibration or noise-map input; neither is loaded
automatically, and absence is recorded as `fixed_map_applied: false`.
Qualify map/mode compatibility, overlap-seed refusal/retry, telemetry freshness,
stop completion and illumination/exposure readbacks before reusing those paths.
Sampled telemetry and setpoint checks do not establish physical stopping distance,
exposure-associated pose or emitted optical power. Remaining source/docstring
cleanup and fresh artifact/link audits still gate publication.
The [1 December private review](../08_session_logs/20261201T_daily_documentation_review/README.md)
records this static audit and unchanged historical artifact blockers.

The [30 November private review](../08_session_logs/20261130T_daily_documentation_review/README.md)
preserves route measurements and revisit-launch history before detachment from
the public changelog. Frame-derived route endpoints and commanded schedules
retain distinct provenance. The endpoint helper checks numeric pairs but does
not itself reject non-finite values; qualify that refusal boundary before trusting
derived geometry. Reviewed-revisit chains compose calibration loading, camera
settings and revisit in order; they do not establish landing acceptance.
Throughput reporting accepts a non-empty arm list, not exactly three arms, and
derives rates from supplied positive finite frames, seconds and area. It does not
measure or independently verify common valid support or elapsed-time provenance.
Qualify these inputs and chain early-failure behavior on an identified build.
Remaining private documentation and separately scoped source/configuration/
docstring cleanup, then fresh distribution/link audits, still gate publication.

**Rechecked 2026-11-29:** handoff HEADs/gitlinks and the app's core 0.17.0 /
planner `659996c435f5713f26dcae757a80f24bb9645938` lock are unchanged.
The latest available remote monitor is the 28 November audit below; this review
does not refresh remote refs or change its discovery/adoption dispositions.
The app README now states its exact Git planner revision instead of asserting
that it is public `main`; branch membership is not established by a locked hash.

The [29 November private review](../08_session_logs/20261129T_daily_documentation_review/README.md)
preserves repeat-strip, parked-series, stage-state and panorama measurements and
incidents before detachment from the public changelog. Repeat duration is checked
between passes, not a hard wall-clock deadline. The dark-pass heuristic does not
distinguish a closed light path from an empty specimen. Series analysis uses a
declared interval per sampled row, without multiplying by `frame_stride`; resolve
the intended time basis before interpreting strided-input slopes. It does not use
an exposure clock. Panorama translation uses
image-placement offsets; affine ECC returns a reference-to-moving matrix, which
the host inverts for moving-to-reference placement. This is a coordinate-convention
conversion, unrelated to the stale ECC script's sign bug. Verify direction,
truncation, heuristic behavior and both transform paths on an identified build
before reusing their outcomes. Source/docstring cleanup and fresh archive audits
remain required; no physical, scientific or publication gate changed.

**Rechecked 2026-11-28:** local HEADs/gitlinks and the app's core 0.17.0 /
Git planner lock are unchanged. The [28 November monitor](redsun_external_update_monitor.md#audit-2026-11-28-0803-americanew_york-1303-utc)
records incoming core PR #338 at `1a86fdcdcc9fc1aaf552786bcc59e0837d7c60c6`:
constructor-parameter descriptions, `redsun describe`, constructor-value checks
and stopped-build/key-path diagnostics. Its open, non-draft status and exact
identity are attributed to that audit; direct official PR retrieval cache-missed
on 28 November. It is not merged/released behavior or adopted by this app.
Review constructor introspection against app session factories, parameter/schema
compatibility and invalid-value diagnostics before proposing adoption. Core main
and v0.18.4 remain as recorded in the 27 November audit. Mimir's new dependency
PRs #66/#67 remain engineering candidates pending merge and compatibility review.

The [28 November private review](../08_session_logs/20261128T_daily_documentation_review/README.md)
preserves survey backlash and anchor-return measurements before detachment from
the public changelog. Source inspection corrects two overstatements: backlash
restoration can be skipped when prior values are unreadable or differ per axis,
and the revisit return allows four commands total, updating each target by
subtracting the latest residual. The 0.5 um per-axis readback criterion is a
software predicate, not calibrated physical accuracy. Qualify restoration
outcomes and return refusal on an identified build before physical reuse.
Remaining public documents and source/configuration/docstrings still require
review and fresh archive/link audits; no acceptance or publication clearance changed.

**Rechecked 2026-11-27:** handoff HEADs/gitlinks and the app's core 0.17.0 /
Git planner lock are unchanged. The [27 November monitor](redsun_external_update_monitor.md#audit-2026-11-27-0802-americanew_york-1302-utc)
records core main `e2560311dc9f6827115493249e64b6f8d3680936` and release
v0.18.4 at `d3e8bc1ec1b07665a637b4ddab9259b708e03fbd`.
The [official release page](https://github.com/redsun-acquisition/redsun/releases/tag/v0.18.4)
was read on 27 November and confirms the configuration-signal value fix:
`DeviceConfiguration.add` preserves relayed values while a device is added,
including the value used after a failed readback. This is discovery, not adoption.
The monitor also records Typer CLI/subcommands, plugin listing, `redsun run`,
`redsun check`, session-field validation and serving-label/map discovery changes.
Their PR pages were unavailable during this review; exact heads and merge
identities remain attributed to the dated monitor. Before any upgrade, qualify
CLI compatibility, invalid-session refusal, plugin discovery, configuration-value
preservation and failed-readback behavior alongside the existing lifecycle gates.

Remote Presenter PRs #316–#321 were consolidated into draft PR #327 on
`feat/web-session`, not merged to core main, according to the monitor.
Its head is `10ab63bc7c605292090a900193afc224c146054e`; direct PR retrieval
was unavailable. Retain the API/security/session-authority gates below; do not
treat feature-branch merges as adoption or enable a remote listener.

The [27 November private review](../08_session_logs/20261127T_daily_documentation_review/README.md)
preserves report geometry, pair counts, selection timing, illumination and strip
placement measurements before detachment from the public changelog. Report
rendering consumes supplied records; it does not independently measure geometry,
registration, optical power or throughput. The report script recognizes a fixed
set of grid-step tokens, so new comparison geometries require compatibility
review before trusting panel matching. Remaining public-document and separately
scoped source/configuration/docstring cleanup, fresh builds and extracted-link
audits still block publication. No physical or biological acceptance changed.

**Rechecked 2026-11-26:** local handoff HEADs/gitlinks and the app's core
0.17.0 / Git planner lock remain unchanged. The latest available monitor is
25 November; no external refs were refreshed in this documentation review.
Its draft remote-Presenter and released-core dispositions above remain discovery,
not adoption.

The [26 November private review](../08_session_logs/20261126T_daily_documentation_review/README.md)
preserves further public-changelog broom measurements, replay outcomes and
instrument incidents before detachment. The bounded jog issues one relative
command and adds no client-side take-up; the old measured-backlash explanation
was stale. Capture-before-traverse waits for the stored-frame count to increase;
a tail frame target can time out short. `associate_outside_window` removes the
telemetry lower-bound filter, while timestamp and bracket checks still apply.
These options do not establish exposure-associated pose or complete physical
coverage. Keep their acceptance gates separate from command completion.

The rehearsal skill also references `02_docs_offline/live_cell_readiness_checklist.md`,
which is absent from this checkout. Recover the owning checklist before using
its historical gate labels as current readiness authority; do not reconstruct
acceptance from the skill's run summaries. Publication still requires remaining
public-document and separately scoped source/configuration/docstring cleanup,
then fresh wheel/sdist and standalone-link audits. No acceptance gate changed.

**Rechecked 2026-11-25:** local handoff HEADs/gitlinks and the app's core
0.17.0 / Git planner lock remain unchanged. The [25 November monitor](redsun_external_update_monitor.md#audit-2026-11-25-0757-americanew_york-1257-utc)
records draft core remote-Presenter PRs #316–#321, with core main
`89f7b1e2db6f320c7b42454c919c9c3633937fba`; latest recorded release remains
0.18.2 at `0846d42f0f7594dc4873d1902dfa467076de1cb4`. The monitor retains
all six exact draft heads and its audit time. Direct official PR retrieval
cache-missed during this review; this is attributed discovery, not an independent
remote refresh. These drafts are deferred and are not adopted software contracts.

Before considering this optional frontend, review declared command exposure,
authentication/origin policy, per-session resource locking and operator policy,
async view-slot opt-in, HTTP/WebSocket disconnect and cancellation semantics,
and startup/shutdown cleanup. A remote frontend must preserve one session and
RunEngine as command authority. Require reviewed API maturity, host-policy fit,
mock failure-path and installed-build qualification before any adoption; discovery
does not authorize enabling a listener or remote control. Keep this separate
from the released storage/readback and post-release widget-lifecycle gates below.

The [25 November private review](../08_session_logs/20261125T_daily_documentation_review/README.md)
archives further changelog stage/laser incidents before replacing them with
software contracts. Sapphire enable completion can carry an unconfirmed-emission
warning; it is not proof of optical state. Configured landing tolerances do not
qualify positioning accuracy. Existing wheel/sdist privacy findings remain
blocked pending separately scoped source/configuration/docstring cleanup,
fresh builds and standalone-link audits. No physical or scientific gate changed.

**Rechecked 2026-11-24:** local handoff HEADs/gitlinks and the app's core
0.17.0 / Git planner lock remain unchanged. The [24 November monitor](redsun_external_update_monitor.md#audit-2026-11-24-0800-americanew_york-1300-utc)
reports core v0.18.2 at `0846d42f0f7594dc4873d1902dfa467076de1cb4`,
published 2026-11-23 13:22:53 UTC. Its writer store-switch completion and
Presenter readback fixes supersede yesterday's unreleased/changelog-only status.
Direct official release/PR retrieval cache-missed during this review; these are
attributed discovery identities, not an independently refreshed release audit.
The app has not adopted this release. Review multi-store resource-URI completion,
error propagation, last-value/stale-state indication and shutdown against 0.17.0,
then require owning-repository and installed-build qualification before a pin change.

The same monitor records post-release plan-widget lifecycle PR #298, head
`286de68748dfd37db0c3021ddced63c8c9cfbb38`, merged into core main
`457b1a459a1ea2d10608714c098ca2e4a31efeb8`. Review the corresponding
plan-page/magicgui container parenting and visibility in the app's custom
Presenter/view path. Require offscreen ownership/visibility checks and normal-host
PyQt6 exit verification; do not retry a full GUI from this sandbox. This fix
postdates 0.18.2. Incoming dependency PRs #299/#300 remain deferred pending merge
and storage/sharedbox/toolchain compatibility review; they are not adopted here.

The [24 November private review](../08_session_logs/20261124T_daily_documentation_review/README.md)
preserves further fixed-changelog scale, calibration, registration and broom
capture measurements before detachment. Public contracts now distinguish
receipt-time speed estimates and internal strip-mode flags from physical or
scientific acceptance. Source comments/docstrings, configuration and remaining
documentation still need review before fresh wheel/sdist and standalone-link
audits. No physical, biological or publication acceptance gate changed.

**Prior review, 2026-11-23:** root dependency guidance now matches the app's Git
planner lock and the compatibility host's sibling-path wheel. Missing root
instruction evidence links are explicitly marked unavailable; recover the original
records before reusing their historical outcomes. The [23 November review](../08_session_logs/20261123T_daily_documentation_review/README.md)
preserves the remaining public changelog's local shutter/profile incident before
detachment. Monitor state below is superseded by the dated update here.

The [23 November monitor](redsun_external_update_monitor.md#audit-2026-11-23-0801-americanew_york)
reports merged Mimir tooling PR #65 at `6fc737c66511deef3d1b0a815b8766bee1131da7`
and core main `480d47c2f96f8d6d03374ff209093957a9fbaa34`. Mimir's lock-only
merge is deferred until app-specific tooling review. Core PR #291 (head
`7993b402cbc5e3888247791d620abbd60f49fc92`) concerns writer completion on
store changes; PR #295 (head `6bddfc7f4d605e93be311f76572fb1bcd31ab4f1`)
concerns the last reported value after Presenter readback failure. Before porting,
check multi-store completion, error propagation, stale-value indication and
shutdown against the locked 0.17.0 host. Require owning-repository and
installed-build evidence. These are attributed, unreleased discovery records:
direct official-page retrieval cache-missed during this review. PR #296's
0.18.2 changelog preparation is not a release or adoption. No pins changed.

**Prior review, 2026-11-22:** the handoff HEADs/gitlinks and app core 0.17.0 /
planner `659996c435f5713f26dcae757a80f24bb9645938` lock remain unchanged.
The [22 November review](../08_session_logs/20261122T_daily_documentation_review/README.md)
preserves added/fixed changelog measurements and local incidents before
replacing them with software contracts. Configurable ASI `counts_per_um` and
software tolerance defaults do not establish physical scale or accuracy;
camera-receipt pose association does not establish exposure-associated pose.
The remote monitor's latest available entry remains 21 November; this review
does not refresh external refs or change its deferred dispositions.

Complete remaining public-document review and separately authorized
source/configuration/docstring cleanup before building fresh distributions.
Inspect wheel and sdist contents and standalone source-archive links; retain
exact source, lock and artifact hashes. Existing archives remain blocked.
Destination qualification, missing ix71/AOTF records and physical/biological
acceptance gates remain open.

Private Sapphire head/port/power measurements and localizer survey results were
archived in the [private documentation review](../08_session_logs/20261118T_daily_documentation_review/README.md)
and removed from public Markdown guidance. Shipped example JSON/YAML, source
comments/docstrings, scripts and historical changelog content still need a
separately authorized software/configuration publication pass. The Sapphire
example contains a specific head identity, port, measured limits and a private
session reference; it is not a portable deployment template. Existing distribution
archives remain historical and must be rebuilt and audited after that cleanup.
No environment, software or pin was changed by this review.

## Primary acquisition foundation (2026-10-15)

**Historical ix71 AOTF calibration preparation (2026-10-23):** an isolated
AOTF zero-order calibration module was prepared
for MDSnC and PM100USB/S120C. It sweeps one isolated laser at a time, selected
manually or through optional MMCore OBIS 405/640 and Sapphire 488/561 bindings,
records zero-order minima and RF-power curves, and keeps device construction
opt-in. It was a standalone instrument calibration executor, used only while
other owners of those resources were stopped. That module is absent from this
checkout; Redsun now implements an AAAOTF shutter service. Physical calibration
acceptance remains pending; the current
hardware context and open gates belong to the
[missing ix71 setup record](#missing-ix71-setup-record).
The Redsun transfer contract (`../04_code/aotf_calibration/REDSUN_TRANSFER.md`, unavailable in this checkout)
maps the prepared laser/AOTF/meter engine to application-owned service clients,
Presenter plans and callbacks without adding another RunEngine or adopting the
legacy IX83 laser command dialects for these newly identified heads.

The copied `03_external/redsun-mimir/` repository is established as
[`03_external/redsun-searching-is-imaging/`](../03_external/redsun-searching-is-imaging/README.md).
It is the new primary acquisition module, with distribution/CLI/plugin name
`redsun-searching-is-imaging` and import `redsun_searching_is_imaging`.
The architecture root is upstream redsun-mimir's mainline implementation,
including applicable features and engineering decisions, rather than only its
presenter example. No generic Redsun hardware-bundle template was available for
this establishment; the repository was copied instead of using a GitHub fork.

**Exact source:** copied main `293e8ba0f2f5229eb5ca202e372647dd9338f216`;
latest official release `v0.5.1` at
`66a4b3b656649156d6aab6c4111bdd724c1fe765`. Main includes post-release changes.
Official GitHub main refs and the latest-release API were verified on 2026-10-15 after retrying with network access.
The [baseline and parity matrix](../03_external/redsun-searching-is-imaging/docs/upstream_baseline.md)
records retained/adapted/excluded decisions and the update procedure.

**Implemented establishment:** upstream Git history, tags, authorship and license
are preserved; the copied remote is removed. Package/import/plugin/CLI/session
identities are renamed, versioning starts at `0.1.0.dev0`, automatic publication
is removed and release preparation automation is archived. The inherited
DemoCamera remains the simulation launch path. The IX83 camera commissioning
profile uses PVCAM / Camera-1 with simulated stages and lights; actual camera
startup/readback smoke now succeeds through a Redsun-managed PVCAM service
(2026-10-17; see the [camera check record](../08_session_logs/20261017T_physical_redsun_rehearsal/README.md));
full imaging and scan acceptance remains pending. Origin-specific board drivers, sessions and copied
deployment documents are removed; original versions remain in inherited history.

**Upstream tracking location:** `C:/Users/YipGroup/Documents/GitHub/redsun-mimir`
continues to be the official implementation checkout for pulling fresh versions.
It is separate from the new repository and must retain its official remote.
Record exact main and release revisions when reviewing updates; port applicable
features/fixes with parity evidence. Do not overwrite the derived repository or
silently integrate upstream branches into its main branch.

**Historical establishment ownership (2026-10-15 to 2026-10-21; the handoff above supersedes dependency identities):** the new repository owns Redsun sessions, presenters/views,
managed device services, device clients and application acquisition composition.
Preserve upstream typed discovery/wiring, built-in controls, plan maps/actions,
callback selection, run nesting, ROI/exposure behavior, locks, napari hooks,
service-side Zarr assets, lifecycle and engineering checks where applicable.
The instrument bundle continues to own physical profiles, firmware, wiring,
calibration, execution policy and acceptance evidence. Its existing
`04_code/ix83_acquisition/` implementation is a temporary Pycro-Manager
compatibility and qualification path. Planner remains an installed reusable
Bluesky library. This repository uses its bundle-local `../sample_search` source;
the planner is a registered bundle submodule with origin
`https://github.com/deanziyangyu/redsun-planner.git`. On 2026-10-18 the bundle index and local planner HEAD both recorded
`95e35aaf16c9bdcaa463344fa2c2cef24bf4422a`; remote CI and the wheel refresh
reported then apply to that source. The 2026-10-21 documentation audit finds
planner HEAD `2c863cb3b18b9aa82e53dc4a6ec583300e856153` with staged source
edits, while the bundle index still records `95e35aa`. The app HEAD is now
`9792619566cbc46452bac006c302c18e9d81201b`, versus index `8365ac4`.
Neither checkout identity establishes the currently installed planner wheel. This source pin
does not make the consumers' non-editable sibling-path dependencies portable or
identify their installed wheel contents when the planner worktree is modified.
The planner now owns a committed `uv.lock` for its development checks. Standalone
consumer installation/CI and an immutable distribution reference still need
validation. RTASPT retains reusable processing ownership.

**Establishment checks:** the renamed project lock resolves with unchanged registry versions; source/wheel builds, CLI/plugin packaging, Ruff, strict PyQt6/PySide6 typing and 101 hardware-free tests pass. Twenty-two demo-adapter/OpenGL tests are skipped. Documentation checks pass; Mermaid was checked structurally but not rendered. This is software establishment evidence, separate from IX83 runtime, graphical session and physical acceptance.

**Port started:** installed `redsun-planner` recipes now flow through
`acquisition.bind_snap_scan()` into Bluesky messages bound to a supplied stage and
camera; metadata preserves planner boundary identity. The Ludl `OxiSerialSession`
transport is ported into `device/ludl/`, with host-call timing, bounded raw reads,
serialized exchanges and explicit close semantics. Fake-device/port checks are added.
**Implemented in Redsun presenter:** `PlannerPresenter.plan_map()` registers a
geometry-only snake-snap preview in the AcquisitionView. It records proposed
positions and coverage metadata and issues no device commands. The bounded
2×2 Presenter snap qualification also runs against managed mock XY and
DemoCamera services over loopback PVA: four stage readbacks and four fresh
image-buffer arrays are emitted in position-associated Bluesky events. The
Presenter document callback now persists inline snap events to a Zarr image
stack and writes a matching position/ROI sidecar; a mock acquisition has
round-tripped that stack through saved-stack review. Combined physical
PVCAM/Ludl acquisition subsequently produced a 225-frame 15x15 scan in the
[physical rehearsal record](../08_session_logs/20261017T_physical_redsun_rehearsal/README.md).
Registration quality, physical scale and specimen FoV acceptance remain pending.
The Presenter also now has an opt-in in-process Demo broom path through
`LiveRun` into RTASPT's live slit processor. A five-strip run produced 153
frames/observations, per-strip TIFF products, and a passed run-integrity check;
the requested four-frame TDI depth was limited to two by the simulated slit
residence. This validates the software data path only. See the [run
record](../08_session_logs/20261019T_redsun_demo_broom_rtaspt_live_01/README.md).
For completed MMCore broom data, the app now has an offline helper that joins
the recorded geometry/context export to RTASPT Zarr replay; its physical speed
input remains a declared scenario value and pose timing is not yet calibrated.
The helper completed on a copied 20-frame managed Demo strip, producing
20 operating-point observations and 14 four-frame TDI planes; physical timing
and pose qualification remain pending (see the [bridge validation record](../08_session_logs/20261019T_redsun_broom_rtaspt_bridge_validation_01/README.md)).
The Redsun application composes a typed bounded Ludl XY device through MMCore
and starts it in its managed service; small physical qualification of standard
Ophyd moves passed on 2026-10-17 (see the [bundle Ludl qualification
record](ix83_ludl_stage_qualification.md)). The limited saved-snap review flow now exports a standalone checkpoint page, validates an exported decision, and composes a bounded selected-target revisit plan against the exact source files. A separate Presenter action fits stage-prior overlapping tile pairs, solves a weighted placement graph, and records registration-versus-hand-eye positions. Another offline action exports a downsampled mosaic, coverage map and labeled placement map. The checkpoint can optionally consume the verified registration record: it checks exact run, sidecar, calibration, camera-mode and frame-hash lineage, applies registration residuals before target deduplication within multi-tile graph components, and leaves singleton components at their stage-prior positions. This refines candidate placement; biological review and physical qualification remain outstanding. A shared structured preflight now records structural capabilities and host-supplied checks. Snap/broom geometry previews emit scoped geometry reports; reviewed-target and snap-grid execution share a pure relative-XY envelope check, which the native broom plan also records. Bounded snap and native broom plans accept direct absolute XY limits or an optional limits-profile path; profile mode matches camera and stage against Redsun session device names, checks camera mode and stage calibration before using its bounds; the camera name is not hardware-unique. The profile checksum and live identity context are recorded. Profile evidence resolution, freshness and safety margins remain caller-owned. These reports do not establish device readiness. **Still planned:** general recipe binding, broader Presenter review/acceptance and comprehensive capability/physical-limit/resource preflight; biological RTASPT qualification with exposure- and pose-linked data; qualifying cancellation, resource policy and scan-level hardware limits; and calibrated physical acceptance. The registered-support coverage review now has a dedicated dock and
hash-checked preview path. The saved-snap checkpoint HTML also opens in the
Plan review dock when Qt WebEngine is available, with a system-browser fallback
when unavailable or when the embedded page fails to load;
full GUI acceptance remains pending. Its data and geometry are covered by the focused
headless regression, but its Qt dock has not been instantiated in a normal GUI;
the offscreen smoke cannot load Qt bindings in the Codex Windows sandbox. See
the [coverage-preview evidence](../08_session_logs/20261017T172857_focused_headless_test_run/README.md).
The separate native
serial path is an experimental protocol slice: `OxiSerialSession` now supports
length-framed MAC6000 messages, the codec reads position counts and
`REPORT_STATUS_POS`, exposes read-only current module ID/version/type registers,
and has an explicit read-only probe CLI; all are hardware-free tested. The CLI
opens serial only when invoked and never sends motion/configuration commands. A
calibrated XY facade now requires explicit module IDs and per-axis
calibration, captures a startup position and enforces a ±2 mm software envelope;
paired changed-axis targets use a masked global start command. A separate opt-in FastCS/PVAccess native-stage
service is registered. A hardware-free integration test now drives its FastCS
axis I/O through the real calibration, MAC6000 codec, and OxiSerial framing
against a fake serial peer; it confirms count targets, µm readbacks, hard-stop
  frames, and session close. A spawned child fixture now exercises startup reads
  and shutdown cleanup. The two managed PVA tests failed before readiness in the
  Codex sandbox, but passed in the focused normal-host run: **16 passed**,
  including startup/shutdown, timed-report register setup/readback/restoration,
  host-bracketed telemetry through PVA into the Ophyd stage port, and bounded
  endpoint motion against a fake serial peer. The native PVA gate is therefore
  passed for hardware-free service integration; see the [timed-report PVA evidence](../08_session_logs/20261017T210303_full_test_run/README.md).
  An opt-in idle event reader now supports timed-report telemetry and paired-move
  status demultiplexing. Axis mapping, the controller's
  selected wire mode, measured count-to-distance calibration
  and physical qualification remain pending. A user-authorized read-only COM22
  probe on 2026-10-17 queried candidate module IDs 1 and 2 successfully; both
  returned firmware raw value 87 and position counts -256240 / -47029. This
  confirms query-path communication only, not axis identity or calibration.
  A later user-authorized read-only ASCII check on COM22 at 9600 baud received
  the `WHERE X Y` reply `:A -270056 -23554 ` without sending a mode selector.
  Its first parser rejected the trailing space and stopped after that single
  query; the parser was corrected and now has an offline regression. No other
  ASCII command or any motion/profile/stop/mode write was sent. The newer raw
  counts are not calibrated or directly comparable to the earlier binary
  counts until units, mode and position semantics are established. See the
  [read-only ASCII probe record](../08_session_logs/20261018T013222Z_ludl_ascii_readonly_probe/README.md).
  After that parser fix passed the offline regression suite, the same
  read-only query set succeeded without a selector: both axes reported not
  busy, `SPEED=100/100`, `STSPEED=1000/1000`, and `ACCEL=4/4`. These agree with
  the source-derived MMCore values for the captured profile. This establishes
  command and readback parity at current settings, not motion or ramp parity;
  no setting or motion was changed. Raw bytes showed that replies end in LF;
  changing the expected host terminator reduced `WHERE` round-trip from 516 ms
  to 16 ms and profile reads from about 500 ms to 31-32 ms. A subsequent
  100-sample read-only 50 ms polling run measured 47 ms median start interval,
  63 ms p95/max, and 15.5 ms median query time; status remained idle and final
  raw XY matched the starting point with a one-count transient in Y. See the
  [cadence evidence and plot](../08_session_logs/20261018T014333Z_ludl_ascii_poll_cadence/README.md).
  This short capture is not a hard real-time guarantee. The 9600 baud result above is a historical 2026-10-17 observation. On 2026-10-19 a read-only COM22 `BAUD 1` query at host 115200 8N2 returned `:A  115200`; checked-in COM22 profiles and active Redsun defaults now use 115200. Link configuration and read-only ASCII polling are verified; matched-rate physical motion timing remains unmeasured. See the [polling comparison](../08_session_logs/20261019T_ludl_baud115200_performance_01/README.md). See the [read-only verification record](../08_session_logs/20261019T_ludl_baud115200_readonly_verify/README.md). The next hardware parity gate is a
  separately authorized, small bounded move with before/during/after XY and
  timing measured against MMCore at the same configured profile. The current
  headless/offline regression passed 203 tests, skipped one, and deselected
  three; log: `../08_session_logs/20261017T215300_focused_headless_test_run/pytest-focused-headless.log`.
  See the [native Ludl
adapter assessment](ludl_serial_adapter_design.md)
for implementation and test details. The native serial adapter is integrated
into the adopted Redsun application as a separate stage backend. The signed
legacy-ASCII MMCore/serial comparison closed the stage parity gate on
2026-10-19; use the serial `ludl_stage` path by default for new physical scans
and calibration. MMCore Ludl is an explicit comparison/reference path. Native
binary MAC6000 operation remains a separate qualification gate. Inherited
per-device FastCS/PVAccess processes remain the
baseline topology.
One session/RunEngine owns command policy; device services perform delegated I/O.
Additional planner/processing services require measured need. This adoption does
not transfer donor runtime or physical acceptance to IX83.

## Authority and status

IX83-Automation is the instrument integration project; IX83-Selfdriving-Bundle is the current checkout name. The primary acquisition architecture and mainline implementation are [redsun-searching-is-imaging](../03_external/redsun-searching-is-imaging/README.md), derived from upstream redsun-mimir main. The bundle-owned [sample search workflow research](sample_search_workflow_research.md), especially sections 7-15 and its section 0 status assessment, remains supporting reusable-workflow/processing research and proposes verification cases. It does not supersede the inherited acquisition application architecture.

Historical external documentation audit: 2026-10-04, RTASPT checkout commit `56a09dd487fc48e267f88605470fea74d54597dd`. This records the inspected checkout, not a tested release or a changed submodule pin. Supporting references are its [architecture](../03_external/Realtime-Anisotropy-SPT-Analysis/docs/architecture.md), [input contracts](../03_external/Realtime-Anisotropy-SPT-Analysis/docs/data-input-contracts.md) and [removed live-workflow record](../03_external/Realtime-Anisotropy-SPT-Analysis/docs/live-acquisition.md). Current source audit (2026-10-18): RTASPT HEAD is `61d2dfbb339174629e1362b67ceb3800d5ece0a7`; its CLI accepts only `argv`, and the acquisition modules/factory hook are absent.

**Existing artifacts:** numbered directories, module descriptions, optical schematic, Micro-Manager profiles, shutter firmware and auxiliary scripts. Their presence does not establish current-PC hardware acceptance.

**Python environment ownership:** each independently managed project has its own interpreter environment and lock. The dated machine-local inventory is in [Python environment inventory](python_environment_inventory.md); this covers the primary Redsun app, reusable planner source, temporary IX83 acquisition host, RTASPT, and the upstream source-review checkout. Use Python 3.12 for IX83 bundle operation; Python 3.8 is prohibited. Environment status snapshots do not replace the project lockfiles or establish future runtime health.

**Implemented in this setup:** [ix83_acquisition](../04_code/ix83_acquisition/README.md) is a small local Python package with camera/XYZ-stage protocols, stage-aware mocks, optional Pycro-Manager Core adapters, free-run/finite acquisition lifecycle, bounded preview, cooperative cancellation, capture metadata, channel/timepoint MDA settings and a recorded-plane RTASPT handoff. Its former RTASPT backend-factory integration is historical: that acquisition frontend was removed on 2026-10-17. Dependencies are locked locally; no PyPI publication is required. Basic demo ZMQ and hardware-free lifecycle checks pass; physical IX83 acceptance remains unverified.

**Implemented recording/handoff:** `RunRecorder` writes raw NPY planes incrementally with a checksummed JSONL frame ledger and final run manifest. Cancelled/failed runs retain their recorded prefix; captured and recorded counts remain distinct. Replay supplies actual `YXPlane` objects to RTASPT's `IterablePlaneInput`. RTASPT's original acquisition runner and TIFF writer also passed a check using the local backend, with pixel-identical raw output and matching event counts. This is a local interchange baseline, not a frozen published microscopy format.

**Historical frontend hooks (2026-10-04; removed from RTASPT on 2026-10-17):** RTASPT's former CLI, napari launcher and finite MDA runner accepted a caller-owned backend factory. The bundle launcher supplies local mock devices or explicitly selected demo-only Core adapters. The actual RTASPT controller passed free-run/stop and three-frame MDA with runtime exposure refresh and pixel-identical raw output. These checks described then-uncommitted changes against the historical RTASPT commit above; neither that frontend nor its default backend remains available in current RTASPT. The local mock launcher requires a single detector and does not simulate dual/split polarization optics.

**Implemented sample-search prototype:** [03_external/sample_search](../03_external/sample_search/README.md) provides reusable `redsun-planner` recipes, calibrated geometry/calculation helpers, modular Bluesky plan generators, review metadata and hardware-free run/checkpoint records. The canonical import is `planner` in a `src/` layout; the former `samplescout` shim was removed, so `planner` is the only importable name. `redsun-planner` is a reusable library of building blocks that wrap Bluesky plan stubs or provide customized subplans. Its Bluesky plan interface can support non-Redsun hosts through compatible adapters, maintained as supporting examples or skills. The package requires Bluesky but no Redsun runtime. Interoperability with Blop and `bluesky-adaptive` is a design target whose current API contracts remain to be validated. The planner creates no RunEngine and owns no instrument devices. The bundle-owned host in [04_code/ix83_acquisition/src/ix83_acquisition/scan_host](../04_code/ix83_acquisition/src/ix83_acquisition/scan_host/) owns orchestration transitions, action execution, device calls, resource arbitration, recording/storage coordination and cancellation. A local wheel is built and installed in the Python 3.12 acquisition integration environment. A checksummed review checkpoint pauses after survey/detection; a local HTML page displays saved images and accepts target selection and manual additions with reasons. Context, bounds and freshness checks precede resumed revisits. Seeded specimen acceptance, a 12-tile mock integration with 15 recorded movie planes, and a saved-checkpoint review/resume check with nine movie planes pass. **Implemented in the adopted Redsun application:** the AcquisitionView registers geometry-only snake-snap and observed-coverage previews; the latter verifies the support TIFF dimensions and SHA-256 before displaying registered support, proposed footprints, misses and overscan. Bounded snap execution persists Zarr images with a frame/position/ROI sidecar. Broom recipe, coordinator, native-stage/MMCore-camera binding, Presenter entry and managed-Demo path are also present. The focused Codex headless regression records 81 passed and one optional Micro-Manager adapter skip; software tests do not qualify camera-to-stage timing or physical scan behavior. **Still planned:** independent upstream release, Presenter plan-block metadata consumption and host acceptance, complete capability/limit/resource preflight, broader Redsun runtime acceptance, Blop/`bluesky-adaptive` interop, supporting non-Redsun adapter examples/skills, and portable consumer dependency references. The IX83 bundle temporarily adapts supported plan messages to Pycro-Manager.

**Plan-block metadata update (2026-10-20):** the planner catalog now describes all public Bluesky plan generators in `planner.plans`, `planner.search_imaging` and `planner.operating_schedule`. This is runtime metadata only; it does not implement Presenter widgets, device preflight, resource locking or host acceptance. See the [descriptor contract](../03_external/sample_search/docs/plan_blocks.md).

**Planned:** rendered napari acceptance, detector-specific processing parity, wider instrument execution policy, versioned real calibration and calibrated real-specimen sample-search acceptance. RTASPT has removed its acquisition controller; the compatibility host acquisition lifecycle remains independent of RTASPT, napari and Qt.

**Implemented explicit scanning procedure:** stage-grid and target scanning uses the original Beanshell scan behavior as a reference and the bundle host launcher/executor as its backend. Pure recipe/grid-position calculations are in `planner`; execution, readbacks, storage, action journal and bounded cleanup are host-owned. Column-major traversal, optional serpentine/orientation and settling are implemented at fixed Z. The 50 x 25 um real grid saved all six frames and returned to origin within tolerance. Explicit stage spacing needs no inferred optical transform; image coverage and calibrated targeting still require one. This historical mechanical validation remains valid; the import-boundary refactor adds no new hardware acceptance.

**Scanning development increment (2026-10-14):** the [next-action plan](redsun_rtaspt_integration_next_steps.md) prioritizes biological replay with intensity-based fast-search/slow-imaging speed proposals and registered virtual integration/digital TDI. Settled snap-scan and fixed-speed continuous policies remain comparison controls; perfusion is deferred. Pure [bounded scan geometry](../03_external/sample_search/src/planner/bounded_scanning.py) now accepts confirmed two-corner rectangles or ordered convex four-corner bounds, plans snake snapshots and alternating/same-direction broom strips, and constrains complete detector footprints to the confirmed region. Polygon edge coverage is explicitly limited. The [demo workflow](../04_code/ix83_acquisition/docs/scan_workflow/demo_scan_workflow.md) adds CLI corner readback/confirmation and a final execution gate. Four running-Java-Core DemoCamera checks completed: two/four-corner snake scans saved 12 frames each; two/four-corner broom emulations saved 16 frames each. All frames passed checksummed replay, with origin and exposure restored. Broom uses commanded step/readback/snap emulation and declares `continuous_capture: false`; synchronized moving capture and live speed-policy binding remain planned. The [biological replay](../07_experiment_notebook/tools/scanning_replay/README.md) aligns recorded observations into a fixed image atlas, generates synthetic moving exposures over the same domain, and compares latest-frame and weighted integration with modeled snap/slow/fast/adaptive paths. Source and virtual clocks, valid support, score thresholds and inherited blur are explicit. Simulated timing and image-derived geometry do not establish physical motion/blur acceptance. See the [evidence record](../07_experiment_notebook/2026-10-14_scanning_workflow_evidence/README.md) for verification status and exported figures.

**Pose/identity and ROI-gating assessments (2026-10-17):** two offline assessments now bound how observations are placed and how a scan may adapt. The [identity pose estimation assessment](identity_pose_estimation_assessment.md) concludes that identity handoff to RTASPT does not need a full SLAM setup: use a stage-prior pose graph that keeps stage priors and image registration as separate covariance-bearing constraints, with explicit per-strip scale and drift states. The operator-confirmed 0.5 physical-per-reported Ludl correction reconciles the measured 3.8 px/reported-µm image fit with the 7.69 px/µm implied by the accepted 0.13 µm/pixel calibration; physical geometry estimates apply it once. Independent verification of the controller/drive setting remains pending. The MMCore Ludl path still has about 4.7 Hz reporting and an interpolation error (5.6 px median, 16.3 px p90) larger than the 8 px per-frame advance it would need to predict, so exposure-associated pose remains unavailable. The native MAC6000 serial path documents pulse/s² acceleration, timed status reports and typed stop semantics, but it is unqualified. COM22 now uses 115200 8N2; a 300-sample read-only `WHERE` comparison found 16 ms median / 31 ms p95 host-call latency and no material gain over historical 9600-baud polling. Neither path supplies exposure-synchronized pose. See the [baud performance record](../08_session_logs/20261019T_ludl_baud115200_performance_01/README.md). The [in-FOV motion gating assessment](in_fov_motion_gating_assessment.md) covers the control side: under the instrument-owner premise that a specimen is either static or dynamic with a stable level, a rolling-buffer-bounded detector is assessed as a regime classifier whose decision is applied at a boundary. Recorded evidence confines sensitivity during motion to bulk change (compensation residual about 5.6 px median, 16.3 px p90), and every recorded scan is static, so detection performance is unmeasured. The motion-gate assessment now includes partial E1 evidence from the 2026-10-20 static leave-one-strip-out probe: global residual medians were 0.54–0.66 px, while local-block residual medians were 3.40–5.13 px. The same-scan fitted prior is not an accepted calibration or a detector sensitivity floor. First define E0 sensitivity and labeled controls, then complete E1 prior/uncertainty qualification before E2 false-alarm and E3 injected-motion evaluation. No motion classifier or adaptive acquisition is accepted; see the [E1 analysis](../08_session_logs/20261020T_in_fov_motion_gate_E1/README.md).

**Real-time processing and storage assessment (2026-10-17):** six parallel investigations plus a bundle sweep are consolidated in the [real-time processing and storage assessment](realtime_processing_and_storage_assessment.md). It finds that measurement and geometry can keep up with a live scan but actuation and display cannot: a content metric over eight candidate widths costs 1.42 ms, but a camera ROI write stops the sequence and the store shape is frozen at the first frame; per-pair ECC at downsample 4 costs 9.3-10 ms against a 20.03 ms frame, while the recorded native-resolution pipeline runs at 1.9x real time and falls behind; Trackpy localization at 1024² with 573 features costs 218 ms/frame, so only a reduced ROI or a GPU backend fits; the viewer receives one queued texture upload per frame with no drop policy; and the camera store is plain Zarr with the time axis unbounded, so a live reader needs a commit sidecar rather than the metadata shape. It recommends a per-strip worker plus a coalesced preview, keeps stitching out of the acquisition plan, and treats the Redsun `tiled`/`ome-tiled` path as a publishing layer rather than a live reader; a per-strip OME-Zarr store preallocated through `ome-writers`, with a commit cursor and `ome-tiled` serving, is the adopted serving path in the 2026-10-17 update below. That assessment predates the current app worktree: bounded live capture, injected processing and local Tiled serving now exist under `acquisition/live/`. Hardware/runtime qualification remains separate; use the current [implementation order and gates](redsun_rtaspt_integration_next_steps.md#immediate-order), not the historical absence claim.

**Real-time compute with a working GPU path (2026-10-17 update):** CuPy is now installed in the RTASPT environment as `cupy-cuda12x` 13.6.0 with NumPy held at the locked 1.26.4, and measured costs replace the earlier CPU-only estimates. The live median is a gated, geometry-bounded product rather than a per-frame obligation: a flatfield is either a loaded reference (0.33 ms divide) or a median fitted only on intensity-gated accepted frames, amortized to about 4 ms per accepted frame, and the SPT window is the slit's own parallelepiped (`N_obs = w_s/(v T_f)`), where a (16, 128, 1024) volume gives a 0.81 ms GPU median, 0.22-0.33 ms en-face projections and 0.87 ms shear accumulation, against 33.6 ms for a full 1024² window. Digital TDI is 0.38 ms per four-frame sum, and 1-D line deconvolution along the motion axis is 1.07-2.73 ms per GPU iteration, so deconvolution is no longer compute-limited; it now lacks evidence, and a new exposure sweep is required before any brightness or blur claim. The plain-Zarr per-frame archive remains the crash-tolerant capture store. The resident bounded ring buffer and the per-frame composition now exist as RTASPT library code (`resident.py`, `liveproc.py`), and the [slit processor placement assessment](slit_processor_placement_assessment.md) keeps them there: pixels stay in RTASPT, while a scalar metrics record crosses to the planner's policy and the framework's coordinate model. The separate [plan-generation placement assessment](optimization_plan_generation_placement_assessment.md) puts the lowering from an operating-point request to Bluesky messages in `redsun-planner`, with the framework owning the cube model and the host executing. Every GPU claim remains a benchmark on this host, not an acquisition or physical acceptance.

**Runtime identity for the 2026-10-14 Pycro-Manager demo verification:** Pycro-Manager 1.0.2/PyJavaZ 1.2.8 connected to the operator-created and loaded MMStudio Java Core 12.5.0 configuration, Device API 75, with the adapter search path identifying `Micro-Manager_2.0.3_20260225` under the local `pymmcore-plus` installation. This is historical evidence for that MMStudio/Pycro-Manager run, not the current Redsun runtime selection. The Python lock pins `pymmcore==12.5.0.75.0`; it does not lock external Micro-Manager adapter DLLs.

**Historical IX83 Redsun MMCore runtime note (2026-10-17; superseded for current ix71):** the IX83-era check recorded the `C:/Users/YipGroup/AppData/Local/pymmcore-plus/pymmcore-plus/mm/Micro-Manager_2.0.3_20260420` adapter bundle (Device Interface 75), selected by `pymmcore_plus.find_micromanager()` for locked `pymmcore==12.5.0.75.0`. This is historical evidence for that setup; it is not the current ix71 runtime. The current ix71 plan and the user-authorized 2026-10-24 Redsun host-side check identify `C:/Users/yipgroup/AppData/Local/pymmcore-plus/pymmcore-plus/mm/Micro-Manager_2.0.3_20260821` as the selected adapter bundle. Use the ix71 record for current laser work and do not transfer the IX83 path to ix71. The `C:/Program Files/Micro-Manager-2.0` installation reports Device Interface 70 and is incompatible with Redsun's locked MMCore; do not select it. The user clarified that the 20260828 nightly was installed by overwriting executables in the directory still named `C:/Users/YipGroup/AppData/Local/pymmcore-plus/pymmcore-plus/mm/Micro-Manager_2.0.3_20260225`; its observed MMCore/adapter DLL timestamps of 2026-08-29 are consistent with that. Retain this overwritten bundle for separate MMStudio validation, not for ix71 runtime discovery. Redsun starts and owns its own MMCore instance through its managed device service; MMStudio is not required for Redsun. Only concurrent ownership of COM22 prevents both from controlling the Ludl at once. See the [environment inventory](python_environment_inventory.md) for the historical paths and discovery evidence.

**Authorized Ludl diagnostics (2026-10-14):** the operator loaded the [real Ludl with DemoCamera profile](../04_code/02_mmcfg/ix83_ludl_democam_mmconfig.cfg) and limited XY motion to ±2000 µm about the initial readback. The bundle-owned [finite-motion host](../04_code/ix83_acquisition/docs/scan_workflow/ludl_motion.md) validates that profile, retains the original envelope across resumed runs, separates command acknowledgement from completion, and checks stable idle plus target readback before accepting completion. Unknown outcomes block further actions until reconciliation. The [investigation notebook](../07_experiment_notebook/2026-10-14_ludl_timeout_investigation/README.md) preserves the complete pre-motion Ludl/COM property snapshot associated by the operator with the biological movies, adapter DLL hashes, timer/source audit and physical traces. The 50 µm X/Y checks passed after a settling-related first failure was preserved and reconciled. Long-move waiting and in-motion speed updates are separate diagnostics; coordinated moving-camera capture and intensity-driven hardware execution remain planned. This uses demo Z and issues no physical Z or illumination commands.

**Ludl diagnostic outcome:** a 5 s Core completion wait timed out while the bounded move continued and reached its target; the same wait with 60 s succeeded, with serial AnswerTimeout=50 s throughout. A 3000 µm traverse between −1500/+1500 µm endpoints completed in 29.594 s. Valid-range mid-MOVE Speed changes 200→100 and 100→200 changed controller property readbacks without the requested velocity transitions in the sampled position traces. Smooth live blending is not accepted for this tested adapter/controller combination; use pre-move settings with explicit segment overhead until another controller capability is characterized. Final stable XY was within 0.1 µm of the original anchor, and Speed=10, StartSpeed=100, Acceleration=4 and Core timeout=60 s were restored. This remains limited mechanical evidence, with no optical or synchronized moving-camera acceptance.

**Redsun native Ludl integration (updated 2026-10-18):** the native OxiSerial MAC6000 binary and legacy ASCII adapters, managed FastCS/PVA services, and `PlannerPresenter` plans are already implemented in `03_external/redsun-searching-is-imaging/`; the application is the shipping target. Do not duplicate the bundle transport module into the app. The native `LudlSerialStage` now satisfies the shared snap-plan XY contract, and its plan-spec regression exposes both MMCore `XY` and native `ludl_stage` as snap-stage choices. The coordinated broom plan remains paired with the MMCore camera backend. The app was also rerun as a headless managed Demo session through the Redsun RunEngine: a three-strip serpentine completed with 20/26/25 simulated frames and Zarr readback. This validates session, Presenter plan execution and storage only; the Demo session has no physical Ludl or camera and does not establish native motion acceptance. Two further hardware-free managed runs now exercise the native stage itself against the fake MAC6000 serial peer plus the DemoCamera service over loopback PVA: the 2x2 snap qualification (four 512x512 Zarr frames at the expected snake positions, position sidecar, return to anchor) and the three-strip coordinated broom (14 frames per strip, geometry and telemetry sidecars, return to anchor). Those runs exposed and fixed an MMCore-camera broom ordering gap: the camera stream descriptor was available only after a per-strip prepare, while Bluesky declares the stream first. The focused Codex-safe headless suite passed 223 tests, skipped one optional adapter test and deselected three managed PVA child tests. A separate operator-authorized physical probe used a direct OxiSerial legacy-ASCII client with the Redsun PVCAM service to capture five frames around separate +100-count X/Y moves and measured-count returns. It measured a provisional image-content matrix of `[[0.0144, -0.7648], [-0.7888, -0.0092]] px/raw count` and 90.35° axis angle; both requested moves settled at +102 counts, X returned to anchor and Y had a −2-count residual. This establishes ASCII stage-to-camera image-space mapping for that run, not the native MAC6000 binary service path or physical µm/count: objective and binning were not read. Evidence: [Demo scan](../08_session_logs/20261018T0550Z_redsun_managed_demo_scan_02/README.md), [native fake-peer scan](../08_session_logs/20261018T_native_ludl_scan_01/README.md), [physical ASCII calibration](../08_session_logs/20261018T0522Z_native_ludl_count_image_calibration/README.md), [latest read-only port check](../08_session_logs/20261018T_native_ludl_continuation_01/README.md), [focused suite](../08_session_logs/20261018T015509_focused_headless_test_run/README.md), [full-suite result](../08_session_logs/20261018T030549_full_test_run/README.md), and [native adapter design](ludl_serial_adapter_design.md). The bounded +100-count authorization is consumed. The larger survey or native-binary physical scan remains gated on objective/binning readbacks and physical scale/reference, verified binary module-to-axis mapping and `INVALID_PARAM` interpretation, profile preflight, a bounded area inside ±2 mm, and fresh run-specific authorization. Keep MMCore as the behavioral reference until that native binary comparison is complete.

**Paired MMCore/legacy-ASCII comparison (completed 2026-10-19):** the authorized sequential test used the standard MMCore `SerialManager`/Ludl composition and Redsun's OxiSerial legacy-ASCII client against the same physical controller, preserving baud, motion profile and camera/IX83 settings. Three repetitions of signed ±100-count-equivalent X/Y legs and measured returns were completed per backend, followed by nominal 5 µm comparisons. Directional movement means agreed within 0.67 count; each individual return residual was at most 2 counts. The 5 µm probe exposed the key unit distinction: MMCore's software-default `StepSize-X/Y = 0.1 µm/count` yields about 50 counts, while the native provisional 50 nm/count model requests 100 counts and observed about 102. This is evidence of a factor-of-two adapter/model mismatch, not independent physical calibration. ECC image registration produced similar local mappings (0.94 px MMCore and 0.63 px native fit RMS). Final readback showed a small residual; no extra recenter was authorized or sent. COM22 was released and stage idle at final read-only preflight. Camera initialization state before this run was unknown because a fresh PVCAM device was created without loading a profile; no explicit camera-property writes occurred. The complete result and limitations are in the [paired comparison evidence](../08_session_logs/20261019T_ludl_signed_backend_comparison/README.md), with design implications in the [native Ludl adapter design](ludl_serial_adapter_design.md). This closes the signed legacy-ASCII parity gate and its manifest-to-run gap. It does not qualify the native binary service, physical µm/count, speed/acceleration parity or large-area scanning.

**Remaining Ludl qualification:** use serial legacy ASCII as the default stage path for new physical work; retain MMCore for explicit comparison/reference. The initial full-frame ECC fit was weak (median correlation about 0.44) and underestimated shifts; reprocessing both the 2026-10-18 positive-only frames and the 2026-10-19 paired frames with the same centered crop ECC gives matching row norms of roughly 0.75–0.79 px/count. The canonical setup is an Olympus UAPO N 100×/1.49 TIRF objective with system magnification fixed at 1.0. The paired run camera readback was 1×1; applying the accepted 0.13 µm/px calibration at 2× binning and scaling for the binning gives 0.065 µm/px, yielding an image-derived estimate of 48.6–50.9 nm/count, within 2.8% of the provisional 50 nm/count claim. Ludl's BioPrecision2 inverted-stage LE2 sheet lists 50 nm minimum resolution and 0.20 µm repeatability, but no LE2 accuracy value; this is consistent with the resolution claim, not an accuracy qualification. The objective was not read back during the paired run, and no independent length standard was used, so retain the optical conversion as image-calibration-derived rather than an independent stage measurement. The stage label suffix remains uncertain. The next scale gate is an independent physical length reference; camera binning must be read from the active setup for each qualification run. A later legacy-ASCII/MMCore profile sweep is recorded in the [current next-action plan](redsun_rtaspt_integration_next_steps.md#immediate-order); it provides finite-move and host-polled count-rate evidence, not independently calibrated physical rates. Next establish an independent length reference and the configured controller-rate ceiling before qualifying scan-speed limits. The original matrix remains in [the speed/ramp qualification plan](../07_experiment_notebook/2026-10-14_ludl_timeout_investigation/native_motion_followup.md#speed-and-acceleration-calibration-plan-priority-update-2026-10-18). Keep speed/acceleration writes separate from active moves; compare measured trajectories, not property readbacks. Qualify the native binary service after its status/axis mapping gate. Any additional physical move or profile write needs fresh run-specific authorization.

**Native session-profile gap (2026-10-18):** the app's `ix83-native-ludl`
command still requires `--session-config <path>`, and the app contains no
packaged `ix83_native_ludl.yaml`. This is a Redsun session profile, not a
Micro-Manager Studio `.cfg`; the camera service declares its adapter/device and
the native stage uses no MMCore adapter. If “compose the configuration during
the run” means no operator-supplied Redsun YAML either, that requirement is
still open. Do not invent a packaged calibration: module mapping, camera
binning and per-axis physical scale/reference remain unverified. The canonical
optical setup is the Olympus UAPO N 100×/1.49 objective with system
magnification 1.0; record this declared configuration in the profile and read
actual camera binning from the active session.
Resolve this with a measured, versioned instrument profile and a runtime
composer before physical native-stage use; see the [adapter design record](ludl_serial_adapter_design.md).

**MMCore protocol comparison update (2026-10-19):** official `Ludl/XYStage`
source shows the standard MMCore reference uses legacy ASCII `MOVE`, `WHERE`,
`STATUS`, `SPEED`, `STSPEED` and `ACCEL` calls. The checked local profiles
select this standard `Ludl` adapter on COM22. The separate `LudlLow` adapter is
documented as incomplete and untested; its current source disables XY-stage
registration/construction, uses legacy MAC2000/5000 low-level bytes for
peripheral devices, and retains ASCII commands in its unregistered XY class.
It is not evidence that selecting `LudlLow` improves stage polling.

The bundled [90M061 MAC6142 manual](09_ludl_manuals/90M061-mac6142manualb.pdf)
distinguishes high-level ASCII, legacy MAC2000/2002/5000 low-level commands,
and direct MAC6000 binary commands. It
says old high/low mode-switch sequences are ignored by MAC6142 and valid
commands from all three formats are accepted; direct MAC6000 binary messaging
avoids interface translation and is described as fastest. This exact behavior
is conditional on the installed interface actually being MAC6142; the saved
snapshot only establishes a MAC6000 Interface, USB/ETH, firmware 13.500, so
confirm the module identity before applying the manual as the installed wire
contract. Use a read-only `VER *` during the next exclusive COM22 session to
capture the full interface/module version report; the saved `VER` property
does not identify an exact interface model. Do not conflate the `LudlLow`
legacy packets with MAC6000 binary
frames. The signed MMCore-versus-Redsun legacy-ASCII comparison is now complete;
see the paired comparison result above. The better future timing candidate is
qualified direct MAC6000 position/event messaging, after its interface/module
identity and terminal-report behavior are established.

MMCore `Speed`/`StartSpeed` are µm/s properties converted through
`StepSize-X/Y`; `Acceleration` is a 1–255 legacy control, unlike the native
profile's pulse/s² registers. These controls are not mapped by matching names.
With the recorded 0.1 step size, source arithmetic maps the saved Speed 10 and
StartSpeed 100 settings to legacy target rates of 100 and 1000 controller
steps/s; that is not a physical-speed measurement. No source-based conversion
from Acceleration 4 to native pulse/s² is established. The upstream source
review, manual distinction and completed comparison are recorded in the
[native adapter assessment](ludl_serial_adapter_design.md) and [paired adapter
review](../08_session_logs/20261018T_ludl_adapter_source_review/README.md).
Keep direct binary control opt-in and MMCore as the reference until the
installed interface/adaptor revision, protocol, scales, bounded endpoint
behavior and motion profiles have matched evidence.

**IX83 laser/shutter serial adaptation (updated 2026-10-17):** `LaserUI.bsh` now has a direct Oxiserial service path in `redsun-searching-is-imaging`, surfaced through its Redsun light device. The physical 561 channel on COM10 identified as SMD12/6H firmware 3.1.0 (`VERSION?`); ON returned controller status ENABLED, and the operator confirmed emission while the shutter blocked the beam. `POWER?` returned −0.2 mW, so that readback is not reliable evidence of optical output here. The COM5 MMConfig 20/21 probe was physically confirmed to move the 561 shutter; response text was not read, so installed firmware and reply behavior remain unknown. These observations verified the 561 command dialect and shutter travel, not calibrated power or interlocks. The Redsun commissioning session now declares only 561; its laser and manual shutter controls remain separate. Its opt-in per-laser auto-shutter checkbox now links to bounded snap scans: checked runs enable emission behind a closed shutter and cycle the shutter around each completed snap, closing before stage motion; normal completion restores the original emission command state, while stop, abort or error requests shutter-close and laser-off. Eleven isolated hardware-free checks cover checkbox selection, readable and streamable snap ordering, dark cleanup and a whole-broom shutter interval through stream drain. The broom binder can hold the shutter open for the whole acquisition, but no physical broom Presenter plan exposes it; the synthetic replay remains hardware-free. The Codex sandbox cannot import the installed PyQt6 QtWidgets DLL (access denied), so actual QWidget signal delivery remains unverified. The already-running physical session predates this change and needs reload plus 561-only UI verification. The service supports explicit legacy no-acknowledgement mode for this command-verified channel, reporting command state only. Other heads, fourth-channel 640/670 identity, and Redsun-managed physical service operation remain unqualified. COM22 remains Ludl. See the [Redsun laser/shutter migration record](ix83_laser_shutter_migration.md) and [physical rehearsal log](../08_session_logs/20261017T_physical_redsun_rehearsal/README.md).

**Mixed Ludl/DemoCamera snake execution (2026-10-15):** the operator created and loaded the mixed configuration in the intended Micro-Manager installation. A fresh read-only Core preflight confirmed MMCore 12.5.0 / Device API 75, Ludl XY on COM22, DemoCamera camera and Z, stopped Live, disabled auto-shutter, and the current Ludl property readbacks. After the operator confirmed E-stop/travel limits and approved a small centered test region, the [bounded workflow](../04_code/ix83_acquisition/scripts/scan_workflow/mixed_ludl_demo_scan_workflow.py) ran a 9-position snake snap-scan and a 3-strip / 18-frame commanded-step broom emulation. The immutable XY envelope was ±2000 µm from the live origin (57829.8, 557.1 µm); maximum observed displacement was approximately 100.2/100.1 µm X/Y. It issued no Z or illumination commands, restored exposure to 10 ms, retained Speed/StartSpeed/Acceleration = 10/100/4, and finished idle within 0.3 µm of origin. All saved-frame and dataset-ledger hashes passed. See the [session log and plots](../08_session_logs/20261015T072614Z_mixed_ludl_demo_snake/README.md). Broom remains emulated: no continuous capture, calibrated optical overlap or biological comparison is established. An initial zero-frame broom attempt exposed an executor-lifecycle issue; the failed record is preserved and the completed continuation is separately journaled.

**Redsun Ludl adapter and managed-service qualification (2026-10-17):** using the designated MMCore 2.0.3_20260420 / Device Interface 75 runtime, the Redsun managed session started the MMCore/PVAccess stage, DemoCamera and demo-Z services, read XY at (−25623.6, −4702.8) µm, and completed standard high-level Ophyd X/Y +50 µm moves and returns. A subsequent bounded 2×2 snake snap plan moved the physical Ludl within a 50 × 50 µm square, produced four DemoCamera event documents at requested XY positions within 0.3 µm, held the 100 ms exposure readback, and returned to within 0.2 µm per axis of its captured anchor. The RunEngine span was 6.347 s (0.63 events/s). No image files were found in the configured stream directory; this measures stage/trigger timing only, not specimen FoV throughput or image quality. No IX83 properties, Z, illumination, speed, acceleration or origin property was changed. The test process exited non-zero during cleanup/finalization after writing its evidence; the exact exception was not retained, and a second movement was not attempted. Next: resolve cleanup and verify DemoCamera stream persistence before using the actual camera path for FoV coverage qualification. See the [bounded scan record](../08_session_logs/20261017T0146Z_ludl_bounded_snap_qualification/README.md) and [per-move smoke record](../08_session_logs/20261017T005611Z_redsun_ludl_hardware_smoke/README.md).

**Historical verification (2026-10-04):** the project-owned acquisition environment used Python 3.12.13, Pycro-Manager 1.0.2, PyJavaZ 1.2.8 and NumPy 1.26.4 from the package's Python 3.12 `uv.lock`. PyJavaZ expected protocol 5.1.0, matching the running Java server. Earlier source-only checks used Python 3.8.10 / Pycro-Manager 0.24.1 and remain historical evidence only.

With the operator-loaded `ix83_demo_mmconfig.cfg`, that environment passed direct capture, XYZ move/readback, worker-based finite capture, bounded preview and free-run cancellation. Direct capture produced three 512 x 512 uint8 frames; stage readback for a +10/+5/+2 um move was within 0.01 um. Three recorded demo frames replayed pixel-for-pixel. Starting XYZ position, camera exposure and binning were restored. Twenty-two hardware-free tests passed, Ruff passed, and strict mypy passed over the package source. A separate Python 3.12.13 environment with the then-locked `rtaspt-check` extra verified RTASPT acquisition and data APIs using NumPy 1.26.4. That extra is retired with the obsolete frontend; these are historical checks, not current RTASPT acquisition support or a released instrument manifest.

**Deferred:** arbitrary concurrent graphs, distributed scheduling, continuous stage scanning, periodic event search, deep-model/optimizer dependencies and LLM integration until a verification case requires them.

**Historical RTASPT frontend verification (superseded):** the 2026-10-04 controller/CLI check passed with 95 tests and 10 skips under offscreen Qt, and confirmed refreshed exposures of 10, 20, 20 ms plus cleanup of both constructed backends. RTASPT removed that frontend on 2026-10-17; its launcher, controller-check script and local compatibility shim are now retired. These results describe only the historical revision. Current RTASPT integration is a recorded-data handoff through the current plane-input interface, temporarily using the RTASPT source checkout because its NumPy requirement conflicts with the IX83 acquisition lock. The [mixed Ludl/PVCAM profile](../04_code/02_mmcfg/ix83_mixed_ludl_pvcam_mmconfig.cfg) uses the existing COM22 serial settings and PVCAM Camera-1, retaining demo Z. Static checks preceded the separately authorized hardware measurements below.

**Limited hardware validation (2026-10-04):** the operator loaded the mixed profile and explicitly authorized real-device validation with a maximum 1 mm displacement on each XY axis. The check enforced a 1 mm-wide envelope centred on the original readback and tested positive 25/100 um offsets, retaining demo Z. Ludl target/readback errors were at most 0.3 um; final XY was within 0.2 um of the starting readback. PVCAM returned 2048 x 2048 uint16 images, completed three-frame recording with pixel-identical replay, and stopped free run cleanly. Exposure was restored; binning and illumination were unchanged. A first attempt stopped at the floating-point boundary of a 0.2 um tolerance; its record was preserved and positions reconciled before returning to the original origin and completing the check at 0.5 um tolerance. This verifies limited software/device operation, not calibrated optical accuracy, shutter/interlock acceptance or fluorescent specimen performance. Details remain in local session records. The package now passes 24 hardware-free tests, including pre-command motion-bound rejection.

**Non-goals for this setup:** physical driver installation, firmware flashing, pin changes, and adoption of the reference project's robotic holotomography architecture. The port includes narrowly scoped backend-injection hooks in RTASPT's owning checkout. Physical access requires separately scoped operator authorization; the limited check above does not authorize broader motion or illumination changes.

**Initial 10 ms throughput stress test (camera-rate storage unqualified):** [full validation](camera_throughput_validation.md) distinguishes requested, received and saved frames. At full 2048 x 2048 uint16, 1x1, 10 ms exposure, camera sequences produced approximately 43.6 fps, while Python drained approximately 31–35 fps with checksums deferred. The existing RTASPT serial runner saved all 64 requested frames without pixel/order loss, at 4.51 fps including audit overhead. A longer sequence overflowed the default 250 MB buffer and received 160/256 frames; all 160 were written correctly. A temporary 512 MB buffer completed 256/256 with exact OME pixels, order and hardware-ID continuity. Buffer size was restored to 250 MB. This is finite-burst evidence, not a sustained camera-rate guarantee or proof of the cause of the earlier reported RTASPT issue. The sequence backend requirements established by this test are to separate complete recording from processing/preview, preserve frame IDs and counts, reject incomplete runs as success, and demonstrate stable buffering and concurrent write throughput at its declared target rate.

**Implemented 20 fps sequence baseline:** the operator selected 50 ms exposure and a 20 fps target. `SequenceRequest` and `AcquisitionController.start_sequence` now own finite fixed-position camera sequences; optional Pycro-Manager streaming retains hardware IDs/source timestamps and fails on gaps, overflow, early termination or stalls. Cancellation stops production and drains its queued prefix. `OMERecorder` writes BigTIFF/OME on a separate bounded worker; queue exhaustion and write errors fail the run, and final requested/received/submitted/written counts cannot silently declare a short run successful. Preview remains bounded and may discard old images independently. The headless CLI defaults to 50 ms, requires explicit real-device selection, checks the loaded profile, never moves stages, and restores the prior exposure after stopping.

**Sequence acceptance (2026-10-04):** the actual camera produced 600/600 frames at 19.99 fps over approximately 30 s, with no Core overflow or hardware-ID gaps. All 600 pages in the 4.69 GiB OME BigTIFF passed pixel-hash replay and actual RTASPT TYX input handoff; observed writer queue depth peaked at one frame. A separately tested native cancellation retained and verified 21/200 frames as a cancelled prefix, stopped the camera and left no unread Core frames. Forty-four hardware-free tests, Ruff and strict source mypy pass. This validates the fixed-position, fixed-channel 20 fps recording baseline; longer stress runs, sequence-aware GUI composition, multichannel/position sequences and processing parity remain pending. The RTASPT GUI acquisition hooks were subsequently removed on 2026-10-17; the native recording path remains exposed through the compatibility host CLI/API.

## Documentation and acceptance recheck (2026-10-21)

The current RTASPT checkout is feature-branch commit
`7a09c4aedfb3974bb52c432289367d486e16ba2b`. Its background processing,
PCC/ECC strip registration and motion-shear library code are present locally;
the [remote monitor](redsun_external_update_monitor.md#audit-2026-10-21-0802-americanew_york)
records incoming branch discovery, not a released or accepted bundle dependency.
Redsun retains host ownership of acquisition, placement and physical commands.
Planner's adaptive-speed/search observations remain calculations and plan messages,
not qualified feedback control.

The [second delayed-shutter bead rescan](../08_session_logs/20261021T0357Z_autoshutter_bead_rescan_02/README.md)
saved nine event-buffer frames and yielded a connected 12/12-edge image-only graph
after noise-reference subtraction (0.125 px cycle RMS on the primary crop).
This is limited capture/registration evidence; it does not accept a hand-eye fit,
the physical count scale, shutter edge timing or measured optical power. The
[headless broom attempt](../08_session_logs/20261021T0516Z_headless_broom_bead_test_01/README.md)
saved 543 frames but the enclosing plan failed during anchor return. Its sampled
registration remained partial (22/35 frames in the largest component), and all
543 events lacked finite exposure-start times. Do not report this as a successful
full scan or exposure-associated pose acceptance. These dated records supersede
the older statement that the running session predates shutter integration; broad
optical/interlock and GUI acceptance remain open.

Prioritize: resolve terminal-state/anchor-return failure without blind retry;
review shutter stream timing and complete connected, repeated matched-footprint
hand-eye comparisons; then qualify exposure/pose clocks and common valid support
before speed/quality claims. Record exact source, wheel and lock identities before
consumer acceptance. None of these next gates authorizes hardware operation.

Private RTASPT benchmark, notebook and sandbox details have been detached from
package guidance into the [documentation review archive](../08_session_logs/20261021T_daily_documentation_review/README.md).
Historical distribution artifacts can still contain earlier private documents;
publication requires a fresh artifact audit after rebuilding from a reviewed tree.

**Superseded 2026-10-25.** The priorities above are replaced by the single
[canonical backlog](redsun_rtaspt_integration_next_steps.md#immediate-handoff-priorities-rechecked-2026-11-18); this section stays as
the 2026-10-21 record. Where its items landed, stated so a reader can follow the move:

- "Resolve terminal-state/anchor-return failure without blind retry" — on the ix71 the anchor now
  returns 0.000 um across repeated plans and an opt-in pose gate refuses unposed placement captures.
  What remains is that a stopped run still reports `success`, which is the presenter/RunEngine
  stop-result plumbing in [H7](redsun_rtaspt_integration_next_steps.md#immediate-order).
- "Review shutter stream timing" — the IX83 561 shutter path is not the current instrument; the ix71
  uses the Sapphire 488 laser as the illumination gate on COM4, and the optical edge is unmeasured on
  both (`A9`-`A11`).
- "Complete connected, repeated matched-footprint hand-eye comparisons" — open: no accepted ASI
  hand-eye record exists (`R1`), and the low-contrast field is a project decision (`R2`).
- "Qualify exposure/pose clocks and common valid support" — partial: a camera-side `TimeStampMsec`
  exists at ~47 ms cadence and ~33 ms before service arrival, but no exposure interval does (`A6`,
  `A7`).
- "Record exact source, wheel and lock identities before consumer acceptance" — the RTASPT source is
  committed at `c30d508` and a wheel consumer test passes; the consumer pin and the opt-in extra are
  open (`S5`).

## Repository map

| Directory | Responsibility |
| --- | --- |
| 01_docs_public/ | Shareable instrument and user documentation |
| 02_docs_offline/ | Internal plans and developer-maintained offline hardware snapshot |
| 03_external/ | Independently owned software checkouts/submodules |
| 04_code/ | Instrument-specific profiles, firmware and auxiliary scripts |
| 05_simulations/ | Local simulation/replay work; currently ignored by Git |
| 06_module_description/ | Optical modules, drawings and calibration procedures |
| 07_experiment_notebook/ | Experiment records; exclude secrets and large raw datasets |
| 08_session_logs/, 09_commit_logs/ | Local archives, created as needed and ignored by Git |

## Three-layer architecture

1. **Reusable planner package (local distribution; independent upstream release planned):** recipe descriptors, pure grid/geometry calculations, typed observation/result records, review metadata, plan generators and hardware-free replay/checkpoint serialization live under `03_external/sample_search/`. The `redsun-planner` distribution imports as `planner`; acquisition declares it as a non-editable local path dependency, so its wheel and Bluesky dependencies are built/installed from the pinned `uv.lock`. Redsun/Bluesky plan generation and examples are the default user path. Planner owns reusable calculations, proposals, plan generators and framework-compatible run records; it does not own IX83 device calls or the temporary bundle's MM execution policy. The bundle runner remains under `04_code/ix83_acquisition/src/ix83_acquisition/scan_host/`; a bounded combined-XY Pycro-Manager/Ophyd snap binding is now implemented and fake-Core tested, while continuous flyer adaptation remains planned. An independent package release, finalized plan contract and portable consumer dependency reference remain future work; the bundle already pins the planner source gitlink.
2. **Reusable processing (RTASPT):** reconstruction, calibration, anisotropy, tracking and structural analysis. Processing reports observations, not device commands. Camera acquisition, the live controller and the `acquire` CLI were removed on 2026-10-17. Processing-only slit/resident-window APIs now exist; the independently installable processing-package extraction remains planned.
3. **IX83 device integration:** `04_code/ix83_acquisition/` defines minimal camera/XYZ-stage contracts and mock devices; its optional Pycro-Manager adapter and acquisition-only controller have passed basic demo ZMQ and mock lifecycle checks. Its RTASPT backend-factory launcher targets the removed historical frontend, not the current RTASPT CLI. Recorded-plane handoff remains the integration boundary. Consolidating the higher-level lifecycle, execution policy, resource arbitration, physical limits and acceptance records remains planned. Scripts, GUIs and future agents should use the same executor.

### Application ownership and Redsun-compatible seams

**Adopted application foundation; IX83 integration planned:** scanning procedures are authored as Bluesky-compatible plans and the Redsun plugin bundle is the first-class composition target. One active acquisition runtime owns physical commands, execution policy, resource arbitration and cancellation. The temporary IX83 bundle has a bounded combined-XY Pycro-Manager/Ophyd binding for planner snap plans; it is fake-Core tested, not accepted on the live microscope. The mid-term goal is to port the full functional `ix83_acquisition` stack into `redsun-searching-is-imaging`, using its existing session, per-device services, Ophyd-async clients, RunEngine, Presenter plan-map, document callbacks and storage. Keep the bundle implementation as the parity reference while migrating module by module; Pycro-Manager remains a temporary device adapter where needed. Do not create competing command authorities between Redsun, a search IOC, an RTASPT IOC and the acquisition host.

Build `redsun-planner` with import package `planner` around Redsun/Bluesky plan generation and composition as the default. It publishes reusable plan functions, proposals and typed results; the selected run owner decides when device actions execute. Keep Pycro-Manager integration in the temporary IX83 adapter rather than making MM the planner's primary API. RTASPT remains a separately owned reusable processing package: bounded, latency-sensitive operations may be called in-process when timing supports that choice, while the heavier tubular/block pipeline is a candidate for a worker or IOC only if throughput, memory isolation or lifecycle measurements justify a process boundary. Such a service consumes typed block/data references and returns run/target/channel/calibration-linked results; it does not command devices. An independently deployed planner IOC remains an option only if deployment, scaling or lifecycle requirements later establish a need.

The first pass standardizes the current single-channel execution and recorded-data seam. Remaining work includes split-detector/channel geometry and block-processing job/result contracts when their use cases are established. While the bundle stack remains the parity reference, its Pycro-Manager and Redsun/ophyd-async integrations stay in host adapters. As the stack migrates, the acquisition application owns the Redsun/ophyd-async types and session composition; reusable planner and processing packages continue to avoid host-specific device classes in their public APIs. Local sample-search launchers use one isolated `source_bootstrap.py` during migration from the source tree to an installed upstream package. The obsolete `rtaspt_app.py` launcher and backend-factory checks have been removed; a recorded-data-only handoff validator now consumes completed IX83 recordings through RTASPT's plane-input interface. The temporary source overlay is explicit because IX83 pins NumPy 1.26.4 while RTASPT requires NumPy 2.4+; resolve this at the planned processing-package extraction rather than mutate `sys.path` or install incompatible dependency sets together.

The `MedianPresenter.plan_map()` source audit at upstream main commit
`293e8ba0f2f5229eb5ca202e372647dd9338f216` remains historical evidence
([audit record](../07_experiment_notebook/2026-10-15_redsun_planwidget_audit/README.md)).
The whole acquisition application is now adopted as the architecture root and
mainline source in `redsun-searching-is-imaging`. Its presenters retain the
callable/callback and `@continuous`/`PlanAction` composition, alongside upstream
session, service, storage and UI decisions. Bind installed planner blocks there;
assess bluesky-adaptive at that composition layer. Planner retains no hard Redsun
dependency. The audit alone is not runtime compatibility or IX83 acceptance.

Bluesky plan compatibility is the default plan surface. bluesky-adaptive remains optional; planner's recipe and result records remain its own contracts.

#### First contract pass

**Implemented first contract pass (2026-10-04; adapter extension 2026-10-15):** standardize the existing single-channel survey/revisit and stage-scan paths before Redsun composition. The local `planner` source owns reusable recipe, observation, proposal and run records; the acquisition package owns camera/stage contracts and immutable binding capabilities; the bundle host owns typed execution requests, device results, policy, cancellation and storage coordination. The local `redsun-planner` package provides the Bluesky-compatible plan surface; the temporary IX83 host now binds snap plans to a combined-XY Pycro-Manager/Ophyd adapter. Extend its supported contract to continuous flyer capture and matched event/storage records. The host translates recorded datasets to RTASPT's existing YX-plane or block interfaces, which remain owned by RTASPT.

At the host boundary, carry run/recipe/request, specimen, phase, tile/target, coordinate-frame and calibration identity with every device operation and result. Dataset references identify storage format, named axes, shape/dtype, verified frame count, terminal status and manifest integrity. Plane axes are uppercase and named; arrival sequence is distinct from a T coordinate. Capability declarations describe the selected binding, and unsupported recipe requirements fail before physical commands.

For stage-aware scans, seed image alignment from the recorded stage translation and a mode-matched hand-eye calibration. Image correspondences determine pair registration; a rough stage displacement only initializes the search/placement estimate. The hand-eye fit separately relates image-derived translations to measured stage deltas. A provisional or assumed count-to-distance scale can affect the search window or physical-unit conversion, but it does not determine the image-only registration. Missing stage observations block a calibrated stage-to-camera fit and physically interpreted scan, not a clearly labeled image-only registration.

Make this a fixed scan-session startup action using the [stage-to-camera calibration workflow](stage_to_camera_startup_calibration.md): acquire a centered anchor and mode metadata, then run a configurable dense grid with paired images, measured raw stage deltas and return frames. The current Presenter/Planner binding already accepts independent odd column/row counts and X/Y spacing; it makes one snake pass. First compare matched-coverage 3×3 at 50 µm spacing with 5×5 at 25 µm spacing; keep crop, camera mode, specimen, illumination and motion profile fixed. Fit image-derived content translation against measured stage deltas, retain separate image-content and mosaic-placement transforms, report repeatability/covariance and loop closure, and persist a versioned calibration ID. Add repeated/reversed grid traversals only if the first comparison requires more directional redundancy. Only after selecting grid geometry should separate runs vary speed and then acceleration one factor at a time. The reusable plan belongs in `redsun-planner` as a Bluesky plan stub/result; the active Redsun session owns execution policy, while the host supplies its device binding. Current biological evidence shows nearly transposed camera/stage axes and a 3.8 px/reported-µm image fit. Apply the operator-confirmed 0.5 physical-per-reported factor once, yielding about 7.6 px per estimated physical µm consistent with the accepted optical scale. Persist raw fit, corrected estimate, factor provenance and residuals; independently confirm the stage/controller scaling mechanism in a later hardware audit.

Both survey/revisit and explicit scan execution now validate recorded dataset completion, frame count, axes and image shape through one host contract. Recipes declare exclusive stage, camera and storage resources; the serial prototype rejects unsupported sharing modes and checks required operations, resources and acquisition settings before its first command.

The search and scan hosts also emit the same typed `ActionRecord` status events for proposed, accepted, started and terminal outcomes. Their outer journal containers remain workflow-specific, but request IDs, statuses, timestamps, parameters, readbacks and errors now share one action contract.

Each run snapshot now carries a framework-neutral `ExecutionBindingSnapshot` containing the provider type and declared capabilities, resources and settings, plus an optional adapter-supplied configuration reference. This is adapter provenance, not proof of physical device identity or profile revision; those remain release-manifest and instrument-acceptance evidence.

Cancellation is cooperative during an active operation. The host requests device stop, drains the captured prefix and finishes recording before releasing resources. Timeouts or failures with unverified physical outcomes remain outcome-unknown and prohibit blind retries or automatic return moves. Persist action intent before dispatch, then record the terminal result and available readbacks. This contract pass does not add split-detector geometry or a processing-service interface; those seams follow when their current data and timing needs are established.

Version 3 run/replay records are written by the current implementation. Their dataset reference is a framework-neutral typed value carrying a URI, format, named axes, shape, dtype, verified frame count, terminal status and manifest SHA-256. The library preserves typed references through replay and review checkpoints; the bundle storage adapter alone resolves local `file:` URIs and checks the reference digest against the stored manifest, while older v1/v2 string paths remain readable. The version 1 review-checkpoint reader verifies the original checksum and review bindings before normalizing old lowercase axes to named uppercase axes. Prototype Python APIs changed with the new typed boundary. Hardware-free mock/replay tests cover search, scan, cancellation-prefix recording, and legacy checkpoint conversion. This work adds no Redsun runtime, shared distribution, packaging migration or hardware authorization.

Keep recipes, skills and runs distinct. A recipe manifest declares typed parameters and units, capabilities, preconditions, resources, physical effects, outputs, completion/failure conditions and versioned validation evidence. Skills expose guidance; runs record resolved parameters, bindings, decisions and outcomes.

## Data, timing and recovery contracts

Use YXPlane/IterablePlaneInput for sequential data and ArrayBlockInput for random access where supported. Current RTASPT reconstruction still includes ndarray and TIFF-page consumers; generic input types do not make all processing stages source-independent. RTASPT no longer owns an acquisition controller.

Carry experiment/dataset/target IDs, phase, channel/polarization, Z position/index, axes, timestamps and calibration. Preserve sequence versus time-coordinate semantics, explicit missing-frame behavior and polarization pairing. Reset tracking at declared target boundaries; link survey/full datasets separately when shapes or dtypes differ.

Preserve acquisition and processing/publication times separately. Conditions need freshness/validity, sufficient support, persistence windows, timeout and missing-data behavior; delayed measurements must not affect unrelated targets or later phases. Simulation uses an injectable clock.

Record proposed, accepted, started, completed, failed, cancelled and outcome-unknown actions with request IDs, policy/recipe versions, decision reasons, data references and available readbacks. Recovery depends on action semantics: a timeout after delivery may require reconciliation rather than a second dose. Do not promise exactly-once physical execution or universal rollback. Backend timing and capability gaps must be explicit.

## First recipe and acceptance gate

**Implemented generic prototype:** a same-objective, two-pass step-and-snap search supports calibrated image-to-stage coordinates, overlapping tiles, candidate detection/deduplication, optional saved-review checkpoint, targeted revisit, and RTASPT handoff. Seeded mock execution passes. It currently uses a connected-component detector, fixed-Z host binding, single-channel scan settings and the saved offline review page; those are not the final first IX83 recipe below.

**First IX83 example recipe, specification refined; new recipe behavior planned:**

1. **Operator well localization:** before arming a run, guide the operator to either two opposite well corners or four ordered well corners. Each point requires an explicit operator confirmation and a recorded XY readback. Show the proposed boundary and require a final start confirmation after all points are accepted. Two-point localization means an axis-aligned rectangle; four-point localization records the well boundary. Until polygon coverage is implemented, reject unsupported skewed/nonrectangular boundaries instead of silently scanning their bounding box.
2. **Focus:** use the IX83 body focus-lock/autofocus drive to hold relative focus. A Z focus map and per-tile absolute-Z surface are not part of this recipe. The host must declare and validate the body focus-lock capability; a software adapter/mock for its relative focus operation remains to be implemented and tested. Do not treat the current Demo Z binding as microscope autofocus.
3. **Survey:** execute a bounded, settled step-scan at the survey settings. At each location, acquire a short frame group and form a per-pixel temporal median. Use recorded positions and the applicable image-to-stage transform to place the median tiles into a channel-specific survey map. No user-drawn tissue mask or specimen-specific segmentation model is required.
4. **Intensity-based detail suggestions:** compute an Otsu threshold and intensity/area metrics independently for each channel map. Suggest detail imaging only where the configured per-channel evidence is high in both channels; retain each channel's score, threshold and contributing tiles in the proposal record. This is an intensity-selection rule, not a claim of cell/object segmentation. Exact score, area, threshold and no-hit policies require seeded/replay tuning before real-specimen acceptance.
5. **Minimal operator GUI:** launch a local survey-map/review window from the bundle CLI after survey processing. Show well boundary, tile coverage, the channel maps, Otsu/intensity overlays and paired-channel detail suggestions, and let the operator accept/reject suggestions before the detail MDA. The existing saved HTML review can review detector candidates but does not yet display median channel maps or implement this recipe's well-corner wizard and acceptance gate.
6. **Detector and channel geometry:** support single-camera, split-detector and multi-channel acquisition explicitly. The [planned split-detector and astigmatism calibration](Stage_Scanning_TIRF_Implementation_Work_Packages.md#split-detector-and-astigmatism-calibration) derives each view's pixel-to-stage mapping from the reference-window hand-eye fit and a measured view-to-reference map. The initial reference is `parallel` for polarization splitting or `488` for color splitting. For channel-group MDA, acquire and score each channel independently, preserve channel/exposure/timing metadata, and cross-register channel maps before applying the “high in both channels” rule. A split detector may be present within each acquisition channel. Preserve each view through geometric mapping and intensity measurement. The acquisition baseline can parse basic channel/timepoint MDA settings, while per-tile channel-group MDA orchestration remains planned.

The first survey-map renderer, saved-checkpoint launch command and image-pixel registration helper now exist. They do not implement steps 1-4 or 6 end to end: the production well-corner GUI, body focus-lock binding, temporal-median channel maps, Otsu proposal policy, split-view spatial calibration and channel-group MDA orchestration remain planned. The separate demo CLI now supports corner readback capture and final confirmation; that does not establish this full biological recipe. The current acquisition/search adapter intentionally rejects channel/ROI/binning changes.

The next hardware-free acceptance case should use a stage-aware multi-channel specimen mock with a 4 x 3 scan, two- and four-corner inputs, temporal intensity variation, hot areas present in both channels, hot areas in only one channel, blank areas, overlap and split-detector crops. Verify no motion occurs before boundary confirmation; median maps and independent Otsu metrics are reproducible; only paired-channel hits are proposed; each detector/channel transform is respected; cancellation/missing channel planes are explicit; and the GUI round-trips operator decisions. Follow with supplied-image/replay testing, then separately authorized calibrated specimen acceptance. Simulation success is not specimen validation.

**Planned second recipe:** baseline acquisition, validated baseline, configured perfusion request/outcome, explicit arrival/mixing criterion, anisotropy monitoring and sustained-response/timeout transition. Pump completion is not reagent arrival; chamber-wide resource and specimen state must be explicit. Hardware and response criteria remain undecided.

## Setup phases

1. **Minimal acquisition baseline (basic gate passed):** local camera/XYZ interfaces, stage-aware mocks, snapshot/native-sequence lifecycle, bounded preview, cooperative cancellation, raw/OME recording and checksummed replay are implemented. The locked supported environment, 44 tests, demo ZMQ, authorized Ludl/PVCAM smoke checks and the 600-frame 20 fps recording/cancellation checks pass. Longer stress runs, hardware-trigger timing and wider device-specific acceptance remain outside this gate.
2. **RTASPT boundary cleanup (acquisition removal implemented; extraction planned):** the compatibility host retains acquisition lifecycle, MDA reader/planner, raw recording/replay and recorded-plane handoff. The 2026-10-04 backend-factory/controller checks are historical; current RTASPT has no acquisition controller or factory hook. Next validate recorded-data detector/processing parity and explicit acquisition context against the current input contracts, then qualify the offline GUI separately. Do not restore the removed live frontend to satisfy old launchers.
3. **Sample-search workflow (local prototype gate passed):** the library supplies reusable descriptors/calculations and hardware-free records; the IX83 host owns serial orchestration and device execution. Stage-aware 4 x 3 replay/simulation acceptance passes for coordinate transforms, coverage, deduplication, revisit tolerance, failure/cancel outcomes and per-target movie handoff. Supplied-data and mechanical scanning evidence belongs in the domain validation record; calibrated real-specimen recall remains pending.
4. **Primary Redsun acquisition integration (bounded survey/review and multi-strip broom plans implemented; physical acceptance open):** `PlannerPresenter.plan_map()` registers `preview_snap_scan_geometry` in the AcquisitionView. This geometry-only entry takes two operator-confirmed corner readbacks, footprint, overlap and provenance IDs, then emits planner-generated snake positions and coverage metadata without device arguments or device commands. `execute_snap_coverage_survey_and_prepare_review` now combines a bounded snake survey (10×10 with 200 reported µm steps, about 100 µm physical per step under the 0.5 model, with configurable dimensions and spacing) with a pre-motion check that the camera footprints cover the complete review-config region, then creation/opening of its review checkpoint from that run's exact positions sidecar. Human candidate review remains an explicit boundary; `execute_reviewed_snap_revisit_from_decision` validates or writes the selected-target result, then invokes the existing live calibration, camera-mode, fresh-anchor and envelope checks before revisiting. The integrated snap plans require the native ludl_stage parent so they can check stage busy and terminal outcome; anchor return is skipped for unknown or failed stage state. The integrated sequence is not physically qualified. The standalone review, decision and revisit actions remain available for recovery and inspection. `PlannerPresenter.run_ludl_mmcore_coordinated_broom` is the selectable full bounded multi-strip native-Ludl broom plan, composing two-corner rectangle or four-corner convex-polygon geometry, camera/stage binding, frame persistence and stage telemetry. It rejects routes whose estimated total exceeds 20,000 frames across all strips and records that bound. Its finalizer returns to the captured anchor only after a completed traverse confirms its endpoint and idle state, or an acknowledged stop confirms idle; unknown or failed-stopped outcomes block another move even if busy=false. The camera is prepared/drained per strip; route-level capture continuity remains a parity gap. Stable focus, exposure-associated stage pose, physical FoV and scan-quality acceptance remain open. The opt-in snap qualification captured a real PVCAM frame, and the physical Ludl stage completed a separate 50×50 µm 2×2 DemoCamera path on 2026-10-17. A subsequent combined PVCAM/Ludl 15×15 run completed 225/225 frames and produced a connected flatfield-corrected image graph for 214 tiles (evidence in `08_session_logs/20261017T_physical_redsun_rehearsal/`). Use the operator-confirmed 0.5 physical-per-reported scale correction once for physical geometry estimates; do not change stage commands or optical calibration. The mosaic still needs operator review of seams and valid specimen support, and the saved illumination commands do not establish calibrated dose. The earlier 6×6 recipe's 1 mm span is only a nominal adapter-reported coordinate span. Keep `planner` returning Bluesky plans and requiring Bluesky but no Redsun runtime; do not add `PlanEntry`, `PlanAction` or presenter callbacks to its public API. The `preview_observed_coverage_snap_grid` plan now loads the referenced support TIFF after verifying its dimensions and SHA-256 and renders the registered support, proposed tile footprints, missed support and overscan in a separate Coverage Preview dock; its axes are explicitly the registered-mosaic pixel frame. Before physical acquisition, preflight current camera mode, native-stage module and scaling, limits, storage, illumination and timing. Camera service-arrival records do not provide exposure-synchronized pose, so keep that result unavailable until clock and exposure mapping are validated. Assess `bluesky-adaptive` at this Presenter composition layer. Keep non-Redsun adapters as supporting examples or skills, and standardize their data/capability contracts with the temporary Pycro-Manager host. Measure before placing block processing in a worker/IOC or introducing a sample-search service.
   **Broom geometry contract (2026-10-20):** the Presenter now prefers a loaded,
   scan-preflight-accepted, mode-matched hand-eye calibration to derive a
   conservative camera field in reported-stage coordinates. It verifies camera,
   ROI, binning, XY service identity and its recorded basis, plus coordinate frame before use, so
   camera rotation is handled by the calibration. The current physical fit is provisional and does not
   meet this gate. Without an accepted calibration, the operator supplies
   manually calibrated physical stage-axis field extents; this fallback does
   not establish calibration acceptance by itself. The default
   0.5 physical-per-reported factor converts those extents into reported-stage
   units for strip geometry. Corners, readbacks and motion commands remain in
   reported-stage coordinates; the run records field source, calibration
   provenance when used, both footprint values and the factor. Calibration
   records lacking the XY service identity or naming another signal endpoint fail
   preflight. Physical coverage still requires comparison with registered valid
   specimen support.

   **New mock evidence (2026-10-17):** the expanded base-Python headless suite
   passed 164 tests with one optional skip because matching Micro-Manager
   adapters were unavailable. It includes the delayed native-Ludl terminal
   readback regression, camera configuration defaults, auto-shutter routing,
   per-snap versus whole-broom shutter cadence, and offline protocol/replay
   cases. The full application suite then passed 318 tests, skipped 25 and
   emitted 18 warnings through the existing runner with escalation outside the
   Codex sandbox. These are software checks; they do not qualify GUI behavior,
   physical shutter timing or illuminated specimen coverage. See the
   [focused evidence](../08_session_logs/20261017T180917_focused_headless_test_run/README.md)
   and [full-suite evidence](../08_session_logs/20261017T180942_full_test_run/README.md).
   **Native Ludl scan integration evidence (2026-10-18):** the Redsun app now
   has hardware-free integration coverage for both scan recipes using its native
   serial stage service, a fake MAC6000 serial peer and DemoCamera over loopback
   PVA. The bounded 2×2 snap snake persisted four 512×512 frames and a four-point
   position sidecar, then returned to its anchor. The three-strip broom run
   persisted 42 frames, geometry and stage telemetry sidecars, then returned to
   its anchor. These checks also found and fixed broom stream descriptor ordering
   before capture. A post-run audit caught incorrect physical-execution flags in
   the original fake-peer broom documents; they remain preserved as produced and
   are explicitly marked pre-fix. The native PVA snap/broom tests were rerun
   after the correction through the app runner: **2 passed in 27.68 s**. Their
   new reports and sidecars show `simulation_only=true`,
   `hardware_commands_issued=false`, and `execution_authorized=false`. A separate
   host-side full-suite run passed 359 tests, skipped 26 and failed one known
   legacy-ASCII fake-service startup test (`not ready after 15 s`). These runs
   validate software plan/service/storage composition only; physical calibration,
   module/axis mapping, motion, timing and image quality remain unqualified. The
   next gate is a verified physical profile and newly authorized bounded scan.
   See the [native scan evidence](../08_session_logs/20261018T_native_ludl_scan_01/README.md),
   [post-fix PVA test record](../08_session_logs/20261018T031030_full_test_run/README.md),
   [full-suite record](../08_session_logs/20261018T030549_full_test_run/README.md),
   and [adapter design record](ludl_serial_adapter_design.md).
   **RTASPT broom context handoff (2026-10-19):** resource-backed broom events
   now carry the stream-resource UID resolved from their `stream_datum` index
   interval. At RunStop, the Presenter verifies each matching TYX Zarr store
   and optional camera timing sidecar, writes `frame_contexts.jsonl` plus its
   coverage report beside the store, and records each export result in the
   geometry JSON. This removes the manual join for new captures. A headless
   managed-Demo three-strip snake completed, all three resource sidecars
   matched their Zarr frame counts, and the existing RTASPT CPU replay
   processed strip 0 (10 frames; 10 observations; background, en-face and TDI
   outputs). The Redsun Presenter replay action also processed the corrected
   three-strip context sidecars on CPU, wrote integrity-verified replay runs
   and slit/background/en-face/TDI products for all 30 frames. A fresh managed
   Demo run after the context-export change verified that RunStop automatically
   writes the nominal linear-route speed and provenance to all three sidecars.
   The first run exposed and the follow-up fixed a stale Demo camera
   clock origin: the corrected three-strip run had 30/30 frames with associated
   poses and monotonically advancing strip start times. RTASPT CPU replay
   completed on all 30 frames using the known Demo linear-route speed, with
   velocity provenance marked as simulation-derived and gated by accepted
   same-clock poses. The Presenter now converts its offline ROI speed curve
   into a quantized, minimum-duration epoch schedule and executes a second
   source-frame pass with a fresh RTASPT processor/TDI volume per epoch. It
   writes separate products and records source frame ranges and scenario
   velocities. This does not replay stage motion; it tests the processing
   consequence of a modeled search-to-detail curve. The 34-frame biological
   replay covered source indices 36–69 in three contiguous epochs, verified
   per-epoch processor speeds/resets and `TYX` product stacks, and emitted 22
   modeled TDI planes versus 31 from the fixed 200 µm/s baseline. Effective
   TDI durations varied from 22.87 to 91.48 ms as depth changed from one to
   four frames. This is an integration-window model, not a throughput or image
   quality benchmark. At matched source indices, fixed-to-variable TDI median
   signal ratios were 4.07 at one temporal-sum frame and 1.96 at two. Frame
   69's fixed and slow outputs were pixel-identical because both summed the same
   four raw slit images; this does not indicate a stationary image or stage.
   RTASPT's current `tdi` product is an unshifted temporal sum. Redsun now adds
   an opt-in motion-sheared `virtual_tdi` using RTASPT's geometric accumulation
   helper and an explicit image-motion direction. It quantizes modeled offsets
   to whole pixels and remains unqualified until the scan axis/sign are checked
   against accepted pose or registration data. The bright-slit replay emitted
   30 virtual planes, but the fastest epoch's legal depth was one frame, so it
   did not perform multi-frame integration. Supplied advances of 175.73, 106.33
   and 21.00 pixels/frame are scenario calculations, not source motion
   measurements. Fractional shifts and coverage normalization remain open.
   See the [motion-sheared TDI evidence](../08_session_logs/20261019T_roi_speed_epoch_biological_replay_01/README.md#redsun-motion-sheared-rtaspt-product).
   A further Presenter/RTASPT slice groups contiguous source frames into
   unnormalized virtual exposure sums during the variable-speed pass. It keeps
   the original individual-frame ROI intensity trace, starts a new grouping
   window at each speed epoch, and carries each exact source span into the
   saved plane map. In the bright 34-frame interval, group size four produced
   10 virtual exposures (3.4-fold realized data-rate reduction due to epoch
   boundaries), with each sum and RTASPT product exported. This exposes an
   integrated-blur/data-rate corner for sample-search simulation; it does not
   establish a physical fourfold stage speed because source poses and exposure
   clocks are not recorded. See the
   [grouped virtual-exposure replay](../08_session_logs/20261019T_roi_speed_epoch_biological_replay_01/README.md#four-frame-virtual-exposure-and-rtaspt-replay).
   The source records a focus
   change and lacks per-frame pose/exposure context, so neither image quality
   nor physical motion can be concluded. Next, acquire a focus-stable
   moving region with exposure-synchronized stage pose, then compare against an
   accepted sharp reference over matched support before treating the speed
   curve as an acquisition recipe. See the
   [automatic broom-to-RTASPT evidence](../08_session_logs/20261019T_rtaspt_auto_broom_context_01/README.md),
   [speed-epoch implementation record](../08_session_logs/20261019T_rtaspt_speed_epoch_schedule_01/README.md),
   [biological variable-speed replay and validation](../08_session_logs/20261019T_roi_speed_epoch_biological_replay_01/README.md),
   and the [RTASPT handoff contract](redsun_upstreaming_evidence_20261020.md#replay-stored-strips-through-rtaspt).
5. **Profile and supervised device acceptance (started):** a Redsun PVCAM-only
   session starts the real Camera-1 adapter and exposes a 2048 × 2048 `uint16`
   frame; a later camera-only RunEngine snap saved one fresh PVCAM frame and a
   pixel-intensity plot without starting a stage or illumination service. A
   separate physical Ludl qualification then completed a 50×50 µm 2×2 snake
   through the Redsun RunEngine and MMCore `SerialManager`/`LudlController`/
   `XYStage` path on COM22 with DemoCamera frames, returning to within
   0.2 µm X / 0.1 µm Y of its captured anchor. On 2026-10-20 a second 50×50 µm
   2×2 DemoCamera qualification completed through the Redsun RunEngine with
   native legacy-ASCII serial on COM22 at 115200 baud; the post-run raw readback
   was within 4 X counts / 2 Y counts of its fresh anchor. The first attempt
   exposed stale PVA motion-state telemetry at cleanup; a bounded three-second
   terminal-state wait resolved it on retry. Both stage paths now have small
   physical DemoCamera snap evidence, while the 15×15 PVCAM/Ludl survey remains
   the larger-area integrated acquisition baseline. Neither DemoCamera test
   establishes specimen coverage or independent physical scale. Calibrated
   optical and laser/shutter integration acceptance remain pending. The original
   `Technique=storm` group in `ix83_full_mmconfig.cfg` cannot yet be applied as
   Redsun defaults: its Gain `3-Sensitivity` is unsupported by Redsun's
   designated 20260420 PVCAM adapter (which reports `1-HDR` and `2-CMS`), and
   the separate MMStudio-validation PVCAM DLL has a different hash. The
   2026-10-16 biological snap record shows `3-Sensitivity` before and after the
   operator-loaded MMStudio run with no settings written, so the saved preset
   was effective in that runtime. The binary difference makes runtime-specific
   behavior the leading explanation, but a matched-profile comparison is still
   needed to establish causation. Before setting any mapped defaults, compare
   the same camera/profile with the MMStudio-validation runtime after Redsun
   releases camera ownership; verify the complete property set and readbacks.
    The hardware-free optics protocol tests also pass (13 tests); they exercise
    command ordering, failure cleanup, firmware acknowledgement rejection,
    channel limits, and Redsun light-presenter integration using fake ports.
    The operator confirmed the shutter Arduino is on COM5. The full and mixed
    MMCore profiles plus the captured 2026-10-16 live property snapshot all
    assign the four laser shutter devices to COM5; COM19 is the separate
    Arduino LED/shutter controller in the GS2/DPC profile. Windows identifies
    both as Arduino Uno class boards. The operator supplied the current
    `LaserUI.bsh` map as 405→COM12, 488→COM6, 561→COM10, and fourth channel
    `670`→COM9. Windows enumerated COM6–COM13 during the session, so each
    mapped port was present; enumeration does not identify laser heads or
    verify safe operation. The historical live MMCore `561`→COM10 entry
    agrees with this map. COM22 remains the qualified Ludl stage port and is
    no longer part of the laser map. Laser command dialects remain unverified;
    the fourth-channel label `670` differs from the bundle optical record's
    647/637 nm entry. A single PVCAM snap with the operator-
    reported 561 source enabled but no shutter/laser commands showed no clear
    signal increase versus the earlier camera-only frame (mean 175.61 vs
    175.80 ADU; SD 12.91 vs 12.87); the Redsun snap did not use or read the
    shutter. Historical MMCore broom records explicitly required 561 shutter
    state 1 and `get_shutter_open=True` during the live sequence, while the
    post-adjustment run recorded idle state 0. This documents the MMCore
    commanded/readback sequence, not physical shutter position or current
    firmware. The bounded 2026-10-17 COM5 probe sent MMConfig 561 shutter
    close/open/close commands at 9600 8N1; transport writes returned without
    error, no response was received (MMConfig ignores responses), and the
    final command was close. The operator confirmed physical shutter travel and
    that the 561 source emits while the shutter blocks the beam. A direct COM10
    controller probe sent ON, POWER?, and STATUS? at 9600 8N1: STATUS? returned
    ENABLED and POWER? returned -000.2mW. No setpoint or shutter command was sent
    during that probe; the controller remains enabled and the shutter closed.
    The optical observation conflicts with the near-zero power readback, so
    POWER? is not a reliable emission proxy here. This verifies command/readback
    transport and operator-observed emission/shutter travel, not calibrated
    optical power, exact firmware identity, interlock behavior, or Redsun
    integration. See
    [physical rehearsal evidence](../08_session_logs/20261017T_physical_redsun_rehearsal/README.md).
    COM22 was opened separately by the MMCore Ludl stage service. Before
    physical Redsun laser/shutter acceptance, verify installed COM5 firmware and wiring/polarity
    plus laser stop/interlock behavior.
    Broader acceptance remains planned:
   review profiles/firmware against the developer's
   [hardware snapshot](hardware_devices_available_to_agents.md), verify
   applicable shutter/watchdog/interlock provisions, and obtain authorization
   for a stable fluorescent specimen. Measure calibrated motion, recall,
   revisit error, duration and data volume.
6. **Release record (planned):** record exact tested software commits, firmware checksums, profile revisions, hardware configuration and calibration IDs. Pin changes and publication require their own authorization.

**Repository-state audit (2026-10-19):** the acquisition app and planner are registered submodules in `.gitmodules` and the bundle index. The app index pin is `7a510fc6f3506624ce048784e6b2710449b4a60e`, while its checkout HEAD is `8365ac46ec9e550dc20b3baeebdacc61885d1245` with additional local changes. Planner index/HEAD is `95e35aaf16c9bdcaa463344fa2c2cef24bf4422a`; the bundle HEAD still pins `dce582bf8347c92b560d10d9c545d0ecbdbe8aa0`, so that index advance is staged, not committed. RTASPT HEAD is `2f38d1e9a0a0eec801f13dbd6ecdfc953f86195a` with local changes; `.gitmodules` declares it, but the current index contains no RTASPT gitlink. These are source identities, not exact tested release manifests or installed-wheel identities. Reconcile intended pins only after owning-repository validation and separate authorization; this review changes none. Publication requires approval immediately before each push. Remote discovery remains in the [update monitor](redsun_external_update_monitor.md).

See the [architecture flowchart](architecture_flowchart.md). This plan does not authorize connecting to hardware or modifying the developer-maintained snapshot.

**Native Ludl read-only port recheck (2026-10-18 07:18 UTC):** two separate
base-Python processes opened COM22, read both idle modules and exited with code
0; the second process reacquired the port successfully. Current raw positions
were X=349/Y=36, differing from the earlier X=352/Y=37 snapshot. Do not treat
either as a calibrated anchor or move from them without fresh bounded
authorization. No physical stage action was issued. See the [reopen evidence](../08_session_logs/20261018T_native_ludl_continuation_01/README.md).

**Hardware continuation (2026-10-18 23:56 UTC):** a fresh ASCII COM22
preflight found X=354/Y=33 counts, idle, at 9600 baud. The first 100 µm-bounded
2×2 PVCAM snap scan acquired three frames. On its Y return, the requested count
was 34 and the idle readback was 19, an overshoot of 15 counts (about 0.77 µm
on the provisional scale); the adapter correctly returned an outcome-unknown
error. Plan cleanup returned near the captured anchor. No laser/shutter or
camera/IX83 property writes were issued. See the [physical scan and
frame-pipeline evidence](../08_session_logs/20261018T_live_frame_path_physical_scan_01/README.md).

**Retained-frame consumer qualification (2026-10-19 00:05 UTC):** the existing
Redsun venv was synchronized from its lock with `--extra tiled --extra cuda12`
(not rebuilt). The four retained real PVCAM frames were replayed through
RTASPT's injected slit processor in NumPy/CPU and CuPy CUDA/device-resident
modes. Each path wrote four `LiveRun` frames and four `rtaspt-operating-point-v3`
records; TDI/background/en-face products were ready on the final synthetic
four-frame volume. Both outputs opened and were served through OME-Tiled/Tiled
with `t,y,x` axes and exact pixel equality to the captured frames. The focused
OME-Tiled tests passed 4/4. RTASPT remained a separate source import over
`PYTHONPATH`; it is not an app dependency. The velocity, period, pixel size and
slit geometry were nominal software parameters only: the camera frames were
captured stationary and had no calibrated stage positions, so this does not
qualify a physical TDI scan or position-associated processing. The Y-axis
settlement issue remains under bounded qualification. See the [hardware and
consumer evidence](../08_session_logs/20261018T_live_frame_path_physical_scan_01/README.md).

**Managed ASCII snap retry (2026-10-19 00:15 UTC):** after an isolated
50 µm Y excursion and return landed within 0.15 µm of its captured anchor, a
fresh idle/profile check preceded an identical 50 µm 2×2 scan through the
Redsun RunEngine, managed ASCII service and PVCAM. It completed all four
frames in 5.01 s, recorded all four expected waypoints, and returned within
0.12 µm Euclidean distance of its scan anchor (0.10 µm maximum per-axis error).
The subsequent read-only COM22 check found X=351,
Y=32 counts, idle, with the same 9600 baud, 18,000 steps/s, 5,000 start speed
and acceleration value 4. The earlier 15-count Y overshoot did not recur in
these two bounded checks; this does not establish general motion accuracy or
accept the provisional scale. Camera binning, exposure and ROI were read-only;
no laser/shutter commands were issued. The stage scan is no longer blocked
from the next **bounded** qualification, but larger-area motion still needs
repeatable return evidence and a calibration-backed stage-to-image fit. Offline
SIFT-seeded ECC stitched the four images into a coherent 2×2 mosaic, with
61.2–62.8% pairwise overlap and 756–785 px main-axis offsets. These agree
closely with the earlier image/count-derived scale, but are not independent
absolute-stage calibration because the native count-to-µm mapping uses that
same prior fit. Phase-correlation-only initialization failed on the repeated
cell pattern; feature-seeded ECC converged. The mosaic still shows illumination
seams; no flatfield or photometric homogenization was applied. See
the [managed retry record](../08_session_logs/20261018T_live_frame_path_physical_scan_01/managed_scan_retry_01/README.md).

## Tracking and 488 follow-up rechecked 2026-12-14

The [installed tracking audit](../08_session_logs/20261214T_ix83_488_repeat/APP_INTEGRATION.md)
records replacement of the app-installed RTASPT wheel with a build from
`8b911d6a28e15d1a50978f16913077fa1a054f81` plus local changes, SHA-256
`022a0d4ae89de36333fcb3289f309d37f7df291c8d75330d48a77784d02c211c`.
Its saved replay reports matching detections and IDs on six strips and its saved
SPT log reports 35 passes. This narrows the earlier installed-API uncertainty;
it does not qualify the full app environment or resolve the live APR configuration
entry/descriptor problem. Keep package version 0.1.0 distinct from wheel identity.

Prioritize camera-start readiness in darkness and native descriptor/configuration
qualification before sustained use. Check acquisition, processing and optical
outcomes separately. The later [488 survey](../08_session_logs/20261214T_ix83_488_survey2mm/README.md)
records operator-confirmed fault resolution and passing pre/post optical checks;
the earlier failed-closure record remains valid for that attempt. Do not carry its
isolation state forward as the latest state. Inter-lane extinction remains
unmeasured, and serial close writes are not optical acknowledgements. Require
independent closed-path verification before separately authorized repeated imaging.
Treat same-survey directional gains and review-route timing as provisional:
independent correction data, transfer timing, moving-target identity and optical
calibration remain gates. No images were re-reviewed or outcomes reproduced in
this documentation audit.

[14 December 2026 · Native registered tracking](../08_session_logs/20261214T_ix83_561_native_tracks/README.md) reached 54.21 s mean field revisits over nine complete unpaced cycles. All 39 committed lanes produced incremental IDs before the next available deadline. The last camera sequence failed to start. Verify camera readiness in darkness before sustained use. Moving-target accuracy remains open.

[14 December 2026 · Local 488 rehearsal](../08_session_logs/20261214T_ix83_488_local/README.md) recorded one fluorescent strip with a closed-warmup and post-return baseline. The single cycle does not qualify repeated shutter operation. Reduce approach and drain exposure before longer live imaging.

[14 December 2026 · Repeated 488 gate failure](../08_session_logs/20261214T_ix83_488_repeat/README.md). Six per-capture shutter command windows and live processing completed. The optical check after return failed despite close commands. Operator confirmed darkness and 488 isolation after shutdown. Keep repeated 488 imaging on hold pending independent closed-path verification with a non-sensitive target.

[14 December 2026 · New 488 survey](../08_session_logs/20261214T_ix83_488_survey2mm/README.md) followed operator-confirmed shutter fault resolution and repeated closure verification. All 16 lanes completed and pre/post optical checks passed. Individual inter-lane extinction remains unmeasured. The same-run directional correction is a survey estimate.
