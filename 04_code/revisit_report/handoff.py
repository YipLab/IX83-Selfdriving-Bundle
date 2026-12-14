"""Select one SPARTA route from local evidence. No device imports or execution."""
import argparse
import hashlib
import json
import math
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5

SCHEMA = "ix83.revisit-review/v1"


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
    if m not in range(1, 8) or (m == 4 and row["period"] != limit):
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
    if len(center) != 2 or not all(map(math.isfinite, center)) or not row["legs"]:
        raise ValueError("Invalid survey center or empty route")
    end = 0
    for leg in row["legs"]:
        a, b, x, y, u, v, speed = leg
        if (not all(map(math.isfinite, leg)) or not end <= a < b <= row["time"] + .0001
                or any(abs(z - center[i % 2]) > width / 2 for i, z in enumerate(leg[2:6]))):
            raise ValueError("Invalid segment timing or envelope")
        if m == 7:
            if speed != 0 or (x, y) != (u, v) or row["axis"] != "XY":
                raise ValueError("Expected stationary landing")
        elif (speed <= 0 or row["axis"] not in ("X", "Y")
              or (row["axis"] == "Y" and (x != u or y == v))
              or (row["axis"] == "X" and (y != v or x == u))):
            raise ValueError("Invalid scan geometry")
        end = b
    return dict(schema="ix83.revisit-plan/v1", state="reviewed_pending_binding",
                review=review, center_um=center, survey_width_um=width,
                frame_period_s=d["framePeriod"], route=row,
                field_ids_one_based=sorted(i + 1 for i in served),
                observation="stationary_burst" if m == 7 else "continuous_window",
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
