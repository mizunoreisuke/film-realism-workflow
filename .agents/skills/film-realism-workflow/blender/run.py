"""Audit an open Blender scene or render a new sequence in a separate process."""
import argparse
import json
import sys
from pathlib import Path
from fractions import Fraction

import bpy

if not bpy.app.background:
    raise RuntimeError("Use a separate Blender background process")
root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "tools"))
import film

cli = argparse.ArgumentParser(description="Background audit or render, no .blend save")
cli.add_argument("--scene")
cli.add_argument("--project", help="project folder or JSON")
cli.add_argument("--out", help="new output directory, omit for inspection")
cli.add_argument("--start", type=int, help="inclusive frame")
cli.add_argument("--stop", type=int, help="exclusive frame")
cli.add_argument("--samples", type=int, help="override Cycles samples for this job")
cli.add_argument("--exr", action="store_true", help="multilayer 16-bit EXR instead of PNG")
args = cli.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
scene = bpy.data.scenes.get(args.scene) if args.scene else bpy.context.scene
film.require(scene is not None, "Scene not found")
r = scene.render
vse = bool(r.use_sequencer and scene.sequence_editor and
           getattr(scene.sequence_editor, "strips", getattr(scene.sequence_editor, "sequences", [])))
missing = []
for im in bpy.data.images:
    if im.source not in ("FILE", "MOVIE") or im.packed_file or not im.filepath:
        continue
    if not Path(bpy.path.abspath(im.filepath, library=im.library)).is_file():
        missing.append(im.name)
for lib in bpy.data.libraries:
    if not Path(bpy.path.abspath(lib.filepath)).is_file():
        missing.append(lib.name)
fps = r.fps/r.fps_base
file_nodes = []
if r.use_compositing and scene.use_nodes and scene.node_tree:
    def contains_output(tree, seen):
        if tree.name in seen:
            return
        seen.add(tree.name)
        for n in tree.nodes:
            if n.type == "OUTPUT_FILE":
                file_nodes.append(n.name)
            if n.type == "GROUP" and n.node_tree:
                contains_output(n.node_tree, seen)
    contains_output(scene.node_tree, set())
report = {
    "blender": bpy.app.version_string, "scene": scene.name, "scenes": list(bpy.data.scenes.keys()),
    "engine": r.engine, "range_inclusive": [scene.frame_start,scene.frame_end],
    "fps": fps, "size": [r.resolution_x, r.resolution_y, r.resolution_percentage],
    "camera": scene.camera.name if scene.camera else None,
    "meshes": sum(o.type == "MESH" for o in scene.objects),
    "active_sequencer": vse, "file_output_nodes": file_nodes,
    "missing_basic_files": missing, "view": scene.view_settings.view_transform,
    "look":scene.view_settings.look, "display":scene.display_settings.display_device,
    "motion_blur":r.use_motion_blur, "samples":scene.cycles.samples if r.engine == "CYCLES" else None,
}
print("SCENE_AUDIT " + json.dumps(report,ensure_ascii=False), flush=True)

if args.out:
    film.require(args.project and args.start is not None and args.stop is not None,
                 "Supply --project, --start inclusive and --stop exclusive")
    project = film.load(args.project)
    first, stop = args.start, args.stop
    film.require(args.scene or len(bpy.data.scenes)==1, "Choose a scene with --scene")
    film.require(scene.camera and not vse and not missing and not file_nodes,
                 "Need real camera scene, no active sequencer, unresolved basic files or File Output nodes")
    film.require(not r.use_border and not r.use_multiview, "Border and multiview require custom rendering")
    film.require(abs(fps - float(Fraction(project["fps"]))) < .00001, "Align project and scene fps first")
    film.require(project["first"] <= first < stop <= project["first"] + project["frames"],
                 "Range outside the project")
    film.require(scene.frame_start <= first < stop <= scene.frame_end+1, "Range outside scene")
    if args.samples is not None:
        film.require(1 <= args.samples <= 65536 and r.engine == "CYCLES", "Expected valid Cycles samples")
        scene.cycles.samples = args.samples
    width, height = film.size(project["size"])
    film.require((width, height) == (r.resolution_x,r.resolution_y) or
                 width * r.resolution_y == height * r.resolution_x,
                 "Aspect ratio changed. Reframe camera before rendering")
    film.require(width >= 4 and height >= 4 and r.pixel_aspect_x == r.pixel_aspect_y,
                 "Use a square-pixel project")
    r.resolution_x, r.resolution_y = width,height
    r.resolution_percentage = 100
    r.image_settings.file_format = "OPEN_EXR_MULTILAYER" if args.exr else "PNG"
    r.image_settings.color_mode = "RGBA" if args.exr else "RGB"
    r.image_settings.color_depth = "16" if args.exr else "8"
    if args.exr:
        r.image_settings.exr_codec = "ZIP"
        for layer in scene.view_layers:
            for name in ("z", "normal", "vector", "diffuse_direct", "diffuse_indirect", "diffuse_color",
                         "glossy_direct", "glossy_indirect", "glossy_color", "emit", "transmission_direct",
                         "transmission_indirect", "transmission_color", "cryptomatte_object", "cryptomatte_material"):
                key = "use_pass_" + name
                if hasattr(layer, key):
                    setattr(layer, key, True)
    else:
        film.require(not r.film_transparent, "RGB review requires opaque background. Use EXR for alpha")
        film.require(scene.display_settings.display_device=="sRGB", "Check non-sRGB display manually")
    out = Path(args.out).absolute()
    out.mkdir(parents=True, exist_ok=False)
    r.use_file_extension=True
    r.use_overwrite=False
    report.update(dict(target_size=[width,height], start=first,stop=stop,format=r.image_settings.file_format,
                       job_samples=scene.cycles.samples if r.engine=="CYCLES" else None))
    film.write(out / "job.json",json.dumps(report,ensure_ascii=False,indent=2))
    suffix=".exr" if args.exr else ".png"
    for frame in range(first,stop):
        path=out / f"frame_{frame:06d}{suffix}"
        film.require(not path.exists(), "Target exists")
        scene.frame_set(frame)
        r.filepath=str(path)
        status=bpy.ops.render.render(write_still=True,scene=scene.name)
        film.require("FINISHED" in status and path.is_file() and path.stat().st_size>0, "Frame write failed")
    print("DONE",stop-first,"frames")
