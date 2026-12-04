"""Validate a completed local recording through RTASPT's public plane input.

This is a recorded-data check only. It never creates a camera, stage, or new
acquisition. Expose the RTASPT source checkout through PYTHONPATH for this
local integration check.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from ix83_acquisition.rtaspt_handoff import rtaspt_planes


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", type=Path, help="completed IX83 recording directory")
    options = parser.parse_args()

    manifest_path = options.dataset / "run_metadata.json"
    if not manifest_path.is_file():
        parser.error(f"not a completed IX83 recording: {options.dataset}")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    axes = "TYX" if manifest.get("format") == "ome-tiff" else "QYX"
    from rtaspt.data_inputs import IterablePlaneInput

    source = IterablePlaneInput(planes=rtaspt_planes(options.dataset), axes=axes)
    count = 0
    shapes: set[tuple[int, ...]] = set()
    dtype_names: set[str] = set()
    for plane in source:
        shapes.add(tuple(plane.pixels.shape))
        dtype_names.add(str(plane.pixels.dtype))
        count += 1
    expected = manifest["frames_written"]
    if count != expected:
        raise RuntimeError(f"handoff produced {count} planes; manifest records {expected}")
    if count == 0:
        raise RuntimeError("recording contains no image planes")
    if len(shapes) != 1 or len(dtype_names) != 1:
        raise RuntimeError("recording contains inconsistent plane shapes or dtypes")

    print(
        json.dumps(
            {
                "result": "PASS",
                "dataset": str(options.dataset.resolve()),
                "axes": axes,
                "planes": count,
                "shape_yx": next(iter(shapes)),
                "dtype": next(iter(dtype_names)),
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
