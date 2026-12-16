"""Select one SPARTA route from local evidence. No device imports or execution."""
import argparse
import hashlib
import json
import math
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5

SCHEMA = "ix83.revisit-review/v1"
PLAN_SCHEMA = "ix83.revisit-plan/v1"
SCHEDULE_SCHEMA = "ix83.hybrid-revisit-schedule/v1"
HYBRID_OBSERVATION = "hybrid_landing_and_treadmill"
_TIME_TOLERANCE_S = 1e-4


def catalog(raw: bytes, width: float) -> dict:
    data = json.loads(raw)
    if not math.isfinite(width) or width <= 0:
        raise ValueError("Bad survey width")
    digest = hashlib.sha256(raw).hexdigest()
    data.update(source_sha256=digest, size=width)
    for index, row in enumerate(data["rows"]):
        key = f"ix83/sparta/{digest}/{float(width).hex()}/{index}"
        row["uuid"] = str(uuid5(NAMESPACE_URL, key))
    return data


def review_key(uuid, cycles, budget, coverage):
    return f"{SCHEMA}|{uuid}|{cycles}|{float(budget):.6f}|{coverage}"


def validate_route_legs(row: dict, center: list, width: float, frame_period: float) -> None:
    """Validate one candidate route's ordered legs for its declared method.

    Every leg is seven finite values ``[start, end, X, Y, to_X, to_Y, speed]``
    in seconds and micrometres, ordered without overlap inside ``row["time"]``
    and inside the survey envelope. Methods 1 to 6 move along a single X or Y
    axis. Method 7 is stationary landing bursts on the XY plane. Method 8 is a
    mixed XY route with at least one stationary landing burst and at least one
    straight moving treadmill leg. Stationary legs keep speed zero and the same
    start and end position and last at least the requested frame window; moving
    legs have positive speed and change exactly one coordinate. Gaps between
    legs are transfers or stops.
    """
    m = row.get("m")
    if type(m) is not int or m not in range(1, 9):
        raise ValueError("Unsupported method")
    if type(center) not in (list, tuple) or len(center) != 2 or not all(
        isinstance(value, (int, float)) and not isinstance(value, bool)
        and math.isfinite(value)
        for value in center
    ):
        raise ValueError("Invalid survey center")
    if type(width) not in (int, float) or isinstance(width, bool) or not math.isfinite(width) or width <= 0:
        raise ValueError("Bad survey width")
    time_s = row.get("time")
    if type(time_s) not in (int, float) or isinstance(time_s, bool) or not math.isfinite(time_s) or time_s <= 0:
        raise ValueError("Invalid route time")
    axis = row.get("axis")
    if axis not in ("X", "Y", "XY"):
        raise ValueError("Invalid route axis")
    legs = row.get("legs")
    if not isinstance(legs, list) or not legs:
        raise ValueError("Expected one or more seven-column route segments")
    frames = row.get("frames")
    if m == 8:
        if type(frames) is not int or frames <= 0:
            raise ValueError("Invalid frame count")
        if (
            type(frame_period) not in (int, float)
            or isinstance(frame_period, bool)
            or not math.isfinite(frame_period)
            or frame_period <= 0
        ):
            raise ValueError("Invalid frame period")
        if axis != "XY":
            raise ValueError("Method 8 requires the XY axis")
    stationary = 0
    moving = 0
    end = 0.0
    for leg in legs:
        if not isinstance(leg, (list, tuple)) or len(leg) != 7:
            raise ValueError("Expected one or more seven-column route segments")
        if not all(
            isinstance(value, (int, float))
            and not isinstance(value, bool)
            and math.isfinite(value)
            for value in leg
        ):
            raise ValueError("Invalid segment values")
        a, b, x, y, u, v, speed = leg
        if not (end <= a + 1e-9 and a < b <= time_s + _TIME_TOLERANCE_S):
            raise ValueError("Invalid segment timing or envelope")
        if any(abs(z - center[i % 2]) > width / 2 for i, z in enumerate(leg[2:6])):
            raise ValueError("Invalid segment timing or envelope")
        if m == 7:
            if speed != 0 or (x, y) != (u, v) or axis != "XY":
                raise ValueError("Expected stationary landing")
        elif m == 8:
            if speed == 0:
                if (x, y) != (u, v):
                    raise ValueError("Expected stationary landing")
                if b - a + 1e-3 < frames * frame_period:
                    raise ValueError("Landing burst shorter than requested frames")
                stationary += 1
            elif speed > 0:
                if (x == u) == (y == v):
                    raise ValueError("Expected straight treadmill lane")
                moving += 1
            else:
                raise ValueError("Invalid treadmill speed")
        else:
            if (
                speed <= 0
                or axis not in ("X", "Y")
                or (axis == "Y" and (x != u or y == v))
                or (axis == "X" and (y != v or x == u))
            ):
                raise ValueError("Invalid scan geometry")
            moving += 1
        end = b
    if m == 8 and (not stationary or not moving):
        raise ValueError("Method 8 requires landing and treadmill legs")


