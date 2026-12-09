"""Translation-stitch a continuous stage scan or an ordered grayscale image series.

The ECC fitting steps adapt RTASPT's ``processing._fit_ecc`` implementation
(OpenCV ``findTransformECC``); they are copied here to keep this experiment
self-contained and independent of RTASPT's internal Python API.
"""

from __future__ import annotations

import argparse
import atexit
import csv
import json
import logging
import math
import re
import time
from collections import OrderedDict
from pathlib import Path
from xml.etree import ElementTree

import cv2
import numpy as np
import tifffile
from tqdm.auto import tqdm


DEFAULT_MOVIE = Path(r"E:/test2/med_scan_blurred_ test2_MMStack_Pos0.ome-1.tif")
logger = logging.getLogger("continuous_stitch")


class TiffMovie:
    """Random-access TYX view over a single or split Micro-Manager TIFF movie."""

    def __init__(self, path: Path):
        self.path = path
        self.files = resolve_tiff_members(path)
        self._tifs = [tifffile.TiffFile(member) for member in self.files]
        self._tif = self._tifs[0]
        series = self._tif.series[0]
        self.axes = str(series.axes).upper()
        self.source_shape = tuple(int(value) for value in series.shape)
        self.dtype = np.dtype(series.dtype)
        if len(self.source_shape) < 2 or not self.axes.endswith("YX"):
            self.close()
            raise ValueError(f"Expected TIFF axes ending in YX; got {self.axes}{self.source_shape}")
        leading_axes = self.axes[:-2]
        leading_shape = self.source_shape[:-2]
        time_positions = [i for i, axis in enumerate(leading_axes) if axis in "TI"]
        if len(time_positions) > 1:
            self.close()
            raise ValueError(f"Expected one time axis in grayscale TIFF; got {self.axes}{self.source_shape}")
        self.time_position = time_positions[0] if time_positions else None
        for i, size in enumerate(leading_shape):
            if i != self.time_position and size != 1:
                self.close()
                raise ValueError(f"Expected singleton non-time axes in grayscale TIFF; got {self.axes}{self.source_shape}")
        declared_frames = 1 if self.time_position is None else leading_shape[self.time_position]
        self._mapped: list[np.ndarray | None] = []
        self._frame_counts: list[int] = []
        for member, handle in zip(self.files, self._tifs):
            member_series = handle.series[0]
            if (str(member_series.axes).upper() != self.axes
                    or tuple(int(value) for value in member_series.shape) != self.source_shape):
                self.close()
                raise ValueError(f"Split TIFF member {member} has axes/shape that differ from {path}")
            try:
                mapped = tifffile.memmap(member, mode="r")
                frame_count = declared_frames
            except (ValueError, OSError):
                mapped = None
                page_count = len(handle.pages)
                frame_count = min(declared_frames, page_count)
                if frame_count < declared_frames:
                    logger.warning("TIFF member %s contains %d frame pages, below its declared %d; "
                                   "remaining frames are expected in numbered sibling files",
                                   member, frame_count, declared_frames)
            self._mapped.append(mapped)
            self._frame_counts.append(frame_count)
            mode = "memory-mapped" if mapped is not None else "streamed page reads"
            logger.info("TIFF member read mode: %s (%d frames): %s", mode, frame_count, member)
        self._file_offsets = np.cumsum([0, *self._frame_counts[:-1]]).tolist()
        self.frame_count = sum(self._frame_counts)
        self.shape = (self.frame_count, *self.source_shape[-2:])
        if len(self.files) > 1:
            logger.info("Resolved %d TIFF members as one ordered movie (%d frames total)",
                        len(self.files), self.frame_count)
        self._cache: OrderedDict[int, np.ndarray] = OrderedDict()
        atexit.register(self.close)

    def __len__(self) -> int:
        return self.frame_count

    def __getitem__(self, index: int) -> np.ndarray:
        if isinstance(index, slice):
            return np.stack([self[i] for i in range(*index.indices(self.frame_count))])
        if index < 0:
            index += self.frame_count
        if index < 0 or index >= self.frame_count:
            raise IndexError(index)
        cached = self._cache.get(index)
        if cached is not None:
            self._cache.move_to_end(index)
            return cached
        member_index = max(i for i, offset in enumerate(self._file_offsets) if offset <= index)
        local_index = index - self._file_offsets[member_index]
        mapped = self._mapped[member_index]
        if mapped is not None:
            if self.time_position is None:
                selector = tuple(0 for _ in self.source_shape[:-2]) + (slice(None), slice(None))
            else:
                selector = tuple(local_index if i == self.time_position else 0
                                 for i in range(len(self.source_shape) - 2)) + (slice(None), slice(None))
            frame = np.asarray(mapped[selector])
        else:
            frame = np.asarray(self._tifs[member_index].pages[local_index].asarray())
            while frame.ndim > 2 and frame.shape[0] == 1:
                frame = frame[0]
        if frame.shape != self.shape[-2:]:
            raise ValueError(f"TIFF frame {index} has shape {frame.shape}, expected {self.shape[-2:]}")
        self._cache[index] = frame
        if len(self._cache) > 2:
            self._cache.popitem(last=False)
        return frame

    def close(self) -> None:
        getattr(self, "_cache", {}).clear()
        for mapped in getattr(self, "_mapped", []):
            if mapped is None:
                continue
            mmap_handle = getattr(mapped, "_mmap", None)
            if mmap_handle is not None and not mmap_handle.closed:
                mmap_handle.close()
        self._mapped = []
        for handle in getattr(self, "_tifs", []):
            handle.close()
        self._tifs = []
        self._tif = None


def resolve_tiff_members(path: Path) -> list[Path]:
    """Find ordered ``_1``, ``_2`` Micro-Manager TIFF sidecars for a movie."""
    match = re.fullmatch(r"(?P<stem>.+?)\.(?P<ext>(?:ome\.)?tiff?)", path.name, re.IGNORECASE)
    if match is None:
        return [path]
    stem, extension = match.group("stem"), match.group("ext")
    sidecar = re.fullmatch(r"(?P<base>.+)_(?P<index>\d+)", stem)
    if sidecar:
        base_candidate = path.with_name(f"{sidecar.group('base')}.{extension}")
        if base_candidate.exists():
            stem = sidecar.group("base")
    pattern = re.compile(rf"^{re.escape(stem)}(?:_(?P<index>\d+))?\.{re.escape(extension)}$", re.IGNORECASE)
    members: list[tuple[int, Path]] = []
    for sibling in path.parent.iterdir():
        found = pattern.fullmatch(sibling.name)
        if found and sibling.is_file():
            number = found.group("index")
            members.append((-1 if number is None else int(number), sibling))
    ordered = [member for _, member in sorted(members, key=lambda item: item[0])]
    return ordered if path in ordered else [path]


def ome_plane_interval_seconds(ome_xml: str | None) -> float | None:
    """Infer frame timing from OME per-plane DeltaT stamps.

    Micro-Manager writes DeltaT in milliseconds, although OME readers may
    encounter the same values as seconds when the unit is omitted. Follow
    RTASPT's magnitude heuristic for unitless timestamps: intervals >10 are
    milliseconds; smaller values are interpreted as seconds.
    """
    if not ome_xml:
        return None
    try:
        root = ElementTree.fromstring(ome_xml)
    except ElementTree.ParseError:
        logger.warning("Could not parse OME-XML plane timestamps")
        return None
    first_by_t: dict[int, tuple[float, str | None]] = {}
    for plane in root.findall(".//{*}Plane"):
        t_value, delta_t = plane.get("TheT"), plane.get("DeltaT")
        if t_value is None or delta_t is None:
            continue
        try:
            time_index, stamp = int(t_value), float(delta_t)
        except ValueError:
            continue
        unit = plane.get("DeltaTUnit")
        current = first_by_t.get(time_index)
        if current is None or stamp < current[0]:
            first_by_t[time_index] = (stamp, unit)
    ordered = [first_by_t[index] for index in sorted(first_by_t)]
    if len(ordered) < 2:
        return None
    intervals: list[float] = []
    for (earlier, unit_a), (later, unit_b) in zip(ordered, ordered[1:]):
        unit = unit_a or unit_b
        gap = later - earlier
        if unit:
            scales = {"s": 1.0, "ms": 1e-3, "us": 1e-6, "µs": 1e-6,
                      "ns": 1e-9, "min": 60.0}
            if unit not in scales:
                logger.warning("Unsupported OME Plane DeltaTUnit %r", unit)
                return None
            gap *= scales[unit]
        elif gap > 10.0:
            # Micro-Manager stores these timestamps in milliseconds without
            # declaring DeltaTUnit; this follows RTASPT's OME fallback.
            gap /= 1000.0
        if not math.isfinite(gap) or gap <= 0:
            return None
        intervals.append(gap)
    return float(np.median(intervals)) if intervals else None


