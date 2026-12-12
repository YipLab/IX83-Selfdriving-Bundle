# IX83 acquisition baseline

Temporary compatibility and qualification package for camera/XYZ-stage devices,
acquisition lifecycle and scan-host workflows. The primary acquisition application
is [Redsun](../../03_external/redsun-searching-is-imaging/README.md); this package
remains its parity reference while migration proceeds. Host-owned registration,
hand-eye analysis and stitching live here; reusable reconstruction, anisotropy
and tracking belong to RTASPT. The installed `planner` library supplies plans and
pure calculations, while the acquisition host owns execution policy and device calls.

## Environment

From this directory:

```shell
uv sync --locked --extra ome --extra pycromanager
uv run --locked --extra pycromanager python scripts/demo_zmq_smoke.py
```

The project targets Python 3.12. The acquisition runtime requires NumPy and the installed `redsun-planner`
distribution; Pycro-Manager remains an optional extra. RTASPT handoff is an optional recorded-data integration; it does not acquire devices or add RTASPT as a runtime dependency. The package is locally installable and is not published on PyPI.

On 2026-10-04, the locked Python 3.12.13 environment then named `.venv-integration` passed the bounded mixed Ludl/PVCAM plus demo-Z hardware smoke check with Pycro-Manager 1.0.2, PyJavaZ 1.2.8 and NumPy 1.26.4; that environment is now preserved under the dated backup name `.venv-integration-broken-20261016` rather than as the run environment. See the [run record](../../08_session_logs/20261004/2026-10-04-mixed-hardware-validation-py312.json); this is limited device-operation evidence, not full instrument acceptance.

## Ported components

- `Camera`, `XYZStage`, `Position`, `Channel`, `DeviceCapabilities` and `Frame`: typed device, capability and image contracts. Frames carry request/target/timepoint context, sequence, stage position and host acquisition-call start/end timestamps.
- `MockXYZStage` and `MockCamera`: absolute XYZ positions with optional limits, and a seeded specimen fixed in XY coordinates. The baseline mock records Z but does not simulate optical defocus or stage timing.
- `PycroManagerCamera` and `PycroManagerXYZStage`: explicit, caller-owned Core adapters. No connection occurs on import. MMStudio Live must be stopped; adapters do not unload devices on close. Optional finite, ordered XYZ `limits_um` reject out-of-bounds targets before sending motion commands; these are software bounds, not calibrated mechanical limits.
- `AcquisitionController`: one worker for free run or finite requests, bounded/coalesced preview, complete finite-run callbacks, cancellation and completed/cancelled/failed run results. Callbacks run on the worker, so GUI consumers must route updates onto their own UI thread.
- `read_mda_settings` and `mda_timepoints`: caller-owned MMStudio settings snapshot and channel/timepoint requests. Timepoint delays apply once per timepoint, independently of channel count. GUI Z/position/custom-interval modes are rejected; explicit XYZ requests are supported separately.
- `RunRecorder` and `replay_frames`: incremental raw NPY recording, checksummed metadata and integrity-checked replay.
- `SequenceRequest` and `start_sequence`: fixed-position native camera sequences, with hardware frame numbers, source timestamps, overflow detection and cancellation that drains the captured prefix.
- `OMERecorder` and `replay_ome_frames`: bounded concurrent OME BigTIFF recording, pixel/ledger checksums and explicit requested, acquired and written counts.
- `rtaspt_handoff.rtaspt_planes`: optional replay as actual RTASPT `YXPlane` objects; imports RTASPT only when consumed.

Historical behavior references: RTASPT checkout `56a09dd487fc48e267f88605470fea74d54597dd`, inspected 2026-10-04, especially `src/rtaspt/acquisition_contracts.py`, `acquisition.py`, `pycromanager_backend.py` and `live.py`. Its backend-factory hooks were removed from RTASPT on 2026-10-17. The local acquisition lifecycle now owns acquisition; the recorded-plane handoff uses RTASPT's current public input types.

## Fixed-position sequence recording

From this directory, the standalone program defaults to 50 ms exposure and 100 frames. For the measured PVCAM configuration this targets 20 fps:

```shell
uv run --locked --extra ome --extra pycromanager ix83-acquire --devices mock
uv run --locked --extra ome --extra pycromanager ix83-acquire --devices mixed --allow-real --frames 600 --exposure-ms 50
```

`python -m ix83_acquisition` provides the same entry point. Mixed mode requires the operator-loaded Ludl/PVCAM/demo-Z configuration, MMStudio Live stopped, an empty Core image queue and no shutter binding. It reads the current stage position and records there. Exposure is restored after cleanup. Ctrl+C stops production, drains queued frames and finalizes a cancelled prefix.

The API is `controller.start_sequence(SequenceRequest(frames=600, exposure_ms=50), on_frame=writer)`, where `writer` is an `OMERecorder`. After `controller.wait()`, use the result returned by `writer.finish(result)` as the final status: storage failure can change capture success to failure. Close both objects in cleanup.

