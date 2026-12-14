"""Offline nominal-488 field relocation experiment. Run from the bundle root."""
import csv
import hashlib
from pathlib import Path

import cv2 as cv
import numpy as np

OUT = Path(__file__).parent
DATA = Path("08_session_logs/20261212T_ix83_live_cells_561_2mm/survey_live/survey_488_parallel.png").parent
R = 64
Y, X = np.mgrid[-R:R+1, -R:R+1].astype("f")
cv.setNumThreads(1)
cv.ocl.setUseOpenCL(False)


def survey():
    path = DATA / "survey_488_parallel.png"
    assert hashlib.sha256(path.read_bytes()).hexdigest() == (
        "4b5752f4a909d711b32443cda2f2ec0dd42102bf671cc4ae6430c8abb6c8727a"
    )
    a = cv.imread(str(path), 0)[108:2128, 104:2100]
    # Suppress acquisition grid cues before generating either side of the pair.
    seams = (a.max(0) == 0) | (a.max(1)[:, None] == 0)
    mask = cv.dilate(seams.astype("uint8"), np.ones((5, 5), "uint8"))
    a = cv.inpaint(a, mask, 5, cv.INPAINT_NS)
    return cv.resize(a, (512, 512), interpolation=cv.INTER_AREA).astype("f")


def smooth(a, sigma):
    return cv.GaussianBlur(a, (0, 0), sigma)


def earlier(a, x, y, seed, case):
    rng = np.random.default_rng(seed)
    scale = rng.uniform(1.03, 1.24)
    angle = rng.uniform(-6, 6)
    warp = 0 if case in ("control", "prune", "mask") else 3
    if not warp:
        scale, angle = 1., 0.
    if case == "severe":
        scale, warp = 1.32, 7
    c, s = scale * np.array([np.cos(np.deg2rad(angle)), np.sin(np.deg2rad(angle))])
    def displacement():
        z = cv.resize(rng.normal(size=(5, 5)).astype("f"), X.shape, interpolation=cv.INTER_CUBIC)
        return warp * (z - z[R, R])

    u = x + c*X - s*Y + displacement()
    v = y + s*X + c*Y + displacement()
    assert min(u.min(), v.min()) >= 0 and max(u.max(), v.max()) < 511
    q = cv.remap(a, u.astype("f"), v.astype("f"), cv.INTER_LINEAR)
    if case in ("prune", "combined", "severe"):
        # Randomly thin patches of signal and shrink surviving bright structures.
        keep = rng.random((24, 24)) > (0.6 if case == "severe" else 0.32)
        weight = smooth(cv.resize(keep.astype("f"), X.shape, interpolation=cv.INTER_NEAREST), 0.9)
        q = 14 + weight * np.maximum(cv.erode(q, np.ones((3, 3), "uint8")) - 14, 0)
    valid = np.ones_like(q, dtype="f")
    if case in ("mask", "combined", "severe"):
        i, j = rng.integers(0, 73, 2)
        valid[max(i-4, 0):i+60, max(j-4, 0):j+60] = 0
        q[i:i+56, j:j+56] = 14
    if case == "redraw":
        # Keep only local density. Sample fresh spot positions and sizes.
        rate = smooth(np.clip((q-20)/90, 0, 1), 4)
        q = np.full_like(rate, 14)
        for radius in (1, 2):
            points = (rng.random(rate.shape) < .035*rate).astype("f")
            q += smooth(points, radius) * (600*radius)
    q = np.clip(q * rng.uniform(.7, 1.2) + rng.normal(0, 5, q.shape), 0, 255)
    return q.astype("f"), scale, angle, valid


def locate(a, q, search, valid=None):
    # Template-to-map similarity about the template centre, x right and y down.
    h = 52
    scores = []
    params = []
    for scale in ([1., 1.12, 1.24] if search else [1.]):
        for angle in ([-6, 0, 6] if search else [0]):
            m = cv.getRotationMatrix2D((R, R), -angle, scale)
            m[:, 2] += h - R
            t = cv.warpAffine(q, m, (2*h+1, 2*h+1))
            if valid is None:
                z = cv.matchTemplate(a, t, cv.TM_CCOEFF_NORMED)
            else:
                mask = cv.warpAffine(valid, m, t.shape, flags=cv.INTER_NEAREST)
                centered = mask * (t - (t*mask).sum()/mask.sum())
                numerator = cv.matchTemplate(a, centered, cv.TM_CCORR)
                total = cv.matchTemplate(a, mask, cv.TM_CCORR)
                squares = cv.matchTemplate(a*a, mask, cv.TM_CCORR)
                variance = np.maximum(squares - total**2/mask.sum(), 1e-5)
                z = numerator / np.sqrt(variance * max((centered**2).sum(), 1e-5))
            scores.append(z)
            params.append((scale, angle))
    heat = np.max(scores, axis=0)
    _, score, _, (i, j) = cv.minMaxLoc(heat)
    fit = params[np.argmax([z[j, i] for z in scores])]
    cv.circle(heat, (i, j), 30, -2, -1)
    return i+h, j+h, score, score - float(heat.max()), *fit


def density(a):
    return smooth(np.clip((a - 22) / 65, 0, 1), 3.5)


