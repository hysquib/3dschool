"""Run from the repository root with python -m unittest discover -s tests."""
import os, sys, time, shutil, sqlite3, subprocess, zipfile
import ast
import hashlib
import json
import re
import runpy
import struct
import tempfile
import unittest
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F

ROOT = Path(__file__).resolve().parents[1]
builder = runpy.run_path(str(ROOT / "scripts/build_colab_notebook.py"))
nb = builder["build_notebook"]()
cells = ["".join(c["source"]) for c in nb["cells"] if c["cell_type"] == "code"]
for cell in cells:
    for node in ast.parse(cell).body:
        if isinstance(node, ast.FunctionDef) or (
            isinstance(node, ast.Assign) and ast.unparse(node.targets[0]) == "_FRAME_IDX_RE"
        ):
            exec(compile(ast.Module([node], []), "cell", "exec"), globals())


class TestCampus(unittest.TestCase):
    def test_generated(self):
        self.assertEqual(len(cells), 8)
        for cell in cells:
            compile(cell, "cell", "exec")
        self.assertEqual(nb, json.loads((ROOT / "notebooks/zhangbei_3dgs_colab.ipynb").read_text()))

    def test_west(self):
        ranges = {"DJI_0109": [70, 82]}
        self.assertTrue(west_candidate(Path("DJI_0109/clip_0082.jpg"), ranges))
        self.assertFalse(west_candidate(Path("DJI_0109/clip_0083.jpg"), ranges))
        self.assertFalse(west_candidate(Path("DJI_0109/clip_0082.jpg"), {}))
        self.assertEqual(len(compute_tile_boxes(960, 540, 4, 3, .25)), 12)

    def test_mask_and_gradient(self):
        sky = torch.zeros(32, 32, dtype=torch.uint8)
        sky[:5] = 255
        keep = torch.full_like(sky, 255)
        keep[:, :4] = 0
        w = static_weights(keep, sky)
        self.assertEqual(w.sum().item(), 27 * 28)
        pred = torch.rand(32, 32, 3, requires_grad=True)
        target = torch.rand_like(pred)
        (1 - ssim_2d(pred, target, w)).backward()
        self.assertEqual(pred.grad[w[...,0] == 0].abs().sum().item(), 0)
        self.assertGreater(pred.grad.abs().sum().item(), 0)
        self.assertEqual(ssim_2d(pred, target, w*0).item(), 1)

    def test_checkpoint(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            f = p / "images.bin"
            f.write_bytes(struct.pack("<Q", 2) + b"".join(
                bytes(64) + n + bytes(1) + struct.pack("<Q", 1) + bytes(24)
                for n in (b"a.jpg", b"b.jpg")))
            self.assertEqual(list(registered_names(f)), ["a.jpg", "b.jpg"])
            h = digest_files(p, ["images.bin"])
            f.write_bytes(struct.pack("<QQdddBBBdQ",1,3,0,0,0,1,1,1,0.75,0))
            self.assertEqual(median_error(f), .75)
            self.assertNotEqual(h, digest_files(p, ["images.bin"]))
            self.assertNotEqual(fingerprint({"n":1}), fingerprint({"n":2}))
            for bad in (None, np.empty((2,1))):
                with self.assertRaises(ValueError):
                    validate_pairs(p, ["a.jpg","b.jpg"], lambda path,_:
                        bad if path.endswith("masks_sky/b.jpg.png") else np.empty((2,2)))

    def test_depth(self):
        d = np.full((4,4), 5.)
        w = np.eye(4)
        w[0,3] = -1
        xyz = np.array([[1,0,5],[1,0,4],[1,0,6],[1,0,-2],[100,0,1]],float)
        seen, agree = depth_votes(xyz, w, np.eye(3), d, .01)
        np.testing.assert_array_equal(seen, [1,1,0,0,0])
        np.testing.assert_array_equal(agree, [1,0,0,0,0])
        low, keep = support_mask(np.array([0,1,1,2,3]),np.array([0,0,1,1,2]))
        np.testing.assert_array_equal(keep,[1,0,1,0,1])
        np.testing.assert_array_equal(low,[1,1,1,0,0])

    def test_plane(self):
        rng = np.random.default_rng(0)
        ground = np.c_[rng.uniform(-10,10,(600,2)),np.zeros(600)]
        roof = np.c_[rng.uniform(-2,2,(900,2)),np.full(900,3.)]
        R,t,*_ = compute_leveling_transform(np.vstack([ground,roof]),np.array([[0,0,15]]))
        self.assertLess(np.abs((ground @ R.T+t)[:,2]).max(), .01)

    def test_coverage(self):
        grid = np.zeros((10,10),np.uint16)
        b = dict(projection_type="orthographic", xmin=-5,ymax=5,units_per_px=1)
        xy = ortho_pixel_to_xy([[2,4],[2,4],[9,0]],b)
        count_cells(grid,xy,-5,5,10)
        self.assertEqual(grid.sum(),2)
        self.assertEqual(grid[4,2],1)
        self.assertEqual(grid[0,9],1)
        with self.assertRaises(ValueError):
            ortho_pixel_to_xy([0,0],dict(b,projection_type="perspective_approx"))

    def test_fast_match(self):
        groups = [95,135,68,42,8,12]
        rng = np.random.default_rng(99)
        feats = rng.standard_normal((360,32))
        scores = feats @ feats.T
        pairs = plan_pairs(groups,scores)
        self.assertLess(len(pairs), 7200)
        self.assertTrue(set(pairs) <= set(plan_pairs(groups,scores,True)))
        self.assertTrue(all(0 <= i < j < 360 for i,j in pairs))
        self.assertEqual(len(set(pairs)),len(pairs))
        offsets = np.cumsum([0]+groups)
        for a,b in zip(offsets,offsets[1:]):
            for i in range(a,b-1):
                self.assertIn((i,i+1),pairs)
            self.assertTrue(any(a <= i < b <= j or i < a <= j < b for i,j in pairs))

    def test_registration_gate(self):
        clips = [{"frames":[{"rel_path": k} for k in range(a,b)]}
                 for a,b in [(0,90),(90,100)]]
        self.assertFalse(coverage_quality(range(90),clips)[0])
        self.assertTrue(coverage_quality(range(97),clips)[0])
        self.assertFalse(coverage_quality([],clips)[0])

    def test_rotation_and_recovery(self):
        with tempfile.TemporaryDirectory() as tmp:
            r = Path(tmp)
            db = r / "db"
            con = sqlite3.connect(db)
            con.execute("PRAGMA journal_mode=WAL")
            con.execute("CREATE TABLE pairs (i INT)")
            for n in range(3):
                con.execute("INSERT INTO pairs VALUES (?)", (n,))
                con.commit()
                save_db(db,r,"run",{(0,i+1) for i in range(n+1)},n)
            con.close()
            dst = r / "copy"
            self.assertEqual(load_db(dst,r,"run")[0],2)
            (r / "sfm_0.db").write_bytes(b"interrupted")
            self.assertEqual(load_db(dst,r,"run"),(1,{(0,1),(0,2)}))
            with sqlite3.connect(dst) as restored:
                self.assertEqual(restored.execute("select count(*) from pairs").fetchone()[0],2)
            self.assertEqual(load_db(dst,r,"changed")[0],-1)

    def test_monitor(self):
        global WORK_DIR, DRIVE_OUT_DIR, sfm_clock, run_id, batch_info, raw_file, log_file
        with tempfile.TemporaryDirectory() as tmp:
            WORK_DIR = DRIVE_OUT_DIR = Path(tmp)
            sfm_clock, run_id, batch_info = time.monotonic(), "test", {"done":512}
            raw_file, log_file = WORK_DIR/"out", WORK_DIR/"events"
            with self.assertRaises(subprocess.CalledProcessError):
                watch_command([sys.executable,"-c","raise ValueError('simulated failure')"],"test")
            self.assertIn("simulated failure",raw_file.read_text())
            self.assertEqual(json.loads((WORK_DIR/"progress.json").read_text())["returncode"],1)
            with self.assertRaises(TimeoutError):
                watch_command([sys.executable,"-c","import time; time.sleep(5)"],"hang",.05,0)
            self.assertIn('"done": 512',log_file.read_text())

    def test_mask_cache(self):
        with tempfile.TemporaryDirectory() as tmp:
            r = Path(tmp)
            out = r / "drive"
            out.mkdir()
            mask = r / "masks_raw/flight/01.jpg.png"
            mask.parent.mkdir(parents=True)
            mask.write_bytes(b"cached")
            args = (r,out,["flight/01.jpg"])
            raw_mask_cache(*args,"v1",False)
            mask.unlink()
            self.assertFalse(raw_mask_cache(*args,"v2",True))
            self.assertTrue(raw_mask_cache(*args,"v1",True))
            self.assertEqual(mask.read_bytes(),b"cached")
            (out/"raw_masks.zip").write_bytes(b"partial")
            self.assertFalse(raw_mask_cache(*args,"v1",True))
