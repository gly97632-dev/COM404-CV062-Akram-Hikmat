# COM404-CV062 · Camera calibration and measuring real sizes

Akram Hikmat Ali Hussein Al-Jubouri

## Problem
Estimate planar edge lengths in millimetres using camera calibration, lens correction and a homography from image pixels to a known plane.

## Dataset
**Simulation only.** No phone photographs or ruler readings were collected. The required self-collected data could not be acquired in time. The program `generate_demo.py` creates 20 synthetic checkerboard views (9 × 6 inner corners, 24 mm virtual squares), five simulated rectangular objects with true edge lengths of 35, 50, 65, 80 and 100 mm, and known camera distortion. Reference lengths in `ruler.csv` are virtual ground truth. The results cannot establish physical phone measurement accuracy.

## Run
With Python 3.11 or 3.12, from the folder containing the source files:

```bash
python -m pip install -r requirements.txt
python generate_demo.py
```

The script generates the images, calibrates the camera, undistorts, measures, evaluates and creates `report.pdf`. In the simulation, projected endpoints are rounded to the nearest pixel. The original program also supports actual phone photos and manual point selection:
```bash
python main.py --square 24
```
For a physical experiment replace the synthetic images with 20 actual calibration photos and five object photos, use the measured square side, enter separately measured reference lengths in ruler.csv and choose the ends of the edges manually. In the object photos the board and edges must be on the same plane. Keep camera resolution, lens, focus and zoom fixed.

## Results
The full-size before/after images and tables are in `results/`. See camera.json for the camera matrix, distortion and reprojection errors; errors.csv for length errors; and report.pdf for the two-page summary.

## Sources
- OpenCV Camera Calibration tutorial: https://docs.opencv.org/4.x/dc/dbb/tutorial_py_calibration.html
- OpenCV calib3d: https://docs.opencv.org/4.x/d9/d0c/group__calib3d.html
- Dataset: original deterministic synthetic generator `generate_demo.py` (seed 62).
- AI assistance: ChatGPT helped write and test the code and generate the documentation and report.
<!-- metrics -->
RMS = 0.1597 px | MAE = 0.260 mm | MAPE = 0.40%
