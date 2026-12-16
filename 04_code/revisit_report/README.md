# SPARTA method comparison template

Build an offline HTML file from one reviewed survey and a scored route set. The renderer requires only Python 3.12. It embeds the image and results, with no network, instrument service or previous session dependency. Use a square stage-oriented PNG with positive X right, positive Y up, and the same center and width as the results. The page uses the survey input plus the eight SPARTA method cards: methods 1–7 as in the December 13 comparison and method 8, a mixed landing-plus-treadmill route.

Run from a session folder using the configured base interpreter in PowerShell.

```powershell
& $base ../../04_code/revisit_report/render.py routes.json directional/broom_parallel.png compare_methods488.html --title "488 nm · Revisit strategy" --size-um 2000 --note "Add this survey's thresholds, calibration and limitations here."
```

## Input contract

- Use UTF-8 JSON. Lengths are µm and times are seconds. Supply absolute stage `center` as [X,Y], center-relative `points` as [[dx,dy],…], zero-based `field` per peak and `rank` listing field indices in decreasing priority. Supply positive `slow` imaging speed, `framePeriod` and ascending `limits`.
- Each item in `rows` represents a candidate. Supply `scope` as All or TopN (such as Top120), `frames`, method number `m` from 1 to 8, travel `axis`, `limit`, active loop `time` including return, and `period` including any pacing. Method 4 needs a separate row for each allowed period and a numeric `base` method. Other rows are eligible at longer limits.
- Include unique zero-based peak indices `ids`, their count `qualified`, distinct occupied `fields` served, one-hour SPARTA peak integral `hours` in peak-hours, and `minVisits` and `maxVisits`. Each segment in `legs` is [start, end, absolute X, Y, end X, Y, speed]. Gaps between segments are transfers or stops. The explicit return from the last leg to the first leg is included in `time`.
- Methods 1–6 use `axis` X or Y with moving legs only: positive speed and straight travel along that axis. Method 7 uses `axis` XY with stationary landing legs only: speed 0 and identical start and end positions. Method 8 uses `axis` XY with mixed legs: at least one stationary landing leg (speed 0, identical start and end positions, duration at least `frames * framePeriod` minus 1 ms) and at least one straight moving leg (positive speed, exactly one coordinate changes). Legs are ordered without overlap inside `[0, time]` and inside the survey envelope. There is no per-leg role field; the role is inferred from speed. The planner emits one constant-speed moving leg per treadmill lane, but the template accepts any ordered straight moving legs.
- Supply fresh detections, calibration, timing and scores for every survey. The renderer ranks the supplied candidates. Coverage filters apply to those candidates only. Coordinate exports support review and carry no acquisition authority.

The [488 example](../../08_session_logs/20261214T_ix83_488_survey2mm/README.md) documents the session-specific detector, route search, scoring and control checks. Its input data are local archives. Method 8 candidates can be constructed with `redsun-planner`; see [hybrid_revisit.md](../../03_external/sample_search/docs/hybrid_revisit.md) for the pure planner model, joint scoring, comparison and limitations.

## Method 8 rows

A method 8 row uses the same keys as the other candidates and `m: 8`, `axis: "XY"`, `base: 0`. `ids` contains only qualified covered peaks and its length equals `qualified`; `fields` is the number of distinct occupied fields served. `hours` is the peak-hours integral of the joint landing and treadmill windows over the one-hour horizon. `minVisits` and `maxVisits` are the per-peak visit counts. `time` is the active loop period including the return transfer and `period` is the start-to-start period (`period == time` for unpaced routes).

The rendered comparison labels method 8 as **Hybrid landing + treadmill**, describes a landing burst for stationary legs and a treadmill segment for moving legs, and uses the observation label `mixed landing + treadmill`. The map draws moving legs as lines and stationary landings as marked points.

## Review a generated method

1. Open the HTML locally, choose constraints, and expand a qualifying card. The dialog shows the exact ordered legs, field and peak counts, observation window and remaining period margin. Over-budget and empty cards cannot generate plans.
2. Set 2–10 timepoints. Right-click **Review link** to copy the link or share the route UUID and selected options. The fragment stores route, timepoints, maximum interval and coverage. It reopens that route in the matching HTML. A local file link requires access to the same file. Share the report and append its fragment on another computer.
3. Check the review box and select **Confirm and export review**. Changing timepoints clears confirmation. The browser needs Web Crypto for the JSON download. The CSV remains an inspection aid.
4. Resolve the JSON against the original trusted input with the same survey width. From the report tool directory run the following command, substituting paths.

