# Continuous scan stitching experiment

[`stitch_continuous_scan.py`](stitch_continuous_scan.py) compares two image-only reconstructions of a continuously translated sample. It uses translation-only ECC by default, checks pair shifts against the configured scan direction and a straight-line course, then checks the complete motion series for shifts inconsistent with robust local and global medians. Suspect fits are treated as failures and retried from interpolated motion estimates; residual failures are interpolated before reconstruction.

Input may be one multi-frame grayscale TIFF or an ordered list of single-frame grayscale images. Common raster formats readable by OpenCV (such as PNG, JPEG and BMP) and single-frame TIFFs are accepted in a list; every image must have the same dimensions. At least two frames are required. The command-line order is the temporal order used for registration and the TYX export.

Multi-frame TIFF movies are read lazily: the reader memory-maps compatible TIFF layouts, or decodes one page at a time when mapping is unavailable. Flatfield correction and ROI cropping are evaluated per frame, so they do not expand the full movie into a second in-memory array. The reader keeps only a small frame cache for adjacent registration and closes TIFF handles when the process exits. Ordered lists of separate image files are still combined in memory.

`--range START,STOP` selects a frame interval before registration. `START` is inclusive and `STOP` is exclusive, following Python slicing; indexing follows the ordered input, including across numbered TIFF sidecars. For example, `--range 500,900` processes source frames 500 through 899. The selected range and original frame count are recorded in the report.

## Optional preprocessing

`--noise NOISE.tif --flatfield FLATFIELD.tif` applies the correction before registration and reconstruction:

```text
(image - noise) / (flatfield - noise) * mean(flatfield - noise)
```

Both calibration inputs must be single-plane grayscale TIFFs. They must match the source frame dimensions, except that an exact isotropic integer-factor larger calibration is area-downsampled (for example, 2048×2048 to 1024×1024); the operation is logged. Prefer an already matching calibration when available. Invalid or non-positive flatfield-minus-noise pixels are set to zero in corrected frames and counted in the report. `--roi TOPLEFT_Y0,TOPLEFT_X0,H,W` (commas or four separate integers) then crops the corrected movie in source-image pixel coordinates. The ROI is bounds-checked against the original frame dimensions, and physical pixel calibration is retained.

Example for the raw test2 movie:

```powershell
python 07_experiment_notebook/tools/scanning_replay/stitch_continuous_scan.py `
  E:\test2\test2_MMStack_Pos0.ome.tif `
  --noise E:\noise\MED_frames_1024.tif `
  --flatfield E:\test2\MED_test2_MMStack_Pos0.ome.tif `
  --roi 20,20,480,980
```

### Derived intensity-gated median flat field

`--gated-flatfield` replaces the loaded calibration with a flat field **derived from the scan itself**: the temporal median over the frames that pass an intensity gate. It is mutually exclusive with `--flatfield`; `--noise` then supplies the dark level, and omitting `--noise` makes the correction a pure gain normalization (zero dark).

| Option | Default | Meaning |
| --- | ---: | --- |
| `--gated-flatfield-gate-percentile` | 50 | gate threshold as this percentile of the candidate frames' mean intensities; frames at or above it are accepted |
| `--gated-flatfield-threshold` | none | explicit absolute gate threshold in raw DN, overriding the percentile |
| `--gated-flatfield-max-frames` | 200 | maximum accepted frames retained for the median, sampled evenly across the accepted set |
| `--gated-flatfield-min-accepted` | 16 | accepted frames required before a field is fit; below it the run fails rather than fitting from too few frames |

The gate is the deliberate part: only frames whose mean intensity reaches the threshold carry usable illumination, so dim frames never enter the median. The median is taken over the full camera frame in camera coordinates, before `--roi` cropping, and the fitted field is written to `gated_flatfield.tif` beside the other outputs, with the gate statistics in `registration_report.json` under `preprocessing.flatfield_correction.gated_flatfield`. Because the specimen translates during a continuous scan, the moving sample averages out of the temporal median and the static illumination pattern remains — this is an empirical illumination normalization, not a uniform-field calibration, and the report says so.

```powershell
python 07_experiment_notebook/tools/scanning_replay/stitch_continuous_scan.py `
  E:\scan_test_2610\2xbin_2000_1900occupied\4mm_x800_w600_xy_speed_10_100x_20ms_100nm_ceacam1_561_MMStack_Pos0.ome.tif `
  --range 200,1950 --roi 50,50,900,900 --reconstruction-mode slit `
  --noise E:\scan_test_2610\2xbin_darkframe\MED_200_rolling.ome.tif `
  --gated-flatfield --skip-empirical-lsf `
  --output-dir 08_session_logs\20261019T_gated_flatfield_2xbin2000\stitch
