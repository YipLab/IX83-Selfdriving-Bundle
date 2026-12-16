"""Build one self-contained SPARTA comparison with no instrument dependencies."""
import argparse
import base64
import json
from pathlib import Path

if __package__:
    from .handoff import catalog, validate_route_legs
else:
    from handoff import catalog, validate_route_legs


def render(source: Path, image: Path, output: Path, title: str, size_um: float, note: str):
    data = catalog(source.read_bytes(), size_um)
    if size_um <= 0 or len(data["field"]) != len(data["points"]) or not data["rows"]:
        raise ValueError("Check survey scale, point assignments and route results")
    png = image.read_bytes()
    if png[:8] != b"\x89PNG\r\n\x1a\n" or len(png) < 24 or png[16:20] != png[20:24]:
        raise ValueError("Use a square stage-oriented PNG")
    if data["framePeriod"] <= 0 or data["slow"] <= 0 or not data["limits"]:
        raise ValueError("Missing positive cadence, speed or revisit limits")
    for row in data["rows"]:
        ids = row["ids"]
        if not (len(set(ids)) == len(ids) == row["qualified"] and
                0 <= min(ids) <= max(ids) < len(data["points"]) and
                0 < row["time"] <= row["period"] <= row["limit"] and
                row["axis"] in ("X", "Y", "XY") and row["m"] in range(1, 9)):
            raise ValueError("Invalid coverage, timing or method")
        if not row["legs"] or any(len(leg) != 7 for leg in row["legs"]):
            raise ValueError("Expected one or more seven-column route segments")
        if len({data["field"][i] for i in ids}) != row["fields"]:
            raise ValueError("Distinct field count differs from covered points")
        validate_route_legs(row, data.get("center"), size_um, data["framePeriod"])
    folder = Path(__file__).parent
    template = (folder / "comparison.html").read_text(encoding="utf8")
    data.update(title=title, size=size_um, note=note)
    html = template.replace("@@CSS@@", (folder / "comparison.css").read_text(encoding="utf8"))
    html = html.replace("@@PNG@@", base64.b64encode(png).decode())
    output.write_text(html.replace("@@RESULTS@@", json.dumps(data, allow_nan=False,
                      separators=(",", ":")).replace("<", r"\u003c")), encoding="utf8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for path in ["source", "image", "output"]:
        parser.add_argument(path, type=Path)
    parser.add_argument("--title", required=True)
    parser.add_argument("--size-um", type=float, required=True)
    parser.add_argument("--note", default="")
    args = parser.parse_args()
    render(args.source, args.image, args.output, args.title, args.size_um, args.note)
