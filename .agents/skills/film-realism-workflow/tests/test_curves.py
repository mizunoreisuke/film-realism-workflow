import sys
import math
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
from curve_budget import estimate, circle_error


class Curves(unittest.TestCase):
    def test_published(self):
        r=estimate(450,.15,360,8,72)
        self.assertEqual((r["min_segments"],r["segments"]),(122,128))
        self.assertFalse(r["current_within_tolerance"])
        self.assertAlmostEqual(r["current_error_px"],450*(1-math.cos(math.pi/72)))
        self.assertTrue(estimate(450,.15,360,8,128)["current_within_tolerance"])

    def test_minimum(self):
        for r in [0.3,2.,33.,400.,960.,4100.,1e7]:
            for angle in [3,30,90,120,180,270,359,360]:
                with self.subTest(radius=r,angle=angle):
                    a=estimate(r,.10,angle,16)
                    n=a['min_segments']
                    self.assertLessEqual(circle_error(r,n,angle),.10+1e-12)
                    self.assertEqual(a['segments']%16,0)
                    if n>(3 if angle==360 else math.ceil(angle/180)):
                        self.assertGreater(circle_error(r,n-1,angle),.10-1e-12)

    def test_exact_roundoff(self):
        for n in [3,12,50,70,1024]:
            self.assertEqual(estimate(750,circle_error(750,n))["min_segments"],n)

    def test_bad_args(self):
        for kwargs in [dict(radius=x) for x in [0,-1,math.inf,math.nan]]+[
            dict(radius=3,limit=0),dict(radius=3,degrees=361),dict(radius=3,multiple=0),
            dict(radius=3,current=2),dict(radius=3,current=1,degrees=230),
            dict(radius=20,multiple=2.1),dict(radius=2,degrees=0)]:
            with self.assertRaises(ValueError):
                estimate(**kwargs)