```

## Placement sign (fixed 2026-10-20)

The per-pair steps this tool measures are the **content** displacement, which is
what --scan-direction and the direction checks compare against. The panorama
origin is therefore -cumsum(steps): placing a frame at +cumsum(steps) adds the
motion to content that has already moved and doubles every apparent translation.
The doubled form is easy to miss on textured data because the panorama still looks
continuous, but on a sparse specimen it re-draws each object every 2 x advance
pixels instead of collapsing it. Check a reconstruction on a sparse sample by
confirming that a fixed object appears **once**, not once per two frames.

## Dataset summary and takeaways

Runs were performed on 2026-10-13 using RTASPT's venv. Both supplied ImageJ TIFFs contain 200 float32 grayscale frames at 0.13 µm/px and 100.025 ms/frame. The registration runs used translation-only ECC, neg-x direction, and a 5 px cross-track rejection tolerance.

| Dataset | Frame size (Y × X) | Approx. field width | Median ECC advance | Pair fits |
| --- | ---: | ---: | ---: | ---: |
| `med_scan_blurred_ test2_MMStack_Pos0.ome-1.tif` | 513 × 593 px | 77.1 µm | 63.6 px / 8.27 µm | 198 fit, 1 interpolated |
| `med_scan_full_width_test2_MMStack_Pos0.ome-1.tif` | 499 × 991 px | 128.8 µm | 60.1 px / 7.81 µm | 194 fit, 5 interpolated |

At the measured median advance, the full-width field spans about 16.5 frame advances; the blurred field spans about 9.3. This is consistent with a feature remaining in the full-width field for roughly 13 frames, depending on its position and the local step size. The exposure-scaled uniform-motion estimate is 8.27 µm for the blurred run and 7.81 µm for the full-width run, close to the observed 8 µm motion-blur scale. The empirical edge profile has about 17 µm of 99% support but a 0.39 µm FWHM; treat it as a broad-tailed effective reconstruction profile, not as an independent estimate of pure stage blur.

The opt-in registered TYX exports were read back as TYX series with zero-filled unobserved pixels: 200 × 771 × 12,909 px for the blurred dataset and 200 × 811 × 12,622 px for the full-width dataset. These retain one registered source frame per timepoint rather than averaging temporal samples. The blurred slit run's coverage diagnostic still reports 2,544 internal gap pixels across 16 rows, so some seam behavior remains to investigate.

The raw full-resolution movie (`test2_MMStack_Pos0.ome.tif`) was also run with flatfield correction using its matching 1024×1024 noise map and flatfield, followed by ROI `20,20,480,980`. This produced a 200×480×980 corrected input; ECC fitted 193 pairs and interpolated 6, with median X advance 60.80 px (7.90 µm). Its OME-XML has no top-level `TimeIncrement`, but the per-plane `DeltaT` values advance by 100 ms. After adding per-plane timing resolution, the raw movie produced a 61.27 px (7.97 µm) exposure-scaled motion LSF and `panorama_deconvolved.tif`. Results from the slit run and overlap/deconvolution rerun were written to temporary folders `test2_flatfield_roi_1024noise` and `test2_flatfield_roi_overlap_deconv` during this session.

## Reconstruction modes

- `--reconstruction-mode overlap` places complete registered frames on a common canvas and feather blends overlaps.
- `--reconstruction-mode slit` requires ECC. It makes a centered strip per frame, perpendicular to the median scan vector, with boundaries halfway between adjacent registered frame centers. Fractional widths are preserved with pixel-cell coverage weights; placements use the full cumulative 2D registered translations, including interpolated shifts for failed fits. This keeps the strips minimally wide while matching adjacent projected boundaries. `slit_tile_rois.csv` records each source frame and its projected slit interval; `slit_coverage.tif` and the report summarize coverage.

The expected direction defaults to `--scan-direction neg-x`; accepted values are `pos-x`, `neg-x`, `pos-y` and `neg-y`. `--scan-dir auto` or `--scan-direction auto` infers the dominant axis and sign from the median adjacent-frame translations across the first 10 frames, then uses that direction for course filtering and reconstruction. The resolved direction and inference measurements are recorded in `registration_report.json`. `--straightline-tolerance-px` sets the maximum cross-track residual. A sequence-wide consistency pass compares signed along-track and cross-track motion against both a rolling median (`--global-consistency-window`, default 31 pairs) and the overall median. Its robust MAD limits are scaled by `--global-consistency-sigma` (default 6) with a 5 px minimum (`--global-consistency-min-px`). It also rejects forward steps smaller than half the sequence median by default (`--global-min-advance-fraction 0.5`), addressing high-correlation identity fits in a scan expected to move at near-constant speed. Set this fraction to `0` to disable the lower-advance check. Rejected shifts are retried where possible and otherwise interpolated. Thresholds and rejection counts are written to the report, and individual reasons appear in `pairwise_registration.csv`.

Translation-only ECC is bounded to 250 iterations per pair by default, with a convergence epsilon of `1e-5`. Change these with `--ecc-max-iterations` and `--ecc-epsilon`. A nonconvergent pair is logged, retried with a translation seed interpolated from neighboring estimates, then filled by interpolation if the retry also fails. This keeps isolated low-information frames from holding a long scan on OpenCV's former 5000-iteration limit.

An experimental coarse-to-fine fit is available with `--ecc-prior-downsample 8`: it averages pixels into a coarser image with area resampling, fits a translation there, then uses that transform to seed the usual `--downsample 2` refinement. It is disabled by default (`--ecc-prior-downsample 0`). For an explicit scan direction, only the configured along-track component is taken from the coarse fit; the cross-track seed stays anchored to the preceding estimate. On the full 2,000-frame `2200_2` range, however, enabling this prior degraded the result: median advance fell to 3.11 px, 465 pairs were interpolated, and slit coverage had 102,883 internal gaps. Single-scale ECC on the same range measured 6.39 px median advance, interpolated 13 pairs, and had 2,366 internal gaps. The coarse prior remains opt-in; if OpenCV cannot converge at the coarse scale it falls back to the direct fit.

The stage provides an external displacement reference for the 2,000-frame `2200_2` and `2200_3` scans: 2 mm total travel is approximately 1 µm per frame interval, or 7.69 px per interval at 0.13 µm/px (using 1,999 intervals changes the target by less than 0.1%). The full-range single-scale `2200_2` run measured 6.39 px (0.83 µm), about 17% below that reference; the `2200_3` report measured 1.92 px (0.25 µm) after including interpolated near-zero shifts. Among accepted fits, its median was 3.10 px (0.40 µm). The bright-landmark intervals provide a stronger displacement reference: `2200_2` fits scoring at least 0.90 had median -7.83 px/frame (183 pairs), while `2200_3` had +7.72 px/frame (149 pairs). These are both close to the expected magnitude and confirm that weak-image ECC fits bias the overall medians downward.

`--failed-pair-policy` decides what an unresolved pair contributes, and the default `auto` composes the two pieces of evidence that matter:

- **A zero-shift fit that is excellent makes a pair stationary** (advance 0, `motion_source=interpolated`, marked invalid). A moving stage cannot manufacture an exact zero-shift match, so this is the test that separates "the stage stopped" from "the frame is dark". The recorded post-adjustment broom has 30 and 45 such tail pairs; the historical constant reference gave them 8.07/8.15 px each and fabricated roughly 300 and 400 px of travel.
- **Otherwise the high-intensity motion reference fills the pair** — a single median vector from directional ECC fits at or above `--ecc-anchor-score` (default 0.90), with interpolation when no reference is available. This is the right choice on a dark continuous scan with sparse bright landmarks: on frames 200-600 of `2xbin_2000_1900occupied` the reference gives a 7.80 px median advance (1.4 % from the 7.69 px stage reference), while interpolating only between accepted fits gives 7.14 px (7.1 % low, because the weak-image fits themselves are biased low).

`stationary-aware` keeps the stationarity test but always interpolates the rest; `interpolate` is the historical interpolation-only behavior; `constant` is the historical constant reference for every failed pair, including after a stage stop. Check `pairwise_registration.csv`: `motion_source=high_intensity_reference` rows are not measurements, so a run that used them must not report its advance or scale as image-derived. The report records the policy, the anchor vector, the number of qualifying bright-feature fits, and how many pair shifts used it.

### Constant-speed motion prior

A constant-speed scan has a constant along-track advance, so on a weak dark movie the per-pair image fits are the noisy part, not the motion. `--motion-prior-px-per-frame` (or `--motion-prior-um-per-second`, converted with the resolved frame interval and OME pixel size) replaces the **along-track** component of **every** pair with one constant, while each pair keeps its own **cross-track** component, because the scan line's small angle to the camera axis is a real measured rotation. Give the magnitude only; the resolved scan direction sets the sign.

This is deliberately not an image measurement, and it exists because mixing two regimes is worse than either alone: weak-content ECC fits under-read the advance (on `2xbin_2000_1900occupied`, bands scoring 0.10-0.23 read 4.8-6.0 px/frame while bands scoring 0.77-0.98 read 7.9-8.0 px/frame), so a run that fills only the *failed* pairs with a constant steps the local scale at every block boundary. One prior for all pairs removes those steps, gives uniform slit widths and therefore a gapless strip, and leaves the reported advance and scale explicitly model-derived.

`pairwise_registration.csv` still records every pair's measured ECC translation and score, so the prior can be checked against the fits; rows carry `motion_source=stage_prior`. The report's `motion_prior` block records the value, its magnitude source, the velocity when given, and the provenance statement.

```powershell
# Constant stage speed recorded for the scan; frame interval and pixel size come from the metadata.
python 07_experiment_notebook/tools/scanning_replay/stitch_continuous_scan.py `
  E:\scan_test_2610\2xbin_2000_1900occupied\4mm_x800_w600_xy_speed_10_100x_20ms_100nm_ceacam1_561_MMStack_Pos0.ome.tif `
  --range 200,1950 --roi 50,50,900,900 --reconstruction-mode slit --failed-pair-policy interpolate `
  --noise E:\scan_test_2610\2xbin_darkframe\MED_200_rolling.ome.tif `
  --gated-flatfield --motion-prior-um-per-second 50 --skip-empirical-lsf