The storage worker performs hashing and TIFF writes independently of capture and lossy preview. A full writer queue, overflow, missing hardware frame number or short sequence fails the run explicitly. OME recording requires fixed shape, dtype, position, channel and target, with contiguous timepoints. Use the existing request/NPY path for general position/channel plans. Native source timestamps have their own clock domain; host transfer timestamps do not measure exposure timing. Final files and manifests are flushed and synced; crash recovery is not transactional.

The real 50 ms test recorded 600/600 full-resolution frames at 19.99 fps over approximately 30 seconds, with no overflow or frame-number gaps. All saved pixel hashes matched, and RTASPT consumed all 600 TYX planes. The writer queue peaked at one frame. A separate cancellation saved and verified 21 frames of a 200-frame request and left the camera stopped with no unread frames. See the [measurement record](../../02_docs_offline/camera_throughput_validation.md). RTASPT removed its camera GUI/controller on 2026-10-17; sequence-aware acquisition GUI composition belongs to the acquisition host.

## Snapshot finite acquisition

```python
from ix83_acquisition import (
    AcquisitionController,
    CaptureRequest,
    MockCamera,
    MockXYZStage,
    Position,
)

controller = AcquisitionController(MockCamera(), MockXYZStage(), preview_capacity=4)
try:
    controller.start_finite(
        [
            CaptureRequest(position=Position(0, 0, 0), target_id="first"),
            CaptureRequest(position=Position(20, 0, 2), target_id="second"),
        ],
        on_frame=lambda frame: print(frame.request_id, frame.pixels.shape),
    )
    result = controller.wait(timeout=5)
    print(result)
finally:
    controller.close()
```

`start_free_run(CaptureRequest(), interval_s=0.1)` runs until `stop()` is called. Wait for stop completion before starting another run. Preview may discard old frames; persistence belongs in the finite run's `on_frame` callback. A callback error fails the run. Use `request_stop()` inside a callback to cancel without attempting to join the worker itself.

Stop is cooperative between device calls and during waits. A driver call that blocks past a timeout remains active; the controller retains ownership and rejects new runs until cleanup can finish. Run failure/cancellation does not automatically restore stage position or undo physical actions. Acquisition timestamps describe host call boundaries; stage metadata is supplied position context, not exposure-synchronized telemetry.

The local acquisition-only controller uses fixed MDA snapshots. In the historical RTASPT frontend, its controller refreshed settings between timepoints; the single-detector exposure refresh path has been checked locally. Calibration/registration/SPT logic remains in RTASPT.

## RTASPT acquisition removal and recorded-data boundary

RTASPT removed its camera acquisition frontend and controller on 2026-10-17. The old
`rtaspt_app.py`, controller-check script and `RtasptBackend` compatibility shim have been
removed; they targeted APIs no longer present in current RTASPT. Acquisition belongs to
this host or the Redsun application. RTASPT consumes completed recorded data through its
public plane-input interfaces and does not issue device commands.

The [historical 2026-10-04 checks](../../02_docs_offline/device_bundle_setup_plan.md)
remain evidence for that earlier RTASPT revision only. The current data-only handoff
validator accepts a completed IX83 dataset and checks every checksum-validated plane
against RTASPT's `IterablePlaneInput` contract. It opens no devices and starts no
acquisition. RTASPT currently requires NumPy 2.4+ while this host pins NumPy 1.26.4, so
expose the source checkout for this development check instead of installing both into
one environment:

```powershell
uv sync --locked --python 3.12 --extra rtaspt-handoff
$env:PYTHONPATH = (Resolve-Path "..\..\03_external\Realtime-Anisotropy-SPT-Analysis\src").Path
.venv/Scripts/python.exe scripts/rtaspt_handoff_check.py path/to/completed-recording
Remove-Item Env:PYTHONPATH
```

Sync the `rtaspt-handoff` extra first for PyYAML.

For an OME recording, first sync the optional `ome` extra so `tifffile` is available.

## Package checks

The [camera throughput validation](../../02_docs_offline/camera_throughput_validation.md) documents the initial 10 ms buffer-overflow stress tests and the implemented concurrent 50 ms/20 fps recording baseline. The 600-frame native run and cancellation passed with exact OME replay. Longer runs and simultaneous GUI/processing load remain unqualified.

The separately authorized [mixed hardware check](scripts/mixed_hardware_smoke.py) passed on 2026-10-04 with [Ludl/PVCAM plus demo Z](../02_mmcfg/ix83_mixed_ludl_pvcam_mmconfig.cfg). The guard accepts only that inventory/roles, MMStudio Live off and no automatic shutter binding. It uses a 1 mm-wide XY envelope about the starting readback, tests 25/100 um offsets, retains demo Z, and returns to the recorded origin. Out-of-bounds commands are rejected before device calls. A failed/uncertain move is not automatically retried; reconcile its recorded readback before selecting a recovery origin.

