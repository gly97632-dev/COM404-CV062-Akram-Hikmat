from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import ImageReader


def make_report(cam, rows, mae, mape):
    c = Canvas("report.pdf", pagesize=A4)
    navy, teal = "#142F4A", "#007566"

    def line(y, text, size=11, bold=False, x=42, color=navy):
        c.setFillColor(color)
        c.setFont("Helvetica-Bold" if bold else "Helvetica", size)
        c.drawString(x, y, text)

    def title(page, text):
        line(793, "COM404    /    CV-062                                      AKRAM HIKMAT ALI HUSSEIN AL-JUBOURI", 10, True, color=teal)
        line(744, text, 25, True)
        c.setStrokeColor(teal)
        c.line(42, 727, 553, 727)
        line(30, f"COM404     /     Geometry & matching                                                          {page}    /    2", 10)

    def heading(y, text):
        line(y, text, 15, True, color=teal)

    title(1, "Camera calibration and real sizes")
    heading(690, "Problem and data")
    line(664, "Estimate the length of a planar edge from an image and compare with its known length.")
    line(644, f"Synthetic dataset: 20 calibration views and five object views, {cam['size'][0]} x {cam['size'][1]} pixels.")
    line(624, f"Virtual target: 9 x 6 inner corners. Defined square side: {cam['square_mm']:.4f} mm.")
    heading(577, "Method")
    for i, s in enumerate([
        "1. Detect 54 inner corners in each calibration view. Assign coordinates in mm with Z = 0.",
        "2. Fit camera intrinsics and lens distortion by minimizing squared reprojection errors.",
        "3. Undistort each object image and detect the board again in the corrected image.",
        "4. Fit a homography from those pixels to the board plane. Map both selected endpoints.",
        "5. Compute their Euclidean distance. Compare to the simulated reference length."]):
        line(549-21*i, s)
    heading(414, "Camera matrix K  /  pixels")
    for i, row in enumerate(cam["matrix"]):
        for j, v in enumerate(row):
            line(380-i*24, f"{v:.3f}", 14, True, 60+j*145)
    line(290, "Distortion coefficients (k1, k2, p1, p2, k3)", 12, True)
    line(268, "     ".join(f"{v:.6f}" for v in cam["distortion"]))
    line(218, f"Reprojection RMS     {cam['rms_px']:.4f} px", 16, True, color=teal)
    line(194, "This summarizes pixel residuals across 1,080 corners. It does not measure length accuracy.")
    line(148, "Simulation only: no phone or ruler data were collected.", 11, True, color=teal)
    line(122, "Sources and AI assistance", 12, True)
    line(102, "OpenCV calibration guide: https://docs.opencv.org/4.x/dc/dbb/tutorial_py_calibration.html", 10)
    line(84, "OpenAI ChatGPT assisted with Python code, synthetic testing, documentation and report generation.", 10)
    c.showPage()
    title(2, "Measurement accuracy")
    xs = [42, 128, 248, 366, 472]
    for x, t in zip(xs, ["View", "True (mm)", "Image (mm)", "Error (mm)", "Error (%)"]):
        line(694, t, 11, True, x, teal)
    for i, row in enumerate(rows):
        for x, t in zip(xs, [str(i+1)] + [f"{v:.3f}" for v in row[1:]]):
            line(668-24*i, t, 11, False, x)
    line(534, f"Mean absolute error   {mae:.3f} mm         Mean absolute percentage error   {mape:.2f}%", 13, True, color=teal)
    line(509, "Error = |image length - true length|. Percentage error = 100 x error / true length.", 10)
    worst = max(range(5), key=lambda i: rows[i][3])
    heading(466, f"View {worst+1}   /   Largest absolute error")
    img = ImageReader(f"results/pair{worst+1}.jpg")
    w, h = img.getSize()
    scale = min(510/w, 202/h)
    c.drawImage(img, (595-w*scale)/2, 342-h*scale/2, w*scale, h*scale)
    line(220, "Left: original. Right: corrected image with the selected segment in red.", 10)
    heading(182, "Interpretation and limits")
    diff = rows[worst][2] - rows[worst][1]
    line(157, f"View {worst+1} differs from the true length by {diff:+.3f} mm (estimate minus reference).")
    line(137, f"{sum(r[2]>r[1] for r in rows)} of 5 estimates exceed the true value. The simulation does not establish phone accuracy.")
    line(117, "Synthetic points are rounded to pixels; real photographs may have blur, noise and ruler error.")
    line(97, "A raised edge violates the plane assumption. Wrong square size scales every estimate.")
    c.save()
