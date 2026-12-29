import copy
import json
import sys
import tempfile
import wave
import unittest
from pathlib import Path
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"scripts"),str(ROOT/"tools")]
import film, film_studio, studio, materials, quality, foley
from match import compare

def shot(values,intent="normal"):
    rows=[]
    prev=None
    for i,value in enumerate(values):
        y=np.full((36,64),value,dtype=np.uint8) if np.isscalar(value) else value
        rows.append(dict(frame=i+1,**quality.stats(y,prev)))
        prev=y
    s=quality.inspect(rows,intent,24)
    return {"shots":{"A":s}}

class StudioTests(unittest.TestCase):
    def test_authoring_defaults(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"project"
            opts=studio.parser().parse_args(["start","--story","回家。","--out",str(p)])
            studio.start(opts)
            spec=film.load(p)
            self.assertEqual((spec["frames"],spec["size"],spec["fps"],spec["target"]),(900,"3840x2160","60","source"))
            self.assertEqual(spec["shots"][0]["out"],901)
            with self.assertRaises(ValueError):studio.start(opts)
    def test_cli_story_file(self):
        with tempfile.TemporaryDirectory() as td:
            input_path=Path(td)/"story.txt"
            input_path.write_text("鲸在月光下浮出水面。",encoding="utf-8-sig")
            p=Path(td)/"project"
            opts=studio.parser().parse_args(["start","--story-file",str(input_path),"--out",str(p),"--module","nature","--seconds","2","--fps","24"])
            studio.start(opts)
            self.assertEqual(film.load(p)["modules"],["nature"])
            self.assertEqual(film.load(p)["frames"],48)
    def test_examples(self):
        for name in ("dew","tram","still","snow"):
            f=ROOT/"examples"/name
            spec=film.load(f)
            if (f/"world.json").is_file():
                plan=json.loads(film.read(f/"world.json"))
                self.assertEqual([x["sid"] for x in plan["cameras"]],[x["id"] for x in spec["shots"]])
                self.assertTrue(any("identity" in x for x in plan["objects"]))
            else:compile(film.read(f/"scene.py"),"scene.py","exec")
    def test_color_and_chord(self):
        self.assertEqual(materials.linear("#ff0000"),(1,0,0))
        self.assertAlmostEqual(materials.linear("808080")[0],.21586,4)
        self.assertGreaterEqual(len(materials.STOCK),34)
        for v in materials.STOCK.values():materials.linear(v[0])
        self.assertGreater(film_studio.segments(600),film_studio.segments(40))
    def test_handoff(self):
        pose=dict(location=[0,0,0],direction=[0,1,0,0,0,1],scale=[1]*3,state="dry",hidden=False)
        old=dict(cast={"lead":dict(fingerprint="a",end=pose,traits={"cloth":"wool"})})
        new=dict(cast={"lead":dict(fingerprint="b",start={**pose,"state":"wet","location":[0,.2,0],"hidden":True},traits={"cloth":"wool"},tolerance=.01)})
        self.assertEqual(len(compare(old,new)),4)
        new["cast"]["lead"].update(change="换装",jump="隔日")
        self.assertFalse(compare(old,new))
        self.assertTrue(compare(old,{"cast":{}}))
        self.assertFalse(compare(old,{"cast":{},"exits":{"lead":"离场"}}))
    def test_bounded_corrections(self):
        low=shot([16,19])
        self.assertEqual(quality.proposal(low,0,12),{"ev":1.25,"samples":12})
        self.assertEqual(quality.proposal(low,1.25,12)["ev"],2.)
        self.assertIsNone(quality.proposal(low,2,12))
        self.assertIsNone(quality.proposal(shot([18],"dark"),0,12))
        self.assertIsNone(quality.proposal(shot([0]),0,12))
        self.assertIn("blank",shot([255])["shots"]["A"]["flags"])
        self.assertEqual(quality.proposal(shot([225]),0,12)["ev"],-1)
        low["shots"]["B"]=shot([124,137])["shots"]["A"]
        self.assertIsNone(quality.proposal(low,0,12))
    def test_sample_budget(self):
        noisy=np.random.default_rng(11).normal(101,10,(64,96)).astype(np.uint8)
        item=shot([noisy])
        self.assertTrue("check_grain" in item["shots"]["A"]["flags"])
        self.assertEqual(quality.proposal(item,0,24)["samples"],48)
        self.assertIsNone(quality.proposal(item,0,1024))
    def test_keep_only_better(self):
        a,b=shot([10]),shot([56])
        self.assertTrue(quality.improved(a,b))
        self.assertFalse(quality.improved(b,a))
        self.assertFalse(quality.improved(a,a))
        c=copy.deepcopy(b)
        c["shots"]["A"]["flags"].append("flash")
        self.assertFalse(quality.improved(a,c))
    def test_temporal_warnings(self):
        a=shot([90,170,90]+[90]*12)["shots"]["A"]
        self.assertEqual(a["flash"],[2])
        self.assertEqual(a["jumps"],[2,3])
        self.assertEqual(a["holds"],[3])
        self.assertFalse(shot([80,81,88])["shots"]["A"]["flags"])
    def test_native_luma(self):
        clean=np.full((5,144,144),100,dtype=np.float32)
        self.assertTrue(np.all(quality.patch_score(clean)==0))
        noise=np.random.default_rng(20).normal(0,15,clean.shape)
        self.assertTrue(np.all(quality.patch_score(clean+noise)>5.5))
    def test_foley(self):
        p=film.load(ROOT/"examples"/"dew")
        plan=json.loads(film.read(ROOT/"examples"/"dew"/"foley.json"))
        with tempfile.TemporaryDirectory() as d:
            x=Path(d)/"a.wav"
            y=Path(d)/"b.wav"
            data=foley.render(p,plan,x)
            foley.render(p,plan,y)
            self.assertEqual(x.read_bytes(),y.read_bytes())
            self.assertTrue(0<data["peak"]<.89)
            with wave.open(str(x),"rb") as f:
                self.assertEqual((f.getnchannels(),f.getframerate(),f.getnframes()),(2,48000,144000))
            with self.assertRaises(ValueError):
                foley.render(p,{"events":[{"kind":"tap","frame":74}]},Path(d)/"c.wav")
    def test_legacy_compatibility(self):
        for name in ("city","flight","service"):
            self.assertEqual(film.load(ROOT/"examples"/name)["schema"],1)
        for file in (ROOT/"scripts").glob("*.py"):compile(file.read_text(encoding="utf-8"),str(file),"exec")

if __name__=="__main__":unittest.main()