PVCAM produced 2048 x 2048 uint16 images, three finite frames replayed pixel-for-pixel, and free-run cancellation completed. Ludl errors were at most 0.3 um with a 0.5 um acceptance tolerance; return error was at most 0.2 um. Exposure was restored and binning/illumination were unchanged. Timing includes Python/ZMQ/device calls, not hardware trigger timing. Full optical calibration, fluorescent specimen performance and interlock acceptance remain pending. Logs are local under `08_session_logs/`; the smoke test requires explicit operator authorization and `--allow-real`.

```shell
uv run --locked --extra ome --extra pycromanager pytest
uv run --locked --extra pycromanager ruff check .
uv run --locked --extra pycromanager mypy
```

**Validation status (2026-10-17).** `ruff check .` and strict `mypy` both pass over the
package source (24 files). The suite now collects cleanly: `tests/test_ome_recording.py`
skips when `tifffile` is absent, and `hand_eye_calibration` imports without OpenCV so a
missing `hand-eye` extra records a failed analysis instead of aborting at import. Measured
in `.venv`, which carries no `ome`, `hand-eye` or `visualization` extras:
56 passed, 1 skipped, 57 errors. Every one of those errors is the same `PermissionError`
on the sandbox temp root that `tmp_path` needs, so they require a shell with a writable
and deletable temp directory and are not code failures. `ruff format --check` still
reports 56 of 67 files needing reformatting; that gate is deliberately not applied yet
because it would rewrite unrelated in-progress files.

The pre-port tests cover stage-aware images and limits, pre-command Core motion-bound rejection, bounded preview with complete callbacks, ownership, cancellation during waits, blocked-driver cleanup, callback failure, multichannel timepoint timing, MDA settings validation, dataset collisions, partial/failed recordings and checksum corruption.

For demo ZMQ testing, load [ix83_demo_mmconfig.cfg](../02_mmcfg/ix83_demo_mmconfig.cfg) in Micro-Manager, enable its server and stop Live. The check rejects loaded devices outside the DemoCamera library, tests XYZ readback and image capture, then exercises finite recording/replay and free-run cancellation through the worker. Starting position, exposure and binning are restored. The current client passes without a protocol mismatch warning: three direct 512 x 512 uint8 frames, XYZ error within 0.01 um, a three-frame finite run with pixel-identical replay and a cancelled free run. No physical-device acceptance is implied.

Earlier Python 3.8.10 / Pycro-Manager 0.24.1 results are historical; that client expected protocol 4.2.0 and is superseded for this project by the isolated environment above. The instrument setup and future workflow gates are recorded in the [setup plan](../../02_docs_offline/device_bundle_setup_plan.md).

## Raw recording and replay

Pass a `RunRecorder` to the finite run's `on_frame` callback and call `finish(result)` after the worker exits. Reused dataset names allocate a suffixed directory. Local `recordings/` output is ignored by Git.

```python
from pathlib import Path
from ix83_acquisition import RunRecorder, replay_frames

writer = RunRecorder(Path("recordings"), "demo", context={"specimen_id": "mock"})
try:
    controller.start_finite(requests, on_frame=writer)
    writer.finish(controller.wait(timeout=5))
finally:
    writer.close()

for frame in replay_frames(writer.dataset_dir):
    print(frame.request_id, frame.stage_position, frame.pixels.shape)
```

The ledger preserves channel, target, request, stage, timepoint and host acquisition timestamps. Put calibration/experiment IDs in `context`. Failed and cancelled runs retain saved frames and explicit final status; captured and written counts can differ after a sink failure. Each frame and the ledger have SHA-256 checksums. Replay rejects unfinished recordings and checksum mismatches. A crash may leave an unreferenced raw file; this baseline does not promise transactional recovery or replay of hardware actions.

The interchange axis is `QYX`: Q indexes arrivals, independently of T, channel and target metadata. Keep the ledger as context when handing planes to RTASPT. Generic handoff does not automatically adapt TIFF-specific reconstruction consumers or establish a published storage format.

## RTASPT recorded-data handoff

`rtaspt_handoff_check.py` takes the path to an existing completed `RunRecorder` or
`OMERecorder` directory, verifies the local recording ledger/pixels, then presents the
planes to RTASPT's `IterablePlaneInput`. NPY recordings map arrivals to Q (`QYX`); OME
sequences map timepoints to T (`TYX`). The script checks plane count, shape and dtype. It
does not create a mock recording or synthesize acquisition, so its evidence always
corresponds to the supplied dataset. Sync the `rtaspt-handoff` extra for PyYAML and expose
the RTASPT source checkout in `PYTHONPATH`; the script does not modify `sys.path` or
install dependencies at runtime. A compatible, separately installable processing package
remains planned.
