import json
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import film
import build_brief


def png(w, h, color=60):
    def chunk(label, body):
        return struct.pack(">I",len(body)) + label + body + struct.pack(">I",zlib.crc32(label+body))
    rows = (b"\x00" + bytes([color,45,186]) * w)*h
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR",struct.pack(">IIBBBBB",w,h,8,2,0,0,0))
            + chunk(b"IDAT",zlib.compress(rows)) + chunk(b"IEND",b""))


def has_x264():
    return all(shutil.which(cmd) for cmd in ["ffmpeg","ffprobe"]) and "libx264 " in subprocess.run(
        ["ffmpeg","-hide_banner","-encoders"],capture_output=True,text=True).stdout


class Workflow(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.d=Path(temp.name)
        self.plan=film.load(ROOT/"examples"/"service")
        self.tiny=film.load(ROOT/"blender"/"lab.json")
        self.tiny.update(first=0,frames=4,size="32x18")
        self.tiny["shots"][0].update({"in":0,"out":4})
        film.validate(self.tiny)

    def series(self):
        for i in range(4):
            (self.d/f"frame_{i:06d}.png").write_bytes(png(32,18,20+35*i))

    def test_examples(self):
        for name, count in {"service":900, "city":288, "flight":240}.items():
            self.assertEqual(film.load(ROOT/"examples"/name)["frames"], count)

    def test_gap_overlap(self):
        for delta in [1,-1]:
            self.plan["shots"][1]["in"]=181+delta
            with self.assertRaises(ValueError):
                film.validate(self.plan)

    def test_duplicate(self):
        self.plan["shots"][1]["id"]="s010"
        with self.assertRaises(ValueError):
            film.validate(self.plan)

    def test_duration_mismatch(self):
        self.plan["frames"]=899
        with self.assertRaises(ValueError):
            film.validate(self.plan)

    def test_invalid_module(self):
        self.plan["modules"]=["../../x"]
        with self.assertRaises(ValueError):
            film.validate(self.plan)

    def test_no_overwrite(self):
        dest=self.d/"A.md"
        film.write(dest, "private")
        with self.assertRaises(FileExistsError):
            film.write(dest, "replace")
        self.assertEqual(film.read(dest),"private")

    def test_scene_init_packet(self):
        dest=self.d/"私人 目录"
        init=film.parser().parse_args(["init",str(dest),"--title","夜航","--story","云层",
            "--seconds","10","--fps","24000/1001","--module","air","--first","0"])
        film.initialize(init)
        p=film.load(dest)
        self.assertEqual(p["frames"],240)
        self.assertEqual(p["shots"][0]["in"],0)
        self.assertTrue((dest/"SERIES.md").exists())
        with self.assertRaises(ValueError):
            film.initialize(init)
        note=self.d/"notes.md"
        film.write(note, "上次到达岛屿")
        out=film.packet(p,[note])
        self.assertIn("航空、座舱",out)
        self.assertIn("上次到达岛屿",out)
        self.assertNotIn("工业机械与机器人",out)
        self.assertNotIn(str(self.d),out)

    def test_offline_synchronized(self):
        self.assertEqual((ROOT/"BRIEF.html").read_text(encoding="utf-8"),build_brief.build())
        self.assertEqual(len(film.MODULES),12)

    def test_missing_frame(self):
        self.series()
        film.frame_check(self.tiny,self.d,"png")
        (self.d/"frame_000002.png").unlink()
        with self.assertRaisesRegex(ValueError,"缺少"):
            film.frame_check(self.tiny,self.d,"png")

    def test_png_damage(self):
        self.series()
        f=self.d/"frame_000002.png"
        for raw in [b"",png(32,18)[:-1],png(64,36)]:
            f.write_bytes(raw)
            with self.assertRaises(ValueError):
                film.frame_check(self.tiny,self.d,"png")

    def test_wrong_ext_number(self):
        self.series()
        (self.d/"frame_000004.png").write_bytes(png(32,18))
        with self.assertRaisesRegex(ValueError,"多余"):
            film.frame_check(self.tiny,self.d,"png")

    def test_exr_bad_header(self):
        for i in range(4):
            (self.d/f"frame_{i:06d}.exr").write_bytes(b"\x76\x2f\x31\x01"+b"\0"*256)
        with self.assertRaises(ValueError):
            film.frame_check(self.tiny,self.d,"exr")

    @unittest.skipUnless(has_x264(),"Optional FFmpeg tools with libx264 unavailable")
    def test_media_and_mismatch(self):
        self.series()
        out=self.d/"silent.mp4"
        report=film.review(self.tiny,self.d,out)
        self.assertEqual(report["video"]["nb_read_frames"],"4")
        self.assertEqual(report["video"]["color_transfer"],"iec61966-2-1")
        self.assertTrue(report["full_decode"])
        with self.assertRaises(ValueError):
            film.review(self.tiny,self.d,out)
        for k,v in [("audio","required"),("frames",3),("fps","30"),("size","64x36")]:
            with self.assertRaises(ValueError):
                film.probe({**self.tiny,k:v},out)
        sound=self.d/"sound.mp4"
        film.external("ffmpeg",["-v","error","-i",out,"-f","lavfi","-i",
                               "anullsrc=r=48000:cl=stereo","-t","0.166667","-c:v","copy","-c:a","aac",sound])
        self.assertEqual(film.probe({**self.tiny,"audio":"required"},sound,True)["audio_tracks"],1)

    @unittest.skipUnless(shutil.which("node"),"Optional Node not installed")
    def test_offline_javascript(self):
        subprocess.run(["node",str(ROOT/"tests"/"brief.test.cjs")],check=True)


if __name__=="__main__":
    unittest.main()
