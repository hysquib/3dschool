#!/usr/bin/env python3
"""
Headless Cycles CPU Multi-Camera Renderer for 张北县第一中学 Summer 3D Model.

Usage:
  blender --background output/zhangbei_yizhong_summer.blend --python blender/render_views.py -- --qa
  blender --background output/zhangbei_yizhong_summer.blend --python blender/render_views.py -- --final
  blender --background output/zhangbei_yizhong_summer.blend --python blender/render_views.py -- --qa --cams Cam_06 Cam_04
"""
import argparse
import os
import sys
import time
import bpy

THIS_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.dirname(THIS_DIR)


def parse_args():
    argv = sys.argv
    if '--' in argv:
        argv = argv[argv.index('--') + 1:]
    else:
        argv = []
    parser = argparse.ArgumentParser()
    parser.add_argument('--qa', action='store_true', help='Render fast 960x540 24-sample QA pass')
    parser.add_argument('--final', action='store_true', help='Render crisp 1600x900 64-sample final gallery')
    parser.add_argument('--cams', nargs='*', default=None, help='Optional camera name prefix filters')
    return parser.parse_args(argv)


def main():
    args = parse_args()
    is_qa = args.qa or (not args.final)

    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    enum_items = [it.identifier for it in scene.cycles.bl_rna.properties['denoiser'].enum_items]
    if 'OPENIMAGEDENOISE' in enum_items:
        scene.cycles.use_denoising = True
        scene.cycles.denoiser = 'OPENIMAGEDENOISE'
    elif enum_items:
        scene.cycles.use_denoising = True
        scene.cycles.denoiser = enum_items[0]
    else:
        scene.cycles.use_denoising = False
    scene.cycles.transparent_max_bounces = 24
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.05 if is_qa else 0.025

    if is_qa:
        scene.render.resolution_x = 800
        scene.render.resolution_y = 450
        scene.cycles.samples = 16
        out_dir = os.path.join(ROOT_DIR, 'renders', 'qa')
    else:
        scene.render.resolution_x = 1600
        scene.render.resolution_y = 900
        scene.cycles.samples = 48
        out_dir = os.path.join(ROOT_DIR, 'renders')

    os.makedirs(out_dir, exist_ok=True)

    cams = sorted([o for o in bpy.data.objects if o.type == 'CAMERA'], key=lambda o: o.name)
    if args.cams:
        cams = [c for c in cams if any(c.name.startswith(pref) for pref in args.cams)]

    print(f'Rendering {len(cams)} camera views (mode={"QA" if is_qa else "FINAL"}, '
          f'{scene.render.resolution_x}x{scene.render.resolution_y}, {scene.cycles.samples} samples)...')

    t_all = time.time()
    for cam in cams:
        t0 = time.time()
        scene.camera = cam
        out_path = os.path.join(out_dir, f'{cam.name}.png')
        scene.render.filepath = out_path
        bpy.ops.render.render(write_still=True)
        print(f'  Rendered {cam.name}.png in {time.time() - t0:.1f}s')

    print(f'Done rendering {len(cams)} views in {time.time() - t_all:.1f}s -> {out_dir}')


if __name__ == '__main__':
    main()