```

## Registered temporal stack

`--export-tyx` additionally writes `panorama_tyx.tif`. Every acquired frame remains one T plane and is placed on the same panoramic YX canvas using the full cumulative 2D registration transforms. This makes frame-to-frame feature persistence visible in a common sample-coordinate view; it does not average or blend timepoints. Pixels outside each frame's field of view are zero. The output is streamed as compressed BigTIFF to avoid holding the full TYX array in memory. The registration report records the output shape and metadata.

## Empirical LSF output

`panorama_scan_aligned.tif` is the selected reconstruction rotated so the measured scan course is horizontal; in slit mode it is therefore the straightened slit panorama. Deconvolution uses this same image. For empirical edge-LSF fitting in slit mode, the script can separately use a full-frame overlap reference to avoid slit-boundary seams, rotates it the same way, finds sufficiently strong edge gradients, and combines their profiles into a robust normalized 1D LSF. Pass `--skip-empirical-lsf` to omit that reference and edge-profile estimation when reconstruction speed matters more than that diagnostic. The report includes assembly, warp/blend, and overlap-reference timing.

Slit tile assembly bounds each warp to the destination region touched by that tile and crops the source mask to the narrow slit support before warping, rather than warping full frames onto the entire panorama canvas.

TIFF image outputs use ImageJ-compatible metadata following RTASPT's processed-stack writer: `unit=um`, X/Y resolution in pixels per micrometer when calibration is available, and `finterval` when the input frame interval is known. This applies to the panorama, scan-aligned panorama, coverage map, deconvolution, in-progress checkpoint and optional TYX stack. A missing input pixel calibration is not guessed; output resolution tags are omitted in that case. Panorama and rotated panorama outputs retain the input X/Y pixel-size values.

`--exposure-ms` defaults to the known 100 ms exposure. `--expected-lsf-um` defaults to 8 µm and sizes the empirical profile window; it does not force either result to that value. Pixel size and frame interval are read from OME metadata or ImageJ's `unit`, `finterval`, and resolution tags. If top-level timing is absent, the frame interval is inferred from consecutive OME per-plane `DeltaT` timestamps; unitless intervals above 10 are treated as milliseconds, matching Micro-Manager timing metadata handling in RTASPT.

- `lsf_estimate.csv` contains a uniform-motion kernel integrated over pixel cells. Its length is estimated from ECC frame advance × exposure / frame interval. This is the motion model intended as a starting kernel for deconvolution; it assumes approximately constant stage speed during exposure.
- `empirical_edge_lsf.csv` contains a scan-aligned, edge-gradient estimate from the full-frame overlap reference, avoiding slit-tile seams. It includes optical edge blur, motion blur and reconstruction interpolation, so it is a diagnostic effective LSF rather than a pure motion kernel. A high profile-window edge mass indicates truncation.

Pass `--deconvolve` to apply an optional, regularized Fourier inverse along the aligned scan axis. It uses the exposure-scaled uniform-motion kernel in `lsf_estimate.csv` and writes a separate floating-point `panorama_deconvolved.tif`; the aligned input remains available for comparison. The default `--deconvolution-regularization 0.01` stabilizes frequencies where the motion kernel has little response. Larger values suppress noise more strongly. Deconvolution can amplify noise or produce ringing, and is unavailable when neither top-level nor per-plane frame timing is present.

The report compares the empirical edge-derived width with the exposure-scaled motion estimate. The empirical profile is not constrained to match the approximate 8 µm observation.

Example using RTASPT's environment:

```powershell
.\03_external\Realtime-Anisotropy-SPT-Analysis\.venv\Scripts\python.exe `
  04_code\sample_search\stitch_continuous_scan.py `
  --method ecc --scan-direction neg-x --reconstruction-mode slit --export-tyx
```

The default input is the test2 ImageJ TIFF. `--output-dir` selects the output folder. In-progress `panorama_ipr.tif` writes are disabled by default; use `--ipr-every 10` to overwrite the checkpoint every 10 frames. `--method pcc` selects translation-only phase cross-correlation for overlap reconstruction; slit mode is ECC-based.

