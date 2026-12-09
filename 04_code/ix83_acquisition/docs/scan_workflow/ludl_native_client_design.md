# Refactorable Ludl MAC6000 client design

**Status:** transport instrumentation prepared; command framing and the native event protocol are not implemented. The operator reports that MM is closed and COM22 is released. No serial port was opened and no bytes were sent.

## Decision

A lower-level MAC6000 path is justified for the stage-state freshness problem. In the two bounded DemoCamera/Ludl captures on 2026-10-15, host-polled position sample intervals were 246 ms median on X and 277 ms on Y, against a requested 50 ms loop; sequential X/Y call brackets were 109.5 ms and 94 ms median. This is too coarse for the current 50 ms maximum event-to-readback age used in the ROI-motion join. The phase sensitivity analysis estimates that only 19.8% (X) and 17.5% (Y) of event times would see a preceding readback within 50 ms under a uniform phase assumption. These measurements describe this specific Core/SerialManager path and the two short moves; they are not general COM22 limits.

The controller snapshot identifies a MAC6000 Interface with USB/ETH, firmware 13.500. Ludl documents an optional MAC6000-specific protocol with asynchronous start/stop/position-change event messages intended to avoid polling. The active Micro-Manager adapter identifies itself as “Mac 2000/5000”, and the public `LudlLow` adapter is explicitly described as incomplete and untested. A separate native message/event client therefore has a plausible control-path advantage over the current adapter. A faster direct request/response poll alone is not yet demonstrated to solve the ~100 ms Core read brackets; event delivery or controller-side time-stamped position telemetry is the promising feature.

Keep three interfaces distinct when interpreting `LudlLow`: MAC6142 high-level ASCII commands, legacy MAC2000/2002/5000 low-level commands, and direct MAC6000 binary commands. The bundled [90M061 MAC6142 manual](../../../../02_docs_offline/09_ludl_manuals/90M061-mac6142manualb.pdf) says its old high/low mode-switch sequences are ignored, that it accepts valid commands from all three formats, and that direct MAC6000 binary messaging avoids interface translation. MM's `LudlLow` source contains old low-level byte operations for peripheral devices, but its XY implementation still sends ASCII and is not registered as a stage device. Thus its “low-level” label does not itself demonstrate faster XY motion or polling on this interface. Prioritize verification of direct MAC6000 position/event messages only after matching the exact installed interface/module revision; do not conflate these messages with legacy low-level packets.

A lower-level client is **not sufficient by itself to calibrate physical acceleration**. That requires a calibrated position scale and a time-resolved motion record during acceleration and deceleration. The installed motion-module identity, stepper-versus-servo feedback, encoder availability, exact MAC6000 message framing on firmware 13.500, event cadence, timestamps and axis scaling are not yet recorded. A stepper's commanded microstep position is not an independent encoder measurement. Controller `Speed`, `StartSpeed` and `Acceleration` properties also have no verified unit conversion to µm/s and µm/s² on this stage.

