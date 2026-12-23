"""Run from the project directory. All image coordinates refer to full resolution."""
from pathlib import Path
import argparse
import csv
import json
import cv2 as cv
import numpy as np
from report import make_report

OUT = Path("results")
PATTERN = (9, 6)


def read_photo(path, size=None):
    image = cv.imread(str(path))
    if image is None or (size and image.shape[1::-1] != size):
        raise ValueError(f"Check file, resolution and orientation: {path}")
    return image


def corners(image, path):
    gray = cv.cvtColor(image, cv.COLOR_BGR2GRAY)
    found, points = cv.findChessboardCornersSB(gray, PATTERN)
    if not found:
        raise ValueError(f"Show all 54 inner corners clearly: {path}")
    return points.reshape(-1, 2)


def calibrate(files, grid):
    size = read_photo(files[0]).shape[1::-1]
    views = [corners(read_photo(f, size), f) for f in files]
    rms, K, dist, rotations, translations = cv.calibrateCamera(
        [grid] * len(files), views, size, None, None)
    errors = []
    for points, r, t in zip(views, rotations, translations):
        projected, _ = cv.projectPoints(grid, r, t, K, dist)
        delta = projected.reshape(-1, 2) - points
        errors.append(float(np.sqrt(np.mean(np.sum(delta**2, axis=1)))))
    return size, K, dist, rms, errors


def pick(image, name):
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(12, 8))
    ax.imshow(cv.cvtColor(image, cv.COLOR_BGR2RGB))
    ax.set_title(f"{name} | Click both ends of the measured edge, then Enter. Right-click to undo.")
    points = plt.ginput(-1, timeout=0)
    plt.close(fig)
    return points


def measure(image, grid, points, name):
    # Map corrected pixel coordinates onto the printed plane in millimetres.
    H, _ = cv.findHomography(corners(image, name), grid[:, :2])
    if H is None:
        raise ValueError(f"Unusable board geometry: {name}")
    p = np.asarray(points, dtype=np.float64)
    if p.shape != (2, 2) or not np.all((p >= 0) & (p < image.shape[1::-1])):
        raise ValueError(f"Select exactly two points inside {name}")
    a, b = cv.perspectiveTransform(p[None], H)[0]
    length = float(np.linalg.norm(a - b))
    if not np.isfinite(length) or length <= 0:
        raise ValueError("Invalid length")
    start, end = np.rint(p).astype(int)
    width = max(2, image.shape[1] // 400)
    cv.line(image, tuple(start), tuple(end), (0, 60, 255), width)
    for point in (start, end):
        cv.circle(image, tuple(point), 2 * width, (0, 60, 255), -1)
    return length


def run(square, replay):
    if not np.isfinite(square) or square <= 0:
        raise ValueError("Enter the measured square side in mm")
    files = sorted(f for f in Path("data/calibration").iterdir()
                   if f.suffix.lower() in {".jpg", ".jpeg", ".png"})
    if len(files) != 20:
        raise ValueError("Provide 20 calibration photos")
    with open("ruler.csv", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    if len(rows) != 5 or len({r["image"] for r in rows}) != 5:
        raise ValueError("List five different photos in ruler.csv")
    refs = [float(row["ruler_mm"]) for row in rows]
    if not all(np.isfinite(x) and x > 0 for x in refs):
        raise ValueError("Check ruler measurements")
    grid = np.zeros((54, 3), np.float32)
    grid[:, :2] = np.mgrid[:9, :6].T.reshape(-1, 2) * square
    size, K, dist, rms, errors = calibrate(files, grid)
    print("Camera matrix (px)\n", K, "\nRMS (px)", rms)
    OUT.mkdir(exist_ok=True)
    cache = OUT / "points.json"
    clicks = json.loads(cache.read_text()) if replay else {}
    results = []
    for i, (row, ref) in enumerate(zip(rows, refs), 1):
        name = row["image"]
        raw = read_photo(Path("data/objects") / name, size)
        fixed = cv.undistort(raw, K, dist)
        if not replay:
            clicks[name] = pick(fixed, name)
        length = measure(fixed, grid, clicks[name], name)
        error = abs(length - ref)
        results.append([name, ref, length, error, 100 * error / ref])
        print(results[-1])
        pair = np.hstack([raw, fixed])
        if not cv.imwrite(str(OUT / f"pair{i}.jpg"), pair):
            raise IOError("Cannot save image")
    cache.write_text(json.dumps(clicks, indent=2))
    camera = dict(size=size, square_mm=square, matrix=K.tolist(),
                  distortion=dist.ravel().tolist(), rms_px=rms,
                  per_view_px=dict(zip([f.name for f in files], errors)))
    (OUT / "camera.json").write_text(json.dumps(camera, indent=2))
    with (OUT / "errors.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["image", "ruler_mm", "estimated_mm", "absolute_mm", "absolute_pct"])
        writer.writerows(results)
    mae, mape = np.mean([r[3:] for r in results], axis=0)
    make_report(camera, results, mae, mape)
    path = Path("README.md")
    intro = path.read_text(encoding="utf-8").split("<!-- metrics -->")[0]
    path.write_text(intro + f"<!-- metrics -->\nRMS = {rms:.4f} px | MAE = {mae:.3f} mm | MAPE = {mape:.2f}%\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--square", type=float, required=True, help="Measured side in mm")
    parser.add_argument("--replay", action="store_true", help="Reuse saved endpoints")
    args = parser.parse_args()
    run(args.square, args.replay)
