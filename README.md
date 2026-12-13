# Printed Filament · Coil Generator

Local proof of concept for printing a flat spiral of filament from scrap stock, then feeding it back through a printer. It produces one millimetre-scale STEP solid with smooth CAD surfaces, not a tessellated mesh or printer G-code. This version handles geometry only; material patterns and colour changes are not implemented.

## Run on Windows

Install 64-bit Python 3.12, then run in this folder:

~~~powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
~~~

Open **http://127.0.0.1:8765** and select **Download STEP**. The app listens only on this PC. On Linux/macOS use `python3 -m venv .venv` and `.venv/bin/python` in place of the Windows commands. A STEP export can take a little time, especially with a full bed.

CLI example: `python coil.py --od 232 --id 80 --diameter 1.8 --flat 0.6 --gap 0.6 --output coil.step`. Use `--metrics-only` for numbers without running the CAD kernel, and `--help` for ear parameters.

## Default geometry

| Input | Default | Interpretation |
|---|---:|---|
| Coil OD / ID | 232 / 80 mm | Nominal diameters at the outer and inner edges of the strand, excluding the ears. |
| Printed cross-section | 1.80 mm | Diameter before cutting the flat. This is also the maximum nominal strand width. |
| Bed flat | 0.60 mm | Chord width, not cutting depth. The flat sits at Z = 0. |
| Gap | 0.60 mm | Nominal radial gap between turns. |
| Ear OD / bore / height | 4.00 / 2.70 / 1.00 mm | Tangential join and 0.65 mm nominal radial wall. Both ears are part of the solid. |

The underlying path is an Archimedean spiral represented by a smooth cubic spline; the curved cross-section is rational circular geometry. The planar underside is preserved. The app previews a centred 256 mm square bed and its 10 mm keep-out. Ears may extend beyond the circular OD/ID; inspect the full rectangle and any printer-specific exclusion zones in the slicer. Default output: around **15.15 m** or **47.4 g** at 1.24 g/cm³ PLA density, excluding ears and purge. Keep the coil ID large enough for the material and the feed path; the app does not set a safe universal minimum. A loose gravity-supported cone matching the natural coil diameter is a practical starting point for feed testing. Don't clamp the turns to control them.

### Cross-section and extrusion

For radius *r* and flat width *w*, the center is `a = sqrt(r² − (w/2)²)` above the bed. The retained area is `πr² − [r² acos(a/r) − a(w/2)]`. Divide by `π(1.75/2)²` for the displayed ratio. Default result: **2.524 mm², 1.0493×**, with a geometric starting estimate of **95.3% flow** if the consuming slicer still assumes a 1.75 mm diameter. Use either equivalent diameter or flow compensation, not both. Actual printing and feeding require calibration: measure several cross-sections, inspect the thickest direction and give the feed path enough clearance.

### Slicer comparison

1. Import the STEP without rotating it, and drop it onto the build plate if the slicer does not automatically place it at Z = 0.
2. For the 0.6 mm nozzle, compare the default 2.70 mm bore with 2.60 and 2.80 mm on a short coupon, keeping the outer diameter and height fixed. Preview actual toolpaths at the first layer, through the 1 mm ear, and at the first layer above it.
3. Treat the defaults as a geometric starting point, **not a guaranteed slicer result**. Acceptance is a continuous line through the tail of the strand, no isolated starts or internal solid-fill pocket at the join, fully open bore, and a clean removable ear. Confirm after a trial slice; different line widths, seam settings, and wall generators can give different paths.
4. Start with a short coil, remove the ears, and check feeding with the intended path before running a full job.

Test: `python -m unittest discover -s tests -v`. The geometry test writes and re-imports a short STEP and checks the single solid, bed plane and height. The default full-bed model was checked separately. No physical print or filament feed was tested.