def ecc_neighbor(
    reference: np.ndarray,
    moving: np.ndarray,
    downsample: int,
    initial_matrix: np.ndarray | None = None,
    max_iterations: int = 250,
    epsilon: float = 1e-5,
) -> tuple[float, np.ndarray]:
    """Return RTASPT-style translation-only ECC score and inverse-map matrix."""
    ref = np.asarray(reference, dtype=np.float32)
    mov = np.asarray(moving, dtype=np.float32)
    matrix = np.eye(2, 3, dtype=np.float32) if initial_matrix is None else initial_matrix.astype(np.float32).copy()
    sx = sy = 1.0
    if downsample > 1:
        size = (max(16, ref.shape[1] // downsample), max(16, ref.shape[0] // downsample))
        sx, sy = ref.shape[1] / size[0], ref.shape[0] / size[1]
        ref = cv2.resize(ref, size, interpolation=cv2.INTER_AREA)
        mov = cv2.resize(mov, size, interpolation=cv2.INTER_AREA)
        matrix[0, 2] /= sx
        matrix[1, 2] /= sy
    criteria = (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, max_iterations, epsilon)
    score, matrix = cv2.findTransformECC(
        ref, mov, matrix, cv2.MOTION_TRANSLATION, criteria, None, 1
    )
    matrix[0, 2] *= sx
    matrix[1, 2] *= sy
    return float(score), matrix


def ecc_coarse_to_fine_neighbor(
    reference: np.ndarray,
    moving: np.ndarray,
    downsample: int,
    prior_downsample: int,
    initial_matrix: np.ndarray | None = None,
    scan_axis: int | None = None,
    max_iterations: int = 250,
    epsilon: float = 1e-5,
) -> tuple[float, np.ndarray]:
    """Use a pixel-binned ECC fit to seed the normal-resolution ECC refinement.

    Area downsampling averages neighboring pixels, which can make translation
    estimates less sensitive to individual dim pixels and shot noise. The
    returned transform remains in full-resolution coordinates.
    """
    if prior_downsample <= downsample:
        return ecc_neighbor(reference, moving, downsample, initial_matrix,
                            max_iterations, epsilon)
    try:
        prior_score, prior_matrix = ecc_neighbor(
            reference, moving, prior_downsample, initial_matrix,
            max(50, max_iterations // 2), epsilon,
        )
        if scan_axis in (0, 1):
            # The coarse image improves along-track signal averaging, but can
            # produce noisy cross-track fits in a dim, nearly straight scan.
            # Keep that component anchored to the existing motion seed.
            cross_axis = 1 - scan_axis
            seed = (np.eye(2, 3, dtype=np.float32) if initial_matrix is None
                    else initial_matrix.astype(np.float32, copy=True))
            prior_matrix[cross_axis, 2] = seed[cross_axis, 2]
        score, matrix = ecc_neighbor(
            reference, moving, downsample, prior_matrix,
            max_iterations, epsilon,
        )
        logger.debug("Pixel-binned ECC prior: scale=%d score=%.6f shift=(%.2f, %.2f) px",
                     prior_downsample, prior_score,
                     float(prior_matrix[0, 2]), float(prior_matrix[1, 2]))
        return score, matrix
    except cv2.error as exc:
        # Coarse ECC may be underconstrained for exceptionally feature-poor
        # pairs. Preserve the previous behavior as a fallback for that pair.
        logger.debug("Pixel-binned ECC prior failed; using direct fit: %s", exc)
        return ecc_neighbor(reference, moving, downsample, initial_matrix,
                            max_iterations, epsilon)


def pcc_neighbor(
    reference: np.ndarray, moving: np.ndarray, downsample: int, upsample_factor: int
) -> tuple[float, float, float]:
    """Estimate translation with phase cross-correlation; return content dx, dy."""
    from skimage.registration import phase_cross_correlation

    ref = np.asarray(reference, dtype=np.float32)
    mov = np.asarray(moving, dtype=np.float32)
    if downsample > 1:
        size = (max(16, ref.shape[1] // downsample), max(16, ref.shape[0] // downsample))
        ref = cv2.resize(ref, size, interpolation=cv2.INTER_AREA)
        mov = cv2.resize(mov, size, interpolation=cv2.INTER_AREA)
        scale_x = reference.shape[1] / size[0]
        scale_y = reference.shape[0] / size[1]
    else:
        scale_x = scale_y = 1.0
    shift_yx, error, _ = phase_cross_correlation(
        ref, mov, upsample_factor=upsample_factor, normalization="phase"
    )
    # PCC reports the shift to apply to moving to align it to reference.
    dx = -float(shift_yx[1]) * scale_x
    dy = -float(shift_yx[0]) * scale_y
    return dx, dy, float(error)


def load_movie(path: Path) -> tuple[TiffMovie, dict[str, object]]:
    logger.info("Opening movie: %s", path)
    movie = TiffMovie(path)
    try:
        tif = movie._tif
        metadata: dict[str, object] = {
            "shape": list(movie.shape), "dtype": str(movie.dtype),
            "source_files": [str(member) for member in movie.files],
        }
        ome = tif.ome_metadata or ""
        # OME physical pixel size is optional and may be absent or non-square.
        import re

        unit_to_um = {"µm": 1.0, "um": 1.0, "nm": 1e-3, "mm": 1e3, "m": 1e6}
        for axis in ("X", "Y"):
            match = re.search(rf'PhysicalSize{axis}="([0-9.eE+-]+)"', ome)
            unit = re.search(rf'PhysicalSize{axis}Unit="([^"]+)"', ome)
            if match:
                unit_name = unit.group(1) if unit else "µm"
                metadata[f"physical_size_{axis.lower()}_um"] = float(match.group(1)) * unit_to_um.get(unit_name, float("nan"))
                metadata[f"physical_size_{axis.lower()}_unit"] = unit_name
        time_increment = re.search(r'TimeIncrement="([0-9.eE+-]+)"', ome)
        time_unit = re.search(r'TimeIncrementUnit="([^"]+)"', ome)
        if time_increment:
            time_unit_name = time_unit.group(1) if time_unit else "s"
            unit_to_s = {"s": 1.0, "ms": 1e-3, "us": 1e-6, "µs": 1e-6, "ns": 1e-9}
            metadata["time_increment_s"] = float(time_increment.group(1)) * unit_to_s.get(time_unit_name, float("nan"))
            metadata["time_increment_unit"] = time_unit_name
            metadata["time_increment_source"] = "OME Pixels.TimeIncrement"
        # ImageJ TIFFs often keep physical units and frame interval in the
        # description while encoding pixel density in TIFF resolution tags.
        description = tif.pages[0].description or ""
        ij_unit_match = re.search(r"(?m)^unit=([^\r\n]+)", description)
        ij_period_match = re.search(r"(?m)^finterval=([0-9.eE+-]+)", description)
        if ij_unit_match:
            ij_unit = ij_unit_match.group(1).strip().lower()
            ij_unit_to_um = {"micron": 1.0, "microns": 1.0, "um": 1.0,
                             "µm": 1.0, "nm": 1e-3, "mm": 1e3}
            metadata["imagej_unit"] = ij_unit
            for axis in ("X", "Y"):
                key = f"physical_size_{axis.lower()}_um"
                resolution_tag = tif.pages[0].tags.get(f"{axis}Resolution")
                if key not in metadata and resolution_tag and ij_unit in ij_unit_to_um:
                    numerator, denominator = resolution_tag.value
                    pixels_per_unit = float(numerator) / float(denominator)
                    if pixels_per_unit > 0:
                        metadata[key] = ij_unit_to_um[ij_unit] / pixels_per_unit
                        metadata[f"physical_size_{axis.lower()}_unit"] = ij_unit
            if "time_increment_s" not in metadata and ij_period_match:
                metadata["time_increment_s"] = float(ij_period_match.group(1))
                metadata["time_increment_unit"] = "s (ImageJ finterval)"
                metadata["time_increment_source"] = "ImageJ finterval"
        if "time_increment_s" not in metadata:
            plane_interval = ome_plane_interval_seconds(ome)
            if plane_interval is not None:
                metadata["time_increment_s"] = plane_interval
                metadata["time_increment_unit"] = "s (OME Plane DeltaT)"
                metadata["time_increment_source"] = "OME per-plane DeltaT timestamps"
        logger.info("Loaded movie: %d frames, %d x %d pixels, dtype=%s", *movie.shape, movie.dtype)
        logger.debug("Input metadata: %s", metadata)
        return movie, metadata
    except Exception:
        movie.close()
        raise


def load_image_series(paths: list[Path]) -> tuple[object, dict[str, object]]:
    """Load a movie TIFF or an ordered set of grayscale image files."""
    if len(paths) == 1 and paths[0].suffix.lower() in {".tif", ".tiff"}:
        movie, metadata = load_movie(paths[0])
    else:
        images: list[np.ndarray] = []
        metadata: dict[str, object] = {}
        expected_shape: tuple[int, int] | None = None
        for index, path in enumerate(paths):
            if path.suffix.lower() in {".tif", ".tiff"}:
                loaded, image_metadata = load_movie(path)
                if loaded.shape[0] != 1:
                    loaded.close()
                    raise ValueError(
                        f"When combining image files, each TIFF must contain one frame: {path} has {loaded.shape[0]}"
                    )
                image = np.array(loaded[0], copy=True)
                loaded.close()
            else:
                image = cv2.imread(str(path), cv2.IMREAD_UNCHANGED)
                if image is None:
                    raise ValueError(f"Could not read image input: {path}")
                if image.ndim != 2:
                    raise ValueError(f"Expected a grayscale image, got shape {image.shape} in {path}")
                image_metadata = {"shape": list(image.shape), "dtype": str(image.dtype)}
            if image.ndim != 2:
                raise ValueError(f"Expected a grayscale image, got shape {image.shape} in {path}")
            if expected_shape is None:
                expected_shape = image.shape
                metadata.update(image_metadata)
            elif image.shape != expected_shape:
                raise ValueError(
                    f"All image inputs must have the same dimensions; expected {expected_shape}, "
                    f"got {image.shape} in {path}"
                )
            images.append(image)
        movie = np.stack(images, axis=0)
        metadata["shape"] = list(movie.shape)
        metadata["dtype"] = str(movie.dtype)
        metadata["input_file_count"] = len(paths)
        metadata["source_files"] = [str(path) for path in paths]
    logger.info("Loaded image series: %d frames, %d x %d pixels, dtype=%s",
                *movie.shape, movie.dtype)
    return movie, metadata


def load_calibration_image(path: Path, name: str) -> np.ndarray:
    """Load a single-plane grayscale calibration TIFF as float32."""
    logger.info("Loading %s image: %s", name, path)
    image = tifffile.imread(path)
    if image.ndim != 2:
        raise ValueError(f"{name} calibration must be a single YX image; got shape {image.shape}")
    return np.asarray(image, dtype=np.float32)


class PreprocessedMovie:
    """Per-frame correction and ROI view that preserves lazy TIFF reads.

    Correction is enabled by ``denominator``, not by ``noise``: a derived flat
    field without a supplied dark level has a zero dark, so ``noise`` stays
    ``None`` while the gain normalization still applies.
    """

    def __init__(self, source, noise, denominator, valid_mask, normalization, roi,
                 subtract_noise=False):
        self.source = source
        self.noise = noise
        self.denominator = denominator
        self.valid_mask = valid_mask
        self.normalization = normalization
        self.subtract_noise = subtract_noise
        self.roi = roi
        height, width = source.shape[-2:]
        if roi is None:
            self.shape = (len(source), height, width)
        else:
            self.shape = (len(source), roi[2], roi[3])
        self.dtype = np.dtype(np.float32) if denominator is not None else np.dtype(source.dtype)

    def __len__(self):
        return len(self.source)

    def __getitem__(self, index):
        if isinstance(index, slice):
            return np.stack([self[i] for i in range(*index.indices(len(self)))])
        frame = self.source[index]
        if self.denominator is not None:
            corrected = np.zeros(frame.shape, dtype=np.float32)
            numerator = np.asarray(frame, dtype=np.float32)
            if self.subtract_noise and self.noise is not None:
                numerator = numerator - self.noise
            np.divide(numerator,
                      self.denominator, out=corrected, where=self.valid_mask)
            corrected *= self.normalization
            frame = corrected
        if self.roi is not None:
            y0, x0, height, width = self.roi
            frame = frame[y0:y0 + height, x0:x0 + width]
        return frame


class FrameRangeMovie:
    """Lazy zero-copy time selection with an inclusive start, exclusive stop."""

    def __init__(self, source, start: int, stop: int):
        self.source = source
        self.start = start
        self.stop = stop
        self.shape = (stop - start, *source.shape[1:])
        self.dtype = source.dtype

    def __len__(self):
        return self.stop - self.start

    def __getitem__(self, index):
        if isinstance(index, slice):
            return np.stack([self[i] for i in range(*index.indices(len(self)))])
        if index < 0:
            index += len(self)
        if index < 0 or index >= len(self):
            raise IndexError(index)
        return self.source[self.start + index]


def match_calibration_shape(image: np.ndarray, shape: tuple[int, int], name: str) -> np.ndarray:
    """Match calibration to data only for exact integer-factor downsampling."""
    if image.shape == shape:
        return image
    if (image.shape[0] % shape[0] == 0 and image.shape[1] % shape[1] == 0
            and image.shape[0] // shape[0] == image.shape[1] // shape[1]):
        factor = image.shape[0] // shape[0]
        if factor > 1:
            logger.warning("%s calibration %s is %d times larger than data %s; area-downsampling calibration",
                           name, image.shape, shape, factor)
            return cv2.resize(image, (shape[1], shape[0]), interpolation=cv2.INTER_AREA)
    raise ValueError(f"{name} calibration shape {image.shape} does not match image shape {shape}; "
                     "only exact integer-factor isotropic downsampling is supported")


def find_brightest_slit_position(movie, scan_unit: np.ndarray, slit_width: int):
    """Choose a slit center from a rolling-median temporal intensity profile."""
    height, width = movie.shape[1:]
    yy, xx = np.mgrid[:height, :width]
    projection = (xx + 0.5) * scan_unit[0] + (yy + 0.5) * scan_unit[1]
    projection_min = float(projection.min())
    bins = np.floor(projection - projection_min).astype(np.int32)
    bin_count = int(bins.max()) + 1
    counts = np.bincount(bins.ravel(), minlength=bin_count)
    frame_profiles = np.empty((len(movie), bin_count), dtype=np.float32)
    for frame_index, frame in enumerate(movie):
        frame_profiles[frame_index] = (
            np.bincount(bins.ravel(), weights=np.asarray(frame, dtype=np.float32).ravel(),
                        minlength=bin_count) / counts
        )
    profile = np.median(frame_profiles, axis=0)
    window = min(max(1, int(slit_width)), bin_count)
    candidate_scores = np.median(
        np.lib.stride_tricks.sliding_window_view(profile, window), axis=1
    )
    first_center = projection_min + window / 2.0
    centers = first_center + np.arange(len(candidate_scores), dtype=np.float64)
    selected = int(np.argmax(candidate_scores))
    return float(centers[selected]), float(candidate_scores[selected]), profile, centers, candidate_scores


def _masked_temporal_median_stack(stack: np.ndarray, clip_level: float,
                                  row_block: int = 128) -> np.ndarray:
    """Per-pixel temporal median that ignores saturated samples.

    A clipped value is not a measurement: it is the sensor ceiling. Including it in a
    median pulls the flat field toward that ceiling wherever a bright specimen feature
    passed, and dividing by the inflated field leaves a shadow. Each pixel is therefore
    reduced over the frames where it is below ``clip_level``, falling back to the plain
    median only when too few samples survive.

    The reduction is done in row blocks so the sorted working copy stays small: a full
    (200, 1024, 1024) float32 sort would need another ~800 MB.
    """
    frames, height, width = stack.shape
    field = np.empty((height, width), dtype=np.float32)
    for row in range(0, height, row_block):
        block = np.array(stack[:, row:row + row_block, :], dtype=np.float32, copy=True)
        block[block >= float(clip_level)] = np.inf
        block.sort(axis=0)
        counts = np.isfinite(block).sum(axis=0)
        usable = np.maximum(counts, 1)
        index = np.clip((usable - 1) // 2, 0, frames - 1)
        picked = np.take_along_axis(block, index[None, :, :], axis=0)[0]
        # Pixels with no surviving sample fall back to the plain median of the block.
        empty = counts == 0
        if np.any(empty):
            plain = np.median(np.asarray(stack[:, row:row + row_block, :], dtype=np.float32), axis=0)
            picked = np.where(empty, plain, picked)
        field[row:row + row_block] = picked.astype(np.float32)
    return field


def _temporal_median_stack(stack: np.ndarray) -> np.ndarray:
    """Median over the leading axis using an in-place partition.

    ``np.median`` would copy the whole stack; partitioning the retained frames in
    place keeps a bounded stack the only large allocation.
    """
    count = int(stack.shape[0])
    if count < 1:
        raise ValueError("cannot take a temporal median of an empty frame stack")
    if count % 2:
        middle = count // 2
        stack.partition(middle, axis=0)
        return np.asarray(stack[middle], dtype=np.float32).copy()
    lower, upper = count // 2 - 1, count // 2
    stack.partition([lower, upper], axis=0)
    return (np.asarray(stack[lower], dtype=np.float32)
            + np.asarray(stack[upper], dtype=np.float32)) * np.float32(0.5)


def fit_intensity_gated_flatfield(
    movie,
    *,
    percentile: float = 50.0,
    upper_percentile: float | None = 95.0,
    threshold: float | None = None,
    upper_threshold: float | None = None,
    clip_level: float | None = 2047.0,
    max_clipped_fraction: float | None = 1e-4,
    max_frames: int = 200,
    min_accepted: int = 16,
) -> tuple[np.ndarray, dict[str, object]]:
    """Fit a flat field as the temporal median over intensity-gated scan frames.

    The gate works in **both directions**. A lower bound keeps dim frames out of the
    median, because they carry no usable illumination. An upper bound keeps the
    brightest frames out, and that bound matters as much: a bright specimen feature can
    saturate the sensor (2047 in the 11-bit readout), and a clipped patch is not a
    measurement, it is a plateau. Letting clipped frames into a temporal median puts
    that plateau into the flat field, and the resulting division leaves a broad shadow
    where the bright feature was.

    Two defences are applied: the frame-level gate drops frames whose mean lies above
    ``upper_percentile`` or whose clipped fraction exceeds ``max_clipped_fraction``,
    and the median itself ignores pixels at or above ``clip_level`` per pixel, so a
    single saturated column in a retained frame cannot bias its own flat-field value.

    The first pass measures every frame's mean intensity and clipped fraction and fixes
    the gate from either explicit thresholds or percentiles of those statistics; the
    second pass retains an evenly strided subset of the accepted frames and reduces it
    with a masked temporal median over the leading time axis.

    Because the specimen translates during a continuous scan, the moving sample
    averages out of that median and the static illumination pattern remains. It is
    an empirical illumination normalization rather than a uniform-field
    calibration, and the caller is given the gate statistics to report as such.
    """
    frames = len(movie)
    if frames < min_accepted:
        raise ValueError(f"need at least {min_accepted} frames to fit a gated flat field, have {frames}")
    shape = tuple(int(value) for value in movie.shape[1:])
    intensities = np.empty(frames, dtype=np.float64)
    clipped_fractions = np.zeros(frames, dtype=np.float64)
    for index in tqdm(range(frames), desc="Gated flat-field intensity pass", unit="frame"):
        plane = np.asarray(movie[index], dtype=np.float32)
        intensities[index] = float(np.mean(plane))
        if clip_level is not None:
            clipped_fractions[index] = float(np.mean(plane >= float(clip_level)))
    if threshold is None:
        gate_threshold = float(np.percentile(intensities, percentile))
        gate_source = f"percentile {percentile:g} of the {frames} candidate frame means"
        gate_percentile: float | None = float(percentile)
    else:
        gate_threshold = float(threshold)
        gate_source = "explicit absolute threshold"
        gate_percentile = None
    # Upper bound: the brightest frames are the ones whose clipped features would be
    # baked into the median as a plateau.
    upper_value: float | None = None
    upper_source: str | None = None
    if upper_threshold is not None:
        upper_value = float(upper_threshold)
        upper_source = "explicit upper mean-intensity threshold"
    elif upper_percentile is not None and 0.0 < float(upper_percentile) < 100.0:
        upper_value = float(np.percentile(intensities, float(upper_percentile)))
        upper_source = f"percentile {float(upper_percentile):g} of the candidate frame means"
    above_lower = intensities >= gate_threshold
    below_upper = np.ones(frames, dtype=bool) if upper_value is None else intensities <= upper_value
    clip_ok = (np.ones(frames, dtype=bool) if (clip_level is None or max_clipped_fraction is None)
               else clipped_fractions <= float(max_clipped_fraction))
    accepted = np.flatnonzero(above_lower & below_upper & clip_ok)
    if accepted.size < min_accepted:
        raise ValueError(
            f"only {accepted.size} of {frames} frames pass the two-sided gate "
            f"(mean >= {gate_threshold:.6g}"
            + (f", mean <= {upper_value:.6g}" if upper_value is not None else "")
            + (f", clipped fraction <= {float(max_clipped_fraction):g}" if clip_level is not None
               and max_clipped_fraction is not None else "")
            + f"); at least {min_accepted} are required to fit a flat field"
        )
    if accepted.size > max_frames:
        picks = np.linspace(0, accepted.size - 1, int(max_frames))
        retained = accepted[np.unique(np.round(picks).astype(np.int64))]
    else:
        retained = accepted
    logger.info("Gated flat field: %d/%d frames pass the gate (%s at %.6g); median over %d retained frames",
                int(accepted.size), frames, gate_source, gate_threshold, int(retained.size))
    stack = np.empty((int(retained.size), *shape), dtype=np.float32)
    for position, index in enumerate(tqdm(retained, desc="Gated flat-field fit", unit="frame")):
        stack[position] = movie[int(index)]
    if clip_level is not None:
        field = _masked_temporal_median_stack(stack, float(clip_level))
    else:
        field = _temporal_median_stack(stack)
    del stack
    accepted_intensities = intensities[accepted]
    info: dict[str, object] = {
        "mode": "intensity-gated temporal median, derived from the selected scan frames",
        "gate_statistic": "per-frame mean intensity over the full camera frame",
        "gate_source": gate_source,
        "gate_percentile": gate_percentile,
        "gate_threshold_mean_intensity_dn": gate_threshold,
        "gate_upper_mean_intensity_dn": upper_value,
        "gate_upper_source": upper_source,
        "clip_level_dn": (None if clip_level is None else float(clip_level)),
        "max_clipped_fraction": (None if (clip_level is None or max_clipped_fraction is None)
                                 else float(max_clipped_fraction)),
        "frames_excluded_below_lower": int((~above_lower).sum()),
        "frames_excluded_above_upper": int((~below_upper).sum()),
        "frames_excluded_by_clipping": int((~clip_ok).sum()),
        "clipped_fraction_of_candidates": _distribution(clipped_fractions * 100.0),
        "candidate_frames": frames,
        "accepted_frames": int(accepted.size),
        "accepted_fraction": float(accepted.size / frames),
        "accepted_first_last_indices": [int(accepted[0]), int(accepted[-1])],
        "retained_frames_for_median": int(retained.size),
        "min_accepted": int(min_accepted),
        "frame_mean_intensity_dn": _distribution(intensities),
        "accepted_frame_mean_intensity_dn": _distribution(accepted_intensities),
        "fitted_field_dn": _distribution(field),
        "caveat": ("The median is an empirical illumination estimate from a moving sample, not a blank "
                   "uniform-field acquisition; validate it against a uniform-field reference before "
                   "treating the correction as calibrated radiometry."),
    }
    return field, info


def _distribution(values: np.ndarray) -> dict[str, float]:
    """Small min/percentile summary used in reports."""
    array = np.asarray(values, dtype=np.float64)
    low, p10, median, p90, high = np.percentile(array, [0, 10, 50, 90, 100])
    return {"min": float(low), "p10": float(p10), "median": float(median),
            "p90": float(p90), "max": float(high)}


def preprocess_movie(
    movie,
    noise_path: Path | None,
    flatfield_path: Path | None,
    roi: tuple[int, int, int, int] | None,
    derived_flatfield: np.ndarray | None = None,
    derived_flatfield_info: dict[str, object] | None = None,
) -> tuple[np.ndarray, dict[str, object]]:
    """Apply optional noise division or flatfield correction, then crop.

    The flat field is either a loaded calibration (``--flatfield``) or a derived
    intensity-gated temporal median (``--gated-flatfield``); the two are mutually
    exclusive. A derived field works without ``--noise``, in which case the dark
    level is zero and the correction is a pure gain normalization.
    """
    info: dict[str, object] = {"flatfield_correction": "disabled", "roi_yxhw": None}
    original_shape = tuple(int(v) for v in movie.shape[1:])
    noise = denominator = valid = None
    normalization = None
    if derived_flatfield is not None:
        if flatfield_path is not None:
            raise ValueError("--flatfield and --gated-flatfield are mutually exclusive")
        flatfield = np.asarray(derived_flatfield, dtype=np.float32)
        if flatfield.shape != original_shape:
            raise ValueError(f"Derived flat field shape {flatfield.shape} does not match image shape {original_shape}")
        if noise_path is not None:
            noise = match_calibration_shape(load_calibration_image(noise_path, "Noise"), original_shape, "Noise")
        dark = np.zeros(original_shape, dtype=np.float32) if noise is None else noise
        denominator = flatfield - dark
        valid = np.isfinite(denominator) & (denominator > np.finfo(np.float32).eps)
        if not valid.any():
            raise ValueError("Derived flat field minus the dark level has no positive finite pixels")
        normalization = float(np.mean(denominator[valid], dtype=np.float64))
        logger.info("Applying derived gated flatfield correction: "
                    "(image - dark) / (gated median - dark) * %.6g; %d/%d calibration pixels valid",
                    normalization, int(valid.sum()), valid.size)
        info["flatfield_correction"] = {
            "formula": "(image - dark) / (flatfield - dark) * mean(flatfield - dark)",
            "dark_image": str(noise_path) if noise_path is not None else "zero (no --noise supplied)",
            "flatfield_source": "derived: intensity-gated temporal median of the selected scan frames",
            "gated_flatfield": derived_flatfield_info,
            "mean_flatfield_minus_dark": normalization,
            "valid_calibration_pixels": int(valid.sum()),
            "invalid_calibration_pixels_set_to_zero": int(valid.size - valid.sum()),
        }
    elif noise_path is not None:
        noise = match_calibration_shape(load_calibration_image(noise_path, "Noise"), original_shape, "Noise")
        if flatfield_path is None:
            denominator = noise
            valid = np.isfinite(denominator) & (denominator > np.finfo(np.float32).eps)
            if not valid.any():
                raise ValueError("Noise image has no positive finite pixels to divide by")
            normalization = 1.0
            logger.info("Applying noise-only correction: image / noise; %d/%d calibration pixels valid",
                        int(valid.sum()), valid.size)
            info["flatfield_correction"] = {
                "formula": "image / noise",
                "noise_image": str(noise_path),
                "invalid_calibration_pixels_set_to_zero": int(valid.size - valid.sum()),
                "calibration_resize": "area downsampling used only for exact isotropic integer-factor dimension mismatch",
            }
        else:
            flatfield = match_calibration_shape(load_calibration_image(flatfield_path, "Flatfield"), original_shape, "Flatfield")
            denominator = flatfield - noise
            valid = np.isfinite(denominator) & (denominator > np.finfo(np.float32).eps)
            if not valid.any():
                raise ValueError("Flatfield minus noise has no positive finite pixels")
            normalization = float(np.mean(denominator[valid], dtype=np.float64))
            logger.info("Applying flatfield correction: (image - noise) / (flatfield - noise) * %.6g; "
                        "%d/%d calibration pixels valid", normalization, int(valid.sum()), valid.size)
            info["flatfield_correction"] = {
                "formula": "(image - noise) / (flatfield - noise) * mean(flatfield - noise)",
                "noise_image": str(noise_path), "flatfield_image": str(flatfield_path),
                "mean_flatfield_minus_noise": normalization,
                "valid_calibration_pixels": int(valid.sum()),
                "invalid_calibration_pixels_set_to_zero": int(valid.size - valid.sum()),
                "calibration_resize": "area downsampling used only for exact isotropic integer-factor dimension mismatch",
            }
    if roi is not None:
        y0, x0, height, width = roi
        if min(y0, x0) < 0 or min(height, width) <= 0 or y0 + height > original_shape[0] or x0 + width > original_shape[1]:
            raise ValueError(f"ROI {roi} is outside image YX dimensions {original_shape}")
        logger.info("Applying ROI crop after correction: y=%d:%d, x=%d:%d (%d x %d)",
                    y0, y0 + height, x0, x0 + width, height, width)
        info["roi_yxhw"] = list(roi)
        info["roi_coordinate_origin_yx_px"] = [y0, x0]
    working = PreprocessedMovie(movie, noise, denominator, valid, normalization, roi,
                                subtract_noise=flatfield_path is not None or derived_flatfield is not None)
    info["output_shape_tyx"] = list(working.shape)
    return working, info


def parse_roi(values: list[str] | None) -> tuple[int, int, int, int] | None:
    if values is None:
        return None
    parts = [part.strip() for value in values for part in value.split(",") if part.strip()]
    if len(parts) != 4:
        raise ValueError("--roi expects four integers: top-left-y,top-left-x,height,width")
    try:
        return tuple(int(part) for part in parts)  # type: ignore[return-value]
    except ValueError as exc:
        raise ValueError("--roi values must be integers: top-left-y,top-left-x,height,width") from exc


def parse_frame_range(value: str | None) -> tuple[int, int] | None:
    if value is None:
        return None
    parts = [part.strip() for part in value.split(",")]
    if len(parts) != 2:
        raise ValueError("--range expects two integers: start,stop")
    try:
        start, stop = (int(part) for part in parts)
    except ValueError as exc:
        raise ValueError("--range expects two integers: start,stop") from exc
    if start < 0 or stop <= start:
        raise ValueError("--range requires 0 <= start < stop")
    return start, stop


def interpolate_failed_steps(steps: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Linearly interpolate failed ECC translations between successful pairs."""
    valid = np.isfinite(steps[:, 0]) & np.isfinite(steps[:, 1])
    indices = np.arange(len(steps))
    if not valid.any():
        raise RuntimeError("ECC failed for every adjacent frame pair; cannot infer scan motion")
    filled = steps.copy()
    for axis in range(2):
        filled[:, axis] = np.interp(indices, indices[valid], steps[valid, axis])
    return filled, valid


def infer_scan_direction(
    steps: np.ndarray,
    frame_count: int = 10,
    *,
    scores: np.ndarray | None = None,
    min_shift_px: float = 1.0,
    max_cross_ratio: float = 0.5,
) -> tuple[str, dict[str, object]]:
    """Infer the dominant signed scan axis from adjacent-frame translations.

    ``steps`` are the measured content displacements, so a positive ``dx`` means the
    field translates in +x and the direction token is ``pos-x``.

    Sampling is spread over the **whole** run rather than taken from the first few
    frames. On dim or static-dominated recordings the opening pairs measure ~0 (a
    dim frame correlates at zero shift with a low peak), so a first-frames sample
    either fails or locks onto the wrong axis. Pairs are also filtered by the
    registration score when one is supplied: a pair that measured nothing is not
    evidence of no motion.
    """
    data = np.asarray(steps, dtype=np.float64)
    if data.ndim != 2 or data.shape[1] < 2:
        raise ValueError("indexed steps must be an (n, 2) array")
    valid = np.isfinite(data[:, 0]) & np.isfinite(data[:, 1])
    if scores is not None:
        score_array = np.asarray(scores, dtype=np.float64)
        if score_array.shape[0] == data.shape[0]:
            finite_scores = score_array[np.isfinite(score_array) & valid]
            if finite_scores.size >= 3:
                floor = float(np.median(finite_scores))
                valid = valid & np.isfinite(score_array) & (score_array >= floor)
    indices = np.flatnonzero(valid)
    if indices.size < 3:
        raise ValueError(
            f"Cannot infer scan direction: only {indices.size} usable adjacent-frame translations. "
            "Check that the frames carry moving structure (a dark/fixed-pattern) and that the "
            "calibration inputs remove it; dim or static-dominated frames measure zero shift."
        )
    # Spread the sample across the run so a dim opening does not decide the axis.
    wanted = max(3, int(frame_count))
    if indices.size > wanted:
        picks = np.linspace(0, indices.size - 1, wanted).round().astype(int)
        indices = indices[np.unique(picks)]
    sample = data[indices]
    median_shift = np.median(sample, axis=0)
    median_axis_magnitudes = np.median(np.abs(sample), axis=0)
    axis = int(np.argmax(np.abs(median_shift)))
    cross_axis = 1 - axis
    sign = float(median_shift[axis])
    magnitude = abs(sign)
    if not np.isfinite(sign) or magnitude < float(min_shift_px):
        raise ValueError(
            "Cannot infer scan direction: median shift on the dominant axis is "
            f"{sign:.3f} px (need at least {min_shift_px:.1f}). The frames are either static "
            "or dominated by a fixed pattern; supply a dark reference or a background-free movie."
        )
    if abs(float(median_shift[cross_axis])) > float(max_cross_ratio) * magnitude:
        raise ValueError(
            "Cannot infer scan direction: the motion is not aligned with one axis "
            f"(median dx={median_shift[0]:.3f}, dy={median_shift[1]:.3f}); "
            "pass --scan-direction explicitly."
        )
    axis_name = "x" if axis == 0 else "y"
    direction = f"{'pos' if sign > 0 else 'neg'}-{axis_name}"
    details: dict[str, object] = {
        "method": "median adjacent-frame content translation, sampled across the run",
        "frames_used": int(indices.max() + 1) if indices.size else 0,
        "valid_pairs_used": int(len(sample)),
        "score_filtered": bool(scores is not None),
        "median_dx_px": float(median_shift[0]),
        "median_dy_px": float(median_shift[1]),
        "median_abs_dx_px": float(median_axis_magnitudes[0]),
        "median_abs_dy_px": float(median_axis_magnitudes[1]),
        "sample_range_pairs": [int(indices.min()), int(indices.max())] if indices.size else None,
    }
    return direction, details


def reject_off_course_steps(
    steps: np.ndarray, tolerance_px: float, scan_direction: str
) -> tuple[np.ndarray, list[str]]:
    """Reject reverse or cross-track outlier shifts relative to the dominant line."""
    filtered = steps.copy()
    reasons = [""] * len(steps)
    valid = np.isfinite(steps[:, 0]) & np.isfinite(steps[:, 1])
    axis, sign = (0, 1) if scan_direction.endswith("x") else (1, 1)
    if scan_direction.startswith("neg"):
        sign = -1
    forward = valid & (sign * steps[:, axis] > 0)
    if not forward.any():
        for i in np.flatnonzero(valid):
            filtered[i] = np.nan
            reasons[i] = f"not part of a {scan_direction} scan"
        return filtered, reasons

    primary = steps[:, axis]
    cross_axis = 1 - axis
    slopes = steps[forward, cross_axis] / primary[forward]
    course_slope = float(np.median(slopes))
    cross_track = steps[:, cross_axis] - course_slope * primary
    center = float(np.median(cross_track[forward]))
    for i in np.flatnonzero(valid):
        if sign * steps[i, axis] <= 0:
            filtered[i] = np.nan
            reasons[i] = f"opposite to configured {scan_direction} scan direction"
        elif abs(cross_track[i] - center) > tolerance_px:
            filtered[i] = np.nan
            reasons[i] = (
                f"off straight-line course: cross-track residual "
                f"{cross_track[i] - center:.2f}px exceeds {tolerance_px:.2f}px"
            )
    return filtered, reasons


def reject_global_step_outliers(
    steps: np.ndarray,
    scan_direction: str,
    window: int = 31,
    sigma: float = 6.0,
    minimum_deviation_px: float = 5.0,
    minimum_advance_fraction: float = 0.5,
) -> tuple[np.ndarray, list[str], dict[str, object]]:
    """Reject translations inconsistent with robust local and sequence-wide motion.

    Adjacent-frame registration can produce plausible-looking but incorrect fits,
    especially at the beginning of a scan. Compare each step against both a
    rolling median and the global median. Also reject near-zero advances below
    a fraction of the dominant positive scan step; low-texture ECC can converge
    to a high-correlation identity transform during a continuous scan.
    """
    filtered = steps.copy()
    reasons = [""] * len(steps)
    valid = np.isfinite(steps[:, 0]) & np.isfinite(steps[:, 1])
    indices = np.flatnonzero(valid)
    if len(indices) < 5:
        return filtered, reasons, {"valid_steps": int(len(indices)), "rejected": 0,
                                   "status": "insufficient_steps"}

    axis = 0 if scan_direction.endswith("x") else 1
    sign = -1.0 if scan_direction.startswith("neg") else 1.0
    primary = sign * steps[:, axis]
    cross = steps[:, 1 - axis]
    # Use signed along-track and cross-track components so the global check is
    # independent of minor scan-axis tilt.
    global_center = np.array([np.median(primary[valid]), np.median(cross[valid])])
    components = np.column_stack((primary, cross))
    half = max(2, int(window) // 2)
    local_center = np.full_like(components, np.nan, dtype=np.float64)
    for i in indices:
        neighborhood = indices[(indices >= i - half) & (indices <= i + half)]
        local_center[i] = np.median(components[neighborhood], axis=0)
    residual = components - local_center
    global_residual = components - global_center
    robust_scale = 1.4826 * np.median(np.abs(global_residual[valid]), axis=0)
    median_advance = float(np.median(np.abs(primary[valid])))
    thresholds = np.maximum(float(minimum_deviation_px), sigma * robust_scale)
    thresholds[0] = max(thresholds[0], 0.5 * median_advance)
    minimum_advance = max(0.0, float(minimum_advance_fraction)) * median_advance
    low_advance_rejected = 0

    for i in indices:
        if primary[i] < minimum_advance:
            filtered[i] = np.nan
            reasons[i] = (
                f"global motion outlier: forward advance {primary[i]:.2f}px is below "
                f"{minimum_advance:.2f}px ({minimum_advance_fraction:.2f} of median "
                f"{median_advance:.2f}px)"
            )
            low_advance_rejected += 1
            continue
        local_bad = np.abs(residual[i]) > thresholds
        global_bad = np.abs(global_residual[i]) > thresholds
        if np.any(local_bad | global_bad):
            filtered[i] = np.nan
            reasons[i] = (
                "global motion outlier: along-track residual "
                f"{global_residual[i, 0]:.2f}px (local {residual[i, 0]:.2f}px), "
                f"cross-track residual {global_residual[i, 1]:.2f}px "
                f"(local {residual[i, 1]:.2f}px); limits "
                f"{thresholds[0]:.2f}/{thresholds[1]:.2f}px"
            )
    info = {
        "valid_steps_before_filter": int(len(indices)),
        "rejected": int(sum(bool(reason) for reason in reasons)),
        "window_pairs": int(window), "sigma": float(sigma),
        "threshold_along_cross_px": [float(v) for v in thresholds],
        "global_median_along_cross_px": [float(v) for v in global_center],
        "median_forward_advance_px": median_advance,
        "minimum_forward_advance_px": minimum_advance,
        "minimum_advance_fraction": float(minimum_advance_fraction),
        "low_advance_rejected": low_advance_rejected,
        "status": "applied",
    }
    return filtered, reasons, info


def estimate_high_intensity_motion_reference(
    steps: np.ndarray,
    scores: list[float | None],
    scan_direction: str,
    minimum_score: float,
    minimum_pairs: int = 5,
) -> tuple[np.ndarray | None, dict[str, object]]:
    """Estimate scan motion from the strongest ECC fits, which usually track bright landmarks."""
    score_array = np.asarray([np.nan if value is None else float(value) for value in scores])
    valid = np.isfinite(steps[:, 0]) & np.isfinite(steps[:, 1]) & np.isfinite(score_array)
    axis = 0 if scan_direction.endswith("x") else 1
    sign = -1.0 if scan_direction.startswith("neg") else 1.0
    candidates = valid & (score_array >= minimum_score) & (sign * steps[:, axis] > 0)
    candidate_steps = steps[candidates]
    info: dict[str, object] = {
        "status": "unavailable", "minimum_ecc_score": float(minimum_score),
        "candidate_pairs": int(candidates.sum()), "anchor_pairs": 0,
        "minimum_pairs_required": int(minimum_pairs),
    }
    if len(candidate_steps) < minimum_pairs:
        info["reason"] = "too few directional high-score ECC fits"
        return None, info
    center = np.median(candidate_steps, axis=0)
    deviations = np.abs(candidate_steps - center)
    mad_scale = 1.4826 * np.median(deviations, axis=0)
    limits = np.maximum(1.0, 4.0 * mad_scale)
    inliers = np.all(deviations <= limits, axis=1)
    if int(inliers.sum()) < minimum_pairs:
        info["reason"] = "too few consistent high-score ECC fits"
        info["outlier_limits_xy_px"] = [float(value) for value in limits]
        return None, info
    reference = np.median(candidate_steps[inliers], axis=0)
    info.update({
        "status": "available", "anchor_pairs": int(inliers.sum()),
        "outlier_pairs": int(len(candidate_steps) - inliers.sum()),
        "motion_reference_dx_dy_px": [float(value) for value in reference],
        "outlier_limits_xy_px": [float(value) for value in limits],
    })
    return reference, info


def rotate_to_scan_axis(image: np.ndarray, dx: float, dy: float) -> tuple[np.ndarray, float]:
    """Rotate an image so the measured scan vector lies on the horizontal axis."""
    raw_angle_deg = math.degrees(math.atan2(dy, dx))
    # Scan orientation is an axis, so rotations differing by 180 degrees are
    # equivalent. Choose the representative nearest zero to preserve image up.
    angle_deg = (raw_angle_deg + 90.0) % 180.0 - 90.0
    height, width = image.shape
    center = (width / 2.0, height / 2.0)
    matrix = cv2.getRotationMatrix2D(center, angle_deg, 1.0)
    cos_a, sin_a = abs(matrix[0, 0]), abs(matrix[0, 1])
    out_width = int(math.ceil(width * cos_a + height * sin_a))
    out_height = int(math.ceil(height * cos_a + width * sin_a))
    matrix[0, 2] += out_width / 2.0 - center[0]
    matrix[1, 2] += out_height / 2.0 - center[1]
    rotated = cv2.warpAffine(image, matrix, (out_width, out_height), flags=cv2.INTER_LINEAR,
                             borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    return rotated, angle_deg


def estimate_lsf(image: np.ndarray, radius: int, max_edges: int = 5000) -> tuple[np.ndarray, int]:
    """Estimate an empirical scan-axis LSF from aligned edge-gradient profiles."""
    from scipy.signal import find_peaks

    if radius < 3:
        raise ValueError("LSF profile radius must be at least 3 pixels")
    smoothed = cv2.GaussianBlur(image.astype(np.float32), (0, 0), sigmaX=0.8, sigmaY=0)
    gradient = np.gradient(smoothed, axis=1)
    # Sample rows across the panorama; this limits work on tall, high-resolution scans.
    row_step = max(1, image.shape[0] // 1200)
    profiles: list[np.ndarray] = []
    for row_index in range(0, image.shape[0], row_step):
        row = smoothed[row_index]
        grad = gradient[row_index]
        peaks, properties = find_peaks(np.abs(grad), distance=max(4, radius),
                                       prominence=max(float(np.std(grad)) * 1.2, 1e-6))
        prominence_values = properties.get("prominences", np.zeros(len(peaks)))
        for peak_index in np.argsort(prominence_values)[::-1]:
            center = int(peaks[peak_index]) + 1
            if center - radius < 0 or center + radius >= len(row):
                continue
            profile = grad[center - radius:center + radius + 1].copy()
            profile *= 1.0 if grad[center] >= 0 else -1.0
            flank = max(2, radius // 4)
            baseline = float(np.median(np.concatenate((profile[:flank], profile[-flank:]))))
            profile = np.maximum(profile - baseline, 0.0)
            area = float(profile.sum())
            if area <= max(abs(float(grad[center])) * 0.5, 1e-6):
                continue
            profiles.append(profile / area)
            if len(profiles) >= max_edges:
                break
        if len(profiles) >= max_edges:
            break
    if len(profiles) < 5:
        raise RuntimeError(f"Only {len(profiles)} usable edge profiles; at least 5 are needed for an LSF")
    lsf = np.median(np.stack(profiles), axis=0)
    lsf = cv2.GaussianBlur(lsf.astype(np.float32)[None, :], (0, 0), sigmaX=0.8)[0]
    lsf = np.maximum(lsf - float(lsf.max()) * 0.005, 0.0)
    total = float(lsf.sum())
    if total <= 0:
        raise RuntimeError("Averaged edge profile produced an empty LSF")
    return lsf / total, len(profiles)


def lsf_width(kernel: np.ndarray, fraction: float = 0.99) -> tuple[float, float, float]:
    """Return central profile width, peak FWHM, and tail mass at window limits."""
    cdf = np.cumsum(kernel)
    low = int(np.searchsorted(cdf, (1.0 - fraction) / 2.0))
    high = int(np.searchsorted(cdf, 1.0 - (1.0 - fraction) / 2.0))
    support = float(high - low)
    above_half = np.flatnonzero(kernel >= float(kernel.max()) / 2.0)
    fwhm = float(above_half[-1] - above_half[0] + 1) if len(above_half) else 0.0
    edge_mass = float(kernel[:3].sum() + kernel[-3:].sum())
    return support, fwhm, edge_mass


def uniform_motion_lsf(length_px: float) -> tuple[np.ndarray, np.ndarray]:
    """Integrate a continuous uniform-motion PSF over discrete pixel cells."""
    half = length_px / 2.0
    start = math.floor(-half - 0.5)
    stop = math.ceil(half + 0.5)
    offsets = np.arange(start, stop, dtype=float)
    kernel = np.maximum(0.0, np.minimum(half, offsets + 0.5) - np.maximum(-half, offsets - 0.5))
    kernel /= kernel.sum()
    return offsets, kernel


def deconvolve_scan_axis(image: np.ndarray, offsets: np.ndarray, kernel: np.ndarray,
                         regularization: float) -> np.ndarray:
    """Tikhonov/Wiener deconvolution independently along each scan-aligned row."""
    from scipy.fft import next_fast_len, rfft, irfft

    pad = max(8, int(np.max(np.abs(offsets))) + 4)
    padded = np.pad(image.astype(np.float32), ((0, 0), (pad, pad)), mode="reflect")
    fft_width = next_fast_len(padded.shape[1])
    psf = np.zeros(fft_width, dtype=np.float32)
    for offset, value in zip(offsets.astype(int), kernel):
        psf[int(offset) % fft_width] += float(value)
    transfer = rfft(psf)
    inverse_filter = np.conj(transfer) / (np.abs(transfer) ** 2 + regularization)
    transformed = rfft(padded, n=fft_width, axis=1)
    restored = irfft(transformed * inverse_filter[None, :], n=fft_width, axis=1)
    return np.asarray(restored[:, pad:pad + image.shape[1]], dtype=np.float32)


def warp_affine_to_canvas_region(
    image: np.ndarray, transform: np.ndarray, canvas_shape: tuple[int, int]
) -> tuple[int, int, np.ndarray] | None:
    """Warp into only the clipped destination rectangle touched by an image."""
    height, width = image.shape[:2]
    corners = np.array([[0.0, 0.0, 1.0], [float(width), 0.0, 1.0],
                        [0.0, float(height), 1.0], [float(width), float(height), 1.0]])
    mapped = corners @ transform.T
    canvas_height, canvas_width = canvas_shape
    x0 = max(0, int(math.floor(float(mapped[:, 0].min()))) - 1)
    y0 = max(0, int(math.floor(float(mapped[:, 1].min()))) - 1)
    x1 = min(canvas_width, int(math.ceil(float(mapped[:, 0].max()))) + 1)
    y1 = min(canvas_height, int(math.ceil(float(mapped[:, 1].max()))) + 1)
    if x1 <= x0 or y1 <= y0:
        return None
    local_transform = transform.copy()
    local_transform[0, 2] -= x0
    local_transform[1, 2] -= y0
    warped = cv2.warpAffine(image, local_transform, (x1 - x0, y1 - y0))
    return x0, y0, warped


def write_calibrated_tiff(
    path: Path, data: np.ndarray, axes: str, source_metadata: dict[str, object]
) -> None:
    """Write ImageJ-compatible axes and calibration metadata, following RTASPT's writer pattern."""
    imagej_metadata: dict[str, object] = {"axes": axes}
    resolution = None
    pixel_x = source_metadata.get("physical_size_x_um")
    pixel_y = source_metadata.get("physical_size_y_um")
    if (pixel_x is not None and pixel_y is not None
            and np.isfinite(float(pixel_x)) and np.isfinite(float(pixel_y))
            and float(pixel_x) > 0 and float(pixel_y) > 0):
        resolution = (1.0 / float(pixel_x), 1.0 / float(pixel_y))
        imagej_metadata["unit"] = "um"
    interval = source_metadata.get("time_increment_s")
    if interval is not None and np.isfinite(float(interval)) and float(interval) > 0:
        imagej_metadata["finterval"] = float(interval)
    if source_metadata.get("source_axes"):
        imagej_metadata["Info"] = f"source_axes={source_metadata['source_axes']}"
    output = np.asarray(data)
    # ImageJ TIFF supports float32 but not float64; panorama accumulation uses
    # float64 internally, so convert only at the output boundary.
    if output.dtype == np.float64:
        output = output.astype(np.float32)
    logger.info("Writing calibrated ImageJ TIFF %s (axes=%s, shape=%s, resolution=%s px/um)",
                path, axes, output.shape, resolution)
    tifffile.imwrite(path, output, imagej=True, resolution=resolution,
                     metadata=imagej_metadata, photometric="minisblack")


def export_registered_tyx(movie, origins: np.ndarray, bounds: tuple[int, int, int, int],
                          output_path: Path, source_metadata: dict[str, object],
                          dtype: str = "uint16") -> dict[str, object]:
    """Stream acquired frames into a shared registered panorama coordinate system."""
    left, top, right, bottom = bounds
    output_shape = (bottom - top, right - left)
    frame_interval_s = source_metadata.get("time_increment_s")
    pixel_x = source_metadata.get("physical_size_x_um")
    pixel_y = source_metadata.get("physical_size_y_um")
    resolution = None
    if (pixel_x is not None and pixel_y is not None
            and np.isfinite(float(pixel_x)) and np.isfinite(float(pixel_y))
            and float(pixel_x) > 0 and float(pixel_y) > 0):
        resolution = (1.0 / float(pixel_x), 1.0 / float(pixel_y))
    source_weight = np.ones(movie.shape[1:], dtype=np.float32)
    logger.info("Writing registered TYX stack: %d x %d x %d px", len(movie), *output_shape)
    # A plain (big) TIFF rather than ImageJ mode: tifffile cannot combine ImageJ
    # metadata with a compressed, non-contiguous series, and the canvas is mostly
    # background so compression is what makes this export practical. The axes,
    # frame interval and background value live in the first page description.
    description = json.dumps({
        "axes": "TYX",
        "shape": [len(movie), *output_shape],
        "frame_interval_s": frame_interval_s,
        "background_value": 0,
        "dtype": dtype,
        "quantisation": ("0.5 DN, clipped to [0, 65535]" if dtype == "uint16" else "none"),
        "description": ("Each source timepoint placed by cumulative 2D registration; "
                        "unobserved pixels are zero. Compressed planes."),
    })
    # zstd halves the write time and usually beats zlib on ratio, but it needs the
    # optional imagecodecs dependency; fall back to zlib rather than failing.
    try:
        import imagecodecs  # noqa: F401

        tyx_compression: object = "zstd"
    except Exception:
        tyx_compression = "zlib"
    with tifffile.TiffWriter(output_path, bigtiff=True) as writer:
        for index, (frame, (x, y)) in enumerate(tqdm(
            zip(movie, origins), total=len(movie), desc="Writing TYX timepoints", unit="frame"
        )):
            transform = np.array([[1, 0, x - left], [0, 1, y - top]], dtype=np.float32)
            warped = cv2.warpAffine(frame.astype(np.float32), transform, output_shape[::-1],
                                    flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT,
                                    borderValue=0)
            coverage = cv2.warpAffine(source_weight, transform, output_shape[::-1],
                                      flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT,
                                      borderValue=0)
            plane = np.divide(warped, coverage, out=np.zeros_like(warped), where=coverage > 1e-6)
            if dtype == "uint16":
                # float32 stores noise in its mantissa, which compresses badly.
                # Rounding to whole DN keeps the data lossless to 0.5 DN and shrinks the
                # stored plane by ~3.7x on measured data.
                stored = np.clip(np.round(plane), 0, 65535).astype(np.uint16)
            else:
                stored = plane.astype(np.float32)
            writer.write(stored[None], photometric="minisblack", compression=tyx_compression,
                         description=description if index == 0 else None)
    logger.info("Saved registered TYX stack: %s", output_path)
    return {
        "status": "ok", "path": output_path.name, "axes": "TYX",
        "shape_tyx": [len(movie), *output_shape],
        "background_value": 0,
        "registration": "full cumulative 2D adjacent-frame translations, including interpolated shifts",
        "compression": tyx_compression,
        "dtype": dtype,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inputs", nargs="*", type=Path, default=None,
                        help="one grayscale movie TIFF or an ordered list of single-frame images")
    parser.add_argument("--output-dir", type=Path, default=None)
    parser.add_argument("--noise", type=Path, default=None,
                        help="single-plane noise calibration TIFF; alone divides image by noise")
    parser.add_argument("--flatfield", type=Path, default=None,
                        help="single-plane flatfield calibration TIFF; with --noise applies noise-subtracted flatfield correction")
    parser.add_argument("--gated-flatfield", action="store_true",
                        help="derive the flat field as an intensity-gated temporal median of the selected scan frames "
                             "instead of loading one; mutually exclusive with --flatfield, and --noise then supplies "
                             "the dark level (zero when omitted)")
    parser.add_argument("--gated-flatfield-gate-percentile", type=float, default=50.0,
                        help="gate threshold as this percentile of the candidate frames' mean intensities; frames at "
                             "or above it are accepted (default 50, i.e. the brighter half)")
    parser.add_argument(
        "--gated-flatfield-upper-percentile", type=float, default=95.0,
        help="drop frames above this percentile of mean intensity; 100 disables the upper bound",
    )
    parser.add_argument(
        "--gated-flatfield-clip-level", type=float, default=2047.0,
        help="sensor ceiling; samples at or above it are masked out of the median (0 disables)",
    )
    parser.add_argument(
        "--gated-flatfield-max-clipped-fraction", type=float, default=1e-4,
        help="drop frames whose clipped-pixel fraction exceeds this (0.0001 = 0.01%%)",
    )
    parser.add_argument("--gated-flatfield-threshold", type=float, default=None,
                        help="explicit absolute gate threshold in raw DN, overriding the percentile")
    parser.add_argument("--gated-flatfield-max-frames", type=int, default=200,
                        help="maximum accepted frames retained for the median, sampled evenly across the accepted set")
    parser.add_argument("--gated-flatfield-min-accepted", type=int, default=16,
                        help="minimum accepted frames required before a flat field is fit")
    parser.add_argument("--motion-prior-px-per-frame", type=float, default=None,
                        help="constant along-track advance in pixels per frame applied to every pair: a stage "
                             "kinematic prior for a constant-speed scan, not an image measurement. Give the "
                             "magnitude only; the resolved scan direction sets the sign. The cross-track "
                             "component still comes from each pair's own fit.")
    parser.add_argument("--motion-prior-um-per-second", type=float, default=None,
                        help="constant stage velocity whose along-track advance per frame is derived from the "
                             "resolved frame interval and the OME pixel size; mutually exclusive with "
                             "--motion-prior-px-per-frame")
    parser.add_argument("--motion-prior-from-anchor", action="store_true",
                        help="use the high-intensity motion reference (the median 2D vector of the ECC fits "
                             "scoring at or above --ecc-anchor-score) as one constant vector for every pair, "
                             "i.e. a straight constant-speed scan line; mutually exclusive with the two "
                             "explicit magnitude options")
    parser.add_argument("--roi", nargs="+", default=None,
                        metavar="TOPLEFT_Y0,TOPLEFT_X0,H,W",
                        help="crop after correction using source-image pixel coordinates; comma-separated or four values")
    parser.add_argument("--range", dest="frame_range", default=None,
                        metavar="START,STOP",
                        help="process frames START through STOP-1 from the ordered input movie/series")
    parser.add_argument("--downsample", type=int, default=2,
                        help="ECC/PCC registration downsampling factor for the refinement fit")
    parser.add_argument("--ecc-prior-downsample", type=int, default=0,
                        help="Experimental coarse pixel-binned ECC seed scale before the normal fit; disabled by default")
    parser.add_argument("--ecc-anchor-score", type=float, default=0.90,
                        help="ECC fits at or above this score provide the high-intensity motion reference "
                             "(median vector) used for unresolved pairs; set 0 to disable")
    parser.add_argument("--failed-pair-policy", choices=("auto", "stationary-aware", "interpolate", "constant"),
                        default="auto",
                        help="what an unresolved pair contributes. auto (default): a zero-shift fit that is "
                             "excellent makes it stationary (zero advance), otherwise the high-intensity "
                             "reference fills it (interpolation when no reference is available). "
                             "stationary-aware: stationary-confirmed pairs get zero, the rest keep the local "
                             "interpolation. interpolate: always interpolate. constant: always the reference "
                             "(the historical behavior, including after a stage stop)")
    parser.add_argument("--ecc-max-iterations", type=int, default=250,
                        help="maximum ECC iterations per pair; failed fits are interpolated after a bounded seeded retry")
    parser.add_argument("--ecc-epsilon", type=float, default=1e-5,
                        help="ECC convergence threshold (larger values stop optimization sooner)")
    parser.add_argument("--method", choices=("ecc", "pcc"), default="ecc",
                        help="registration estimator; PCC is translation-only")
    parser.add_argument("--reconstruction-mode", choices=("overlap", "slit"), default="overlap",
                        help="blend full registered frames or assemble ECC-width slit strips")
    parser.add_argument("--slit-position", choices=("center", "brightest"), default="center",
                        help="slit band position; brightest searches the FOV using rolling-median intensity")
    parser.add_argument(
        "--tyx-dtype", choices=("uint16", "float32"), default="uint16",
        help="storage dtype for --export-tyx; uint16 is ~3.7x smaller at 0.5 DN quantisation",
    )
    parser.add_argument(
        "--no-advance-bias-correction", dest="correct_advance_bias", action="store_false",
        help=("skip scaling the per-pair steps to match long-baseline advance; adjacent-pair "
              "estimates read ~7%% short on slow scans and the error accumulates"),
    )
    parser.add_argument(
        "--advance-model", choices=("constant", "per-pair"), default="constant",
        help=("constant: place every pair at the long-baseline velocity (default; removes the "
              "small-shift bias and the accumulated cross-track noise); per-pair: keep the "
              "measured steps, only rescaled"),
    )
    parser.add_argument(
        "--advance-baseline-frames", type=int, default=200,
        help="frame separation for the long-baseline advance anchors (default 200)",
    )
    parser.add_argument("--export-tyx", action="store_true",
                        help="write every acquired frame on the common registered panorama canvas as TYX")
    parser.add_argument("--pcc-upsample", type=int, default=1,
                        help="PCC subpixel refinement factor (1 is fastest; larger is finer)")
    parser.add_argument("--ipr-every", type=int, default=0,
                        help="overwrite the in-progress panorama after this many frames; disabled by default")
    parser.add_argument("--max-step-px", type=float, default=None,
                        help="reject ECC pair shifts above this magnitude as failures")
    parser.add_argument("--straightline-tolerance-px", type=float, default=5.0,
                        help="reject per-pair cross-track shifts beyond this course tolerance")
    parser.add_argument("--global-consistency-window", type=int, default=31,
                        help="rolling-median window in pairs for global translation outlier checks")
    parser.add_argument("--global-consistency-sigma", type=float, default=6.0,
                        help="robust-MAD multiplier for global/local translation outlier limits")
    parser.add_argument("--global-consistency-min-px", type=float, default=5.0,
                        help="minimum along/cross-track deviation that triggers a global outlier rejection")
    parser.add_argument("--global-min-advance-fraction", type=float, default=0.5,
                        help="reject forward steps below this fraction of the sequence median advance")
    parser.add_argument("--scan-direction", "--scan-dir",
                        choices=("auto", "pos-x", "neg-x", "pos-y", "neg-y"),
                        dest="scan_direction", default="neg-x",
                        help="expected motion direction; auto infers axis and sign from translations among the first 10 frames")
    parser.add_argument("--exposure-ms", type=float, default=100.0,
                        help="known camera exposure used to contextualize motion blur")
    parser.add_argument("--expected-lsf-um", type=float, default=8.0,
                        help="approximate observed LSF length used to size edge-profile windows")
    parser.add_argument("--deconvolve", action="store_true",
                        help="write an optional regularized deconvolution of the scan-aligned panorama")
    parser.add_argument("--skip-empirical-lsf", action="store_true",
                        help="skip empirical edge-LSF estimation and its full-frame overlap reference in slit mode")
    parser.add_argument("--deconvolution-regularization", type=float, default=0.01,
                        help="Wiener/Tikhonov denominator regularization; larger values suppress noise more")
    parser.add_argument("--ecc-accept-score", type=float, default=0.90,
                        help="a pair whose zero-shift fit reaches this score and whose shift is within "
                             "--stationary-eps-px is classified stationary (0 advance) under the "
                             "stationary-aware policy")
    parser.add_argument("--stationary-eps-px", type=float, default=0.5,
                        help="maximum zero-shift fit magnitude for a stationary classification")
    parser.add_argument("--log-level", choices=("DEBUG", "INFO", "WARNING"), default="INFO")
    args = parser.parse_args()
    if args.failed_pair_policy not in ("auto", "stationary-aware", "interpolate", "constant"):
        parser.error("invalid failed-pair policy")
    logging.basicConfig(
        level=getattr(logging, args.log_level),
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    if (args.downsample < 1 or args.ecc_prior_downsample < 0
            or not 0.0 <= args.ecc_anchor_score <= 1.0
            or args.ecc_max_iterations < 1 or args.ecc_epsilon <= 0
            or args.pcc_upsample < 1 or args.ipr_every < 0
            or args.straightline_tolerance_px < 0 or args.exposure_ms <= 0 or args.expected_lsf_um <= 0
            or args.deconvolution_regularization <= 0
            or not 0.0 <= args.global_min_advance_fraction < 1.0):
        parser.error("downsample/upsample must be >= 1; ECC prior downsample must be >= 0; ECC anchor score must be in [0,1]; tolerances >= 0; global minimum-advance fraction must be in [0,1); exposure and expected LSF must be > 0")
    if not 0.0 <= args.gated_flatfield_gate_percentile <= 100.0:
        parser.error("--gated-flatfield-gate-percentile must be in [0, 100]")
    if args.gated_flatfield_max_frames < 1:
        parser.error("--gated-flatfield-max-frames must be >= 1")
    if args.gated_flatfield_min_accepted < 2:
        parser.error("--gated-flatfield-min-accepted must be >= 2")
    if args.gated_flatfield_threshold is not None and not math.isfinite(args.gated_flatfield_threshold):
        parser.error("--gated-flatfield-threshold must be finite")
    if sum(value is not None for value in (args.motion_prior_px_per_frame, args.motion_prior_um_per_second)) \
            + int(bool(args.motion_prior_from_anchor)) > 1:
        parser.error("--motion-prior-px-per-frame, --motion-prior-um-per-second and "
                     "--motion-prior-from-anchor are mutually exclusive")
    for name, value in (("--motion-prior-px-per-frame", args.motion_prior_px_per_frame),
                        ("--motion-prior-um-per-second", args.motion_prior_um_per_second)):
        if value is not None and not (math.isfinite(value) and value > 0):
            parser.error(f"{name} must be a positive finite magnitude")
    # Slit reconstruction needs a per-frame motion direction and width, which both
    # estimators produce: PCC gives the translation directly, ECC gives it after a fit.
    # The earlier restriction to ECC was a convenience assumption, not a mathematical
    # requirement - validated by running both methods on the same scan and comparing
    # the reconstructed strips.
    if args.reconstruction_mode == "slit" and args.method == "pcc" and args.downsample > 1:
        logger.warning("Slit mode with PCC and downsample > 1 uses downsampled step widths")

    input_paths = args.inputs or [DEFAULT_MOVIE]
    try:
        roi = parse_roi(args.roi)
        selected_range = parse_frame_range(args.frame_range)
        source_movie, metadata = load_image_series(input_paths)
        derived_flatfield = None
        derived_flatfield_info = None
        if args.gated_flatfield:
            if args.flatfield is not None:
                parser.error("--flatfield and --gated-flatfield are mutually exclusive")
            reference = source_movie
            if selected_range is not None:
                range_start, range_stop = selected_range
                if range_stop > len(source_movie):
                    parser.error(f"--range stop {range_stop} exceeds the {len(source_movie)} available frames")
                reference = FrameRangeMovie(source_movie, range_start, range_stop)
            derived_flatfield, derived_flatfield_info = fit_intensity_gated_flatfield(
                reference,
                percentile=args.gated_flatfield_gate_percentile,
                upper_percentile=(None if args.gated_flatfield_upper_percentile >= 100.0
                                  else args.gated_flatfield_upper_percentile),
                threshold=args.gated_flatfield_threshold,
                clip_level=(None if args.gated_flatfield_clip_level <= 0.0
                            else args.gated_flatfield_clip_level),
                max_clipped_fraction=(None if args.gated_flatfield_max_clipped_fraction < 0.0
                                      else args.gated_flatfield_max_clipped_fraction),
                max_frames=args.gated_flatfield_max_frames,
                min_accepted=args.gated_flatfield_min_accepted,
            )
        movie, preprocessing_info = preprocess_movie(
            source_movie, args.noise, args.flatfield, roi,
            derived_flatfield=derived_flatfield,
            derived_flatfield_info=derived_flatfield_info,
        )
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    source_frame_count = len(movie)
    if selected_range is not None:
        range_start, range_stop = selected_range
        if range_stop > source_frame_count:
            parser.error(f"--range stop {range_stop} exceeds the {source_frame_count} available frames")
        movie = FrameRangeMovie(movie, range_start, range_stop)
        metadata["selected_frame_range_start_stop"] = [range_start, range_stop]
        metadata["source_frame_count"] = source_frame_count
        logger.info("Selected frames %d:%d of %d (stop is exclusive)",
                    range_start, range_stop, source_frame_count)
    else:
        metadata["selected_frame_range_start_stop"] = [0, source_frame_count]
        metadata["source_frame_count"] = source_frame_count
    if len(movie) < 2:
        parser.error("At least two image frames are required for registration and stitching")
    output_stem = input_paths[0].stem if len(input_paths) == 1 else f"{input_paths[0].stem}_image_series"
    out_dir = args.output_dir or input_paths[0].parent / f"{output_stem}_continuous_stitch"
    out_dir.mkdir(parents=True, exist_ok=True)
    if derived_flatfield is not None:
        field_path = out_dir / "gated_flatfield.tif"
        tifffile.imwrite(field_path, np.asarray(derived_flatfield, dtype=np.float32),
                         photometric="minisblack")
        correction_info = preprocessing_info.get("flatfield_correction")
        if isinstance(correction_info, dict):
            correction_info["gated_flatfield_tiff"] = str(field_path)
        logger.info("Saved derived gated flat field (full camera frame): %s", field_path)
    logger.info("Writing results to %s", out_dir)
    logger.info("Reconstruction mode: %s", args.reconstruction_mode)
    logger.info("Registration method: %s%s", args.method,
                f" (upsample={args.pcc_upsample})" if args.method == "pcc" else " (translation-only ECC)")
    if args.method == "ecc":
        logger.info("ECC stopping criteria: at most %d iterations, epsilon=%g; coarse pixel-binned prior=%s; high-intensity motion anchor score=%.2f; failed pairs use interpolated seeds then interpolation",
                    args.ecc_max_iterations, args.ecc_epsilon,
                    "disabled" if args.ecc_prior_downsample == 0 else f"{args.ecc_prior_downsample}x",
                    args.ecc_anchor_score)
    # Keep TIFF-backed movies lazy; ECC/PCC cast only the two requested planes.
    frames = movie
    raw_steps = np.full((len(frames) - 1, 2), np.nan, dtype=np.float64)
    scores: list[float | None] = [None] * len(raw_steps)
    failures: list[str | None] = [None] * len(raw_steps)
    previous_warp = np.eye(2, 3, dtype=np.float32)
    # Direction is already known for explicit settings. Auto mode remains
    # unconstrained during the first pass and is inferred from those fits.
    scan_direction = args.scan_direction

    for i in tqdm(range(len(raw_steps)), desc=f"Adjacent {args.method.upper()} registration", unit="pair"):
        try:
            if args.method == "pcc":
                dx, dy, score = pcc_neighbor(
                    frames[i], frames[i + 1], args.downsample, args.pcc_upsample
                )
            else:
                logger.debug("Pair %d->%d ECC initial matrix: %s", i, i + 1, previous_warp.tolist())
                score, warp = ecc_coarse_to_fine_neighbor(
                    frames[i], frames[i + 1], args.downsample,
                    args.ecc_prior_downsample, previous_warp,
                    scan_axis=(0 if scan_direction.endswith("x") else 1)
                    if scan_direction != "auto" else None,
                    max_iterations=args.ecc_max_iterations, epsilon=args.ecc_epsilon,
                )
                # cv2.findTransformECC returns a warp whose translation is the
                # *content* displacement of the moving frame relative to the
                # reference (verified on a synthetic +5 px shift: W[0, 2] = +5.01).
                # Steps must use that same convention as the PCC path, which stores
                # the content displacement, because placement applies
                # ``-cumsum(steps)``. Inverting the matrix here negated the motion and
                # made placement add the content motion instead of removing it, so each
                # feature was written twice, 2 x advance apart.
                dx, dy = float(warp[0, 2]), float(warp[1, 2])
            if args.max_step_px is not None and np.hypot(dx, dy) > args.max_step_px:
                raise ValueError(f"shift {np.hypot(dx, dy):.1f}px exceeds max-step")
            raw_steps[i] = (dx, dy)
            scores[i] = score
            if args.method == "ecc":
                previous_warp = warp
            metric_name = "PCC error" if args.method == "pcc" else "ECC score"
            logger.debug("Pair %d->%d: shift=(%.2f, %.2f) px, %s=%.6f",
                         i, i + 1, dx, dy, metric_name, score)
        except (cv2.error, ValueError) as exc:
            failures[i] = str(exc)
            logger.warning("%s failed for pair %d->%d: %s", args.method.upper(), i, i + 1, exc)

    requested_scan_direction = args.scan_direction
    scan_direction = requested_scan_direction
    direction_inference: dict[str, object] | None = None
    if requested_scan_direction == "auto":
        try:
            scan_direction, direction_inference = infer_scan_direction(
                raw_steps, frame_count=40, scores=scores,
            )
        except ValueError as exc:
            parser.error(str(exc))
        sample_range = direction_inference.get("sample_range_pairs") or [0, 0]
        logger.info("Auto scan direction %s from %d sampled pairs over frames %d-%d "
                    "(median dx=%.2f, dy=%.2f px, score-filtered=%s)",
                    scan_direction, int(direction_inference["valid_pairs_used"]),
                    int(sample_range[0]), int(sample_range[1]),
                    float(direction_inference["median_dx_px"]),
                    float(direction_inference["median_dy_px"]),
                    direction_inference.get("score_filtered"))

    high_intensity_reference: np.ndarray | None = None
    high_intensity_reference_info: dict[str, object] = {"status": "disabled"}
    reference_assigned = np.zeros(len(raw_steps), dtype=bool)
    stage_prior_assigned = np.zeros(len(raw_steps), dtype=bool)
    if (args.method == "ecc" and args.ecc_anchor_score > 0
            and (args.failed_pair_policy in ("auto", "constant") or args.motion_prior_from_anchor)):
        high_intensity_reference, high_intensity_reference_info = estimate_high_intensity_motion_reference(
            raw_steps, scores, scan_direction, args.ecc_anchor_score,
        )
        if high_intensity_reference is None:
            logger.warning("No high-intensity motion reference available: %s",
                           high_intensity_reference_info.get("reason", "insufficient anchor fits"))
        else:
            axis = 0 if scan_direction.endswith("x") else 1
            sign = -1.0 if scan_direction.startswith("neg") else 1.0
            logger.info("High-intensity motion reference from %d ECC fits: displacement=(%.3f, %.3f) px, along-track=%.3f px/frame",
                        int(high_intensity_reference_info["anchor_pairs"]),
                        float(high_intensity_reference[0]), float(high_intensity_reference[1]),
                        sign * float(high_intensity_reference[axis]))
            score_array = np.asarray([np.nan if value is None else float(value) for value in scores])
            if args.failed_pair_policy == "constant":
                low_confidence = (np.isfinite(raw_steps[:, 0]) & np.isfinite(raw_steps[:, 1])
                                  & (~np.isfinite(score_array) | (score_array < args.ecc_anchor_score)))
                raw_steps[low_confidence] = high_intensity_reference
                reference_assigned[low_confidence] = True
                for i in np.flatnonzero(low_confidence):
                    failures[i] = (f"low-confidence ECC score {score_array[i]:.3f}; "
                                   "used high-intensity motion reference")
                high_intensity_reference_info["low_score_pairs_assigned"] = int(low_confidence.sum())
            else:
                # auto: low-confidence shifts stay as fitted estimates; only pairs that
                # remain unresolved after filtering fall back to the reference.
                high_intensity_reference_info["low_score_pairs_assigned"] = 0

    # Reject outliers and retry failed pairs after successful neighbors provide an interpolated
    # motion seed. ECC's matrix is an inverse sampling map, so its translation
    # has the opposite sign of the measured content displacement.
    raw_steps, course_reasons = reject_off_course_steps(
        raw_steps, args.straightline_tolerance_px, scan_direction
    )
    logger.info("Straight-line filter rejected %d initial estimates", sum(bool(reason) for reason in course_reasons))
    for i, reason in enumerate(course_reasons):
        if reason:
            failures[i] = reason
            logger.warning("Rejected pair %d->%d: %s", i, i + 1, reason)
    raw_steps, global_reasons, global_consistency_info = reject_global_step_outliers(
        raw_steps, scan_direction, args.global_consistency_window,
        args.global_consistency_sigma, args.global_consistency_min_px,
        args.global_min_advance_fraction,
    )
    logger.info("Global motion consistency filter rejected %d initial estimates "
                "(residual limits %.2f/%.2f px; forward-advance floor %.2f px)",
                int(global_consistency_info.get("rejected", 0)),
                *global_consistency_info.get("threshold_along_cross_px", [0.0, 0.0]),
                float(global_consistency_info.get("minimum_forward_advance_px", 0.0)))
    for i, reason in enumerate(global_reasons):
        if reason:
            failures[i] = reason
            logger.warning("Rejected pair %d->%d: %s", i, i + 1, reason)
    successful = np.isfinite(raw_steps[:, 0]) & np.isfinite(raw_steps[:, 1])
    if args.method == "ecc" and successful.any() and (~successful).any():
        retry_seeds, _ = interpolate_failed_steps(raw_steps)
        failed_indices = np.flatnonzero(~successful)
        logger.info("Retrying %d failed ECC pairs with interpolated motion seeds", len(failed_indices))
        for i in tqdm(failed_indices, desc="ECC seeded retries", unit="pair"):
            seed = np.eye(2, 3, dtype=np.float32)
            seed[0, 2] = -retry_seeds[i, 0]
            seed[1, 2] = -retry_seeds[i, 1]
            logger.debug("Pair %d->%d interpolated ECC initial matrix: %s", i, i + 1, seed.tolist())
            first_failure = failures[i]
            try:
                score, warp = ecc_coarse_to_fine_neighbor(
                    frames[i], frames[i + 1], args.downsample,
                    args.ecc_prior_downsample, seed,
                    scan_axis=(0 if scan_direction.endswith("x") else 1)
                    if scan_direction != "auto" else None,
                    max_iterations=args.ecc_max_iterations, epsilon=args.ecc_epsilon,
                )
                content = cv2.invertAffineTransform(warp)
                dx, dy = float(content[0, 2]), float(content[1, 2])
                if args.max_step_px is not None and np.hypot(dx, dy) > args.max_step_px:
                    raise ValueError(f"shift {np.hypot(dx, dy):.1f}px exceeds max-step")
                raw_steps[i] = (dx, dy)
                scores[i] = score
                if (high_intensity_reference is not None
                        and score < args.ecc_anchor_score):
                    raw_steps[i] = high_intensity_reference
                    reference_assigned[i] = True
                    failures[i] = (f"seeded ECC score {score:.3f} below high-intensity anchor threshold; "
                                   "used high-intensity motion reference")
                    logger.info("Seeded retry pair %d->%d used high-intensity reference=(%.2f, %.2f) px after low score %.6f",
                                i, i + 1, float(high_intensity_reference[0]),
                                float(high_intensity_reference[1]), score)
                elif (args.failed_pair_policy == "stationary-aware"
                      and score < args.ecc_accept_score):
                    raw_steps[i] = (np.nan, np.nan)
                    failures[i] = (f"initial: {first_failure}; seeded retry score {score:.3f} below "
                                   "the accept threshold, left unresolved for the stationary-aware pass")
                    logger.info("Seeded retry pair %d->%d scored %.6f below the accept threshold; "
                                "left unresolved", i, i + 1, score)
                else:
                    failures[i] = None
                    logger.info("Seeded retry recovered pair %d->%d: shift=(%.2f, %.2f) px, ECC=%.6f",
                                i, i + 1, dx, dy, score)
            except (cv2.error, ValueError) as exc:
                failures[i] = f"initial: {first_failure}; seeded retry: {exc}"
                logger.warning("Seeded retry failed for pair %d->%d: %s", i, i + 1, exc)

    # Apply the course constraint to seeded recoveries as well.
    raw_steps, final_course_reasons = reject_off_course_steps(
        raw_steps, args.straightline_tolerance_px, scan_direction
    )
    for i, reason in enumerate(final_course_reasons):
        if reason:
            failures[i] = reason
            logger.warning("Rejected pair %d->%d after retry: %s", i, i + 1, reason)

    raw_steps, final_global_reasons, final_global_info = reject_global_step_outliers(
        raw_steps, scan_direction, args.global_consistency_window,
        args.global_consistency_sigma, args.global_consistency_min_px,
        args.global_min_advance_fraction,
    )
    logger.info("Post-retry global consistency filter rejected %d estimates",
                int(final_global_info.get("rejected", 0)))
    for i, reason in enumerate(final_global_reasons):
        if reason:
            failures[i] = reason
            logger.warning("Rejected pair %d->%d after retry: %s", i, i + 1, reason)

    steps, valid = interpolate_failed_steps(raw_steps)
    # Confirm stationarity from the images for every unresolved pair: an exact
    # zero-shift fit cannot be manufactured by a moving stage, so it is the one
    # piece of evidence that separates "the stage stopped" from "the frame is dark".
    stationary_confirmed = np.zeros(len(steps), dtype=bool)
    if args.failed_pair_policy in ("auto", "stationary-aware"):
        for i in np.flatnonzero(~valid):
            try:
                score, warp = ecc_neighbor(
                    frames[i], frames[i + 1], args.downsample, None,
                    max(50, args.ecc_max_iterations), args.ecc_epsilon,
                )
                content = cv2.invertAffineTransform(warp)
                dy, dx = float(content[1, 2]), float(content[0, 2])
            except cv2.error:
                continue
            if score >= args.ecc_accept_score and np.hypot(dx, dy) <= args.stationary_eps_px:
                steps[i] = (0.0, 0.0)
                stationary_confirmed[i] = True
                failures[i] = "unresolved; zero-shift fit confirms a stationary pair"
        logger.info("%d of %d unresolved pairs confirmed stationary (zero advance)",
                    int(stationary_confirmed.sum()), int((~valid).sum()))
        if args.failed_pair_policy == "auto" and high_intensity_reference is not None:
            fill = np.flatnonzero(~valid & ~stationary_confirmed)
            steps[fill] = high_intensity_reference
            reference_assigned[fill] = True
            for i in fill:
                failures[i] = "unresolved; used high-intensity motion reference"
            valid[reference_assigned] = False
            logger.info("%d unresolved moving pairs filled with the high-intensity reference",
                        int(fill.size))
    if high_intensity_reference is not None and args.failed_pair_policy == "constant":
        failed_indices = np.flatnonzero(~valid)
        steps[failed_indices] = high_intensity_reference
        reference_assigned[failed_indices] = True
        for i in failed_indices:
            failures[i] = "no accepted ECC estimate; used high-intensity motion reference"
        valid[reference_assigned] = False
    # A constant-speed scan has a constant along-track advance, so a stage
    # kinematic prior can replace the along-track component of every pair. This is
    # deliberately not an image measurement: weak-content ECC fits under-read the
    # advance, and mixing biased fits with a constant fill leaves local scale steps
    # along the strip. The cross-track component stays per-pair, because the scan
    # line's small angle to the camera axis is a real measured rotation.
    stage_prior_info: dict[str, object] = {"status": "disabled"}
    if (args.motion_prior_px_per_frame is not None or args.motion_prior_um_per_second is not None
            or args.motion_prior_from_anchor):
        prior_axis = 0 if scan_direction.endswith("x") else 1
        cross_axis = 1 - prior_axis
        fixed_vector: np.ndarray | None = None
        prior_velocity = None
        if args.motion_prior_from_anchor:
            if high_intensity_reference is None:
                parser.error("--motion-prior-from-anchor needs an available high-intensity motion reference; "
                             "raise the fit quality or lower --ecc-anchor-score")
            fixed_vector = np.asarray(high_intensity_reference, dtype=np.float64)
            prior_magnitude = abs(float(fixed_vector[prior_axis]))
            prior_source = (f"constant 2D vector from the median of "
                            f"{int(high_intensity_reference_info.get('anchor_pairs', 0))} ECC fits scoring "
                            f">= {args.ecc_anchor_score:g}")
        elif args.motion_prior_px_per_frame is not None:
            prior_magnitude = float(args.motion_prior_px_per_frame)
            prior_source = "explicit pixels per frame"
        else:
            frame_period = metadata.get("time_increment_s")
            pixel_size = metadata.get("physical_size_x_um")
            if not frame_period or not pixel_size:
                parser.error("--motion-prior-um-per-second needs a resolved frame interval and OME pixel size")
            prior_velocity = float(args.motion_prior_um_per_second)
            prior_magnitude = prior_velocity * float(frame_period) / float(pixel_size)
            prior_source = f"{prior_velocity:g} um/s x {float(frame_period):g} s / {float(pixel_size):g} um/px"
        prior_along = (-1.0 if scan_direction.startswith("neg") else 1.0) * prior_magnitude
        if fixed_vector is not None:
            # A straight constant-speed scan line: one vector for every pair, so the
            # mosaic edges stay straight instead of following the cross-track noise.
            steps[:] = fixed_vector
        else:
            steps[:, prior_axis] = prior_along
        stage_prior_assigned[:] = True
        prior_pixel_size = metadata.get("physical_size_x_um")
        stage_prior_info = {
            "status": "applied",
            "mode": ("constant 2D vector for every pair (straight constant-speed scan line)"
                     if fixed_vector is not None
                     else "constant along-track advance for every pair (stage kinematic prior)"),
            "along_track_px_per_frame": prior_along,
            "along_track_um_per_frame": (prior_magnitude * float(prior_pixel_size)) if prior_pixel_size else None,
            "cross_track_px_per_frame": (float(fixed_vector[cross_axis]) if fixed_vector is not None else None),
            "magnitude_source": prior_source,
            "stage_velocity_um_per_s": prior_velocity,
            "scan_axis": "X" if prior_axis == 0 else "Y",
            "cross_track_source": ("constant from the same anchor vector" if fixed_vector is not None
                                   else "each pair's own measured or interpolated ECC translation, retained"),
            "provenance": ("A constant stage-implied advance for a constant-speed scan, not an image "
                           "measurement. Per-pair ECC translations remain in pairwise_registration.csv "
                           "for comparison but no longer set the along-track geometry, so the reported "
                           "advance must not be described as image-derived."),
        }
        logger.info("Motion prior applied: %s along-track = %+.3f px/frame (%.4f um/frame), "
                    "cross-track %s, for all %d pairs",
                    stage_prior_info["scan_axis"], prior_along,
                    float(stage_prior_info["along_track_um_per_frame"] or 0.0),
                    (f"{float(fixed_vector[cross_axis]):+.4f} px/frame" if fixed_vector is not None
                     else "from each pair's own fit"),
                    len(steps))
    scan_axis = 0 if scan_direction.endswith("x") else 1
    axis_name = "X" if scan_axis == 0 else "Y"
    logger.info("Pair fits: %d accepted ECC estimates, %d reference/interpolated motion estimates",
                int(valid.sum()), int((~valid).sum()))
    if high_intensity_reference is not None:
        logger.info("High-intensity reference supplied motion for %d pairs",
                    int(reference_assigned.sum()))
    scan_advance = np.abs(steps[:, scan_axis])
    logger.info("Interpolated %s advance range: %.2f .. %.2f px", axis_name,
                scan_advance.min(), scan_advance.max())
    scan_steps = steps[:, scan_axis]
    # steps is the measured *content* displacement (the direction checks above
    # compare it against the declared scan direction). Placing a frame at
    # +cumsum(steps) therefore adds the motion instead of removing it and
    # doubles every apparent translation; the canvas origin must advance by the
    # negated sum. Verified on the TetraSpeck rolling movie: the doubled form
    # reproduced each bead every 2 x advance px instead of collapsing it.
    # Adjacent-pair estimates are biased toward zero at small displacements, and their
    # scatter accumulates. Measured on the speed_5_7 scan: per-pair ECC reads 1.376
    # px/frame, a 200-frame baseline reads 1.496 and a kymograph reads 1.499; the
    # cross-track per-pair terms also sum to -8 px over 300 planes although the
    # cross-track kymograph shows 0.002 px/frame, i.e. no real drift at all.
    #
    # A long-baseline registration measures both components without that bias, because
    # its displacement is large. ``windowed`` (the default) measures the speed in
    # overlapping long-baseline windows, so it also follows the ~1 % speed variation that
    # a single constant vector cannot, and interpolates the result to per-frame steps.
    advance_model_info: dict[str, object] = {"status": "disabled", "model": args.advance_model}
    if args.correct_advance_bias and len(steps) > 2 * args.advance_baseline_frames:
        try:
            baseline = int(args.advance_baseline_frames)
            pair_median = np.median(steps, axis=0)
            pair_speed = float(np.hypot(pair_median[0], pair_median[1]))

            def long_velocity(first: int) -> tuple[np.ndarray, float]:
                dx_long, dy_long, peak_long = pcc_neighbor(
                    np.asarray(movie[first], dtype=np.float32),
                    np.asarray(movie[first + baseline], dtype=np.float32), 1, 10,
                )
                return np.array([float(dx_long), float(dy_long)]) / baseline, float(peak_long)

            centres: list[float] = []
            velocities: list[np.ndarray] = []
            step = max(20, baseline // 2) if args.advance_model == "windowed" else max(
                1, (len(steps) - baseline) // 6)
            for window_start in range(0, len(steps) - baseline - 1, step):
                velocity, peak = long_velocity(window_start)
                if peak > 1e-4:
                    centres.append(window_start + baseline / 2.0)
                    velocities.append(velocity)
            if len(velocities) >= 2 or (velocities and args.advance_model == "constant"):
                velocity_array = np.asarray(velocities, dtype=np.float64)
                if args.advance_model == "windowed" and len(centres) >= 3:
                    frames_axis = np.arange(len(steps), dtype=np.float64) + 0.5
                    profile = np.stack([
                        np.interp(frames_axis, np.asarray(centres), velocity_array[:, 0]),
                        np.interp(frames_axis, np.asarray(centres), velocity_array[:, 1]),
                    ], axis=1)
                    modelled_speed = float(np.hypot(*np.median(profile, axis=0)))
                    if pair_speed > 1e-6 and 0.85 <= modelled_speed / pair_speed <= 1.15:
                        steps = profile
                        advance_model_info = {
                            "status": "applied",
                            "model": "windowed long-baseline velocity profile",
                            "windows": int(len(centres)),
                            "baseline_frames": baseline,
                            "window_step_frames": step,
                            "velocity_x_range_px": [round(float(velocity_array[:, 0].min()), 4),
                                                    round(float(velocity_array[:, 0].max()), 4)],
                            "velocity_y_range_px": [round(float(velocity_array[:, 1].min()), 4),
                                                    round(float(velocity_array[:, 1].max()), 4)],
                            "per_pair_median_px": [round(float(pair_median[0]), 4),
                                                   round(float(pair_median[1]), 4)],
                            "effective_median_px": [round(float(np.median(profile[:, 0])), 4),
                                                    round(float(np.median(profile[:, 1])), 4)],
                        }
                        logger.info("Advance model windowed: %d windows of %d frames; vx %.4f..%.4f, "
                                    "effective median %.4f px/frame against per-pair %.4f",
                                    len(centres), baseline,
                                    float(velocity_array[:, 0].min()), float(velocity_array[:, 0].max()),
                                    float(np.median(profile[:, 0])), float(pair_median[0]))
                    else:
                        advance_model_info = {"status": "rejected",
                                              "reason": "windowed speed outside 0.85-1.15 of per-pair"}
                        logger.warning("Advance model rejected: windowed %.4f vs per-pair %.4f",
                                       modelled_speed, pair_speed)
                elif args.advance_model == "constant":
                    velocity = np.median(velocity_array, axis=0)
                    modelled_speed = float(np.hypot(velocity[0], velocity[1]))
                    if pair_speed > 1e-6 and 0.85 <= modelled_speed / pair_speed <= 1.15:
                        steps = np.repeat(velocity[None, :], len(steps), axis=0)
                        advance_model_info = {
                            "status": "applied",
                            "model": "constant velocity from long baselines",
                            "long_baseline_velocity_px": [round(float(velocity[0]), 5),
                                                          round(float(velocity[1]), 5)],
                            "per_pair_median_px": [round(float(pair_median[0]), 4),
                                                   round(float(pair_median[1]), 4)],
                            "baseline_frames": baseline,
                            "anchors_used": int(len(velocities)),
                        }
                        logger.info("Advance model constant: v=(%.4f, %.4f) px/frame against per-pair "
                                    "(%.4f, %.4f)", velocity[0], velocity[1],
                                    pair_median[0], pair_median[1])
                    else:
                        advance_model_info = {"status": "rejected",
                                              "reason": "long-baseline speed outside 0.85-1.15 of per-pair"}
                elif args.advance_model == "per-pair":
                    velocity = np.median(velocity_array, axis=0)
                    modelled_speed = float(np.hypot(velocity[0], velocity[1]))
                    if pair_speed > 1e-6:
                        steps = steps * (modelled_speed / pair_speed)
                        advance_model_info = {"status": "applied",
                                              "model": "per-pair steps rescaled",
                                              "scale": round(modelled_speed / pair_speed, 5)}
            else:
                advance_model_info = {"status": "unavailable", "reason": "no usable anchors"}
        except Exception as exc:  # a diagnostic must not break the stitch
            advance_model_info = {"status": "failed", "detail": f"{type(exc).__name__}: {exc}"}
            logger.warning("Advance model failed: %s", exc)
    origins = np.vstack((np.zeros(2), -np.cumsum(steps, axis=0)))
    frame_height, frame_width = movie.shape[1:]
    tile_rois: list[tuple[int, int, int, int]] = []  # integer source crop x, y, width, height
    slit_intervals: list[tuple[float, float]] = []
    tile_origins = origins.copy()
    if args.reconstruction_mode == "slit":
        scan_unit = np.median(steps, axis=0)
        scan_unit /= max(float(np.linalg.norm(scan_unit)), 1e-12)
        source_corners = np.array([[0.0, 0.0], [frame_width, 0.0],
                                   [0.0, frame_height], [frame_width, frame_height]])
        source_projection = source_corners @ scan_unit
        advances = np.clip(np.abs(steps @ scan_unit), 1.0, max(frame_width, frame_height))
        slit_nominal_width = max(1, int(round(float(np.median(advances)))))
        slit_search_info = {"mode": args.slit_position, "criterion": "centered"}
        if args.slit_position == "brightest":
            center_projection, selected_score, score_profile, score_centers, candidate_scores = (
                find_brightest_slit_position(movie, scan_unit, slit_nominal_width)
            )
            best_index = int(np.argmax(candidate_scores))
            slit_search_info = {
                "mode": "brightest", "criterion": "maximum rolling median of temporal-median projected intensity",
                "selected_center_projection_px": center_projection,
                "selected_score": selected_score,
                "candidate_count": int(len(candidate_scores)),
                "nominal_width_px": slit_nominal_width,
                "projection_origin_px": float(source_projection.min()),
                "score_profile": score_profile.tolist(),
            }
            logger.info("Brightest slit position: projected center %.2f px, rolling-median intensity %.3f "
                        "(candidate %d/%d)", center_projection, selected_score,
                        best_index + 1, len(candidate_scores))
        else:
            center_projection = 0.5 * (float(source_projection.min()) + float(source_projection.max()))
        slit_search_info["selected_center_projection_px"] = center_projection
        for frame_index in range(len(movie)):
            # Bound each centered strip halfway to its adjacent registered
            # frame centers. Neighboring projected intervals then meet exactly.
            previous_advance = float(advances[max(frame_index - 1, 0)])
            next_advance = float(advances[min(frame_index, len(advances) - 1)])
            roi_start = center_projection - previous_advance / 2.0
            roi_end = center_projection + next_advance / 2.0
            slit_intervals.append((roi_start, roi_end))
            tile_rois.append((0, 0, frame_width, frame_height))
        logger.info("Slit mode uses centered fractional ROI widths from registered advances: %.2f..%.2f px",
                    min(advances), max(advances))
    else:
        slit_search_info = {"mode": args.slit_position, "criterion": "not used; reconstruction mode is overlap"}
        tile_rois = [(0, 0, frame_width, frame_height)] * len(movie)

    if args.reconstruction_mode == "slit":
        bounds = [(tile_origins[i, 0], tile_origins[i, 1],
                   tile_origins[i, 0] + frame_width, tile_origins[i, 1] + frame_height)
                  for i in range(len(movie))]
    else:
        bounds = [(tile_origins[i, 0], tile_origins[i, 1],
                   tile_origins[i, 0] + tile_rois[i][2], tile_origins[i, 1] + tile_rois[i][3])
                  for i in range(len(movie))]
    left = int(np.floor(min(item[0] for item in bounds)))
    top = int(np.floor(min(item[1] for item in bounds)))
    right = int(np.ceil(max(item[2] for item in bounds)))
    bottom = int(np.ceil(max(item[3] for item in bounds)))
    canvas_shape = (bottom - top, right - left)
    logger.info("Panorama bounds: x=[%d,%d), y=[%d,%d), output=%d x %d px",
                left, right, top, bottom, canvas_shape[1], canvas_shape[0])
    accum = np.zeros(canvas_shape, dtype=np.float64)
    weights = np.zeros(canvas_shape, dtype=np.float32)
    if args.reconstruction_mode == "slit" and not args.skip_empirical_lsf:
        full_left = int(np.floor(np.min(origins[:, 0])))
        full_top = int(np.floor(np.min(origins[:, 1])))
        full_right = int(np.ceil(np.max(origins[:, 0]) + frame_width))
        full_bottom = int(np.ceil(np.max(origins[:, 1]) + frame_height))
        full_shape = (full_bottom - full_top, full_right - full_left)
        lsf_accum = np.zeros(full_shape, dtype=np.float32)
        lsf_weights = np.zeros(full_shape, dtype=np.float32)
        logger.info("Building a full-frame overlap reference for LSF extraction: %d x %d px",
                    full_shape[1], full_shape[0])
    else:
        full_left = full_top = 0
        lsf_accum = lsf_weights = None
    edge_x = np.minimum(np.arange(frame_width, dtype=np.float32) + 1,
                        frame_width - np.arange(frame_width, dtype=np.float32))
    edge_y = np.minimum(np.arange(frame_height, dtype=np.float32) + 1,
                        frame_height - np.arange(frame_height, dtype=np.float32))
    edge = np.minimum(edge_y[:, None], edge_x[None, :])
    feather = np.clip(edge / max(1.0, min(frame_height, frame_width) * 0.08), 0.05, 1.0)
    projection_radius = (0.5 * (abs(scan_unit[0]) + abs(scan_unit[1]))
                         if args.reconstruction_mode == "slit" else 0.0)
    if args.reconstruction_mode == "slit" and args.skip_empirical_lsf:
        logger.info("Skipping full-frame overlap reference and empirical edge-LSF estimation")
    ipr_path = out_dir / "panorama_ipr.tif"
    assembly_started = time.perf_counter()
    tile_warp_seconds = 0.0
    overlap_reference_seconds = 0.0
    for index, (frame, (x, y), roi) in enumerate(tqdm(
        zip(movie, tile_origins, tile_rois), total=len(movie),
        desc="Blending panorama" if args.reconstruction_mode == "overlap" else "Assembling slit tiles", unit="frame"
    )):
        roi_x, roi_y, roi_width, roi_height = roi
        tile = frame[roi_y:roi_y + roi_height, roi_x:roi_x + roi_width]
        transform = np.array([[1, 0, x - left], [0, 1, y - top]], dtype=np.float32)
        if args.reconstruction_mode == "slit":
            roi_start, roi_end = slit_intervals[index]
            # Bound the strip analytically along the dominant scan axis first,
            # so neither the mask nor its nonzero bounding box scans a full frame.
            if abs(scan_unit[0]) >= abs(scan_unit[1]):
                scan_coord = (np.arange(frame_width, dtype=np.float64) + 0.5) * scan_unit[0]
                other_coord = (np.arange(frame_height, dtype=np.float64) + 0.5) * scan_unit[1]
                possible = ((scan_coord + other_coord.max() + projection_radius > roi_start)
                            & (scan_coord + other_coord.min() - projection_radius < roi_end))
                active = np.flatnonzero(possible)
                crop_x0, crop_x1 = int(active[0]), int(active[-1]) + 1
                crop_y0, crop_y1 = 0, frame_height
            else:
                scan_coord = (np.arange(frame_height, dtype=np.float64) + 0.5) * scan_unit[1]
                other_coord = (np.arange(frame_width, dtype=np.float64) + 0.5) * scan_unit[0]
                possible = ((scan_coord + other_coord.max() + projection_radius > roi_start)
                            & (scan_coord + other_coord.min() - projection_radius < roi_end))
                active = np.flatnonzero(possible)
                crop_y0, crop_y1 = int(active[0]), int(active[-1]) + 1
                crop_x0, crop_x1 = 0, frame_width
            tile = tile[crop_y0:crop_y1, crop_x0:crop_x1]
            yy_crop, xx_crop = np.ogrid[crop_y0:crop_y1, crop_x0:crop_x1]
            projection_crop = ((xx_crop + 0.5) * scan_unit[0]
                               + (yy_crop + 0.5) * scan_unit[1])
            tile_weight = np.clip(np.minimum(projection_crop + projection_radius, roi_end)
                                  - np.maximum(projection_crop - projection_radius, roi_start),
                                  0.0, 1.0).astype(np.float32)
            transform[0, 2] += crop_x0
            transform[1, 2] += crop_y0
            tile_to_warp = tile.astype(np.float32, copy=False) * tile_weight
        else:
            tile_weight = feather[roi_y:roi_y + roi_height, roi_x:roi_x + roi_width]
            tile_to_warp = tile.astype(np.float32, copy=False)
        tile_started = time.perf_counter()
        region = warp_affine_to_canvas_region(tile_to_warp, transform, canvas_shape)
        weight_region = warp_affine_to_canvas_region(tile_weight, transform, canvas_shape)
        tile_warp_seconds += time.perf_counter() - tile_started
        if region is not None and weight_region is not None:
            dest_x, dest_y, warped = region
            _, _, weight = weight_region
            dest = np.s_[dest_y:dest_y + warped.shape[0], dest_x:dest_x + warped.shape[1]]
            accum[dest] += warped if args.reconstruction_mode == "slit" else warped * weight
            weights[dest] += weight
        if lsf_accum is not None and lsf_weights is not None:
            reference_started = time.perf_counter()
            full_transform = np.array([[1, 0, origins[index, 0] - full_left],
                                       [0, 1, origins[index, 1] - full_top]], dtype=np.float32)
            reference_region = warp_affine_to_canvas_region(
                frame.astype(np.float32, copy=False), full_transform, full_shape
            )
            reference_weight_region = warp_affine_to_canvas_region(feather, full_transform, full_shape)
            if reference_region is not None and reference_weight_region is not None:
                ref_x, ref_y, full_warped = reference_region
                _, _, full_weight = reference_weight_region
                ref_dest = np.s_[ref_y:ref_y + full_warped.shape[0], ref_x:ref_x + full_warped.shape[1]]
                lsf_accum[ref_dest] += full_warped * full_weight
                lsf_weights[ref_dest] += full_weight
            overlap_reference_seconds += time.perf_counter() - reference_started
        logger.debug("Placed frame %d ROI %s at panorama offset (%.2f, %.2f)",
                     index, tile_rois[index], x, y)
        frames_processed = index + 1
        if args.ipr_every and frames_processed % args.ipr_every == 0:
            ipr = np.divide(accum, weights, out=np.zeros_like(accum), where=weights > 0)
            if np.issubdtype(movie.dtype, np.integer):
                ipr = np.clip(np.rint(ipr), np.iinfo(movie.dtype).min,
                              np.iinfo(movie.dtype).max).astype(movie.dtype)
            write_calibrated_tiff(ipr_path, ipr, "YX", metadata)
            logger.info("Updated in-progress panorama after %d/%d frames: %s",
                        frames_processed, len(movie), ipr_path)
    assembly_seconds = time.perf_counter() - assembly_started
    logger.info("Reconstruction timing: total loop %.1fs; tile warp/blend %.1fs; full-frame LSF reference %.1fs",
                assembly_seconds, tile_warp_seconds, overlap_reference_seconds)
    panorama = np.divide(accum, weights, out=np.zeros_like(accum), where=weights > 0)
    slit_coverage_summary = None
    if args.reconstruction_mode == "slit":
        write_calibrated_tiff(out_dir / "slit_coverage.tif", weights, "YX", metadata)
        covered = weights > 1e-6
        row_holes = []
        for row in covered:
            positions = np.flatnonzero(row)
            if len(positions):
                row_holes.append(int(np.count_nonzero(~row[positions[0]:positions[-1] + 1])))
        slit_coverage_summary = {
            "covered_canvas_pixels": int(covered.sum()),
            "uncovered_canvas_pixels": int(covered.size - covered.sum()),
            "minimum_positive_coverage": float(weights[covered].min()) if covered.any() else 0.0,
            "fractional_pixel_cell_coverage": True,
            "rows_with_internal_gaps": int(sum(value > 0 for value in row_holes)),
            "internal_gap_pixels": int(sum(row_holes)),
        }
        logger.info("Slit coverage: %d/%d canvas pixels covered; %d uncovered",
                    covered.sum(), covered.size, covered.size - covered.sum())
        logger.info("Slit coverage within row spans: %d internal gaps across %d rows",
                    slit_coverage_summary["internal_gap_pixels"],
                    slit_coverage_summary["rows_with_internal_gaps"])
    if np.issubdtype(movie.dtype, np.integer):
        panorama = np.clip(np.rint(panorama), np.iinfo(movie.dtype).min, np.iinfo(movie.dtype).max).astype(movie.dtype)
    panorama_write_started = time.perf_counter()
    write_calibrated_tiff(out_dir / "panorama.tif", panorama, "YX", metadata)
    logger.info("Saved panorama: %s (write %.1fs)", out_dir / "panorama.tif",
                time.perf_counter() - panorama_write_started)
    tyx_export_info: dict[str, object] = {"status": "disabled"}
    if args.export_tyx:
        tyx_export_info = export_registered_tyx(
            movie, origins, (left, top, right, bottom), out_dir / "panorama_tyx.tif", metadata,
            args.tyx_dtype,
        )
    lsf_reference = panorama
    if args.reconstruction_mode == "slit":
        if lsf_accum is not None and lsf_weights is not None:
            lsf_reference = np.divide(lsf_accum, lsf_weights, out=np.zeros_like(lsf_accum),
                                      where=lsf_weights > 0)
            if np.issubdtype(movie.dtype, np.integer):
                lsf_reference = np.clip(np.rint(lsf_reference), np.iinfo(movie.dtype).min,
                                        np.iinfo(movie.dtype).max).astype(movie.dtype)
        else:
            lsf_reference = None

    slit_px = max(1, int(round(float(np.median(np.abs(scan_steps))))))
    step_um = None
    physical_size_key = f"physical_size_{axis_name.lower()}_um"
    pixel_size_um = float("nan")
    if physical_size_key in metadata and np.isfinite(float(metadata[physical_size_key])):
        pixel_size_um = float(metadata[physical_size_key])
        step_um = float(np.median(np.abs(scan_steps))) * pixel_size_um

    # Align the selected reconstruction for the user-facing scan-aligned image
    # and deconvolution. In slit mode this must represent the slit reconstruction;
    # the overlap reference remains separate for seam-resistant empirical LSF fitting.
    #
    # The scan axis is the direction the frames were actually placed along, i.e. the
    # placement drift over the run. Taking it from the median per-pair step is wrong
    # when the dy distribution is skewed: many pairs measure 0.0, the mean is +0.09
    # px, and the strip drifts hundreds of pixels, yet the median stays 0 and the
    # "aligned" export keeps the tilt.
    if len(origins) > 1:
        axis_dx = float(origins[-1, 0] - origins[0, 0])
        axis_dy = float(origins[-1, 1] - origins[0, 1])
    else:  # pragma: no cover - a single frame has no axis
        axis_dx = axis_dy = 0.0
    if (not (np.isfinite(axis_dx) and np.isfinite(axis_dy))
            or abs(axis_dx) + abs(axis_dy) < 1e-6):
        axis_dx = float(np.median(steps[:, 0]))
        axis_dy = float(np.median(steps[:, 1]))
    scan_aligned, rotation_deg = rotate_to_scan_axis(panorama, axis_dx, axis_dy)
    scan_axis_info = {
        "axis_dx_px": axis_dx,
        "axis_dy_px": axis_dy,
        "rotation_to_horizontal_deg": float(rotation_deg),
        "source": "cumulative placement drift (origins[-1] - origins[0])",
    }
    logger.info("Scan-aligned export: axis (%.2f, %.2f) px -> rotation %.3f deg",
                axis_dx, axis_dy, rotation_deg)
    scan_aligned_write_started = time.perf_counter()
    write_calibrated_tiff(out_dir / "panorama_scan_aligned.tif", scan_aligned, "YX", metadata)
    logger.info("Scan-aligned panorama write time: %.1fs", time.perf_counter() - scan_aligned_write_started)
    if args.skip_empirical_lsf or lsf_reference is None:
        lsf_scan_aligned = None
    elif args.reconstruction_mode == "slit":
        lsf_scan_aligned = rotate_to_scan_axis(lsf_reference, axis_dx, axis_dy)[0]
    else:
        lsf_scan_aligned = scan_aligned
    deconvolution_info: dict[str, object] = {"status": "disabled"}
    frame_period_s = float(metadata.get("time_increment_s", float("nan")))
    motion_lsf_info: dict[str, object] = {"status": "unavailable", "exposure_ms": args.exposure_ms}
    if np.isfinite(frame_period_s) and frame_period_s > 0:
        blur_lengths_px = np.abs(scan_steps) * (args.exposure_ms / 1000.0) / frame_period_s
        motion_length_px = float(np.median(blur_lengths_px))
        offsets_px_model, motion_kernel = uniform_motion_lsf(motion_length_px)
        offsets_um_model = (offsets_px_model * pixel_size_um if np.isfinite(pixel_size_um)
                            else np.full_like(offsets_px_model, np.nan))
        with (out_dir / "lsf_estimate.csv").open("w", newline="", encoding="utf-8") as stream:
            writer = csv.writer(stream)
            writer.writerow(("offset_px_along_scan", "offset_um_along_scan", "normalized_motion_lsf"))
            writer.writerows(zip(offsets_px_model, offsets_um_model, motion_kernel))
        motion_length_um = motion_length_px * pixel_size_um if np.isfinite(pixel_size_um) else None
        motion_lsf_info = {
            "status": "ok", "model": "uniform line motion integrated over pixel cells",
            "length_px_median": motion_length_px,
            "length_px_p10_p90": [float(v) for v in np.percentile(blur_lengths_px, [10, 90])],
            "length_um_median": motion_length_um,
            "exposure_ms": args.exposure_ms, "frame_period_s": frame_period_s,
            "source": "ECC frame advance scaled by exposure_ms / resolved TIFF frame interval",
            "assumption": "Stage velocity is approximately constant within each exposure.",
        }
        logger.info("Motion-model LSF: %.2f px%s for %.1f ms exposure", motion_length_px,
                    f" ({motion_length_um:.2f} um)" if motion_length_um is not None else "",
                    args.exposure_ms)
        if args.deconvolve:
            restored = deconvolve_scan_axis(scan_aligned, offsets_px_model, motion_kernel,
                                            args.deconvolution_regularization)
            deconvolved_path = out_dir / "panorama_deconvolved.tif"
            write_calibrated_tiff(deconvolved_path, restored, "YX", metadata)
            deconvolution_info = {
                "status": "ok", "method": "scan-axis Tikhonov/Wiener inverse filter",
                "input": "panorama_scan_aligned.tif", "output": deconvolved_path.name,
                "regularization": args.deconvolution_regularization,
                "kernel": "uniform-motion LSF from ECC advance scaled by exposure / frame interval",
                "kernel_length_px": motion_length_px,
                "kernel_length_um": motion_length_um,
                "note": "Floating-point output may contain negative values and ringing; compare with the aligned input.",
            }
            logger.info("Saved scan-axis deconvolution: %s (regularization %.5g)",
                        deconvolved_path, args.deconvolution_regularization)
    else:
        logger.warning("No frame interval in TIFF metadata; cannot scale inter-frame motion to the exposure")
        if args.deconvolve:
            deconvolution_info = {"status": "unavailable", "reason": "frame interval missing from TIFF metadata"}
    expected_lsf_px = (args.expected_lsf_um / pixel_size_um
                       if np.isfinite(pixel_size_um) and pixel_size_um > 0 else 32.0)
    lsf_radius = max(4, min(int(math.ceil(expected_lsf_px * 1.5)), max(4, scan_aligned.shape[1] // 3)))
    lsf_info: dict[str, object] = {
        "status": "unavailable",
        "rotation_to_horizontal_deg": rotation_deg,
        "exposure_ms": args.exposure_ms,
        "expected_lsf_um_for_profile_window": args.expected_lsf_um,
    }
    try:
        if lsf_scan_aligned is None:
            raise RuntimeError("empirical LSF skipped by --skip-empirical-lsf")
        lsf, edge_count = estimate_lsf(lsf_scan_aligned, lsf_radius)
        support_px, fwhm_px, edge_mass = lsf_width(lsf)
        offsets_px = np.arange(len(lsf), dtype=float) - len(lsf) // 2
        offsets_um = (offsets_px * pixel_size_um if np.isfinite(pixel_size_um)
                      else np.full_like(offsets_px, np.nan))
        with (out_dir / "empirical_edge_lsf.csv").open("w", newline="", encoding="utf-8") as stream:
            writer = csv.writer(stream)
            writer.writerow(("offset_px_from_edge", "offset_um_from_edge", "normalized_lsf"))
            writer.writerows(zip(offsets_px, offsets_um, lsf))
        support_um = support_px * pixel_size_um if np.isfinite(pixel_size_um) else None
        fwhm_um = fwhm_px * pixel_size_um if np.isfinite(pixel_size_um) else None
        predicted_blur_um = motion_lsf_info.get("length_um_median")
        lsf_info.update({
            "status": "ok", "edge_profile_count": edge_count,
            "profile_radius_px": lsf_radius,
            "support_99_percent_px": support_px, "fwhm_px": fwhm_px,
            "support_99_percent_um": support_um, "fwhm_um": fwhm_um,
            "profile_window_edge_mass_fraction": edge_mass,
            "profile_window_may_truncate_lsf": edge_mass > 0.02,
            "predicted_motion_blur_um_from_frame_period": predicted_blur_um,
            "interpretation": "Empirical effective LSF includes optical edge blur, motion blur, and reconstruction resampling.",
        })
        logger.info("LSF from %d edges: 99%% support %.2f px%s; FWHM %.2f px%s; window-edge mass %.3f",
                    edge_count, support_px,
                    f" ({support_um:.2f} um)" if support_um is not None else "",
                    fwhm_px, f" ({fwhm_um:.2f} um)" if fwhm_um is not None else "", edge_mass)
    except (RuntimeError, ValueError) as exc:
        lsf_info["reason"] = str(exc)
        logger.warning("LSF extraction unavailable: %s", exc)
    with (out_dir / "pairwise_registration.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow(("frame_from", "frame_to", "dx_px", "dy_px", "registration_metric_value",
                         "interpolated", "motion_source", "failure"))
        for i, (dx, dy) in enumerate(steps):
            motion_source = ("stage_prior" if stage_prior_assigned[i]
                             else "high_intensity_reference" if reference_assigned[i]
                             else "ecc" if valid[i] else "interpolated")
            writer.writerow((i, i + 1, dx, dy, scores[i], not valid[i], motion_source, failures[i]))
    if args.reconstruction_mode == "slit":
        with (out_dir / "slit_tile_rois.csv").open("w", newline="", encoding="utf-8") as stream:
            writer = csv.writer(stream)
            writer.writerow(("frame", "source_x", "source_y", "crop_width_px", "crop_height_px",
                             "panorama_x", "panorama_y", "source_scan_start_px",
                             "source_scan_end_px", "fractional_scan_width_px"))
            for i, (roi, origin) in enumerate(zip(tile_rois, tile_origins)):
                interval = slit_intervals[i]
                writer.writerow((i, *roi, float(origin[0]), float(origin[1]), interval[0], interval[1],
                                 interval[1] - interval[0]))
    report = {
        "input": str(input_paths[0].resolve()),
        "input_files": metadata.get("source_files", [str(path.resolve()) for path in input_paths]),
        "input_shape_tyx": list(movie.shape), "preprocessing": preprocessing_info,
        "output_tiff_metadata": {
            "format": "ImageJ-compatible TIFF metadata, matching RTASPT's processed-stack writer",
            "axes": "YX for images; TYX for panorama_tyx.tif",
            "pixel_size_x_um": metadata.get("physical_size_x_um"),
            "pixel_size_y_um": metadata.get("physical_size_y_um"),
            "pixel_size_source": "input OME PhysicalSize or ImageJ unit and resolution tags",
            "time_increment_s": metadata.get("time_increment_s"),
            "unavailable_calibration": "spatial resolution tags omitted when input pixel size is unavailable",
        },
        "selected_frame_range_start_stop": metadata["selected_frame_range_start_stop"],
        "input_metadata": metadata, "panorama_shape_yx": list(panorama.shape),
        "panorama_coordinate_origin_in_frame0_px": [left, top],
        "reconstruction_mode": args.reconstruction_mode,
        "reconstruction_performance": {
            "assembly_loop_seconds": float(assembly_seconds),
            "tile_warp_blend_seconds": float(tile_warp_seconds),
            "full_frame_lsf_reference_seconds": float(overlap_reference_seconds),
            "full_frame_lsf_reference_built": bool(lsf_accum is not None),
        },
        "registration": ("Adjacent-frame phase cross-correlation; translation-only." if args.method == "pcc" else
                         "Adjacent-frame translation-only ECC; high-score directional fits define a global motion reference for low-score or failed fits; optional coarse pixel-binned prior is disabled by default."),
        "registration_method": args.method,
        "pcc_upsample": args.pcc_upsample,
        "generated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "ecc_stopping_criteria": ({"max_iterations": args.ecc_max_iterations,
                                   "epsilon": args.ecc_epsilon,
                                   "prior_downsample": args.ecc_prior_downsample,
                                   "refinement_downsample": args.downsample,
                                   "prior_method": ("area-downsampled translation-only ECC; configured along-track seed with cross-track held to previous estimate"
                                                    if args.ecc_prior_downsample > args.downsample and scan_direction != "auto" else
                                                    "area-downsampled translation-only ECC" if args.ecc_prior_downsample > args.downsample else "disabled"),
                                   "high_intensity_anchor_score": args.ecc_anchor_score,
                                   "failed_pair_policy": args.failed_pair_policy}
                                  if args.method == "ecc" else None),
        "high_intensity_motion_reference": (high_intensity_reference_info if args.method == "ecc" else None),
        "motion_prior": stage_prior_info,
        "reconstruction_details": (
            "Full registered frames with feather-weighted overlap blending."
            if args.reconstruction_mode == "overlap" else
            "Centered strips are perpendicular to the median scan vector, bounded halfway between adjacent registered frame centers, and retain full cumulative 2D registered translations; pixel-cell coverage weights limit resampling seams without feather blending."
        ),
        "straightline_course": {"requested_direction": requested_scan_direction,
                                "direction": scan_direction, "direction_inference": direction_inference,
                                "cross_track_tolerance_px": args.straightline_tolerance_px,
                                "rejected_pair_count": int(sum("straight-line course" in (failure or "")
                                                                or "opposite to configured" in (failure or "")
                                                                or "not part of a " in (failure or "")
                                                                for failure in failures))},
        "global_motion_consistency": {
            "window_pairs": args.global_consistency_window,
            "sigma": args.global_consistency_sigma,
            "minimum_deviation_px": args.global_consistency_min_px,
            "minimum_advance_fraction": args.global_min_advance_fraction,
            "initial_pass": global_consistency_info,
            "post_retry_pass": final_global_info,
        },
        "registration_metric_column": "registration_metric_value (ECC correlation score; PCC registration error)",
        "ecc_successful_pairs": int(valid.sum()), "ecc_interpolated_pairs": int((~valid).sum()),
        "ecc_high_intensity_reference_pairs": int(reference_assigned.sum()),
        f"{axis_name.lower()}_advance_px_median": float(np.median(np.abs(scan_steps))),
        f"{axis_name.lower()}_advance_px_p10_p90": [float(v) for v in np.percentile(np.abs(scan_steps), [10, 90])],
        "slit_roi": {"axis": axis_name, "width_px_nominal": slit_px,
                     "position_search": slit_search_info,
                     "used_for_reconstruction": args.reconstruction_mode == "slit",
                     "per_frame_widths_px": ([interval[1] - interval[0] for interval in slit_intervals]
                                              if args.reconstruction_mode == "slit" else []),
                     "per_frame_rois_xywh": (tile_rois if args.reconstruction_mode == "slit" else []),
                     "height_px": int(movie.shape[1] if scan_axis == 0 else movie.shape[2]),
                     "x_origin_px": int((movie.shape[2] - slit_px) // 2) if scan_axis == 0 else 0,
                     "y_origin_px": int((movie.shape[1] - slit_px) // 2) if scan_axis == 1 else 0,
                     "interpretation": "Nominal slit width equals median measured frame advance; slit reconstruction uses a per-frame width."},
        "median_advance_um_if_ome_calibrated": step_um,
        "scan_axis_alignment": scan_axis_info,
        "advance_bias_correction": advance_model_info,
        "lsf_estimate": lsf_info,
        "motion_lsf_model": motion_lsf_info,
        "deconvolution": deconvolution_info,
        "tyx_export": tyx_export_info,
        "slit_coverage": slit_coverage_summary,
        "limitations": ["Image-only ECC measures apparent content motion, which includes the stated motion blur.",
                        "Absolute scale is unavailable unless OME or ImageJ physical pixel calibration is present.",
                        "The empirical edge-derived LSF includes optical edge blur and reconstruction interpolation; it is not a pure motion kernel.",
                        "Slit-mode ROI widths use interpolated values for failed or rejected pair fits."],
    }
    (out_dir / "registration_report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    logger.info("Nominal slit ROI: axis=%s, width=%d px; median advance=%.2f px/frame",
                axis_name, slit_px, float(np.median(np.abs(scan_steps))))
    if step_um is None:
        logger.warning("No usable OME %s pixel calibration; slit width in micrometers was not calculated", axis_name)
    else:
        logger.info("Median %s advance: %.3f um/frame", axis_name, step_um)
    logger.info("Saved scan-aligned panorama and LSF profiles: %s, %s, %s",
                out_dir / "panorama_scan_aligned.tif", out_dir / "lsf_estimate.csv",
                out_dir / "empirical_edge_lsf.csv")
    logger.info("Saved fit table and report: %s, %s", out_dir / "pairwise_registration.csv",
                out_dir / "registration_report.json")
    if args.reconstruction_mode == "slit":
        logger.info("Saved per-frame slit ROIs: %s", out_dir / "slit_tile_rois.csv")
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())


