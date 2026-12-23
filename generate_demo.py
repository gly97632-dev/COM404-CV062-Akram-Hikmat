"""Generate 20 virtual checkerboard views and five virtual planar objects.
No phone or ruler measurements are represented by these synthetic data.
"""
from pathlib import Path
import csv
import json
import cv2 as cv
import numpy as np
from main import run, calibrate, read_photo

SIZE = (960, 720)
K = np.array([[850., 0., 480.], [0., 830., 360.], [0., 0., 1.]])
DIST = np.array([-0.22, 0.07, 0.001, -0.002, 0.0])
rng = np.random.default_rng(62)
# For each distorted output pixel, find its location in the clean image.
yy, xx = np.indices(SIZE[::-1], dtype=np.float32)
pix = np.stack((xx, yy), axis=-1).reshape(-1, 1, 2)
mapping = cv.undistortPoints(pix, K, DIST, P=K).reshape(*SIZE[::-1], 2)
board = Path("data/calibration")
objects = Path("data/objects")
board.mkdir(parents=True, exist_ok=True)
objects.mkdir(parents=True, exist_ok=True)
Path("results").mkdir(exist_ok=True)
lengths = [35., 50., 65., 80., 100.]
endpoints = {}
for i in range(25):
    image = np.full((SIZE[1]*2, SIZE[0]*2, 3), 175, np.uint8)
    r = rng.uniform(-0.42, 0.42, 3)
    t = np.array([-96. + rng.uniform(-75, 45),
                  -60. + rng.uniform(-65, 65),
                  rng.uniform(470, 720)])
    if i >= 20:
        t[0] -= 35
        t[2] += 30

    def project(points, distortion=None):
        xyz = np.float64([[x, y, 0.] for x, y in points])
        return cv.projectPoints(xyz, r, t, K, distortion)[0].reshape(-1, 2)

    for a in range(-1, 9):
        for b in range(-1, 6):
            points = [(24*(a+x), 24*(b+y)) for x,y in [(0,0),(1,0),(1,1),(0,1)]]
            p = np.int32(np.round(2 * project(points)))
            cv.fillConvexPoly(image, p, (255*((a+b)%2),)*3)
    if i >= 20:
        name = f"object{i-19}.jpg"
        length = lengths[i-20]
        edge = [(220., -12.), (220., -12.+length)]
        rect = [edge[0], (255., -12.), (255., -12.+length), edge[1]]
        cv.fillConvexPoly(image, np.int32(np.round(2*project(rect))), (95,145,195))
        endpoints[name] = project(edge, DIST)
        path = objects / name
    else:
        path = board / f"board{i+1:02}.jpg"
    clean = cv.resize(image, SIZE, interpolation=cv.INTER_AREA)
    distorted = cv.remap(clean, mapping, None, cv.INTER_LINEAR, borderMode=cv.BORDER_CONSTANT, borderValue=(175,175,175))
    if not cv.imwrite(str(path), distorted):
        raise OSError(path)

grid = np.zeros((54,3), np.float32)
grid[:,:2] = np.mgrid[:9,:6].T.reshape(-1,2)*24.
_, estimated_K, estimated_dist, _, _ = calibrate(sorted(board.glob("*.jpg")), grid)
# Transform projected ground-truth endpoints into the estimated corrected image.
# Round to the nearest pixel to simulate finite-resolution endpoint selection.
clicks = {name: np.round(cv.undistortPoints(p.reshape(-1,1,2),
    estimated_K, estimated_dist, P=estimated_K).reshape(-1,2)).tolist()
    for name,p in endpoints.items()}
Path("results/points.json").write_text(json.dumps(clicks, indent=2))
with open("ruler.csv", "w", newline="") as f:
    writer = csv.writer(f)
    writer.writerow(["image", "ruler_mm"])
    writer.writerows(zip(endpoints, lengths))
run(24., True)