def save(name, rows):
    with (OUT / name).open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def benchmark():
    a = survey()
    d = density(a)
    fine = smooth(np.minimum(a, 120), 1.5)
    rows = []
    examples = []
    for case in ("control", "prune", "mask", "warp", "redraw", "combined", "severe", "absent"):
        for k in range(36):
            rng = np.random.default_rng(48800 + k)
            x, y = (130 + np.array([k % 6, k // 6])*50 + rng.integers(-10, 11, 2)).tolist()
            if case == "absent":
                # A real query from one side searched only on the opposite side.
                x = 108 if k % 2 else 404
                y = int(rng.integers(100, 412))
            q, scale, angle, valid = earlier(a, x, y, 8200+k, case)
            for method, target, template in (("raw", a, q), ("density", d, density(q)),
                                             ("similarity", d, density(q)),
                                             ("blind", fine, smooth(np.minimum(q, 120), 1.5)),
                                             ("fine", fine, smooth(np.minimum(q, 120), 1.5))):
                start, end = (0, 512)
                if case == "absent":
                    start, end = (256, 512) if x < 256 else (0, 256)
                i, j, score, gap, sf, af = locate(
                    target[:, start:end], template, method in ("similarity", "fine", "blind"),
                    valid if method == "fine" and not valid.all() else None
                )
                i += start
                err = np.hypot(i-x, j-y) if case != "absent" else None
                accepted = score >= .55 and gap >= .08
                rows.append(dict(case=case, site=k, method=method, x=x, y=y, scale=scale,
                                 degrees=angle, fit_x=i, fit_y=j, fit_scale=sf, fit_degrees=af,
                                 error=err, score=score, gap=gap, accepted=int(accepted)))
                if case == "control":
                    assert err <= 2
                if case == "combined" and method == "fine":
                    examples.append((err, q, x, y, i, j, sf, af, accepted))
    save("trials.csv", rows)
    summary = []
    for case, method in dict.fromkeys((r["case"], r["method"]) for r in rows):
        group = [r for r in rows if (r["case"], r["method"]) == (case, method)]
        errors = [r["error"] for r in group if r["error"] is not None]
        med, p90 = np.round(np.percentile(errors, [50, 90]), 2) if errors else ("", "")
        passed = [r for r in group if r["accepted"]]
        good = lambda r: r["error"] is not None and r["error"] <= 8
        summary.append(dict(case=case, method=method, n=len(group), median=med, p90=p90,
                            within8=sum(map(good, group)), accepted=len(passed),
                            wrong_accepted=sum(not good(r) for r in passed)))
        print(*summary[-1].values())
    save("summary.csv", summary)
    figure(a, sorted(examples, key=lambda e: e[0]))


def figure(a, examples):
    canvas = np.full((630, 936, 3), 245, "uint8")
    def label(x, y, msg):
        cv.putText(canvas, msg, (x, y), cv.FONT_HERSHEY_SIMPLEX, .59, (50, 40, 25), 1, cv.LINE_AA)
    for k, title in enumerate(("Recorded 488", "Simulated earlier", "Density overlay")):
        label(20+306*k, 27, title)
    for row, (err, q, x, y, i, j, sf, af, ok) in enumerate((examples[17], examples[-1])):
        top = 42+295*row
        m = cv.getRotationMatrix2D((R, R), -af, sf)
        m[:, 2] += [i-x, j-y]
        aligned = cv.warpAffine(density(q), m, q.shape)
        ref = a[y-R:y+R+1, x-R:x+R+1]
        green = density(ref)
        rgb = cv.merge((aligned, green, aligned))
        for k, panel in enumerate((ref/155, q/155, rgb)):
            tile = cv.resize(np.clip(255*panel, 0, 255).astype("uint8"), (246, 246))
            left = 20+306*k
            canvas[top:top+246, left:left+246] = tile if k == 2 else tile[:, :, None]
        cv.drawMarker(canvas, (755, top+123), (255,255,255), cv.MARKER_CROSS, 16, 1)
        cv.circle(canvas, (755+round((i-x)*246/129), top+123+round((j-y)*246/129)), 9, (0,165,255), 2)
        label(20, top+271, f"Site error {err:.1f} px     " + ("Retained" if ok else "Rejected"))
    assert cv.imwrite(str(OUT / "comparison.png"), canvas)


def revisits():
    """Blind retrieval against all 544 survey frames in camera orientation."""
    digest = hashlib.sha256()
    def tile(index):
        data = (DATA / f"{index:04}_488.tif").read_bytes()
        digest.update(data)
        im = cv.imdecode(np.frombuffer(data, np.uint8), -1)[14:1015, 16:501]
        return cv.resize(im.astype("f"), (61, 125), interpolation=cv.INTER_AREA)

    gallery = [tile(i) for i in range(544)]
    rows = []
    for index, expected in [(544, 77), (545, 488)]:
        q = tile(index)
        contrast = float(np.percentile(q, 95) - np.percentile(q, 5))
        template = smooth(q, 1.5)[6:-6, 6:-6]
        scores = [cv.minMaxLoc(cv.matchTemplate(smooth(g, 1.5), template,
                                                cv.TM_CCOEFF_NORMED)) for g in gallery]
        order = sorted(range(len(scores)), key=lambda i: -scores[i][1])
        win, second = order[:2]
        _, peak, _, (x, y) = scores[win]
        gap = peak - scores[second][1]
        rows.append(dict(query=index, expected=expected, rank=order.index(expected)+1,
                         best=win, score=peak, gap=gap, contrast=contrast,
                         accepted=int(contrast >= 25 and peak >= .55 and gap >= .08),
                         dx=x-6, dy=y-6))
        print(rows[-1])
    print("TIFF sequence SHA256", digest.hexdigest())
    save("revisits.csv", rows)


if __name__ == "__main__":
    revisits()
    benchmark()