```powershell
& $base handoff.py $routes $review $output --size-um 2000
```

The output must be new. The resolver verifies the exact source SHA-256, UUIDv5 derived from source, width and row index, review checksum, eligibility, bounds, ordered times and field coverage. The checksum detects accidental changes. It cannot authenticate an operator. Regenerating routes invalidates old links if any source byte changes.

The versioned plan includes the selected row from trusted survey data, center, field IDs, requested timepoints and maximum interval. Its state is `reviewed_pending_binding`. A landing uses the given frame count per stop. Continuous scans use that many frames as the minimum visibility window. The plan has no hardware authority. Binding to a specific sample, current calibration, instrument settings, controller capability and physical authorization remains separate. The offline renderer and resolver have no instrument dependencies.

`resolve` returns `observation` as `continuous_window` for methods 1–6, `stationary_burst` for method 7 and `hybrid_landing_and_treadmill` for method 8. For method 8 it also requires an XY axis, at least one stationary and one moving leg, straight axis-aligned moving legs, stationary bursts long enough for the requested frames, and ordered non-overlapping legs inside the route time and survey envelope. `handoff.validate_route_legs` exposes the same leg and timing validation used by both the renderer and resolver.

## Offline checks

In this directory run `& $base -m unittest test_handoff -v` with the bundle Windows test environment. For the December 14 example, use the following mock DOM smoke test with Node 24 and the matching routes file. It checks deep linking, the confirmation reset, method 8 labels and mixed-leg display when a method 8 row is present, browser export and Python ingestion without issuing device commands.

```powershell
node test_review.cjs demo488.html | & $base -c "import sys,json,handoff; print(handoff.resolve(open(sys.argv[1],'rb').read(),2000,json.load(sys.stdin))['state'])" $routes
```

## Local Y treadmill binding

For method 5, pass the freshly resolved plan and instrument speed calibration into handoff.treadmill_schedule. It returns the native revisit_y_schedule object, including the reverse_y flag for a negative first stroke. Serialize this object as JSON for the application. The host must construct the corresponding X lane centers from the trusted legs, validate the complete geometry including X, and check the live origin and optical readiness separately. The schedule is unpaced because the interval is a maximum. The helper rejects uncalibrated speeds, other axes and other methods. It does not connect to the instrument.

## Method 8 hybrid schedule

For method 8, pass a freshly resolved plan into `handoff.hybrid_schedule(plan)`. It validates the reviewed state, non-authorization, method, axis, observation label, mixed legs, timing and timepoints, then splits one loop into ordered execution segments. It does not connect to the instrument, choose speeds or create commands.

```powershell
& $base -c "import json,handoff; p=handoff.resolve(open('routes.json','rb').read(),2000,json.load(open('review.json'))); print(json.dumps(handoff.hybrid_schedule(p),indent=2))"
```

Returned schema `ix83.hybrid-revisit-schedule/v1`:

```text
schema, state="reviewed_pending_binding", hardware_authorized=false,
route_uuid, source_sha256, scope, cycles, loop_time_s, period_s, limit_s,
frames, frame_period_s, observation_s,
units={x:"um", y:"um", time:"s", speed:"um/s"},
segments=[...], landing_stops=[...], treadmill_groups=[...]
```

`segments` is one loop in execution order; repeat the whole loop `cycles` times. Do not repeat individual segments independently. A landing segment is `{kind:"landing", start_s, end_s, dwell_s, x_um, y_um, frames}` at an absolute stage position. A treadmill segment is `{kind:"treadmill", start_s, end_s, duration_s, axis:"X"|"Y", speed_um_s, legs}` where `legs` keeps each seven-column `[start, end, X, Y, to_X, to_Y, speed]` leg. Consecutive moving legs on the same axis form one group; a landing or an axis change starts a new group. `speed_um_s` is `null` when a group mixes speeds; each leg still carries its own speed. `landing_stops` and `treadmill_groups` are ordered views of the same segments. Times are seconds from the start of the loop and positions are absolute stage coordinates in micrometres.

`hybrid_schedule` rejects plans that are not reviewed method 8 plans, have an observation label other than `hybrid_landing_and_treadmill`, contain invalid or non-mixed legs, exceed the reviewed maximum, or use timepoints outside 2–10. It does not validate controller capabilities, stage speed calibration or physical authorization; the execution host owns those checks and one physical command authority.
