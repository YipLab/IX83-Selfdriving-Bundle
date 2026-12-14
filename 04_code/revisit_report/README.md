# SPARTA method comparison template

Build an offline HTML file from one reviewed survey and a scored route set. The renderer requires only Python 3.12. It embeds the image and results, with no network, instrument service or previous session dependency. Use a square stage-oriented PNG with positive X right, positive Y up, and the same center and width as the results. The page uses the seven-method layout of the December 13 comparison.

Run from a session folder using the configured base interpreter in PowerShell.

```powershell
& $base ../../04_code/revisit_report/render.py routes.json directional/broom_parallel.png compare_methods488.html --title "488 nm · Revisit strategy" --size-um 2000 --note "Add this survey's thresholds, calibration and limitations here."
```

## Input contract

- Use UTF-8 JSON. Lengths are µm and times are seconds. Supply absolute stage `center` as [X,Y], center-relative `points` as [[dx,dy],…], zero-based `field` per peak and `rank` listing field indices in decreasing priority. Supply positive `slow` imaging speed, `framePeriod` and ascending `limits`.
- Each item in `rows` represents a candidate. Supply `scope` as All or TopN (such as Top120), `frames`, method number `m` from 1 to 7, travel `axis` as X, Y or XY for landing, `limit`, active loop `time` including return, and `period` including any pacing. Method 4 needs a separate row for each allowed period and a numeric `base` method. Other rows are eligible at longer limits.
- Include unique zero-based peak indices `ids`, their count `qualified`, distinct occupied `fields` served, one-hour SPARTA peak integral `hours` in peak-hours, and `minVisits` and `maxVisits`. Each segment in `legs` is [start, end, absolute X, Y, end X, Y, speed]. Use zero speed for stationary bursts. Gaps between segments are transfers or stops.
- Supply fresh detections, calibration, timing and scores for every survey. The renderer ranks the supplied candidates. Coverage filters apply to those candidates only. Coordinate exports support review and carry no acquisition authority.

The [488 example](../../08_session_logs/20261214T_ix83_488_survey2mm/README.md) documents the session-specific detector, route search, scoring and control checks. Its input data are local archives.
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

## Offline checks

In this directory run `& $base -m unittest test_handoff -v` with the bundle Windows test environment. For the December 14 example, use the following mock DOM smoke test with Node 24 and the matching routes file. It checks deep linking, the confirmation reset, browser export and Python ingestion without issuing device commands.

```powershell
node test_review.cjs demo488.html | & $base -c "import sys,json,handoff; print(handoff.resolve(open(sys.argv[1],'rb').read(),2000,json.load(sys.stdin))['state'])" $routes
```

## Local Y treadmill binding

For method 5, pass the freshly resolved plan and instrument speed calibration into handoff.treadmill_schedule. It returns the native revisit_y_schedule object, including the reverse_y flag for a negative first stroke. Serialize this object as JSON for the application. The host must construct the corresponding X lane centers from the trusted legs, validate the complete geometry including X, and check the live origin and optical readiness separately. The schedule is unpaced because the interval is a maximum. The helper rejects uncalibrated speeds, other axes and other methods. It does not connect to the instrument.
