# IX83-Automation architecture flowchart

**Source and flow recheck (2026-12-16, follow-up 4):** app gitlink `899ce4f`
fills the Positioner widget's visible X/Y go-to fields from Coverage preview's
`Copy revisit XY` (operator clicks Go to confirm; no automatic stage motion),
adds a local `Play preview animation` / `Stop preview` control to the scan
geometry visualizer that plays without executing the plan, removes the
operator-facing `stream_live_mosaic_preview` plan (retained only as an internal
helper), and adds `live_stream(diskless=True)` for live view/map acquisition
without disk capture. Other broom capture plans keep their own
`mosaic_preview` / planner live-map options; their native capture-store writes
are not yet converted to a diskless option. Local
`feat/device_bundle_composition` is 17 commits ahead of origin; planner
`44e6047` and RTASPT `2fc56f2` are unchanged. Validation: **157 passed,
9 skipped** across the affected live/GUI/positioner/planner/configuration
tests; `test_plan_defaults` retains its known pre-existing adaptive-plan
failure.

**Source and flow recheck (2026-12-16, follow-up 3):** app gitlink `7cf6b32`
adds operator live-map pause/resume across passive and planner mappers
(`StripMosaicPreview.operator_paused`, `LivePresenter`/`PlannerPresenter`
pause APIs and Coverage preview's `Pause live map` / `Resume live map`),
verified copy-only revisit XY with retry/feedback, an animated scan-geometry
playhead and traversed trail during running acquisition plans, and automatic
post-collection gated-flatfield gate fallback. Local
`feat/device_bundle_composition` is 16 commits ahead of origin; planner
`44e6047` and RTASPT `2fc56f2` are unchanged. Validation: **123 passed,
9 skipped** across the affected live/GUI/planner/configuration tests and
**14 passed** for the new gate-fallback/animation tests; no physical
acceptance is claimed.

**Source and flow recheck (2026-12-16, follow-up 2):** app gitlink `6896e8c`
(on top of `aa6a820`) fixes the blank main viewer: `prepare_webengine` now only
requests shared OpenGL contexts before `QApplication` instead of importing
QtWebEngine at startup, and `SnapReviewView` creates `QWebEngineView` lazily on
the first saved-snap review load. This matches the original Mimir startup
(plain `get_qapp()` with no WebEngine in sessions that never open review) and
avoids eager Chromium/WebEngine global OpenGL initialization competing with the
embedded napari/Vispy canvas. Global napari settings were inspected and are not
overriding the viewer. Local `feat/device_bundle_composition` is 12 ahead of
origin; planner `44e6047` and RTASPT `2fc56f2` are unchanged.

**Source and flow recheck (2026-12-16, follow-up):** app gitlink `aa6a820` fixes
live-map routing so `sig_live_mosaic` reaches both `ImageView` (main viewer
`live-sample-map` layers) and Coverage Preview; previously the live map reached
only Coverage Preview when present. Local `feat/device_bundle_composition` is
11 ahead of origin; the running window requires a restart to load the wiring.
Planner `44e6047` and RTASPT `2fc56f2` are unchanged.

**Source and flow recheck (2026-12-16):** app gitlink `b19bfc6` updates the GUI
Manhattan sample-extent survey with a required stage device binding, an ordered
bounded background tile worker, shared `presenter.live_mosaic` blocks (preview
builder, flatfield/split matcher, pixel-to-stage reader, frame helper) used by
the snap-survey live map and stream preview, target/crop/sparse-canvas controls,
hand-eye stage-guided mapping/residuals and corrected geometry preview. Planner
`44e6047` and RTASPT `2fc56f2` are unchanged; local
`feat/device_bundle_composition` is 10 commits ahead of its origin and not
pushed. No live GUI/hardware acceptance is claimed. See the
[extent-survey checkpoint](device_bundle_setup_plan.md#manhattan-sample-extent-survey-live-composition-checkpoint-2026-12-16)
and [session record](../08_session_logs/20261216T_manhattan_extent_survey/README.md).

**Source and flow recheck (2026-12-15):** app gitlink `c0ebf5e`
(`c1a7493` explicit survey/revisit color modes, broom speed brackets and hybrid
method-8 revisit; `c0ebf5e` in-memory diskless execution and inspection
dataset), planner gitlink `44e6047` (revisit-cycle scoring and method-8 hybrid
candidate builder/comparison; app lock remains origin `c0eff86` because the app
does not import the new planner hybrid APIs) and RTASPT gitlink `2fc56f2`.
Non-pushed app commits were consolidated to seven larger commits plus the two
feature commits on `feat/device_bundle_composition` (9 ahead of
`origin/feat/device_bundle_composition`); no push was performed. See the
[mode and method-8 checkpoint](device_bundle_setup_plan.md#surveyrevisit-modes-hybrid-method-8-and-in-memory-checkpoint-2026-12-15)
and the [implementation round record](../08_session_logs/20261215T_survey_modes_method8/README.md).

**Source and flow recheck (2026-12-14):** app gitlink `1aeec0d` (`47863a4`
split/live checkpoint and `PyQt6-WebEngine` dependency; `e75a6bf` read-only
RTASPT inspection dock; `1aeec0d` WebEngine application-order fix) and RTASPT
gitlink `2fc56f2` (incremental IDs/mask and GUI-free inspection model) are
committed and pinned. The 13 December recheck recorded app `fef735b` with local
changes and RTASPT `8b911d6`.
Recorded APR has bounded prefetch and deferred tracking; local live dual-split
processing remains opt-in. See the [current source and evidence gate](device_bundle_setup_plan.md#split-processing-and-source-recheck-2026-12-13). The live-map implementation uses
a capped sparse canvas and bounded snapshots with optional prior-canvas recovery.
Passive preview supplies observations; the separate stage-bound reclaim plan
dispatches moves through the Session RunEngine. Live-map placements can now seed
saved snap GPU ECC through the positions
sidecar; this bypasses PCC for accepted live seeds and needs policy reconciliation.
Neither path establishes optical or timing acceptance. See the [source recheck](device_bundle_setup_plan.md#live-seeded-split-survey-recheck-2026-12-11).

**Dependency and flow recheck (2026-12-06):** the app now locks Redsun 0.18.5,
Ophyd-async 0.21.5 and planner Git revision
`c0eff86b984c759545d04f1e4c75964232114ea6`; the compatibility host retains
its local planner dependency. See the
[current source/evidence recheck](device_bundle_setup_plan.md#current-source-and-evidence-recheck-2026-12-06).
Persistent AAAOTF service attachment belongs to ix71, while IX83 retains its
Ludl/PVCAM and Sapphire/Arduino composition. No new processing or command authority
is introduced by these changes. Local Ludl stepped-adaptive, telemetry brake-probe
and continuous brake-on-bright plans remain Presenter/RunEngine bindings through
the existing stage service. Their live-buffer sampling publishes no live ring;
the pure lane policy owns no device calls. Recorded placement rails and shared-frame
series/APR preparation remain host-owned processing. Motion-only probe records do
not establish optical braking, and the budget binding currently checks mechanism
only. Combinational moving/dwell reconstruction remains planned.
The [handoff](device_bundle_setup_plan.md#documentation-recheck-2026-11-18)
records exact identities and the missing ix71 setup record. The existing APR
diagram below remains an experimental recorded-data path; focused replay
checks do not qualify devices or biological fidelity. Dated instrument paragraphs
below retain their original scope.

**Historical isolated AOTF calibration utility (2026-10-24):** the former
`04_code/aotf_calibration` CLI (absent from this checkout) owned
bounded MDS RF commands and PM100USB/S120C measurements only during a separate
operator-supervised calibration. Other owners of these resources must be
stopped. The current primary path leaves 488 nm laser state externally
controlled and records it as the incident illumination. Optional native MMCore
OBIS/Sapphire control remains a separate mode. The caller-injected optical
engine creates no RunEngine and has no mechanical shutter authority. Simulation
and optional transport code are implemented; 488 nm hardware qualification and
calibration acceptance remain pending. This record concerns the ix71 system;
the IX83 laser and Arduino shutter profile remains separate.

The persistent AOTF service plan (see the [ix71 recovery gate](device_bundle_setup_plan.md#missing-ix71-setup-record))
keeps the existing Ophyd-async-to-PVA connection shown below. The standalone
mode gives the ix71 AOTF process an instrument-owned lifecycle and lets each
Redsun session attach through the native service declaration. This mode has
passed loopback validation with a fake Core.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "22px"}, "themeCSS": ".nodeLabel { font-size: 22px; } .cluster-label .nodeLabel { font-size: 22px; } .edgeLabel { font-size: 17px; }"}}%%
flowchart LR
    operator["Operator records external illumination<br/>488 nm only for current trial"] --> calibration["Bundle calibration CLI<br/>AOTF + meter command owner"]
    lasers["Externally controlled 488 nm source<br/>state unchanged by default"] -. incident light .-> calibration
    calibration --> mds["MDS serial adapter<br/>bounded RF commands + readbacks"]
    calibration --> pm["Thorlabs PM100USB adapter<br/>S120C zero-order measurements"]
    calibration -. optional mode .-> bank["MMCore laser bank<br/>OBIS 405/640 + Sapphire 488/561"]
    calibration --> evidence["JSONL raw journal<br/>manifest + CSV points"]
    calibration --> sim["Disconnected simulated bench"]
```

**Saved-snap review UI (2026-10-20):** the checkpoint plan emits its local HTML
path and manifest digest to a Plan review dock. The dock embeds Qt WebEngine when
available, handles the exported JSON download, and offers a system-browser
fallback when WebEngine is unavailable or the page fails to load. Applying a review decision remains a separate explicit
Presenter action.

This composition follows the [setup plan](device_bundle_setup_plan.md) and the adopted [redsun-searching-is-imaging application](../03_external/redsun-searching-is-imaging/README.md), with the bundle's [sample search workflow research](sample_search_workflow_research.md). The mock-first camera/XYZ-stage package exists at `04_code/ix83_acquisition/`; capture, XYZ movement, finite acquisition and free-run cancellation passed over demo ZMQ on 2026-10-04. RTASPT CLI/GUI/MDA backend-injection checks are historical; that frontend was removed on 2026-10-17. The retained integration is recorded-plane handoff, with processing-only slit/observation APIs in RTASPT. See the plan for tested versions and compatibility limits. The reusable sample-search source now builds as the local `redsun-planner` distribution with canonical import `planner`; the acquisition project's locked local path dependency builds and installs its wheel. `planner` is the only importable name; the former `samplescout` shim was removed. The planner source is pinned as a bundle submodule; the app now has a Git-pinned source dependency, while an independent package release and finalized hardware adapter contract remain planned. The `04_code/ix83_acquisition/` package is the current Pycro-Manager compatibility and parity baseline; the mid-term target is to port its full functional stack into `redsun-searching-is-imaging` on the existing Redsun session, services, Ophyd-async, RunEngine, Presenter, callback and storage infrastructure. Keep the current package until module-level parity and applicable acceptance pass. The primary application has geometry-only scan previews, a hash-checked registered-coverage overlay, bounded snap binding and persistence, and an opt-in native broom Presenter composition. Complete capability/limit/resource preflight and physical scan acceptance remain planned; the Qt coverage dock still needs normal-host GUI review. The OxiSerial Ludl path has a hardware-free MAC6000 codec/client for position reads, raw-count moves and status reports, with an explicit-calibration XY facade bounded to ±2 mm from service startup. A managed native `ludl_stage` service, monitored telemetry client, and native Ludl + MMCore broom Presenter composition now exist and pass fake-peer/mock tests. Physical module mapping, counts-to-distance calibration, timed-report verification and hardware qualification remain pending. A separate Redsun-managed direct-serial optics service adapts the original laser command families and the Arduino shutter controller without MM laser adapters; laser COM mapping, shutter firmware/wiring checks and physical optical acceptance remain pending. Seeded and recording/replay checks pass. A six-position 50 x 25 um mechanical scan passed on Pycro-Manager with checksum-verified frames and bounded return to origin; optical calibration and real-specimen targeting remain unverified. The saved-checkpoint review CLI and survey coverage GUI are implemented. The first IX83 recipe now specifies operator-confirmed well corners, IX83 body focus-lock, median channel maps and paired-channel intensity suggestions; the production well-corner GUI, relative-focus binding, Otsu proposal generation, split-detector calibration and channel-group MDA remain planned.

`redsun-planner` is a reusable Bluesky plan-generator library: its building blocks wrap existing plan stubs or provide customized subplans, and higher-level recipes compose those blocks. The primary workflow is Redsun-bound: the Presenter plan-map registers geometry previews, bounded snap plans, and a native Ludl + MMCore broom entry. The broom entry composes caller-supplied devices, checks the live route envelope and exposure bound, passes the selected auto-shutter device and returns to the captured anchor after successful completion. Its plan composition is mock-tested; physical controller calibration, telemetry and motion acceptance remain pending. A simulation-only managed broom service also completes through a headless Redsun Session, Presenter plan map, RunEngine and loopback PVA, persisting three snake-strip Zarr stores through the same `acquire_zarr.ZarrStream` writer used by the in-process Demo route. This does not qualify physical broom motion or UI presentation; see the [run evidence](../08_session_logs/20261017T152410Z_managed_demo_broom_pva_headless/README.md). Assess `bluesky-adaptive` at the Presenter composition layer. Non-Redsun consumers may use compatible interfaces/adapters, supplied as supporting examples or skills rather than primary workflow implementations. The planner has no Redsun runtime dependency, creates no RunEngine and owns no instrument device calls. The temporary IX83 bundle has a bounded combined-XY Pycro-Manager/Ophyd snap binding, tested with a fake Core; the broader plan-message surface and physical continuous flyer binding remain planned. The primary application also has a MAC6000 codec/client, a calibrated XY facade and a registered native `ludl_stage` service with telemetry, traverse and stop APIs. The registered-support coverage preview is implemented; normal-host GUI review remains pending. Physical device preflight, live controller report verification, native calibration and physical acceptance remain planned. Each run has one active engine and physical command authority; Redsun and Pycro-Manager are alternative composition/execution paths, not parallel controllers. Independent upstream release and a finalized hardware adapter contract remain planned. A heavy block-processing service remains optional and measurement-driven. Upstream redsun-mimir main `293e8ba0f2f5229eb5ca202e372647dd9338f216` and official release `v0.5.1` are the adopted architecture/mainline source; they do not supply a Ludl protocol. Preserve applicable session, service, storage, UI and engineering parity. Official upstream main/release identity is verified; IX83 runtime acceptance remains pending.

**Presenter replay integration (2026-10-19):** an opt-in plan-map action reads a verified closed run, streams one Zarr strip with its source frame context, and injects RTASPT's slit worker into a new Redsun `LiveComposition`. Normal session startup does not import RTASPT, which is imported only when this action runs. The action records scalar operating-point observations, emits slit, background, en-face and TDI products through a Presenter signal into dedicated `ImageView` layers, and writes incremental BigTIFF stacks with explicit TYX axes, a per-frame plane map and completeness manifest. The actual RTASPT CPU replay produced eight slit planes and four ready planes each for background, en-face and TDI; the output run integrity and per-frame map were checked. The focused host tests passed (19 passed, 9 OpenGL skips) and Ruff passed; host Qt review is pending. The separate host CLI exports derived images and ROI/speed diagnostic plots. It issues no device commands and establishes no live feedback timing. See [slice evidence](../08_session_logs/20261019T_rtaspt_presenter_view_01/README.md). **Broom capture handoff (2026-10-19):** `scripts/process_broom_capture_rtaspt.py` now chains geometry/context export and RTASPT replay for a completed MMCore broom Zarr. On a copied managed Demo strip, 20/20 simulated exposure/pose/cadence rows produced 20 operating-point observations and 14 TDI planes. Physical timing and pose remain unqualified; see [bridge validation evidence](../08_session_logs/20261019T_redsun_broom_rtaspt_bridge_validation_01/README.md).

**Saved-stack pair registration (2026-10-21):** Redsun's Presenter can opt into RTASPT PCC-seeded translation ECC for each selected image pair. RTASPT provides pairwise content displacements; Redsun converts them to its placement convention, then retains the checksummed registration record, placement graph, cycle gates and mosaic renderer. The normal Redsun backend remains the default, and RTASPT is imported only when selected. The 543-frame broom replay with 35 sampled frames accepted 51/67 edges at score threshold 0.5, producing 7 components and a 23-frame largest component with 0.0211 px cycle RMS; evidence is in the [matched registration record](../07_experiment_notebook/2026-10-21_redsun_rtaspt_broom_registration_comparison.md). This is a partial image-only replay, not a calibrated pose map or full-strip acceptance.

**GPU median ROI observer (2026-10-20):** the native broom Presenter has an opt-in `gpu_median` trace. Its MMCore camera port enables the camera's eight-slot shared ring and attaches the existing pinned GPU buffer before the stage traverse. It records source/run frame ordinals, ring drops, upload and observer time, and a proposal-only speed curve. The mock lifecycle and Presenter regressions passed. Actual CUDA testing on the GTX 1070 processed synthetic full-resolution frames with no ring drops. Managed loopback PVA DemoCamera integration also delivered 16/16 frames through the bounded shared and pinned rings, with zero losses, writer drops or writer blocks; GPU median plus detector took 0.544 ms median / 0.677 ms p95 at fixture resolution. These checks do not qualify full-resolution PVA transport, PVCAM cadence, exposure timing, trigger accuracy or stage-speed control. See the [managed PVA/GPU evidence](../08_session_logs/20261019T_gpu_median_pva_observer_01/README.md), [targeted regression](../08_session_logs/20261019T123152_gpu_roi_final_regression/README.md) and [CUDA probe](../08_session_logs/20261019T123000_actual_cupy_median_probe/README.md). Next gates are sustained full-resolution delivery with occupancy and event-latency accounting, then held-out labeled edge-entry evaluation; live speed proposals remain non-actuating.

**Planner policy boundary (2026-10-20):** Redsun computes the selected ROI scalar on the bounded GPU path and passes that scalar to `planner.RoiIntensitySpeedPolicy`, which owns the reusable causal rise detector and optional acceleration-limited speed proposal. The policy sees no image arrays and emits no device commands; calibration, trace persistence, timing and execution limits remain at the acquisition host.

**ix71 ASI integration (2026-10-22):** the temporary `ix71-system` replaces the IX83 Ludl XY stage with a native serial ASI MS2000/LX4000 stage on COM5. The application now has an ASI `2H` ASCII client, a bounded XY facade, a FastCS/PVAccess service and an Ophyd-async device with the same `xy` + `motion` shape the planner already consumes. The ix71 profile declares the ASI stage and a DemoCamera but no Ludl or IX83 optics service; those components remain in code for the IX83 profiles. First physical evidence is limited to a ±100 µm envelope and a four-frame DemoCamera snap; absolute scale, the expected PVCAM camera, 60× optical calibration and optics/laser operation remain open. See the [ix71 setup plan](device_bundle_setup_plan.md#missing-ix71-setup-record) and first motion record (`../08_session_logs/20261022T_ix71_asi_motion_01/README.md`, unavailable in this checkout).

**ix71 update (2026-10-25):** three of that paragraph's open items have closed and one profile has been added, so the composition below shows them. The **motion envelope is 1500 µm** in both ix71 profiles (the ±100 µm guard refused legal recentring), `counts-per-um` is **5.0** (controller counts 0.2 µm per count), so service coordinates are physical micrometres, and the **PVCAM Camera-1 is the working camera** (`ix71_asi_pvcam`). The sampling is **0.18333 µm/px** (11 µm pixels at 60×), confirmed by the MR095 reticle at 0.1823–0.1829 µm/px. The `ix71-asi-sapphire` command adds `ix71_asi_pvcam_sapphire`, which declares the **`laser488`** light device served by the existing optics service's 488 channel on **COM4**; the democam and pvcam profiles still declare no optics service. Still open: absolute scale against an independent reference at the current position, the 60× optical calibration statement, and any physical acceptance of the survey/review/revisit plans. See the [ix71 setup plan](device_bundle_setup_plan.md#missing-ix71-setup-record) and the illumination closeout (`../08_session_logs/20261024T_ix71_illumination_closeout_01/README.md`, unavailable in this checkout).

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "22px"}, "themeCSS": ".nodeLabel { font-size: 22px; } .cluster-label .nodeLabel { font-size: 22px; } .edgeLabel { font-size: 17px; }"}}%%
flowchart TB
    subgraph WORKFLOW["Reusable planner library (redsun-planner local distribution)"]
        observations["Typed observations<br/>target, phase, time, quality"]
        recipe["Reusable search recipe contracts<br/>phases, settings, targets"]
        records["Typed run/checkpoint records<br/>serialization and replay"]
        bounds["Confirmed two/four-corner geometry<br/>snake and broom plans implemented"]
        scanplans["Reusable Bluesky plan blocks<br/>stubs + custom subplans"]
        roiPolicy["ROI intensity-rise and speed policy<br/>scalar input; causal proposal output"]
        handeye["Stage-camera startup calibration<br/>plan, analysis and quality report"]
        recipes["Higher-level scan recipes<br/>snap, snake, broom, adaptive"]
        observations --> recipe
        recipe --> records
        scanplans --> recipes
        reviewmeta["Review metadata and decisions<br/>typed reusable contracts"]
        records --> reviewmeta --> records
    end
    callers["Script, GUI or future agent"] --> cli

    subgraph BUNDLE["IX83-Automation device integration"]
        stitcher["Ordered image registration + mosaic<br/>phase-correlation seeded OpenCV ECC"]
        stitcher --> mosaic["Mosaic and pairwise pixel transforms<br/>split-view/stage calibration still pending"]
        medmap["Per-channel temporal median maps<br/>planned"]
        otsu["Per-channel Otsu intensity scores<br/>paired-channel suggestions planned"]
        medmap --> otsu
        profiles["Profiles, firmware and calibration<br/>existing artifacts, acceptance planned"]
        cli["Bundle scan CLI<br/>selects mock or Pycro-Manager"]
        host["IX83 acquisition scan host<br/>current compatibility and parity baseline"]
        seams["Typed requests, results, dataset references<br/>capabilities and execution control"]
        corners["Operator confirms 2/4 well corners<br/>CLI capture and final gate implemented"]
        ix83recipe["IX83 survey recipe composition<br/>focus-lock and channel policy planned"]
        focuslock["IX83 body relative focus-lock<br/>adapter capability planned; Z-map deferred"]
        reviewcli["Bundle review CLI<br/>launches saved-checkpoint survey GUI"]
        snapreview["Presenter saved-snap review dock<br/>HTML page + JSON export"]
        executor["Bundle executor + acquisition controller<br/>device calls, bounded XY, fixed Z"]
        finite["Bounded Ludl diagnostic host<br/>finite MOVE verified; live Speed blending unqualified"]
        motionledger["Standalone diagnostic JSONL journal<br/>bounds, readbacks and outcomes"]
        backend["Camera + XYZ interfaces<br/>mock baseline implemented"]
        pycro["Optional Pycro-Manager Core adapter<br/>client/server protocol 5.1.0 matched"]
        pycroplan["IX83 Pycro-Manager device bindings<br/>bounded snap implemented; flyer planned"]
        porttarget["Full ix83_acquisition functionality<br/>planned port into Redsun infrastructure"]
        handeyerecord["IX83 calibration run recorder<br/>raw frames, docs and checksums"]
        ledger["Run results and action ledger<br/>outcomes, readbacks, provenance"]
        profiles -. binding references .-> executor
        cli --> host --> seams --> executor
        corners -. confirmed well boundary .-> host
        recipe -. "composed under instrument policy" .-> ix83recipe
        ix83recipe --> host
        host -. imports bounded geometry .-> bounds
        host -. relative focus-lock capability .-> focuslock
        host -. after survey checkpoint .-> reviewcli
        engine -. "checkpoint page-ready signal" .-> snapreview
        reviewcli -. "presents and records" .-> reviewmeta
        executor --> backend
        finite -->|caller-owned Core; sole diagnostic authority| pycro
        finite --> motionledger
        backend -. optional live adapter .-> pycro
        executor --> ledger
        pycroplan --> executor
        pycroplan --> handeyerecord
        handeyerecord -. "host analysis uses planner fit helpers" .-> handeye
    end
    subgraph TARGET["redsun-searching-is-imaging primary acquisition"]
        inherited["Inherited mainline architecture<br/>sessions, typed wiring, controls, napari"]
        pvaservices["Managed FastCS / PVAccess device services<br/>ophyd-async clients inherited"]
        zarrstore["Shared acquire-zarr writer<br/>service capture and stream assets"]
        inherited --> view
        engine -->|"sole plan and command policy"| pvaservices
        pvaservices --> zarrstore
        view["Presenter and view composition<br/>geometry preview registered"]
        engine["Redsun session + Bluesky RunEngine<br/>plan execution owner"]
        redsunadapter["IX83 stack port target<br/>plan and data binding planned"]
        snapbinding["Starter snap-plan message adapter<br/>implemented; preflight pending"]
        demobroomclient["Managed Demo broom client<br/>simulation only; headless PVA tested"]
        demobroomservice["FastCS Demo broom service<br/>virtual stage/camera shared clock"]
        demortaspt["In-process Demo broom plan<br/>LiveRun to RTASPT verified; simulated only"]
        nativebroom["Native Ludl + MMCore broom Presenter<br/>bounded route, auto-shutter, return-to-anchor<br/>mock-tested; hardware unqualified"]
        broomhandoff["Offline broom-to-RTASPT bridge<br/>geometry/context export + Zarr replay<br/>Demo validated; physical timing unqualified"]
        broommotion["Recorded broom motion<br/>cropped GPU PCC + bounded ECC<br/>full frames retained for strips"]
        broomrefine["Per-strip scale, then optional<br/>GPU growth + along translation<br/>route across pitch preserved"]
        closedrun["Closed Redsun run<br/>verified Zarr strips + frame context"]
        rtasptreplay["Presenter replay action<br/>streamed frames; product layers in view<br/>host Qt review pending"]
        adaptive["bluesky-adaptive<br/>composition to assess"]
        realtime["Imported recipe + injected processing<br/>framework-neutral contracts"]
        livestore["Bounded ring, strip store and connector<br/>app worktree; physical route unqualified"]
        gpuobserver["Pinned GPU ROI median observer<br/>eight bounded slots; proposal only"]
        live_sample_map["Live image-led map<br/>capped sparse canvas + recovery"]
        passive_map["Passive detector preview<br/>coalescing worker; frames may skip"]
        map_reclaim["Explicit reclaim plan<br/>target check; calibration unqualified"]
        passive_map --> live_sample_map
        live_sample_map -. "recovery target" .-> map_reclaim
        view -->|"explicit reclaim action"| map_reclaim
        map_reclaim -->|"Bluesky XY request"| engine
        brightfield_session["IX83 brightfield session<br/>PVCAM + native Ludl XY"]
        brightfield_session --> nativebroom
        map_diagnostic["Stage-motion comparison<br/>exposure pose or arrival proxy"]
        nativebroom -->|"shared-ring frames"| live_sample_map
        closedrun -->|"recorded frames"| live_sample_map
        live_sample_map -->|"preview snapshot"| view
        live_sample_map --> map_diagnostic
        roitrace["Intensity trace + typed trigger-event sidecar<br/>bounded queue; stage mapping not asserted"]
        appregistration["App-owned registration and pass-end stitch<br/>OpenCV; compatibility host retained for parity"]
        appmosaic["Single/multi-strip mosaic<br/>declared placement; calibration pending"]
        snapregistration["Saved-stack pair registration<br/>Redsun default; graph and mosaic"]
        rtasptpair["Optional RTASPT pair estimator<br/>PCC or live-seeded translation ECC"]
        snapcheckpoint["Saved-snap checkpoint<br/>optional component placement refinement"]
        view -->|"offline pair registration"| snapregistration
        live_sample_map -. "snap sidecar placement seeds" .-> snapregistration
        snapregistration -. "selected pair backend" .-> rtasptpair
        rtasptpair -. "content displacement converted to placement" .-> snapregistration
        snapregistration -->|"optional residuals before deduplication"| snapcheckpoint
        snapregistration -->|"mosaic pixels and exact crop placements"| snapcheckpoint
        view -->|"checkpoint generation"| snapcheckpoint
        snapcheckpoint -->|"HTML and manifest digest"| snapreview
        revisitprototype["Broom revisit prototype<br/>draft checks and metadata preview<br/>no physical execution binding"]
        snapcheckpoint -. "verified review adapter planned" .-> revisitprototype
        revisitprototype -. "host action lowering planned" .-> engine
        livestore -->|opt-in ordered frame copies| broomram["Bounded broom lane RAM<br/>one active and one waiting"]
        broomram -->|after pose commit| broompreview["Session executor slit preview<br/>hardware timing unqualified"]
        livestore -->|committed Zarr fallback| broompreview
        livestore -->|closed-run frames| appregistration --> appmosaic
        pvaservices -. "opt-in camera shared ring" .-> livestore
        livestore -. "frames and context to injected processor" .-> processing
        blocksvc["Optional block-processing worker / IOC<br/>typed data references and results"]
        subgraph RSHW["Native Ludl device/service integration (experimental)"]
            ludltransport["OxiSerial transport<br/>length-framed reader + writer"]
            ludlcodec["MAC6000 codec/client<br/>position + raw-count moves/status + stop tested"]
            ludlservice["FastCS Ludl stage service<br/>telemetry, bounded traverse/stop<br/>fake-peer PVA tested"]
            ludlclient["Ophyd-async XY + native stage clients<br/>ASCII image-space map measured; binary scale and reports pending"]
            ludltransport --> ludlcodec --> ludlservice --> ludlclient
        end
        subgraph ASIHW["Native ASI device/service integration (ix71-system)"]
            asitransport["OxiSerial 8N1 transport<br/>EOT-framed 2H ASCII"]
            asiclient["AsiXYClient + bounded XY facade<br/>+/-1500 um profile envelope; speed restore"]
            asiservice["FastCS ASI stage service<br/>shared stage/motion PV shape"]
            asidevice["Ophyd-async AsiSerialStage<br/>xy + motion; planner-compatible"]
            asitransport --> asiclient --> asiservice --> asidevice
        end
        ix71profile["ix71_asi_democam and ix71_asi_pvcam profiles<br/>ASI stage; DemoCamera or PVCAM<br/>no Ludl or IX83 optics service"]
        ix71sapphire["ix71_asi_pvcam_sapphire profile<br/>same ASI stage and PVCAM<br/>+ laser488 light device"]
        ix83sapphire["IX83 native Ludl ASCII + PVCAM<br/>Sapphire 488 + Arduino shutter<br/>instrument-owned optical calibration"]
        piezodevice["PI E-709 Z piezo"]
        piezoservice["Managed PI GCS 2 Z service<br/>PIPython serial owner"]
        ix71sapphire -. "operator profile opt-in" .-> piezoservice
        piezoservice --> piezodevice
        profilecheck["Redsun headless profile<br/>YAML services and clients"]
        profilecheck -. "PI Z declaration" .-> piezoservice
        ahtcontracts["Shared MMCore contracts<br/>camera capabilities and stage limits/stop"]
        capturemanifest["Zarr v3 camera capture<br/>AHT v2 checksum manifest"]
        ahtcontracts --> capturemanifest
        runidentity["Bluesky run and detector identity"]
        runidentity --> capturemanifest
        asiaccept["First ix71 ASI + DemoCamera 2x2 snap<br/>limited mechanical evidence; no absolute scale"]
        ix71profile --> asidevice
        ix71sapphire --> asidevice
        ix71sapphire -->|"laser488 binding"| opticsservice
        ix71profile -. "not declared by these profiles" .-> ludlservice
        ix71profile -. "not declared by these profiles" .-> opticsservice
        opticsservice["Direct OxiSerial laser + Arduino shutter service<br/>implemented; physical profile pending"]
        pvcamcommissioning["PVCAM / Camera-1 commissioning profile<br/>mock XYZ and lights; acceptance pending"]
        opticsdevices["Four Ophyd-async laser light devices<br/>LightView binding in commissioning session"]
        aaaotfclient["Ophyd-async AA AOTF profile device<br/>named shutter state client"]
        aaaotfservice["FastCS/PVA AA AOTF service<br/>one persistent MMCore connection"]
        shutterfirmware["Four-channel Arduino firmware<br/>acknowledging protocol; wiring check pending"]
        engine -->|run plans and proposals| realtime
        engine --> redsunadapter
        engine --> demobroomclient --> demobroomservice
        engine --> demortaspt --> livestore
        engine --> nativebroom
        nativebroom -. "recorded geometry and frame indices" .-> broomhandoff
        zarrstore -. "completed capture Zarr" .-> broomhandoff
        broomhandoff -. "offline frame processing" .-> processing
        zarrstore -. "closed broom stores" .-> broommotion
        broommotion -->|"full-frame slit reconstruction"| broomrefine
        broomrefine -. "recorded mosaic and fit/refusal evidence" .-> processing
        engine --> rtasptreplay
        closedrun --> rtasptreplay --> livestore
        rtasptreplay -->|RTASPT product signal| view
        rtasptreplay -. "imports RTASPT when selected" .-> processing
        nativebroom --> ludlclient
        nativebroom --> pvaservices
        nativebroom -. "opt-in per-strip observer" .-> gpuobserver
        livestore -->|pinned device frames| gpuobserver --> roitrace
        roitrace -->|"GPU median scalar"| roiPolicy
        roiPolicy -->|"causal event and speed proposal"| roitrace
        nativebroom --> opticsdevices
        view -. "auto-shutter preference" .-> nativebroom
        engine -. "launches service" .-> demobroomservice
        demobroomservice -->|same acquire-zarr writer| zarrstore
        engine -. measured need only .-> blocksvc
        view -->|"composes plan messages"| engine
        view -. "integrates at the presenter plan-map" .-> adaptive
        redsunadapter -. "binds qualified device package" .-> ludlclient
        opticsdevices --> opticsservice
        aaaotfclient --> aaaotfservice
        pvcamcommissioning --> pvaservices
        shutterfirmware -. "must match installed MCU firmware" .-> opticsservice
        engine --> asidevice
        asidevice -->|PVA stage and motion| asiservice
        asiservice -. "COM5 115200 8N1; sole owner" .-> hardware
        asiaccept -. evidence .-> asiservice
    end
    runowner["Select one run executor<br/>Redsun default; Pycro bridge for temporary IX83"]
    otherhost["Supporting example/skill<br/>non-Redsun adapter"]
    recipes -->|"previews and bounded scan entries"| view
    recipes --> snapbinding
    snapbinding -->|"bounded snap composition implemented"| view
    recipes -. "standard Bluesky plan interface" .-> otherhost
    runowner --> engine
    runowner -. supported plan messages .-> pycroplan
    host -. "module parity migration planned" .-> porttarget
    porttarget -. "uses session, services, RunEngine and storage" .-> redsunadapter
    host -. imports recipe descriptors and pure calculations .-> recipe
    engine -. imports same workflow contracts .-> recipe
    redsunadapter -. "qualified IX83 service bindings planned" .-> pvaservices
    pvaservices -. "IX83 profile qualification pending" .-> hardware
    opticsservice -. "laser and shutter serial ports; sole owner" .-> hardware
    aaaotfservice -. "MMCore AAAOTF adapter; persistent port owner" .-> hardware
    processing -. candidate block-service boundary .-> blocksvc
    hardware["IX83 or ix71 devices<br/>separately authorized access"]
    acceptance["Ludl/PVCAM smoke, 20 fps recording and<br/>six-position mechanical scan passed<br/>optical calibration pending"] -. evidence .-> hardware
    backend -->|authorized commands| hardware
    ludlclient -. "single-owner native path after qualification" .-> hardware
    hardware -->|images and telemetry| backend
    inputs["Acquisition context and inputs<br/>axes, coordinates, calibration IDs"]
    backend --> inputs
    inputs -. future channel survey stack .-> medmap
    replay["Stage-aware simulation and replay<br/>first verification passed"] --> inputs
    bioreplay["Biological replay and virtual integration<br/>offline demonstration implemented"] --> replay
    speedproposal["Intensity and motion-confidence estimates<br/>offline blended-speed curves implemented"]
    bioreplay --> speedproposal
    speedproposal -. live binding planned; host validates actions .-> host
    speedproposal -. in-motion Speed qualification separate from live policy .-> finite
    processing["RTASPT processing<br/>reconstruction, anisotropy, tracking<br/>optional space-time identity"]
    aprScripts["Offline APR script caller<br/>recorded frames + explicit references"]
    temporalApr["RTASPT temporal_apr<br/>experimental image-placement estimate"]
    aprGeometry["Portable correction/status metadata<br/>host applies placement and records support"]
    aprPresenter["Experimental Redsun offline APR plan<br/>disabled by default; no device commands"]
    aprHost["Redsun recorded-data host<br/>hash/ROI/identity and reference validation"]
    aprCompose["Existing slit compositor and blend<br/>accepted layout; baseline and controls"]
    aprProducts["Derived TYX stacks and geometry<br/>provenance and support records"]
    aprScripts --> temporalApr --> aprGeometry
    aprPresenter --> aprHost
    aprHost -->|"explicit arrays and references"| temporalApr
    aprGeometry --> aprHost
    aprAnalysis["Optional APR analysis presenter<br/>session ThreadExecutor"] --> aprHost
    aprCompose -->|"ordered candidate YX"| aprLink["RTASPT IncrementalTrackpy<br/>one linker per recorded series"]
    aprLink --> aprTracks["Track tables and receipt<br/>after APR validation"]
    aprProducts -->|"verified series"| aprTracks
    aprHost --> aprCompose --> aprProducts
    inputs -->|recorded YXPlane handoff checked| processing
    processing --> observations
    otsu -. channel intensity observations .-> observations
    inputs -. optional overlapping image sequence .-> stitcher
    backend -->|execution observations| observations
    storage["Raw NPY or OME BigTIFF + ledger<br/>checksum-validated replay implemented"]
    writequeue["Bounded OME writer queue<br/>concurrent hashing and writes"]
    executor --> writequeue --> storage
    preview["Coalesced preview<br/>old frames may be discarded"]
    executor --> preview
    inputs --> storage
    processing --> storage
    ledger --> storage
```

Implemented first verification: a seeded same-objective survey, calibrated detection, physical-coordinate deduplication and selection, then recorded target movies with RTASPT input handoff. The local library only describes recipes and provides pure calculations; the bundle CLI invokes a bundle-owned runner which interprets them under device limits and owns every physical operation. A saved-checkpoint CLI can open the existing offline map/review page, whose survey overview is coverage polygons plus tile previews. The refined first example recipe adds confirmed well corners, body focus-lock, temporal-median per-channel survey maps, Otsu metrics and split-aware paired-channel suggestions; those recipe-specific stages remain planned. The recent image-stitch utility handles ordered overlapping images in pixel coordinates and is not stage calibration. The six-position hardware scan establishes mechanical scan execution and data capture, not optical calibration or real-specimen targeting. Baseline/perfusion/anisotropy is the second proposed reference recipe.

Processing reports observations; the selected run executor owns physical commands. RTASPT no longer opens a camera or owns an acquisition controller. Its source-independent plane/slit APIs coexist with ndarray/TIFF-specific consumers. The app worktree now owns the optional bounded ring/store/connector route; hardware-free composition does not establish deployed physical processing or timing acceptance. The app's worker has also been driven in-process by RTASPT's real slit processor over a shared ring (2026-10-18, synthetic frames, host and device-resident volumes), so the consumer boundary is exercised; that evidence is still hardware-free.

## Optional lane motion handoff (2026-12-12)

The Redsun application adds a session-injected lane-motion presenter for
first-lane ECC. The existing ring owner retains its sole reader credit.
The [app contract](../03_external/redsun-searching-is-imaging/docs/live_processing.md#first-lane-motion-offload-opt-in)
is opt-in. A private finite ten-loop runner reports live lane reuse and causal
APR; the current GUI binding and sustained-operation acceptance remain open.

```mermaid
%%{init: {"themeCSS": ".nodeLabel {font-size:22px} .edgeLabel {font-size:17px}"}}%%
flowchart LR
    A["Copied ring frames<br/>and mapped poses"] -->|"lane complete"| B["Lane motion presenter"]
    B -->|"shared memory"| C["Session process executor<br/>first-lane ECC"]
    C -->|"checked result"| D["Two-lane strip builder"]
    D -->|"opt-in recorded or live host"| E["Rolling APR<br/>and tracking"]
```

## Broom lane preview (2026-12-13)

The optional route preview uses the session thread executor after the
per-lane positions sidecar commits. This software path awaits physical timing
verification. The final corrected mosaic still consumes the complete route.

```mermaid
%%{init: {"themeCSS": ".nodeLabel {font-size:22px} .edgeLabel {font-size:17px}"}}%%
flowchart LR
    A["Coordinated broom plan"] --> B["Copied ring or sealed Zarr lane<br/>and associated poses"]
    B -->|"bounded queue or busy skip"| C["Session thread executor<br/>motion and slit preview"]
    C --> D["Latest lane image"]
    B -->|"route complete"| E["Pooled correction<br/>and final mosaic"]
```

### Local Ludl Y rehearsal (2026-12-13)

Redsun fef735b plus local changes adds an optional branch within the coordinated broom stage port.
One camera series spans three bounded moves. The same Ludl service confirms each stop before the
port changes and verifies the Y profile. The session restores the original profile on idle.
The [local measurement](../08_session_logs/20261213T_ix83_561_broom_2mm/README.md#local-561-out-and-back)
does not qualify a continuous adaptive route.

### Serpentine survey preview (2026-12-13)

The native Ludl broom port can reuse the previous endpoint Y after the lane step when
fresh readback is in tolerance. The existing session still owns the movement and camera.
The [session-specific GPU TDI preview](../08_session_logs/20261213T_ix83_561_broom_2mm/README.md#accelerated-survey)
consumes committed ring lanes in the existing worker and retains Zarr as a fallback.
The regular application preview renderer remains unchanged.
For multi-lane live-ring Ludl Y scans with capture before traverse, the coordinator
joins camera preparation and corner telemetry before recording. The MMCore writer
uses lossless LZ4 by default. The [2026-12-13 partial run](../08_session_logs/20261213T_ix83_561_broom_lz4/README.md)
covered 11 lanes. The later bounded XY readback path ran on the [two-cycle cluster comparison](../08_session_logs/20261213T_ix83_561_cluster56/README.md).
The optional Y schedule trims existing lanes and repeats them twice. Its stage port
can stop for verified profile changes while recording continues. The session-specific
worker consumes each committed ring lane with three rolling APR references and GPU TDI.

Both the survey and rolling APR workers now send the full-resolution horizontal
TDI plane and its frame placements to the Redsun virtual TDI preview output
stage. The existing lane worker applies GPU Richardson–Lucy deconvolution
before publication and retains the original plane. The plan parameter
`preview_rl_iterations` defaults to 10 and zero bypasses deconvolution.
This is [recorded-data integration evidence](../08_session_logs/20261213T_ix83_561_landing7/README.md#live-preview-integration).
The rolling bank still consumes the original filtered frame data.

The [physical rehearsal](../08_session_logs/20261213T_ix83_561_live_rl10/README.md) verified the shared RL output on the instrument. The coordinated Y plan can now select a measured worker using preview_tdi_config_path. It validates calibration and imaging context before the route and hands committed lanes to the existing preview executor. The selector and native worker were verified offline after shutdown. The default slit worker remains available.

[14 December 2026 · Native ten-cycle method 5](../08_session_logs/20261213T_ix83_561_native10/README.md) verified the native measured TDI selector on the instrument. The coordinated plan now paces cycle preparation at absolute targets, commands shutter closure during waits and keeps a single rolling APR bank across cycles. The existing worker publishes preview results independently of the next capture.

[Incremental tracking replay](../08_session_logs/20261213T_ix83_561_native10/TRACKING.md) uses an offline or read-only preview consumer, one registration reference and one incremental linker per lane. It exports current local IDs before the deferred characterization pass. No instrument commands originate from this path.

The native coordinated plan can also enable registration and incremental RTASPT directly on the measured rolling APR worker. The same serial executor publishes each enhanced plane, samples it in first-visit coordinates, and exports lane-local IDs before worker completion. No second camera consumer or service was added. See the [native tracking rehearsal](../08_session_logs/20261214T_ix83_561_native_tracks/README.md).

The coordinated broom can request shutter closure through its existing illumination binding before automatic return, while retaining the outer cleanup. The [488 local rehearsal](../08_session_logs/20261214T_ix83_488_local/README.md) used this option.

In opt-in unpaced mode the existing camera port gates the selected shutter at kickoff and stop inside the outer emission guard. The measured worker can accumulate three distinct references before enabling APR. [14 December 2026 · Repeated 488 gate failure](../08_session_logs/20261214T_ix83_488_repeat/README.md). Six per-capture shutter command windows and live processing completed. The optical check after return failed despite close commands. Operator confirmed darkness and 488 isolation after shutdown. Keep repeated 488 imaging on hold pending independent closed-path verification with a non-sensitive target.

## RTASPT inspection dock (2026-12-14)

The read-only [inspection dock](../03_external/redsun-searching-is-imaging/docs/inspection_dock.md)
replays completed recorded lane-preview visits through a session-owned
`LaneInspectionPresenter` and the GUI-free
[RTASPT inspection model](../03_external/Realtime-Anisotropy-SPT-Analysis/docs/inspection.md).
The presenter validates and orders completed visits, shares selection and
display-filter state, rejects duplicate or stale-run snapshots, and emits
immutable updates plus layer payloads. The dock shows the registered image
stack, spots, filtered tails, selected track and last-seen marker in the
existing `ImageView`, with filter/statistics tabs and trace, population and
acquisition-quality plots. Controls unavailable for a stream (here paired
anisotropy, foreground mask, calibrated intensity and observation span) are
disabled with reasons. The dock has no device command authority and creates no
second viewer or acquisition path. The
[rehearsal record](../08_session_logs/20261214T_rtaspt_inspection_dock/README.md)
reports recorded-cadence replay on the 488 treadmill preview, overlay parity and
synthetic fault checks; host-side napari OpenGL click-through and a live
completed-visit producer remain open.

```mermaid
%%{init: {"themeCSS": ".nodeLabel {font-size:22px} .edgeLabel {font-size:17px}"}}%%
flowchart LR
    A["Completed lane-preview<br/>folders and tracking receipts"] -->|"validate, warp, recorded deltas"| B["LaneInspectionPresenter<br/>session thread executor"]
    B -->|"LaneInspectionUpdate"| C["Inspection dock<br/>filters and statistics"]
    B -->|"aligned trace arrays"| D["Selected track, population<br/>and quality plots"]
    B -->|"layer payload"| E["ImageView layers<br/>image, points, tails, selection"]
    C -->|"lane, visit, filter, live"| B
    D -->|"visit click"| B
E -->|"spot click"| B
```

## Survey/revisit modes, hybrid method 8 and in-memory execution (2026-12-15)

The grid-snap and broom survey/revisit plans now share one pure color-mode
resolver (`acquisition.survey_modes`): `single`, `sequential_dual` (two ordered
shutter exposures with optional polarization split) and `opto_split_dual`
(simultaneous 488/561 emission through a color-encoded splitter, reference 488,
windows 488/561). The same resolver validates split calibration identity and
the plans record mode, channels, powers and split provenance. Simultaneous
emission uses `CombinedIllumination` over the declared lights; sequential
dual-color keeps the existing paired-excitation binding. Broom plans with a
per-run speed channel resolve a declared `slow`/`fast` method-5/6 speed bracket
from caller-supplied imaging/transfer speeds; native-Ludl coordinated broom,
adaptive and brake-on-bright plans have no speed channel and refuse or omit the
bracket explicitly. See the
[mode contract](../03_external/redsun-searching-is-imaging/docs/survey_revisit_modes.md).

Method 8 is a mixed landing+treadmill revisit route in the same
`ix83.revisit-plan/v1` plan: `redsun-planner` builds and scores landing-only,
treadmill-only and hybrid candidates; the offline revisit report validates
`m=8`, emits `observation="hybrid_landing_and_treadmill"` and splits the route
through `hybrid_schedule`; and `preview_hybrid_revisit_schedule` /
`execute_hybrid_revisit_from_plan` validate and compose the route through
existing timelapse and coordinated-broom primitives with explicit stage-family
executor selection and a manifest. No physical acceptance is claimed.

`acquisition.memory` adds a hardware-free diskless slice: a fail-closed
`DiskWriteGuard`, an in-memory lane tracker reusing existing registration and
RTASPT incremental tracking, an in-memory inspection dataset attached through
`LaneInspectionPresenter.open_preview_dataset`, memory camera/stage doubles for
real `bind_snap_scan`, `bind_push_broom_scan` and `run_broom_strip` primitives,
and an optional in-memory TDI composer. Existing Zarr-backed MMCore broom
capture, the measured-TDI/live-APR preview writers, recorded review products and
the file-backed lane-tracking sink remain disk-bound; this path introduces no
second command authority. See the
[in-memory contract](../03_external/redsun-searching-is-imaging/docs/in_memory_execution.md)
and the [evidence record](../08_session_logs/20261215T_in_memory_execution/README.md).

```mermaid
%%{init: {"themeCSS": ".nodeLabel {font-size:22px} .edgeLabel {font-size:17px}"}}%%
flowchart LR
    subgraph modes["Acquisition mode contract"]
        resolver["survey_modes resolver<br/>single, sequential_dual, opto_split_dual<br/>slow/fast bracket"]
        combined["CombinedIllumination<br/>simultaneous 488 + 561"]
        split["SplitDetector<br/>color or polarization"]
    end
    subgraph plans["Presenter plans"]
        snap["Grid-snap survey/revisit<br/>tile, series, timelapse"]
        broom["Broom survey/treadmill/repeat<br/>speed bracket and opto-split"]
        hybrid["Method-8 hybrid executor<br/>preview_hybrid_revisit_schedule<br/>execute_hybrid_revisit_from_plan"]
    end
    subgraph memory["In-memory slice"]
        memcam["Memory camera/stage doubles"]
        tracker["InMemoryLaneTracker<br/>registration + RTASPT linking"]
        preview["InMemoryLanePreview"]
        dock["LaneInspectionPresenter<br/>open_preview_dataset / feed_snapshot"]
    end
    report["Offline revisit report<br/>m=8 validator + hybrid_schedule"]
    planner["redsun-planner hybrid_revisit<br/>build/score/compare candidates"]

    resolver --> snap
    resolver --> broom
    resolver --> hybrid
    combined --> snap
    combined --> broom
    split --> snap
    split --> broom
    planner --> report
    report -->|"reviewed ix83.revisit-plan/v1"| hybrid
    hybrid -->|"run_timelapse + coordinated broom"| broom
    memcam -->|"real plan primitives"| plans
    memcam -->|"LaneFrame"| tracker
    tracker -->|"completed-visit snapshots"| preview
    preview --> dock
```

Software/synthetic evidence only: the in-memory measurements do not establish
live camera-ring cadence, measured-TDI presenter throughput, GUI/OpenGL
behavior or physical acceptance.

## Manhattan sample-extent survey and shared live-mosaic blocks (2026-12-16)

`LivePresenter.run_manhattan_extent_survey` is a GUI
`live_ctrl` action with a required stage device. It walks a bounded 2D Manhattan
grid around the readback anchor, classifies each tile online, maps every
captured tile in order on a bounded background worker, and returns the stage to
the anchor in cleanup. Optional hand-eye calibration supplies the
delivered-pixel matrix for stage-guided canvas prediction and residual summary.
Snapshots are published on `sig_live_mosaic` to the ImageView live map and
Coverage Preview; no frame, mosaic or sidecar is written.

The blocks shared by the extent search, the grid-snap survey live documents and
the stream preview live in `presenter.live_mosaic`: preview construction,
flatfield/split-mode matching, pixel-to-stage matrix parsing, explicit
trigger/read frame acquisition and the ordered background tile worker. The
passive preview keeps its latest-frame-only coalescing worker; the snap survey
keeps synchronous event/sidecar ordering. The stream preview and extent search
use the ordered worker with a four-tile bounded queue.

```mermaid
%%{init: {"themeCSS": ".nodeLabel {font-size:22px} .edgeLabel {font-size:17px}"}}%%
flowchart LR
    subgraph shared["presenter.live_mosaic shared blocks"]
        builder["build_live_mosaic_preview"]
        flat["match_flatfield_to_split_mode"]
        matrix["parse_pixel_to_stage_matrix"]
        frame["acquire_2d_frame"]
        worker["TileMosaicWorker<br/>ordered, bounded queue"]
    end
    stage["Stage + camera<br/>Manhattan grid walk"] -->|"targets, anchor return"| extent["run_manhattan_extent_survey"]
    snap["Grid-snap survey events<br/>PlannerDocuments"] -->|"preview + flatfield + matrix"| builder
    stream["stream_live_mosaic_preview<br/>detector stream"] -->|"preview + flatfield + frame + worker"| shared
    extent -->|"preview + flatfield + matrix + hand-eye"| shared
    builder --> mapper["StripMosaicPreview<br/>sparse tiles, mipmap, target box, recovery"]
    flat --> mapper
    matrix --> mapper
    frame --> worker
    worker -->|"mapped tiles"| mapper
    mapper -->|"sig_live_mosaic snapshots<br/>disk-free"| views["ImageView live map +<br/>Coverage Preview"]
```

Hardware-free tests cover stage movement and anchor return, worker failure
cleanup, hand-eye residuals, pre-motion option refusals, shared stream worker
use, GUI stage-device exposure and corrected geometry preview. No live
GUI/OpenGL click-through, physical stage timing, GPU throughput or 2D-tile
RTASPT tracking acceptance is claimed.
