import math, tempfile, unittest
from pathlib import Path
import cadquery as cq
from coil import Coil, export
from surface import strand

class CoilTest(unittest.TestCase):
    def test_nominal_dimensions(self):
        c=Coil()
        self.assertAlmostEqual(c.area,2.523980594,places=8)
        self.assertAlmostEqual(c.ratio,1.049349193,places=8)
        self.assertAlmostEqual(c.length,15152.098974,places=4)
        self.assertEqual(len(c.ear_centers()),2)

    def test_circle_and_volume_correction(self):
        c=Coil(diameter=1.75,flat=0,ears=False)
        self.assertAlmostEqual(c.ratio,1,places=12)
        self.assertAlmostEqual(c.metrics()['flow'],100,places=12)
        self.assertEqual(c.ear_centers(),[])

    def test_reject_invalid_inputs(self):
        errs=[dict(id=240),dict(flat=1.8),dict(ear_id=3.8),dict(ear_height=2),dict(gap=.1),dict(id=float('nan')),dict(ears=1)]
        for bad in errs:
            with self.subTest(bad=bad),self.assertRaises(ValueError):
                Coil(**bad)

    def test_short_solid_and_exchange(self):
        c=Coil(od=96)
        body=strand(c)
        self.assertTrue(body.isValid())
        # The kernel's surface quadrature is approximate; geometry should be close to section x length.
        self.assertAlmostEqual(body.Volume()/(c.area*c.length),1,delta=.02)
        with tempfile.TemporaryDirectory() as d:
            step=Path(d)/'coil.step'
            export(c,step)
            self.assertIn(b'ISO-10303-21',step.read_bytes()[:80])
            loaded=cq.importers.importStep(str(step)).val()
            self.assertTrue(loaded.isValid())
            self.assertEqual(len(loaded.Solids()),1)
            b=loaded.BoundingBox()
            self.assertAlmostEqual(b.zmin,0,delta=.003)
            self.assertAlmostEqual(b.zmax,c.height,delta=.004)