Ludl references reviewed: [MAC6000 modules](https://ludlsemi.com/mac6000-modules/) documents dual RS-232 ports and event-based messages; [90M040D command-reference page](https://ludlsemi.com/download/90m040d-mac6000-command-reference/) links the native reference. Micro-Manager's [Ludl page](https://micro-manager.org/Ludl) describes its high-level adapter, while [LudlLow](https://micro-manager.org/LudlLow) describes its low-level adapter as incomplete and untested. The installed controller/manual compatibility remains unverified.

## Prepared transport seam

`ix83_acquisition.ludl_serial` remains opt-in and opens no port on import. `OxiSerialSession` owns one explicit serial endpoint, serializes request/response exchanges, never retries, and has `exchange_timed()` to retain host monotonic call brackets around write/read. The existing `exchange()` still returns raw response bytes for compatibility. `read_chunk()` now provides delimiter-independent raw input chunks with host-call brackets for a future single-reader event demultiplexer. Do not call `read_chunk()` concurrently with `exchange()` because both consume the same input stream. Timing brackets are not wire-level or controller timestamps. No MAC6000 command encoding has been added.

## Expected Redsun hardware-bundle destination

The lasting shipping target is the established [redsun-searching-is-imaging acquisition bundle](../../../../03_external/redsun-searching-is-imaging/README.md). Keep this IX83 package as the current development/qualification host and the Pycro-Manager binding as a temporary adapter. Adapt the independently layered transport, verified MAC6000 codec/event reader and typed bounded controller into the new application's managed device/service architecture, preserving one Redsun RunEngine command policy. This native path must not require ix83_acquisition or MMCore merely to operate its serial transport. Device protocol implementation and physical qualification remain pending.

The new application adopts redsun-mimir main `293e8ba0f2f5229eb5ca202e372647dd9338f216` as architecture root and mainline source, with official release `v0.5.1` as a separate baseline. The official `C:/Users/YipGroup/Documents/GitHub/redsun-mimir` checkout remains the upstream update location. Preserve applicable plugin, typed wiring, service lifecycle, storage and engineering decisions. The inherited UC2 protocol is unrelated to Ludl; retain it as reference source only. Preserve protocol-independent AsyncSerialPort seams, fake-transport fixtures and controller-independent typed records. Native Ludl adaptation is planned, not implemented or hardware-accepted.

Keep these layers separate:

1. **Transport:** Oxiserial port lifecycle, one owner, serial settings, deadlines, byte I/O timing, close state. This layer knows no Ludl command semantics.
2. **Codec:** protocol-specific request/response/event framing. Select legacy ASCII or MAC6000 event protocol only from pinned manual/controller evidence. Store tested golden request/response byte vectors; do not guess delimiters or response grammar.
3. **Reader and demultiplexer:** one reader owns incoming bytes and routes decoded command responses and unsolicited event messages separately. The current `read_until()` request/response seam cannot safely demultiplex an event stream on its own.
4. **Controller client:** narrow typed calls for identity, position, motion state, bounded absolute XY moves, stop and supported speed/ramp parameters. Preserve raw counts/steps beside calibrated µm. Do not export a generic command shell, homing/reset, or unbounded velocity move through the sample-search API.
5. **Stage backend:** a typed XY backend usable by the existing acquisition executor while preserving its immutable ±2,000 µm envelope, request IDs, action lifecycle journal, outcome-unknown state and read-only reconciliation. Exactly one owner (MMCore or native client) may hold the controller port during a run.
6. **Evidence adapter:** convert controller events and position samples to the existing bracketed `stage_position_sample` record with controller timestamp if present, host receive bracket, clock-domain ID, raw units/counts, converted XY, scale/calibration ID, Busy/event status and uncertainty. Do not label arrival-time as event-time.

## Qualification sequence

1. Resolve the installed MAC6000 interface and modules, XY motor type, encoder/limit hardware, controller port mode and full axis scaling from an operator-approved profile snapshot. In the next exclusive, read-only COM22 session, capture `VER *` (the MAC6142 manual's full interface/module version report) rather than relying only on the current `VER` property string. Match manual revision to firmware 13.500, including port framing, baud, flow control, replies, asynchronous event formats and event timestamp semantics.
2. Implement/verify codecs against manual examples and immutable golden vectors using only a fake transport. Add loopback tests for fragmented frames, interleaved unsolicited events, malformed replies, timeout, short write and cancellation before an adapter can issue a physical action.
3. Add a hardware-free client contract for bounded absolute moves and read-only state, keeping all physical limits in the existing executor. Command timeouts must yield outcome-unknown and prohibit retries until read-only reconciliation; never retry an action because a response was lost.
4. With one explicit port owner and separately authorized operation, compare native event/readback cadence to the saved MMCore baseline on a small bounded test region. Keep camera shutter off and DemoCamera selected. Capture both commanded and returned positions/timestamps; do not claim higher update frequency until measured.
5. Calibrate motion using multiple bounded profiles and an independent position/encoder reference where available. Estimate speed and signed acceleration from calibrated position versus a verified clock, report filtering/windowing and uncertainty, and compare to controller ramp settings. Event messages alone are not acceleration calibration unless they provide enough position/time samples.
6. Only after timing, scaling, stop/loss behavior, event parsing, limits and cleanup are qualified should the client become an optional backend for the same executor. The native client is a candidate backend, not a second runtime or an added `redsun-planner` dependency.

The local `native_motion_followup.md` records the earlier command-set audit. The 2026-10-15 X and Y timing records and freshness sensitivity are under `08_session_logs/20261015T190315Z_ludl_xy_telemetry/` and `08_session_logs/20261015T190831Z_ludl_y_telemetry/`.

```mermaid
%%{init: {'theme': 'base', 'themeCSS': '.nodeLabel, .cluster-label { font-size:22px !important; } .edgeLabel { font-size:17px !important; }'}}%%
flowchart LR
    plan["redsun-planner<br/>bounded recipe"] --> executor["IX83 acquisition executor<br/>single command authority"]
    executor --> backend{"Select one stage backend"}
    backend --> mmcore["Current MMCore Ludl adapter<br/>polling baseline"]
    backend -. future qualified option .-> native["Native MAC6000 client"]
    native --> transport["Oxiserial transport<br/>timed byte I/O"]
    transport --> codec["Verified codec +<br/>response/event demultiplexer"]
    codec --> controller["MAC6000 firmware 13.500<br/>wire contract still to verify"]
    controller --> records["Timestamped stage records<br/>with units and uncertainty"]
    records --> model["ROI geometry × current speed<br/>and signed acceleration"]
    scale["Motor/encoder identity +<br/>axis scale + clock"] --> model
    classDef node fill:#edf6ff,stroke:#315f8c,stroke-width:1px
    class plan,executor,backend,mmcore,native,transport,codec,controller,records,model,scale node
```