def resolve(raw: bytes, width: float, review: dict) -> dict:
    d = catalog(raw, width)
    if set(review) != {"schema", "source_sha256", "route_uuid", "timepoints",
                       "maximum_s", "coverage", "confirmation_sha256"}:
        raise ValueError("Invalid review schema")
    if review["schema"] != SCHEMA or review["source_sha256"] != d["source_sha256"]:
        raise ValueError("Review refers to another survey revision")
    uid, n, limit, policy = (review[k] for k in
                             ("route_uuid", "timepoints", "maximum_s", "coverage"))
    if type(n) is not int or not 2 <= n <= 10 or policy not in ("all", "subset"):
        raise ValueError("Review requires 2 to 10 timepoints and a coverage policy")
    if type(limit) not in (int, float) or limit not in d["limits"]:
        raise ValueError("Unknown revisit limit")
    key = review_key(uid, n, limit, policy)
    if hashlib.sha256(key.encode()).hexdigest() != review["confirmation_sha256"]:
        raise ValueError("Changed selection. Review again")
    row = next((r for r in d["rows"] if r["uuid"] == uid), None)
    if not row or not (0 < row["time"] <= row["period"] <= limit):
        raise ValueError("Missing or over-budget route")
    m = row["m"]
    if type(m) is not int or m not in range(1, 9) or (m == 4 and row["period"] != limit):
        raise ValueError("Method or paced interval mismatch")
    scope = row["scope"]
    area = set(d["rank"] if scope == "All" else d["rank"][:int(scope.removeprefix("Top"))])
    occupied = set(d["field"]) & area
    ids = row["ids"]
    if (not ids or len(set(ids)) != len(ids) or len(ids) != row["qualified"]
            or any(type(i) is not int or not 0 <= i < len(d["points"]) for i in ids)):
        raise ValueError("Invalid peak indices")
    served = {d["field"][i] for i in ids}
    if (not served <= occupied or row["fields"] != len(served)
            or (policy == "all" and served != occupied)):
        raise ValueError("Coverage policy mismatch")
    center = d["center"]
    if not isinstance(center, list) or len(center) != 2 or not all(
        isinstance(value, (int, float)) and not isinstance(value, bool)
        and math.isfinite(value)
        for value in center
    ):
        raise ValueError("Invalid survey center or empty route")
    if not row["legs"]:
        raise ValueError("Invalid survey center or empty route")
    frame_period = d.get("framePeriod")
    if (
        type(frame_period) not in (int, float)
        or isinstance(frame_period, bool)
        or not math.isfinite(frame_period)
        or frame_period <= 0
    ):
        raise ValueError("Invalid frame period")
    validate_route_legs(row, center, width, frame_period)
    if m == 7:
        observation = "stationary_burst"
    elif m == 8:
        observation = HYBRID_OBSERVATION
    else:
        observation = "continuous_window"
    return dict(schema=PLAN_SCHEMA, state="reviewed_pending_binding",
                review=review, center_um=center, survey_width_um=width,
                frame_period_s=frame_period, route=row,
                field_ids_one_based=sorted(i + 1 for i in served),
                observation=observation,
                hardware_authorized=False)


def treadmill_schedule(plan: dict, *, slow_steps_s: int, fast_steps_s: int,
                       measured_um_s: float) -> dict:
    """Translate a resolved constant-speed method 5 route to native Y parameters.

    The caller supplies a measured speed from the intended instrument. No
    session, capture command or illumination authority is constructed.
    """
    row = plan["route"]
    legs = row["legs"]
    if (plan["state"] != "reviewed_pending_binding" or plan["hardware_authorized"] is not False
            or row["m"] != 5 or row["axis"] != "Y" or not 1 <= len(legs) <= 8):
        raise ValueError("Expected a reviewed local Y treadmill")
    if (type(slow_steps_s) is not int or type(fast_steps_s) is not int
            or not 0 < slow_steps_s < fast_steps_s <= 18000
            or not math.isfinite(measured_um_s) or measured_um_s <= 0):
        raise ValueError("Invalid stage speed calibration")
    reverse = legs[0][5] < legs[0][3]
    lanes = []
    for i, (_, _, x, y, u, v, speed) in enumerate(legs):
        if (x != u or abs(y-v) < 10 or (v < y) != (reverse ^ bool(i % 2))
                or not math.isclose(measured_um_s, speed, abs_tol=0.01)
                or (i and x <= legs[i-1][2])):
            raise ValueError("Expected increasing X and alternating calibrated Y travel")
        lanes.append([y, v])
    return dict(lanes=lanes, slow=slow_steps_s, fast=fast_steps_s,
                cycles=plan["review"]["timepoints"], period_s=0, reverse_y=reverse)


