# Continuous scan stitching

`stitch_continuous_scan.py` reconstructs a continuously translated specimen from a
recorded movie: it registers adjacent frames, rejects implausible shifts, and
places the frames on a shared canvas, either as an overlap-blended panorama
(`--reconstruction-mode overlap`) or as a slit reconstruction
(`--reconstruction-mode slit`). It is a **simulation and reconstruction reference**,
not part of the acquisition path: it opens no camera, stage or Micro-Manager
session and reads recorded data only.

This directory is the canonical, versioned home of the tool. It was previously
kept only under `07_experiment_notebook/tools/scanning_replay/`, which is
git-ignored, so the tool that several notebook scripts depend on was not under
version control.

| file | role |
| --- | --- |
| [`stitch_continuous_scan.py`](stitch_continuous_scan.py) | the tool (single file; no local imports) |
| [`stitch_continuous_scan.md`](stitch_continuous_scan.md) | usage, options and method notes |
| `README.md` | this record: scope, provenance, revision, environment, limits |

## Revision

- SHA-256 of `stitch_continuous_scan.py`: `4f4feb9e8c2303651bfad085fce813f092ed7fce013fcef7d6a780c05a3885e9`
- 2217 lines; Python 3.12; imports only the standard library plus `numpy`,
  `opencv-python` (`cv2`), `tifffile` and `tqdm`.
- Provenance: moved on 2026-10-20 from
  `07_experiment_notebook/tools/scanning_replay/` (git-ignored) where it had been
  developed during the 2026-10-13 to 2026-10-19 scan-replay work. An earlier
  byte-for-byte copy under `05_simulations/stitch_continuous_scan_reference/` was
  never added to version control, carried no usable hash (its README left a
  `$hash` placeholder) and shipped byte-compiled `.pyc` files; that copy has been
  removed in favour of this directory.

## Behaviour that matters when reading a reconstruction

- **`steps` are the measured *content* displacement.** The placement origin is
  therefore `-cumsum(steps)`. Placing a frame at `+cumsum(steps)` adds the motion
  instead of removing it and draws every fixed object twice, `2 * advance` apart
  (15.6 px on the TetraSpeck rolling movie). See the "Placement sign" section of
  the method notes.
- **The scan-aligned export can be a no-op rotation.** `panorama_scan_aligned.tif`
  rotates the panorama so the measured scan vector is horizontal; when the median
  `dy` is zero the angle is 0 and the file has the same geometry as `panorama.tif`.
- **Beads in a moving-stage movie are motion-blurred in the frames themselves.**
  A 20 ms exposure at 7.9 px/frame smears each bead by ~7.7 px along the scan; the
  reconstruction reproduces that dash rather than adding to it. `--deconvolve`
  with the uniform-motion LSF is the intended remedy.
- **Offsets are chained per pair.** Placement inherits the accumulated per-pair
  estimate, so a long run drifts slowly (measured: 6.4 px over 199 pairs, 2.4 px
  of local wander over a 130-frame transit on a 1,999-pair run). Anchor to a
  reference frame or to an existing reconstruction when absolute placement matters.

## Direction inference

`--scan-direction auto` measures the direction from the frames themselves: it
samples adjacent-frame translations across the **whole** run (40 pairs), keeps only
pairs at or above the median registration score, and takes the median signed
translation. Both movies of the same bead field were acquired in opposite
directions, so this is not a detail that can be fixed by a constant:

| movie | inferred | median content displacement |
| --- | --- | --- |
| `timelapse_..._1` (2,000 frames) | `pos-x` | +8.00 px/frame (dy +0.20) |
| `timelapse_..._2` (2,100 frames) | `neg-x` | -7.20 px/frame (dy 0.00) |

Two conditions are required, and both fail informatively:

- **The fixed pattern must be removed.** On raw frames the static pattern dominates
  the correlation: the opening pairs measure 0.005 px at a peak of 0.08, and the
  inference refuses with "median shift on the dominant axis is 0.000 px ... supply a
  dark reference or a background-free movie". Use the background-free movie or a
  dark/flatfield correction; a silent zero would otherwise be indistinguishable
  from a stationary scan.
- **The sample must not be the first few frames.** They are the dimmest part of these
  recordings. A first-ten-frames sample reported zero for both movies.

The inferred token and its evidence (`median_dx_px`, `median_dy_px`,
`valid_pairs_used`, `sample_range_pairs`, `score_filtered`) are written to
`registration_report.json` under `straightline_course.direction` and
`straightline_course.direction_inference`, and the
rotation for the scan-aligned export is derived from the placement drift separately
(see `scan_axis_alignment`).

## Estimator sign convention (fixed 2026-10-20)

Both estimators must store the **content displacement** in ``steps``, because placement
applies ``-cumsum(steps)``.

- PCC negates scikit-image's alignment shift and therefore already stored the content
  displacement.
- ECC stored ``cv2.invertAffineTransform(warp)``, i.e. the inverse of the content
  displacement. ``cv2.findTransformECC`` returns a warp whose translation *is* the
  content displacement (verified on an exact -5 px synthetic translation: warp
  ``W[0, 2] = -5.0137``), so inverting it negated the motion and placement added the
  motion instead of removing it. Each feature was written twice, 2 x advance apart.

After the fix both estimators agree on the synthetic (-5.11 px) and on the TetraSpeck
window (``pos-x``, +7.83 px, panorama 2,593 px against the PCC product's 2,601 px).
**Products made before the fix with ``--method ecc`` are doubled and should be
regenerated**; PCC products are unaffected.

``--pcc-upsample`` defaults to 1, which quantises the PCC estimate to whole pixels.
Pass 10 or more for sub-pixel work.

## Environment

Run it with a Python that has `numpy`, `opencv-python`, `tifffile` and `tqdm`; the
RTASPT project environment (`03_external/Realtime-Anisotropy-SPT-Analysis/.venv`)
satisfies this and was used for the recorded runs.

```powershell
03_external\Realtime-Anisotropy-SPT-Analysis\.venv\Scripts\python.exe `
  05_simulations\continuous_scan_stitch\stitch_continuous_scan.py `
  <movie.ome.tif> --method pcc --scan-direction pos-x --reconstruction-mode overlap `
  --output-dir <out>
```

## Relation to the other reconstruction paths

- The bundle's experiment records keep their own analysis copy of the reconstructed
  products; this tool is the source they should be re-run from.
- RTASPT's `slitvolume` module owns the reusable slit geometry
  (`SlitVolume`, `shear_offsets`, `motion_shear_integrate`). The slit placement rule
  here matches `motion_shear_integrate` to float32 accumulation order (measured
  maximum difference 0.005 on a 200-frame subset).
- The deprecated path `07_experiment_notebook/tools/scanning_replay/stitch_continuous_scan.py`
  remains as a shim that loads this file, so notebook scripts that resolve the old
  path keep working. New work should import or invoke the path above.