def hybrid_schedule(plan: dict) -> dict:
    """Split a resolved method 8 route into an ordered loop schedule.

    The caller supplies the plan returned by :func:`resolve`; no session,
    capture command or illumination authority is constructed. ``segments`` is
    one loop in execution order, mixing stationary landing stops and contiguous
    same-axis treadmill groups. Repeat the whole loop ``cycles`` times; do not
    repeat individual segments independently. ``landing_stops`` and
    ``treadmill_groups`` are ordered convenience views of the same segments.
    All positions are absolute stage coordinates in micrometres and times are
    seconds from the start of the loop. A group's ``speed_um_s`` is ``None``
    when its legs use more than one speed; every leg keeps its own speed.
    """
    if not isinstance(plan, dict) or plan.get("schema") != PLAN_SCHEMA:
        raise ValueError("Expected a resolved revisit plan")
    if plan.get("state") != "reviewed_pending_binding" or plan.get("hardware_authorized") is not False:
        raise ValueError("Expected a reviewed, non-authorized plan")
    row = plan.get("route")
    review = plan.get("review")
    if not isinstance(row, dict) or not isinstance(review, dict):
        raise ValueError("Plan is missing its route or review")
    if plan.get("observation") != HYBRID_OBSERVATION:
        raise ValueError("Expected a method 8 hybrid plan")
    if row.get("m") != 8 or row.get("axis") != "XY":
        raise ValueError("Expected a method 8 XY route")
    center = plan.get("center_um")
    width = plan.get("survey_width_um")
    frame_period = plan.get("frame_period_s")
    validate_route_legs(row, center, width, frame_period)
    time_s, period_s, limit_s = (row.get("time"), row.get("period"), row.get("limit"))
    if any(
        type(value) not in (int, float)
        or isinstance(value, bool)
        or not math.isfinite(value)
        or value <= 0
        for value in (time_s, period_s, limit_s)
    ):
        raise ValueError("Invalid route timing")
    if not (time_s <= period_s + _TIME_TOLERANCE_S and period_s <= limit_s + _TIME_TOLERANCE_S):
        raise ValueError("Invalid route timing")
    cycles = review.get("timepoints")
    if type(cycles) is not int or not 2 <= cycles <= 10:
        raise ValueError("Review timepoints must be 2 to 10")
    maximum_s = review.get("maximum_s")
    if type(maximum_s) in (int, float) and math.isfinite(maximum_s) and period_s > maximum_s + _TIME_TOLERANCE_S:
        raise ValueError("Route period exceeds the reviewed maximum")
    frames = row["frames"]
    observation_s = frames * frame_period
    segments = []
    landing_stops = []
    treadmill_groups = []
    current = None
    for leg in row["legs"]:
        a, b, x, y, u, v, speed = leg
        if speed == 0:
            stop = {
                "kind": "landing",
                "start_s": a,
                "end_s": b,
                "dwell_s": b - a,
                "x_um": x,
                "y_um": y,
                "frames": frames,
            }
            segments.append(stop)
            landing_stops.append(stop)
            current = None
            continue
        leg_axis = "Y" if x == u else "X"
        if current is not None and current["axis"] == leg_axis:
            current["legs"].append([a, b, x, y, u, v, speed])
            current["end_s"] = b
            current["duration_s"] = current["end_s"] - current["start_s"]
            if current["speed_um_s"] is not None and current["speed_um_s"] != speed:
                current["speed_um_s"] = None
        else:
            current = {
                "kind": "treadmill",
                "start_s": a,
                "end_s": b,
                "duration_s": b - a,
                "axis": leg_axis,
                "speed_um_s": speed,
                "legs": [[a, b, x, y, u, v, speed]],
            }
            segments.append(current)
            treadmill_groups.append(current)
    if not landing_stops or not treadmill_groups:
        raise ValueError("Method 8 schedule requires landing stops and treadmill groups")
    return dict(
        schema=SCHEDULE_SCHEMA,
        state="reviewed_pending_binding",
        hardware_authorized=False,
        route_uuid=row.get("uuid"),
        source_sha256=review.get("source_sha256"),
        scope=row.get("scope"),
        cycles=cycles,
        loop_time_s=time_s,
        period_s=period_s,
        limit_s=limit_s,
        frames=frames,
        frame_period_s=frame_period,
        observation_s=observation_s,
        units={"x": "um", "y": "um", "time": "s", "speed": "um/s"},
        segments=segments,
        landing_stops=landing_stops,
        treadmill_groups=treadmill_groups,
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("source", "review", "output"):
        cli.add_argument(name, type=Path)
    cli.add_argument("--size-um", required=True, type=float)
    args = cli.parse_args()
    result = resolve(args.source.read_bytes(), args.size_um, json.loads(args.review.read_bytes()))
    payload = json.dumps(result, indent=2, allow_nan=False)
    with args.output.open("x", encoding="utf8") as handle:
        handle.write(payload + "\n")
    print(result["route"]["uuid"], result["state"])
