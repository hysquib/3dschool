#!/usr/bin/env python3
"""Generate the Google Colab (A100 / L4 / T4) 3DGS + TSDF rough mesh notebook (v2.3).

Usage:
    python3 scripts/build_colab_notebook.py

Generates:
    notebooks/zhangbei_3dgs_colab.ipynb
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List


REPO_ROOT = Path(__file__).resolve().parent.parent
OUT_NB_PATH = REPO_ROOT / "notebooks" / "zhangbei_3dgs_colab.ipynb"


def _to_source_lines(text: str) -> List[str]:
    cleaned = text.strip("\n")
    if not cleaned:
        return []
    return cleaned.splitlines(keepends=True)


def make_markdown_cell(cell_id: str, text: str) -> Dict[str, Any]:
    return {
        "cell_type": "markdown",
        "id": cell_id,
        "metadata": {},
        "source": _to_source_lines(text),
    }


def make_code_cell(cell_id: str, code: str) -> Dict[str, Any]:
    return {
        "cell_type": "code",
        "id": cell_id,
        "execution_count": None,
        "metadata": {
            "cellView": "form" if "#@param" in code or "# @param" in code else "both"
        },
        "outputs": [],
        "source": _to_source_lines(code),
    }


INTRO_MD = """
# 张北一中 全校园 3D 航拍实景重建（v2.3 优化版 · 支持 A100 / L4 / T4）

**重跑说明**：按顺序运行全部单元，只开一个会话。第 5 格会在 Drive 写入 `progress.json`、`logs/` 和两份轮换的 SQLite 断点。中断后保持同一输出目录和参数，重新全部运行，重新选帧并校验输入，兼容时复用首轮遮罩，匹配从最近可用批次继续。每批 512 对，每批上限 20 分钟，其他 COLMAP 子命令各限 60 分钟，默认禁止意外退回全配对。第 5 格异常会记录错误，默认尝试释放 GPU。强制断线时最后一条心跳只能说明上次运行位置。
Python 3.13 使用 Open3D 0.20 和 Poisson，先做球体自检。旧版 Python 使用 Open3D 0.19 和 TSDF。几何质量以导出的实景结果为准。

本笔记本会自动完成全校园实景三维重建，并把结果存回你的 Google Drive（`MyDrive/3dschool/recon_v2_3/`）：
1. **自动检测显卡并匹配高精度参数**：优先支持 **A100（40/80 GB）**、**L4（24 GB）**，也能自动兼容免费版 **T4（16 GB）**。
2. **全校园航拍覆盖优化（v2.3 新增）**：剔除操场密集军训队列片段，补充**空场操场、5 栋蓝顶宿舍+食堂全貌、东北角篮球场**等视角，用同样帧数最大化覆盖全校建筑与角落。
3. **SAHI 多尺度切片 + Crowd-Closing 人车消融（v2.3 升级）**：使用 `YOLO11x-seg` 做全局 + **3×2 重叠切片扫描**，对西门密集人群/电动车执行闭运算封团与阴影向下延拓，并保守分离阴天天空掩码。
4. **3DGS 训练**：排除人车和天空，对高残差区域降权。保留未参与外观训练的验证视角。
5. **校园边界聚焦导出 `.glb` + 正射底图 + 相机覆盖热图（v2.3 新增）**：聚焦张北一中校内紧包围盒输出 Blender Z-up `zhangbei_rough_mesh.glb`、`campus_orthophoto.png` 和 `camera_coverage_topdown.png`，最后自动断开释放 GPU 省计算单元。

### 新手 4 步运行法
1. 确认已用开通 **Google AI Pro**（或 Colab Pro）的账号打开本页面。
2. 点击顶部菜单 **代码执行程序 → 更改运行时类型 → 硬件加速器选择 `A100 GPU`**（高峰期连不上时选 **`L4 GPU`**）。
3. 点击顶部 **代码执行程序 → 全部运行（Run all）**，并在第 1 格弹窗点击允许挂载 Google Drive。
4. 等待跑完后（默认开启 `AUTO_DISCONNECT=True` 自动断开释放算力点），回到对话回复 **「跑完了」**。

| 显卡档位 | 精选帧数 | COLMAP 特征上限 | 训练长边 | 训练步数 | 网格上限 | 正射底图 |
| --- | --- | --- | --- | --- | --- | --- |
| **A100 (40/80 GB)** | 400 帧 | 5,120 | 1600 px | 30,000 步 | 350,000 面 | 4096×4096 |
| **L4 (24 GB)** | 340 帧 | 4,096 | 1440 px | 25,000 步 | 300,000 面 | 3072×3072 |
| **T4 (16 GB)** | 240 帧 | 3,072 | 1024 px | 18,000 步 | 220,000 面 | 2048×2048 |
"""


CELL_01_MD = """
## 第 1 步：挂载 Google Drive 并检测 GPU 档位（预计 15 秒）
> 西门增强默认检查 DJI_0106 第 1–30 帧及 DJI_0109 第 70–82 帧，这是候选范围。可在首格调整 WEST_RANGES。深度过滤可通过 DEPTH_CONSISTENCY 关闭。覆盖图按每个 XY 网格的有效相机数着色，红、橙、黄、绿、蓝分别表示 0、1、2–3、4–7、≥8。不能据此推断立面完整性。

> 说明：默认输出到 `MyDrive/3dschool/recon_v2_3` 以免和旧目录冲突；弹窗请求 Google Drive 授权时点“允许”。
"""

CELL_01_CODE = r'''
#@title 1. 挂载 Google Drive 并检测 GPU 档位
import json
import os
from pathlib import Path
import torch
import time
RUN_STARTED = time.time()
FAST_MATCH = True  # @param {type:"boolean"}
TRY_COLMAP_GPU = True  # @param {type:"boolean"}
WEST_GATE_ENHANCED_MASK = True  # @param {type:"boolean"}
DEPTH_CONSISTENCY = True  # @param {type:"boolean"}
# Candidate ranges only. Narrow these after reviewing the preview.
WEST_RANGES = {"DJI_0106": [1, 30], "DJI_0109": [70, 82]}

DRIVE_AERIAL_DIR = "/content/drive/MyDrive/张北一中航拍"  # @param {type:"string"}
DRIVE_OUT_DIR = "/content/drive/MyDrive/3dschool/recon_v2_3"  # @param {type:"string"}
RESUME_FROM_COLMAP_CKPT = True  # @param {type:"boolean"}
AUTO_DISCONNECT = True  # @param {type:"boolean"}

try:
    from google.colab import drive
    drive.mount("/content/drive", force_remount=False)
except ImportError:
    print("未检测到 google.colab 环境，跳过 drive.mount（本地调试模式）。")

aerial_path = Path(DRIVE_AERIAL_DIR)
if not aerial_path.exists():
    mydrive = Path("/content/drive/MyDrive")
    available = [p.name for p in sorted(mydrive.iterdir())] if mydrive.exists() else []
    raise FileNotFoundError(
        f"找不到航拍目录: {DRIVE_AERIAL_DIR}\n"
        f"当前 MyDrive 根目录包含: {available}\n"
        "请确认已将「张北一中航拍」文件夹添加到你的 Google Drive（或在上方修改 DRIVE_AERIAL_DIR）。"
    )

if not torch.cuda.is_available():
    raise RuntimeError(
        "当前未启用 GPU！\n"
        "请点击菜单栏：代码执行程序 -> 更改运行时类型 -> 硬件加速器选择 A100 GPU（或 L4 GPU），保存后重新运行。"
    )

gpu_name = torch.cuda.get_device_name(0)
vram_gb = torch.cuda.get_device_properties(0).total_memory / 1e9
cc_major, cc_minor = torch.cuda.get_device_capability(0)
cuda_arch = f"{cc_major}.{cc_minor}"

if vram_gb >= 38.0:
    tier = "A100"
    CONFIG = {
        "tier": tier,
        "max_frames": 400,
        "colmap_max_edge": 2048,
        "colmap_max_features": 4096,
        "train_long_edge": 1600,
        "steps": 30000,
        "refine_stop_iter": 15000,
        "tsdf_long_edge": 960,
        "tsdf_max_views": 180,
        "tsdf_voxel_div": 400,
        "mesh_target_tris": 350000,
        "ortho_res": 4096,
    }
elif vram_gb >= 20.0:
    tier = "L4"
    CONFIG = {
        "tier": tier,
        "max_frames": 340,
        "colmap_max_edge": 1920,
        "colmap_max_features": 4096,
        "train_long_edge": 1440,
        "steps": 25000,
        "refine_stop_iter": 13000,
        "tsdf_long_edge": 800,
        "tsdf_max_views": 150,
        "tsdf_voxel_div": 340,
        "mesh_target_tris": 300000,
        "ortho_res": 3072,
    }
else:
    tier = "T4"
    CONFIG = {
        "tier": tier,
        "max_frames": 240,
        "colmap_max_edge": 1600,
        "colmap_max_features": 3072,
        "train_long_edge": 1024,
        "steps": 18000,
        "refine_stop_iter": 10000,
        "tsdf_long_edge": 640,
        "tsdf_max_views": 110,
        "tsdf_voxel_div": 260,
        "mesh_target_tris": 220000,
        "ortho_res": 2048,
    }

CONFIG.update({
    "pipeline_version": "v2.3",
    "colmap_fast_match": FAST_MATCH,
    "colmap_try_gpu": TRY_COLMAP_GPU,
    "west_ranges": WEST_RANGES if WEST_GATE_ENHANCED_MASK else {},
    "depth_consistency": DEPTH_CONSISTENCY,
    "gpu_name": gpu_name,
    "vram_gb": round(vram_gb, 2),
    "cuda_arch": cuda_arch,
    "drive_aerial_dir": str(aerial_path),
    "drive_out_dir": DRIVE_OUT_DIR,
    "resume_from_colmap_ckpt": bool(RESUME_FROM_COLMAP_CKPT),
    "auto_disconnect": bool(AUTO_DISCONNECT),
})

# Restrict CUDA JIT to the active GPU architecture to speed up first-run compilation
os.environ["TORCH_CUDA_ARCH_LIST"] = cuda_arch
os.environ["MAX_JOBS"] = "4"

WORK_DIR = Path("/content/work")
for sub in ("images_raw", "masks_raw", "masks_dyn", "masks_sky", "colmap/sparse", "undistorted"):
    (WORK_DIR / sub).mkdir(parents=True, exist_ok=True)
Path(DRIVE_OUT_DIR).mkdir(parents=True, exist_ok=True)

with open(WORK_DIR / "config.json", "w", encoding="utf-8") as f:
    json.dump(CONFIG, f, indent=2, ensure_ascii=False)

print("=" * 60)
print(f"GPU: {gpu_name} ({vram_gb:.1f} GB VRAM, Compute Capability {cuda_arch})")
print(f"已自动选择 v2.3 档位: {tier}")
print(f"航拍输入目录: {DRIVE_AERIAL_DIR}")
print(f"Drive 输出目录: {DRIVE_OUT_DIR}")
print(f"跑完自动断开释放 GPU: {AUTO_DISCONNECT}")
print("-" * 60)
for k in (
    "max_frames",
    "colmap_max_edge",
    "colmap_max_features",
    "train_long_edge",
    "steps",
    "refine_stop_iter",
    "tsdf_long_edge",
    "tsdf_max_views",
    "tsdf_voxel_div",
    "mesh_target_tris",
    "ortho_res",
):
    print(f"  {k:<22}: {CONFIG[k]}")
print("=" * 60)
'''


CELL_02_MD = """
## 第 2 步：安装 COLMAP、gsplat、YOLO 与网格提取依赖
> 说明：安装 COLMAP、`gsplat`、`ultralytics`、`open3d` 与 `trimesh`，并自动探测 COLMAP 参数开关（含 `guided_matching` 与 `num_threads`）。
"""

CELL_02_CODE = r'''
#@title 2. 安装 COLMAP / gsplat / YOLO / Open3D 依赖
import json
import subprocess
import sys
from pathlib import Path


def run_cmd(cmd, check=True):
    print("+", " ".join(cmd))
    return subprocess.run(cmd, check=check, text=True, capture_output=False)


print("1/4 安装系统 COLMAP...")
run_cmd(["apt-get", "update", "-qq"])
run_cmd(["apt-get", "install", "-y", "-qq", "colmap"])

print("2/4 安装基础视觉与网格导出依赖...")
base_pkgs = [
    "ninja",
    "jaxtyping",
    "rich",
    "plyfile",
    "trimesh",
    "scipy",
    "scikit-image",
    "ultralytics",
    "pillow",
    "tqdm",
    "opencv-python-headless",
]
run_cmd([sys.executable, "-m", "pip", "install", "-q", *base_pkgs])

print("3/4 安装 gsplat...")
run_cmd([sys.executable, "-m", "pip", "install", "-q", "gsplat"])

print("4/4 安装 Open3D（避开 0.20.0 ScalableTSDFVolume float32 已知 Bug）...")
open3d_pkg = "open3d==0.20.0" if sys.version_info >= (3, 13) else "open3d==0.19.0"
run_cmd([sys.executable, "-m", "pip", "install", "-q", open3d_pkg])

# Detect COLMAP CLI flag prefixes & supported options dynamically
def colmap_help(command):
    result = subprocess.run(["colmap", command, "--help"], capture_output=True, text=True)
    return result.stdout + result.stderr


feat_help = colmap_help("feature_extractor")
match_help = colmap_help("exhaustive_matcher")
pair_help = colmap_help("matches_importer")
FEAT_PREFIX = "FeatureExtraction" if "FeatureExtraction.use_gpu" in feat_help else "SiftExtraction"
MATCH_PREFIX = "FeatureMatching" if "FeatureMatching.use_gpu" in match_help else "SiftMatching"
HAS_GUIDED_MATCHING = f"{MATCH_PREFIX}.guided_matching" in match_help
HAS_FEAT_THREADS = f"{FEAT_PREFIX}.num_threads" in feat_help
HAS_MATCH_THREADS = f"{MATCH_PREFIX}.num_threads" in match_help

cfg_path = Path("/content/work/config.json")
CONFIG = json.loads(cfg_path.read_text(encoding="utf-8"))
CONFIG["colmap_pair_cli"] = all(k in pair_help for k in
    ("match_list_path", "match_type", MATCH_PREFIX + ".use_gpu"))
CONFIG["colmap_cuda"] = "with cuda" in colmap_help("help").lower()
CONFIG["colmap_max_flag"] = ("FeatureExtraction.max_num_features"
    if "FeatureExtraction.max_num_features" in feat_help else "SiftExtraction.max_num_features")
CONFIG["colmap_feat_prefix"] = FEAT_PREFIX
CONFIG["colmap_match_prefix"] = MATCH_PREFIX
CONFIG["colmap_has_guided_matching"] = HAS_GUIDED_MATCHING
CONFIG["colmap_has_feat_threads"] = HAS_FEAT_THREADS
CONFIG["colmap_has_match_threads"] = HAS_MATCH_THREADS
cfg_path.write_text(json.dumps(CONFIG, indent=2, ensure_ascii=False), encoding="utf-8")

import cv2
import gsplat
import open3d as o3d
import torch
import trimesh
import ultralytics
import numpy as np

def check_poisson(lib):
    sphere = lib.geometry.TriangleMesh.create_sphere(radius=1., resolution=24)
    sphere.compute_vertex_normals()
    points = sphere.sample_points_uniformly(number_of_points=3000)
    probe, _ = lib.geometry.TriangleMesh.create_from_point_cloud_poisson(points, depth=5, n_threads=2)
    if not len(probe.triangles) or not np.isfinite(np.asarray(probe.vertices)).all():
        raise RuntimeError("Poisson 预检失败，未启动航拍重建")
    print("Poisson 预检通过，三角面", len(probe.triangles))

CONFIG["mesh_backend"] = "poisson" if o3d.__version__.startswith("0.20.") else "tsdf"
if CONFIG["mesh_backend"] == "poisson":
    check_poisson(o3d)
cfg_path.write_text(json.dumps(CONFIG, indent=2, ensure_ascii=False))

colmap_ver = subprocess.run(
    ["colmap", "-h"], capture_output=True, text=True, check=False
).stdout.splitlines()[:2]

print("\n" + "=" * 60)
print(f"PyTorch     : {torch.__version__} (CUDA {torch.version.cuda})")
print(f"gsplat      : {getattr(gsplat, '__version__', 'installed')}")
print(f"Open3D      : {o3d.__version__}")
print(f"trimesh     : {trimesh.__version__}")
print(f"ultralytics : {ultralytics.__version__}")
print(f"OpenCV      : {cv2.__version__}")
print(f"COLMAP      : {' | '.join(colmap_ver)}")
print(
    f"COLMAP opts : --{FEAT_PREFIX}.* / --{MATCH_PREFIX}.* | "
    f"guided_matching={HAS_GUIDED_MATCHING} | threads=({HAS_FEAT_THREADS}, {HAS_MATCH_THREADS})"
)
print("=" * 60)
'''


CELL_03_MD = """
## 第 3 步：全校园航拍精华片段筛选（v2.3 全域配比 + 清晰度择优，预计 1~2 分钟）
> 说明：去掉了操场军训大队列片段，把有限帧数重新集中到 **正门+主轴+钟塔 (`0106`)、全校园 360° 环拍 (`0108`)、空场操场+思源湖+西北角 (`0109<=82`)、蓝顶宿舍区+食堂+高空全局 (`0138[33..87]`)、东北篮球场 (`0138[98..105]`)、看台近景 (`0142[52..81]`)**。
"""

CELL_03_CODE = r'''
#@title 3. 智能筛选全校园航拍帧（v2.3 全域清洁片段 + 清晰度择优）
import json
import re
import shutil
from pathlib import Path
import cv2
import numpy as np

WORK_DIR = Path("/content/work")
CONFIG = json.loads((WORK_DIR / "config.json").read_text(encoding="utf-8"))
DRIVE_AERIAL_DIR = Path(CONFIG["drive_aerial_dir"])
DRIVE_OUT_DIR = Path(CONFIG["drive_out_dir"])

# Verified whole-campus clean summer-overcast segments across all 23 aerial clips.
# Format: (clip_folder, min_frame_idx, max_frame_idx, base_quota_for_360)
# Excluded intentionally:
# - DJI_0109 > 82 & DJI_0113: pans completely onto neighboring red-brick school
# - DJI_0137 / DJI_0139 / DJI_0138[1..32] / 0140 / 0141 / 0146-0151: dense static student formations on track/field
# - DJI_0138[88..97]: off-campus apartments north of basketball courts
# - DJI_0204-0222: 2025 autumn sunny sports day (season/lighting mismatch + crowds)
CURATED_CLIPS = [
    ("DJI_0106", 1, 157, 95),    # West Gate -> Central Axis -> Clocktower -> High Campus Overview
    ("DJI_0108", 1, 231, 135),   # Full 360 Core Campus + 4 Academic Bldgs + Dorms + Lake + South Gate
    ("DJI_0109", 1, 82, 68),     # 100% EMPTY Sports Field & Grandstand (1..20) -> Lake -> Full Campus -> West Gate & NW Corner (<=82)
    ("DJI_0138", 33, 87, 42),    # High-altitude Full Campus + ALL 5 Blue-Roof Dorms + Canteen + Lake
    ("DJI_0138", 98, 105, 8),    # Northeast 4 Basketball Courts + East Campus Boundary
    ("DJI_0142", 52, 81, 12),    # Clean Grandstand Seat Close-up (only ~10 seated teachers, easily masked)
]

_FRAME_IDX_RE = re.compile(r"(\d+)\.(?:jpg|jpeg|png)$", re.IGNORECASE)


def extract_frame_index(filename: str):
    m = _FRAME_IDX_RE.search(filename)
    return int(m.group(1)) if m else None


def scale_clip_quotas(curated_clips, max_frames: int):
    base_total = sum(item[3] for item in curated_clips)
    raw = [item[3] * max_frames / float(base_total) for item in curated_clips]
    quotas = [int(x) for x in raw]
    remainder = max_frames - sum(quotas)
    order = sorted(range(len(raw)), key=lambda i: raw[i] - quotas[i], reverse=True)
    for idx in order[:remainder]:
        quotas[idx] += 1
    return quotas


def compute_laplacian_sharpness(img_path: Path) -> float:
    gray = cv2.imread(str(img_path), cv2.IMREAD_GRAYSCALE)
    if gray is None:
        return -1.0
    h, w = gray.shape[:2]
    if w > 640:
        new_h = max(1, int(round(h * 640.0 / w)))
        gray = cv2.resize(gray, (640, new_h), interpolation=cv2.INTER_AREA)
    return float(cv2.Laplacian(gray, cv2.CV_64F).var())


def select_sharp_frames_for_clip(
    clip_dir: Path,
    min_idx: int,
    max_idx: int,
    target_n: int,
    scorer=compute_laplacian_sharpness,
):
    if not clip_dir.exists() or target_n <= 0:
        return []
    candidates = []
    for p in clip_dir.iterdir():
        if not p.is_file():
            continue
        f_idx = extract_frame_index(p.name)
        if f_idx is not None and min_idx <= f_idx <= max_idx:
            candidates.append((f_idx, p))
    candidates.sort(key=lambda item: item[0])
    if not candidates:
        return []

    n_bins = min(target_n, len(candidates))
    buckets = np.array_split(np.arange(len(candidates)), n_bins)
    chosen = []
    for bucket in buckets:
        best_score = -1e18
        best_item = None
        for pos in bucket:
            f_idx, f_path = candidates[int(pos)]
            score = scorer(f_path)
            if score > best_score:
                best_score = score
                best_item = (f_idx, f_path, float(score))
        if best_item is not None:
            chosen.append(best_item)
    return chosen


def save_downscaled_copy(src: Path, dst: Path, max_edge: int):
    dst.parent.mkdir(parents=True, exist_ok=True)
    img = cv2.imread(str(src), cv2.IMREAD_COLOR)
    if img is None:
        raise RuntimeError(f"无法读取图像: {src}")
    h, w = img.shape[:2]
    if max(h, w) <= max_edge:
        shutil.copy2(src, dst)
        return w, h
    scale = max_edge / float(max(h, w))
    nw, nh = int(round(w * scale)), int(round(h * scale))
    resized = cv2.resize(img, (nw, nh), interpolation=cv2.INTER_AREA)
    if dst.suffix.lower() in (".jpg", ".jpeg"):
        cv2.imwrite(str(dst), resized, [cv2.IMWRITE_JPEG_QUALITY, 95])
    else:
        cv2.imwrite(str(dst), resized)
    return nw, nh


RAW_IMG_ROOT = WORK_DIR / "images_raw"
if RAW_IMG_ROOT.exists():
    shutil.rmtree(RAW_IMG_ROOT)
RAW_IMG_ROOT.mkdir(parents=True, exist_ok=True)

quotas = scale_clip_quotas(CURATED_CLIPS, CONFIG["max_frames"])
manifest = {
    "pipeline_version": "v2.3",
    "tier": CONFIG["tier"],
    "max_frames": CONFIG["max_frames"],
    "colmap_max_edge": CONFIG["colmap_max_edge"],
    "clips": [],
    "total_selected": 0,
}

seen_rel = set()
print(f"{'片段':<12} {'允许范围':<12} {'目标帧数':>8} {'实选帧数':>8}")
print("-" * 48)
for (clip_name, min_i, max_i, _), q in zip(CURATED_CLIPS, quotas):
    clip_src = DRIVE_AERIAL_DIR / clip_name
    picked = select_sharp_frames_for_clip(clip_src, min_i, max_i, q)
    clip_records = []
    for f_idx, src_path, sharp in picked:
        rel_path = f"{clip_name}/{src_path.name}"
        if rel_path in seen_rel:
            continue
        seen_rel.add(rel_path)
        dst_path = RAW_IMG_ROOT / rel_path
        out_w, out_h = save_downscaled_copy(src_path, dst_path, CONFIG["colmap_max_edge"])
        clip_records.append({
            "frame_idx": f_idx,
            "rel_path": rel_path,
            "sharpness": round(sharp, 2),
            "size": [out_w, out_h],
        })
    manifest["clips"].append({
        "clip": clip_name,
        "min_idx": min_i,
        "max_idx": max_i,
        "target_n": q,
        "selected_n": len(clip_records),
        "frames": clip_records,
    })
    manifest["total_selected"] += len(clip_records)
    print(f"{clip_name:<12} {f'{min_i}..{max_i}':<12} {q:>8d} {len(clip_records):>8d}")

print("-" * 48)
print(f"合计已筛选并写入高速工作区: {manifest['total_selected']} 张")

if manifest["total_selected"] < 30:
    raise RuntimeError(
        f"只找到 {manifest['total_selected']} 张有效航拍图，数量过少！请检查 {DRIVE_AERIAL_DIR} 目录结构是否正确。"
    )

(DRIVE_OUT_DIR / "selected_frames.json").write_text(
    json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8"
)
'''


CELL_04_MD = """
## 第 4 步：SAHI 多尺度 YOLO11x 切片人群遮罩 + 天空分离
> 说明：除整图分割外，每张图还会切为 **3×2 重叠高分辨子块** 批量送入 `YOLO11x-seg` 捕捉远景小人和电动车；再做人群闭运算封团与向下阴影扩张，同时分离阴天平滑天空掩码，并抽样跨片段生成 `mask_preview_grid.jpg`。
"""

CELL_04_CODE = r'''
#@title 4. SAHI 多尺度 YOLO11x 切片遮罩行人/车辆并分离天空掩码
import json
import shutil
from pathlib import Path
import cv2
import numpy as np
from ultralytics import YOLO

WORK_DIR = Path("/content/work")
CONFIG = json.loads((WORK_DIR / "config.json").read_text(encoding="utf-8"))
DRIVE_OUT_DIR = Path(CONFIG["drive_out_dir"])

# Expanded COCO dynamic classes:
# crowd: person(0), bicycle(1), motorcycle(3), backpack(24), umbrella(25), handbag(26), suitcase(28)
# vehicle: car(2), bus(5), truck(7)
CROWD_CLASSES = (0, 1, 3, 24, 25, 26, 28)
VEHICLE_CLASSES = (2, 5, 7)
DYNAMIC_CLASSES = CROWD_CLASSES + VEHICLE_CLASSES


def compute_tile_boxes(
    width: int,
    height: int,
    cols: int = 3,
    rows: int = 2,
    overlap: float = 0.20,
):
    """Return overlapping (x0, y0, x1, y1) crop boxes covering 100% of width x height."""
    def _axis_intervals(length: int, n_segs: int):
        if n_segs <= 1:
            return [(0, int(length))]
        step_f = float(length) / float(n_segs)
        pad = max(1, int(round(step_f * overlap * 0.5)))
        out = []
        for i in range(n_segs):
            s = int(round(i * step_f))
            e = int(round((i + 1) * step_f))
            x0 = max(0, s - (pad if i > 0 else 0))
            x1 = min(int(length), e + (pad if i < n_segs - 1 else 0))
            out.append((x0, x1))
        return out

    xs = _axis_intervals(int(width), int(cols))
    ys = _axis_intervals(int(height), int(rows))
    return [(x0, y0, x1, y1) for (y0, y1) in ys for (x0, x1) in xs]


def postprocess_dynamic_masks(crowd_union: np.ndarray, veh_union: np.ndarray, img_h: int):
    """Morphological closing for dense crowd clusters + downward shadow dilation."""
    crowd_bin = (crowd_union > 0).astype(np.uint8) * 255
    veh_bin = (veh_union > 0).astype(np.uint8) * 255

    down_shift = max(1, int(round(img_h * 0.009)))  # ~10 px at 1080p

    if np.any(crowd_bin):
        close_sz = max(15, int(round(img_h * 0.024))) | 1  # ~27 px at 1080p
        close_k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (close_sz, close_sz))
        crowd_closed = cv2.morphologyEx(crowd_bin, cv2.MORPH_CLOSE, close_k)
        c_dil_k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (23, 23))  # ~11 px radius
        crowd_dil = cv2.dilate(crowd_closed, c_dil_k)
        crowd_shift = np.zeros_like(crowd_dil)
        crowd_shift[down_shift:, :] = crowd_dil[:-down_shift, :]
        crowd_final = np.maximum(crowd_dil, crowd_shift)
    else:
        crowd_final = crowd_bin

    if np.any(veh_bin):
        v_dil_k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (31, 31))  # ~15 px radius
        veh_dil = cv2.dilate(veh_bin, v_dil_k)
        veh_shift = np.zeros_like(veh_dil)
        veh_shift[down_shift:, :] = veh_dil[:-down_shift, :]
        veh_final = np.maximum(veh_dil, veh_shift)
    else:
        veh_final = veh_bin

    return np.maximum(crowd_final, veh_final)


def detect_overcast_sky_mask(img_bgr: np.ndarray) -> np.ndarray:
    """Conservatively detect smooth overcast sky connected to top edge (y=0)."""
    h, w = img_bgr.shape[:2]
    y_cut = max(1, int(round(h * 0.48)))
    top_bgr = img_bgr[:y_cut]
    hsv = cv2.cvtColor(top_bgr, cv2.COLOR_BGR2HSV)
    gray = cv2.cvtColor(top_bgr, cv2.COLOR_BGR2GRAY)

    gx = cv2.Sobel(gray, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(gray, cv2.CV_32F, 0, 1, ksize=3)
    grad_mag = np.hypot(gx, gy)

    cand = ((hsv[:, :, 1] < 45) & (hsv[:, :, 2] > 130) & (grad_mag < 14.0)).astype(np.uint8)
    n_labels, labels = cv2.connectedComponents(cand, connectivity=4)
    top_labels = set(np.unique(labels[0, :]).tolist()) - {0}
    min_area = int(round(0.005 * h * w))

    sky_top = np.zeros((y_cut, w), dtype=np.uint8)
    if top_labels:
        counts = np.bincount(labels.ravel())
        for lbl in top_labels:
            if int(counts[lbl]) >= min_area:
                sky_top[labels == lbl] = 255

    sky_full = np.zeros((h, w), dtype=np.uint8)
    sky_full[:y_cut] = sky_top
    if np.any(sky_full):
        erode_k = np.ones((7, 7), dtype=np.uint8)  # shrink ~3 px away from roofs/towers
        sky_full = cv2.erode(sky_full, erode_k, iterations=1)
    return sky_full


def _accumulate_yolo_result(res, out_w: int, out_h: int, crowd_target: np.ndarray, veh_target: np.ndarray, frame_area=None):
    if res is None or res.masks is None or res.boxes is None or len(res.masks.data) == 0:
        return
    cls_ids = res.boxes.cls.detach().cpu().numpy().astype(int)
    confidences = res.boxes.conf.detach().cpu().numpy()
    raw_masks = res.masks.data.detach().cpu().numpy()
    for m_idx, cls_id in enumerate(cls_ids):
        cid = int(cls_id)
        if cid not in DYNAMIC_CLASSES:
            continue
        m = raw_masks[m_idx]
        if m.shape[0] != out_h or m.shape[1] != out_w:
            m = cv2.resize(m.astype(np.float32), (out_w, out_h), interpolation=cv2.INTER_NEAREST)
        bin_m = m > 0.5
        # Reject implausibly large, uncertain individual detections before closing.
        # Always measure area in full-frame coordinates, including tile detections.
        area = np.count_nonzero(bin_m) / (frame_area or out_w*out_h)
        if area > 0.025 and confidences[m_idx] < 0.65:
            continue
        if cid in VEHICLE_CLASSES:
            veh_target[bin_m] = 255
        else:
            crowd_target[bin_m] = 255


def west_candidate(path, ranges):
    clip = path.parent.name
    if clip not in ranges:
        return False
    lo, hi = ranges[clip]
    idx = extract_frame_index(path.name)
    return idx is not None and lo <= idx <= hi


def run_sahi_dynamic_masks(img_bgr: np.ndarray, yolo_model, enhanced=False):
    h, w = img_bgr.shape[:2]
    crowd_union = np.zeros((h, w), dtype=np.uint8)
    veh_union = np.zeros((h, w), dtype=np.uint8)

    # 1. Global full-frame pass for large vehicles/people
    g_res = yolo_model.predict(
        source=img_bgr,
        conf=0.16,
        imgsz=1280,
        classes=list(DYNAMIC_CLASSES),
        retina_masks=True,
        verbose=False,
    )
    if g_res:
        _accumulate_yolo_result(g_res[0], w, h, crowd_union, veh_union)

    # 2. Batched 3x2 overlapping SAHI pass for dense crowds & distant tiny pedestrians/scooters
    boxes = compute_tile_boxes(w, h, 4, 3, 0.25) if enhanced else compute_tile_boxes(w, h)
    tiles = [img_bgr[y0:y1, x0:x1] for (x0, y0, x1, y1) in boxes]
    t_results = []
    for start in range(0, len(tiles), 6):
        t_results.extend(yolo_model.predict(
            source=tiles[start:start + 6], conf=0.10 if enhanced else 0.12,
            iou=0.45, imgsz=960, classes=list(DYNAMIC_CLASSES),
            retina_masks=True, verbose=False,
        ))
    for (x0, y0, x1, y1), res in zip(boxes, t_results):
        tw, th = x1 - x0, y1 - y0
        c_sub = crowd_union[y0:y1, x0:x1]
        v_sub = veh_union[y0:y1, x0:x1]
        _accumulate_yolo_result(res, tw, th, c_sub, v_sub, w*h)

    dyn_union = postprocess_dynamic_masks(crowd_union, veh_union, h)
    if enhanced:
        # Join short horizontal gaps in rows of parked scooters, near detections only.
        k = max(3, round(w * .018) | 1)
        joined = cv2.morphologyEx(crowd_union, cv2.MORPH_CLOSE, np.ones((3,k), np.uint8))
        dyn_union = cv2.bitwise_or(dyn_union, joined)
    sky_mask = detect_overcast_sky_mask(img_bgr)
    return dyn_union, sky_mask


def generate_dynamic_masks(
    img_root: Path,
    colmap_mask_root: Path,
    yolo_model,
    dyn_mask_root: Path | None = None,
    sky_mask_root: Path | None = None,
):
    img_root = Path(img_root)
    colmap_mask_root = Path(colmap_mask_root)
    for r in [p for p in (colmap_mask_root, dyn_mask_root, sky_mask_root) if p is not None]:
        rp = Path(r)
        if rp.exists():
            shutil.rmtree(rp)
        rp.mkdir(parents=True, exist_ok=True)

    exts = {".jpg", ".jpeg", ".png"}
    img_paths = sorted(
        [p for p in img_root.rglob("*") if p.is_file() and p.suffix.lower() in exts]
    )
    if not img_paths:
        raise RuntimeError(f"在 {img_root} 未找到任何图像文件。")

    masked_frames = 0
    dyn_pcts = []
    sky_pcts = []
    preview_candidates = []

    for idx, img_path in enumerate(img_paths):
        img = cv2.imread(str(img_path), cv2.IMREAD_COLOR)
        if img is None:
            continue
        enhanced = west_candidate(img_path, CONFIG["west_ranges"])
        dyn_union, sky_mask = run_sahi_dynamic_masks(img, yolo_model, enhanced)

        dyn_keep = np.where(dyn_union > 0, 0, 255).astype(np.uint8)
        colmap_keep = np.where((dyn_union > 0) | (sky_mask > 0), 0, 255).astype(np.uint8)

        if np.any(dyn_union):
            masked_frames += 1

        dyn_pct = float((dyn_keep == 0).mean() * 100.0)
        sky_pct = float((sky_mask > 0).mean() * 100.0)
        dyn_pcts.append(dyn_pct)
        sky_pcts.append(sky_pct)

        rel = img_path.relative_to(img_root)
        mask_name = str(rel) + ".png"  # COLMAP naming rule: append ".png" to relative image path

        cm_path = colmap_mask_root / mask_name
        cm_path.parent.mkdir(parents=True, exist_ok=True)
        cv2.imwrite(str(cm_path), colmap_keep)

        if dyn_mask_root is not None:
            dm_path = Path(dyn_mask_root) / mask_name
            dm_path.parent.mkdir(parents=True, exist_ok=True)
            cv2.imwrite(str(dm_path), dyn_keep)
        else:
            dm_path = cm_path

        if sky_mask_root is not None:
            sm_path = Path(sky_mask_root) / mask_name
            sm_path.parent.mkdir(parents=True, exist_ok=True)
            cv2.imwrite(str(sm_path), sky_mask)
        else:
            sm_path = None

        clip_key = rel.parts[0] if len(rel.parts) > 1 else "root"
        preview_candidates.append((dyn_pct, sky_pct, clip_key, img_path, dm_path, sm_path))

        if (idx + 1) % 40 == 0 or (idx + 1) == len(img_paths):
            print(
                f"  SAHI 掩码进度: {idx + 1}/{len(img_paths)} | "
                f"均值人车={np.mean(dyn_pcts):.2f}% | 均值天空={np.mean(sky_pcts):.2f}%"
            )

    # Pick diverse preview frames across clips first, then highest remaining dyn_pct
    by_clip = {}
    for item in preview_candidates:
        by_clip.setdefault(item[2], []).append(item)
    chosen = []
    chosen_paths = set()
    for c_key in sorted(by_clip.keys()):
        top_clip_item = max(by_clip[c_key], key=lambda x: x[0])
        chosen.append(top_clip_item)
        chosen_paths.add(top_clip_item[3])
    remaining = sorted(
        [it for it in preview_candidates if it[3] not in chosen_paths],
        key=lambda x: x[0],
        reverse=True,
    )
    chosen.extend(remaining[: max(0, 6 - len(chosen))])

    return {
        "total": len(img_paths),
        "masked_frames": masked_frames,
        "avg_masked_pct": float(np.mean(dyn_pcts)) if dyn_pcts else 0.0,
        "avg_sky_pct": float(np.mean(sky_pcts)) if sky_pcts else 0.0,
        "west": sorted((it for it in preview_candidates if west_candidate(
            it[3], WEST_RANGES)), key=lambda it: -it[0])[:6],
        "top_samples": chosen[:6],
    }


def save_mask_preview_grid(top_samples, out_path: Path):
    if not top_samples:
        return
    tiles = []
    tile_w, tile_h = 640, 360
    for dyn_pct, sky_pct, _clip_key, img_path, dm_path, sm_path in top_samples[:6]:
        img = cv2.imread(str(img_path), cv2.IMREAD_COLOR)
        dyn_keep = cv2.imread(str(dm_path), cv2.IMREAD_GRAYSCALE)
        if img is None or dyn_keep is None:
            continue
        vis = img.copy()

        # Cyan tint on detected sky
        if sm_path is not None and Path(sm_path).exists():
            sky_m = cv2.imread(str(sm_path), cv2.IMREAD_GRAYSCALE)
            if sky_m is not None:
                sky_area = sky_m > 127
                cyan = np.zeros_like(vis)
                cyan[:, :, 0] = 255
                cyan[:, :, 1] = 220
                vis[sky_area] = (0.70 * vis[sky_area] + 0.30 * cyan[sky_area]).astype(np.uint8)

        # Red tint on ignored dynamic crowd/vehicles
        ignore = dyn_keep == 0
        red = np.zeros_like(vis)
        red[:, :, 2] = 255
        vis[ignore] = (0.42 * vis[ignore] + 0.58 * red[ignore]).astype(np.uint8)

        vis = cv2.resize(vis, (tile_w, tile_h), interpolation=cv2.INTER_AREA)
        cv2.putText(
            vis,
            f"{img_path.name} (dyn {dyn_pct:.1f}%, sky {sky_pct:.1f}%)",
            (12, 30),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.62,
            (255, 255, 255),
            2,
        )
        tiles.append(vis)

    while len(tiles) < 6:
        tiles.append(np.zeros((tile_h, tile_w, 3), dtype=np.uint8))

    grid = np.vstack([np.hstack(tiles[:3]), np.hstack(tiles[3:6])])
    out_path.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(out_path), grid, [cv2.IMWRITE_JPEG_QUALITY, 92])


yolo_model = None
for weights_name in ("yolo11x-seg.pt", "yolo11l-seg.pt", "yolov8l-seg.pt"):
    try:
        yolo_model = YOLO(weights_name)
        print(f"已加载分割模型: {weights_name}")
        break
    except Exception as exc:
        print(f"{weights_name} 加载失败 ({exc})，尝试下一个权重...")
if yolo_model is None:
    raise RuntimeError("未能加载任何 YOLO 分割权重！")

# Cache only COLMAP inputs. Training always gets new undistorted masks.
import hashlib
import zipfile

def raw_mask_cache(root, output, names, key, restore):
    archive = output / "raw_masks.zip"
    if restore:
        if not archive.exists():
            return False
        try:
            with zipfile.ZipFile(archive) as z:
                if z.read("key").decode() != key:
                    return False
                for name in names:
                    mask = name + ".png"
                    dest = root / "masks_raw" / mask
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    dest.write_bytes(z.read(mask))
                for preview in ("mask_preview_grid.jpg", "west_gate_mask_preview.jpg"):
                    if preview in z.namelist():
                        (output / preview).write_bytes(z.read(preview))
            return True
        except (OSError, ValueError, KeyError, zipfile.BadZipFile):
            return False
    local = root / "raw_masks.zip"
    with zipfile.ZipFile(local, "w") as z:
        z.writestr("key", key)
        for name in names:
            z.write(root / "masks_raw" / (name + ".png"), name + ".png")
        for preview in ("mask_preview_grid.jpg", "west_gate_mask_preview.jpg"):
            if (output / preview).exists():
                z.write(output / preview, preview)
    shutil.copyfile(local, archive.with_suffix(".tmp"))
    archive.with_suffix(".tmp").replace(archive)
    return True


raw_names = [f["rel_path"] for c in manifest["clips"] for f in c["frames"]]
raw_key = hashlib.sha256(json.dumps([CONFIG["pipeline_version"], CONFIG["west_ranges"],
    weights_name, raw_names], sort_keys=True).encode())
for name in raw_names:
    raw_key.update(hashlib.sha256((WORK_DIR / "images_raw" / name).read_bytes()).digest())
if CONFIG["resume_from_colmap_ckpt"] and raw_mask_cache(
        WORK_DIR, DRIVE_OUT_DIR, raw_names, raw_key.hexdigest(), True):
    print("已恢复首轮 COLMAP 遮罩", len(raw_names))
else:
    mask_stats = generate_dynamic_masks(
        WORK_DIR / "images_raw",
        WORK_DIR / "masks_raw",
        yolo_model,
        dyn_mask_root=WORK_DIR / "masks_dyn",
        sky_mask_root=WORK_DIR / "masks_sky",
    )
    preview_path = DRIVE_OUT_DIR / "mask_preview_grid.jpg"
    save_mask_preview_grid(mask_stats["top_samples"], preview_path)
    save_mask_preview_grid(mask_stats["west"], DRIVE_OUT_DIR / "west_gate_mask_preview.jpg")

    print("=" * 60)
    print(f"总帧数            : {mask_stats['total']}")
    print(f"检测到人车帧数    : {mask_stats['masked_frames']}")
    print(f"平均人车遮罩占比  : {mask_stats['avg_masked_pct']:.3f}%")
    print(f"平均天空遮罩占比  : {mask_stats['avg_sky_pct']:.3f}%")
    print(f"跨片段预览图已保存: {preview_path}")
    print("=" * 60)
    raw_mask_cache(WORK_DIR, DRIVE_OUT_DIR, raw_names, raw_key.hexdigest(), False)
'''


CELL_05_MD = """
## 第 5 步：按航段和图像相似度加速 COLMAP 空三重建 + 去畸变 + 二次 SAHI 遮罩
> 说明：默认 FAST_MATCH 按时间邻帧、段内回环与跨航段 SIFT 相似度配对。注册不足时自动扩大一次，保留覆盖更好的模型。可关闭 FAST_MATCH 使用全配对。仅在 COLMAP 支持 CUDA 时尝试 GPU，失败自动切换 CPU。去畸变后再次生成匹配尺寸的 `masks_dyn` 与 `masks_sky` 供训练和删星除杂使用，并将 v2.3 断点打包回 Drive，随后释放 YOLO 显存。
"""

CELL_05_CODE = r'''
#@title 5. COLMAP 带遮罩 SfM 重建 + 去畸变 + 二次遮罩 + 释放 YOLO 显存
import gc
import json
import shutil
import struct
import subprocess
import tarfile
from pathlib import Path
import torch

WORK_DIR = Path("/content/work")
CONFIG = json.loads((WORK_DIR / "config.json").read_text(encoding="utf-8"))
DRIVE_OUT_DIR = Path(CONFIG["drive_out_dir"])
FEAT_PREFIX = CONFIG.get("colmap_feat_prefix", "SiftExtraction")
MATCH_PREFIX = CONFIG.get("colmap_match_prefix", "SiftMatching")
HAS_GUIDED_MATCHING = bool(CONFIG.get("colmap_has_guided_matching", False))
HAS_FEAT_THREADS = bool(CONFIG.get("colmap_has_feat_threads", False))
HAS_MATCH_THREADS = bool(CONFIG.get("colmap_has_match_threads", False))
MAX_FEATURES = int(CONFIG.get("colmap_max_features", 4096))
RESUME_FROM_COLMAP_CKPT = bool(CONFIG.get("resume_from_colmap_ckpt", True))

CKPT_PATH = DRIVE_OUT_DIR / "colmap_undistorted_v2_ckpt.tar.gz"
UNDIST_DIR = WORK_DIR / "undistorted"


import sqlite3
import time


def retrieval_scores(db_path, selected):
    """Compare orderless local SIFT histograms, without full pairwise matching."""
    rng = np.random.default_rng(73)
    projections = rng.standard_normal((128, 32)).astype(np.float32)
    hist = np.zeros((len(selected), 1024), np.float32)
    index = {name: i for i, name in enumerate(selected)}
    conn = sqlite3.connect(str(db_path))
    try:
        for name, rows, cols, data in conn.execute(
                "SELECT name, rows, cols, data FROM images JOIN descriptors USING(image_id)"):
            if name not in index or not rows or cols != 128:
                continue
            desc = np.frombuffer(data, np.uint8).reshape(rows, cols)
            desc = desc[np.linspace(0, rows-1, min(rows, 1024), dtype=int)].astype(np.float32)
            desc -= desc.mean(axis=1, keepdims=True)
            codes = np.packbits((desc @ projections) > 0, axis=1)
            for j in range(4):
                hist[index[name], j*256:(j+1)*256] = np.bincount(codes[:,j], minlength=256)
    finally:
        conn.close()
    hist = np.sqrt(hist)
    hist /= np.maximum(1e-6, np.linalg.norm(hist, axis=1, keepdims=True))
    hist -= hist.mean(axis=0)
    hist /= np.maximum(1e-6, np.linalg.norm(hist, axis=1, keepdims=True))
    return hist @ hist.T


def plan_pairs(groups, scores, wide=False):
    # Input order is the concatenation of manifest time buckets, not lexical filenames.
    ids = np.repeat(np.arange(len(groups)), groups)
    n = len(ids)
    assert scores.shape == (n, n)
    pairs = set()
    radius, loops, cross = (8, 4, 10) if wide else (4, 1, 4)
    for i in range(n):
        order = np.argsort(-scores[i], kind="stable")
        same = order[ids[order] == ids[i]]
        other = order[ids[order] != ids[i]]
        candidates = list(same[np.abs(same-i) > radius][:loops]) + list(other[:cross])
        # Include the best bridge into every other segment, even for tiny clips.
        for group in range(len(groups)):
            bridge = other[ids[other] == group]
            if len(bridge):
                candidates.append(bridge[0])
        candidates.extend(j for j in range(i+1, min(i+1+radius, n)) if ids[j] == ids[i])
        pairs.update((min(i,int(j)), max(i,int(j))) for j in candidates)
    return sorted(pairs)


def coverage_quality(names, clips):
    registered = set(names)
    ratios = [sum(f["rel_path"] in registered for f in c["frames"]) / len(c["frames"])
              for c in clips if c["frames"]]
    total = len(registered) / max(1, sum(len(c["frames"]) for c in clips))
    weakest = min(ratios, default=0)
    return (total >= .85 and weakest >= .70, total + .25 * weakest, total, weakest)


import os
import traceback


def atomic_json(path, data):
    tmp = path.with_suffix(".part")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp, path)


def pulse(stage, **fields):
    state = {"stage": stage, "run": run_id, "utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
             "elapsed_s": round(time.monotonic()-sfm_clock), "disk_free_mb": shutil.disk_usage(WORK_DIR).free//1048576,
             "batch": batch_info.copy(), **fields}
    atomic_json(DRIVE_OUT_DIR / "progress.json", state)
    with log_file.open("a", encoding="utf-8") as f:
        f.write(json.dumps(state, ensure_ascii=False) + "\n")


def watch_command(cmd, stage, heartbeat=30, limit=3600):
    # Write subprocess output locally first. Periodically close Drive files to sync.
    local = WORK_DIR / "colmap-current.log"
    pulse(stage, command=cmd)
    started = time.monotonic()
    offset = 0
    with local.open("wb") as sink, local.open("rb") as src:
        proc = subprocess.Popen(cmd, stdout=sink, stderr=subprocess.STDOUT)
        try:
            while True:
                try:
                    proc.wait(timeout=heartbeat)
                except subprocess.TimeoutExpired:
                    pass
                src.seek(offset)
                chunk = src.read()
                offset += len(chunk)
                if chunk:
                    with raw_file.open("ab") as out:
                        out.write(chunk)
                elapsed = int(time.monotonic()-started)
                pulse(stage, seconds=elapsed, returncode=proc.returncode,
                      tail=chunk[-1200:].decode("utf-8", "replace"))
                print(stage, elapsed, "s", batch_info, flush=True)
                if proc.returncode is not None:
                    break
                if elapsed >= limit:
                    raise TimeoutError(f"{stage} exceeded {limit}s")
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait()
    if proc.returncode:
        raise subprocess.CalledProcessError(proc.returncode, cmd)


def _run_colmap(args):
    watch_command(["colmap", *args], args[0], limit=1200 if args[0] == "matches_importer" else 3600)


def save_db(path, folder, key, finished, serial):
    # Only called after COLMAP exits. SQLite backup includes committed WAL data.
    temp = path.with_suffix(".backup")
    temp.unlink(missing_ok=True)
    src = sqlite3.connect(path)
    dst = sqlite3.connect(temp)
    try:
        src.backup(dst)
        if dst.execute("PRAGMA quick_check").fetchone()[0] != "ok":
            raise ValueError("SQLite quick_check failed")
    finally:
        src.close()
        dst.close()
    slot = folder / f"sfm_{serial % 2}.db"
    partial = slot.with_suffix(".tmp")
    shutil.copyfile(temp, partial)
    os.replace(partial, slot)
    atomic_json(slot.with_suffix(".json"), {"key": key, "serial": serial,
        "done": sorted(finished), "sha256": archive_hash(temp)})
    temp.unlink()


def load_db(path, folder, key):
    options = []
    for slot in folder.glob("sfm_[01].json"):
        try:
            info = json.loads(slot.read_text())
            if info["key"] == key:
                options.append((int(info["serial"]), slot, info))
        except (OSError, KeyError, TypeError, ValueError):
            continue
    for serial, slot, info in sorted(options, reverse=True):
        try:
            shutil.copyfile(slot.with_suffix(".db"), path)
            if archive_hash(path) == info["sha256"]:
                return serial, {tuple(pair) for pair in info["done"]}
        except (OSError, KeyError, TypeError, ValueError):
            pass
        path.unlink(missing_ok=True)
    return -1, set()


def _find_sparse_dir(root: Path) -> Path:
    for cand in (root / "sparse" / "0", root / "sparse"):
        if (cand / "cameras.bin").exists() and (cand / "images.bin").exists() and (cand / "points3D.bin").exists():
            return cand
    raise FileNotFoundError(f"在 {root} 下找不到完整的 cameras.bin / images.bin / points3D.bin")


def _count_bin_records(sparse_dir: Path):
    with open(sparse_dir / "cameras.bin", "rb") as f:
        n_cams = struct.unpack("<Q", f.read(8))[0]
    with open(sparse_dir / "images.bin", "rb") as f:
        n_imgs = struct.unpack("<Q", f.read(8))[0]
    with open(sparse_dir / "points3D.bin", "rb") as f:
        n_pts = struct.unpack("<Q", f.read(8))[0]
    return int(n_cams), int(n_imgs), int(n_pts)


def _ensure_yolo_loaded():
    global yolo_model
    if "yolo_model" in globals() and yolo_model is not None:
        return yolo_model
    from ultralytics import YOLO
    yolo_model = YOLO(weights_name)
    return yolo_model


import hashlib
import cv2
import numpy as np


def digest_files(root, names):
    h = hashlib.sha256()
    for name in sorted(names):
        h.update(name.encode() + b"\0")
        h.update(hashlib.sha256((root / name).read_bytes()).digest())
    return h.hexdigest()


def validate_pairs(root, names, read):
    for name in names:
        image = read(str(root / "images" / name), 0)
        if image is None:
            raise ValueError(name)
        for kind in ("masks_dyn", "masks_sky"):
            mask = read(str(root / kind / (name + ".png")), 0)
            if mask is None or mask.shape != image.shape:
                raise ValueError(f"{kind}: {name}")


def registered_names(path):
    with path.open("rb") as f:
        for _ in range(struct.unpack("<Q", f.read(8))[0]):
            f.seek(64, 1)
            name = bytearray()
            while (ch := f.read(1)) != b"\0":
                if not ch or len(name) > 4096:
                    raise ValueError("Invalid COLMAP image name")
                name.extend(ch)
            yield name.decode()
            f.seek(24 * struct.unpack("<Q", f.read(8))[0], 1)


def median_error(path):
    errors = []
    with path.open("rb") as f:
        for _ in range(struct.unpack("<Q", f.read(8))[0]):
            f.seek(35, 1)
            err, length = struct.unpack("<dQ", f.read(16))
            errors.append(err)
            f.seek(length * 8, 1)
    return float(np.median(errors)) if errors else None


def archive_hash(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def fingerprint(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True).encode()).hexdigest()


sfm_clock = time.monotonic()
run_id = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
logs = DRIVE_OUT_DIR / "logs"
logs.mkdir(exist_ok=True)
log_file = logs / (run_id + ".jsonl")
raw_file = logs / (run_id + ".log")
batch_info = {}
try:
    pulse("validating_inputs")
    sf_path = DRIVE_OUT_DIR / "selected_frames.json"
    selected_manifest = json.loads(sf_path.read_text())
    selected = [f["rel_path"] for c in selected_manifest["clips"] for f in c["frames"]]
    if not selected or len(selected) != selected_manifest["total_selected"]:
        raise ValueError("Invalid selection manifest")
    meta_path = DRIVE_OUT_DIR / "checkpoint_manifest.json"
    signature = {
        "pipeline_version": "v2.3",
        "selection_hash": fingerprint(selected),
        "image_hash": digest_files(WORK_DIR / "images_raw", selected),
        "mask_config_hash": fingerprint([CONFIG["west_ranges"], weights_name,
            digest_files(WORK_DIR / "masks_raw", [n + ".png" for n in selected])]),
        "colmap_config_hash": fingerprint({k: v for k, v in CONFIG.items() if k.startswith("colmap_") or k == "train_long_edge"}),
    }
    restored = False
    if RESUME_FROM_COLMAP_CKPT and CKPT_PATH.exists() and meta_path.exists():
        try:
            saved = json.loads(meta_path.read_text())
            if not saved["complete"] or any(saved[k] != v for k, v in signature.items()):
                raise ValueError("配置或素材变化")
            if saved["sha256"] != archive_hash(CKPT_PATH):
                raise ValueError("断点校验失败")
            shutil.rmtree(UNDIST_DIR, ignore_errors=True)
            UNDIST_DIR.mkdir(parents=True)
            with tarfile.open(CKPT_PATH, "r:gz") as tar:
                tar.extractall(UNDIST_DIR, filter="data")
            names = list(registered_names(_find_sparse_dir(UNDIST_DIR) / "images.bin"))
            if not names or len(names) != saved["registered_images"] or not set(names) <= set(selected):
                raise ValueError("注册列表不符")
            validate_pairs(UNDIST_DIR, names, cv2.imread)
            model_counts = saved["model_counts"]
            match_log = saved["match_log"]
            (DRIVE_OUT_DIR / "matching_stats.json").write_text(json.dumps(match_log, indent=2))
            restored = True
            print("已验证并恢复断点")
        except Exception as exc:
            print("重新执行 COLMAP:", exc)

    if not restored:
        colmap_dir = WORK_DIR / "colmap"
        if colmap_dir.exists():
            shutil.rmtree(colmap_dir)
        (colmap_dir / "sparse").mkdir(parents=True, exist_ok=True)
        if UNDIST_DIR.exists():
            shutil.rmtree(UNDIST_DIR)
        UNDIST_DIR.mkdir(parents=True, exist_ok=True)

        db_path = colmap_dir / "database.db"
        img_raw = WORK_DIR / "images_raw"
        mask_raw = WORK_DIR / "masks_raw"

        start_sfm = time.perf_counter()
        gpu = CONFIG["colmap_try_gpu"] and CONFIG["colmap_cuda"]
        match_log = {"cuda_detected": CONFIG["colmap_cuda"], "passes": []}
        print("COLMAP 尝试 CUDA:", gpu)
        if "yolo_model" in globals():
            del yolo_model
            gc.collect()
            torch.cuda.empty_cache()

        def run_features_or_match(args, prefix):
            global gpu
            flag = f"--{prefix}.use_gpu"
            if gpu:
                try:
                    _run_colmap(args + [flag, "1"])
                    return
                except subprocess.CalledProcessError:
                    gpu = False
                    print("COLMAP CUDA 执行失败，切换 CPU")
                    if args[0] == "feature_extractor":
                        for suffix in ("", "-wal", "-shm", "-journal"):
                            Path(str(db_path) + suffix).unlink(missing_ok=True)
            _run_colmap(args + [flag, "0"])

        feat_args = [
            "feature_extractor", "--database_path", str(db_path),
            "--image_path", str(img_raw), "--ImageReader.mask_path", str(mask_raw),
            "--ImageReader.camera_model", "SIMPLE_RADIAL",
            "--ImageReader.single_camera_per_folder", "1",
            "--" + CONFIG["colmap_max_flag"], str(MAX_FEATURES),
        ]
        if HAS_FEAT_THREADS:
            feat_args.extend([f"--{FEAT_PREFIX}.num_threads", "-1"])
        resume_key = fingerprint([signature, colmap_help("-h").splitlines()[:2]])
        serial, finished = load_db(db_path, DRIVE_OUT_DIR, resume_key) if RESUME_FROM_COLMAP_CKPT else (-1,set())
        if serial < 0:
            run_features_or_match(feat_args, FEAT_PREFIX)
            serial = time.time_ns()
            save_db(db_path, DRIVE_OUT_DIR, resume_key, finished, serial)
        else:
            print("恢复匹配断点，已处理", len(finished), "对")
        pulse("features_ready", resumed_pairs=len(finished))
        match_log["features_gpu"] = gpu
        match_log["feature_seconds"] = time.perf_counter() - start_sfm
        clips = selected_manifest["clips"]
        groups = [len(c["frames"]) for c in clips]
        fast = CONFIG["colmap_fast_match"] and CONFIG["colmap_pair_cli"] and not any(
            any(ch.isspace() for ch in n) for n in selected)
        if CONFIG["colmap_fast_match"] and not fast:
            raise RuntimeError("当前 COLMAP 未检测到自定义配对接口或文件名含空格，已阻止自动全配对")
        scores = retrieval_scores(db_path, selected) if fast else None
        full = len(selected)*(len(selected)-1)//2
        best_model = None
        best_quality = None
        previous = set()
        for attempt in range(2):
            started = time.perf_counter()
            if fast:
                planned = set(plan_pairs(groups, scores, wide=bool(attempt)))
                fresh = sorted(planned - previous)
                if not fresh:
                    break
                pair_path = colmap_dir / "pairs.txt"
                fresh = [pair for pair in fresh if pair not in finished]
                previous.update(planned)
                print(f"匹配第 {attempt+1} 轮，新增 {len(fresh)}，累计 {len(previous)}/{full} 对")
                options = ["matches_importer", "--match_list_path", str(pair_path), "--match_type", "pairs"]
            else:
                print("使用全配对:", full)
                options = ["exhaustive_matcher"]
            common = ["--database_path", str(db_path)]
            if HAS_GUIDED_MATCHING and not fast:
                common += [f"--{MATCH_PREFIX}.guided_matching", "1"]
            if HAS_MATCH_THREADS:
                common += [f"--{MATCH_PREFIX}.num_threads", "-1"]
            if fast:
                for first in range(0, len(fresh), 512):
                    block = fresh[first:first+512]
                    batch_info.update(pass_number=attempt+1, done=len(finished), total=len(previous), size=len(block))
                    pair_path.write_text("".join(f"{selected[i]} {selected[j]}\n" for i,j in block))
                    run_features_or_match(options + common, MATCH_PREFIX)
                    finished.update(block)
                    serial += 1
                    pulse("saving_checkpoint")
                    save_db(db_path, DRIVE_OUT_DIR, resume_key, finished, serial)
                    batch_info.update(done=len(finished))
                    pulse("checkpoint_ready")
            else:
                run_features_or_match(options + common, MATCH_PREFIX)
            matched = time.perf_counter()
            pulse("matching_complete", pairs=len(finished))
            atomic_json(DRIVE_OUT_DIR / "matching_stats.json",
                        {**match_log, "pending_mapper": attempt+1, "pairs_done": len(finished)})
            out = colmap_dir / f"pass_{attempt}"
            out.mkdir()
            try:
                _run_colmap([
                    "mapper",
                    "--database_path", str(db_path),
                    "--image_path", str(img_raw),
                    "--output_path", str(out),
                    "--Mapper.ba_refine_focal_length", "1",
                    "--Mapper.ba_refine_principal_point", "0",
                    "--Mapper.ba_refine_extra_params", "1",
                    "--Mapper.num_threads", "-1",
                ])

            except subprocess.CalledProcessError:
                if not fast and best_model is None:
                    raise
                print("本轮 Mapper 未完成，检查可用模型")
                candidates = []
            else:
                candidates = [d for d in sorted(out.iterdir()) if (d / "images.bin").exists()]
            counts = {}
            for model in candidates:
                registered = list(registered_names(model / "images.bin"))
                counts[model.name] = len(registered)
                quality = coverage_quality(registered, clips)
                if best_quality is None or quality > best_quality:
                    best_model, best_quality, model_counts = model, quality, counts
            match_log["passes"].append({"pairs_cumulative": len(previous) if fast else full,
                "all_pairs": full, "matching_s": matched-started, "mapping_s": time.perf_counter()-matched,
                "gpu": gpu, "registered": counts, "best_quality": best_quality})
            (DRIVE_OUT_DIR / "matching_stats.json").write_text(json.dumps(match_log, indent=2))
            if not fast or (best_quality and best_quality[0]):
                break
            if attempt == 0:
                print("注册率不足，保留已有匹配并扩大搜索一次")
        if best_model is None:
            raise RuntimeError("未能重建稀疏模型，请关闭 FAST_MATCH 再运行")
        if not best_quality[0]:
            print("警告：覆盖仍低于建议值，请检查各航段注册率。下一次可关闭 FAST_MATCH。")
        print("选择模型", best_model, "总注册率和最低航段注册率", best_quality[2:])

        pulse("undistort", best_quality=best_quality)
        print("4/4 COLMAP 图像去畸变...")
        _run_colmap([
            "image_undistorter",
            "--image_path", str(img_raw),
            "--input_path", str(best_model),
            "--output_path", str(UNDIST_DIR),
            "--output_type", "COLMAP",
            "--max_image_size", str(CONFIG["train_long_edge"]),
        ])

        print("关键步骤：对去畸变后的图像重新运行 SAHI 二次遮罩...")
        pulse("undistorted_masks")
        undist_mask_stats = generate_dynamic_masks(
            UNDIST_DIR / "images",
            UNDIST_DIR / "masks_colmap",
            _ensure_yolo_loaded(),
            dyn_mask_root=UNDIST_DIR / "masks_dyn",
            sky_mask_root=UNDIST_DIR / "masks_sky",
        )
        print(
            f"去畸变二次遮罩完成: {undist_mask_stats['total']} 张，"
            f"含人车 {undist_mask_stats['masked_frames']} 张"
        )

        names = list(registered_names(_find_sparse_dir(UNDIST_DIR) / "images.bin"))
        if not names or not set(names) <= set(selected):
            raise ValueError("注册图像与选帧不符")
        validate_pairs(UNDIST_DIR, names, cv2.imread)
        print("打包 COLMAP v2.3 断点备份到 Google Drive...")
        pulse("saving_undistorted")
        tmp_ckpt = WORK_DIR / "colmap_undistorted_v2_ckpt.tar.gz"
        with tarfile.open(tmp_ckpt, "w:gz") as tar:
            for sub in ("sparse", "images", "masks_dyn", "masks_sky"):
                sub_path = UNDIST_DIR / sub
                if sub_path.exists():
                    tar.add(sub_path, arcname=sub)
        shutil.copy2(tmp_ckpt, CKPT_PATH)
        meta_path.write_text(json.dumps({**signature, "complete": True,
            "sha256": archive_hash(tmp_ckpt), "registered_images": len(names),
            "model_counts": model_counts, "match_log": match_log}, indent=2))
        tmp_ckpt.unlink(missing_ok=True)

    # Free YOLO VRAM before gsplat training
    if "yolo_model" in globals() and yolo_model is not None:
        del yolo_model
    gc.collect()
    if torch.cuda.is_available():
        torch.cuda.empty_cache()

    sparse_dir = _find_sparse_dir(UNDIST_DIR)
    n_cams, n_reg, n_pts3d = _count_bin_records(sparse_dir)
    total_selected = len(selected)
    segments = {}
    for c in selected_manifest["clips"]:
        key = f"{c['clip']}:{c['min_idx']}-{c['max_idx']}"
        count = sum(f["rel_path"] in names for f in c["frames"])
        segments[key] = {"registered": count, "selected": len(c["frames"]),
                         "ratio": count / max(1, len(c["frames"]))}
    stats = {
        "pipeline_version": "v2.3",
        "segments": segments,
        "matching": match_log,
        "model_counts": model_counts,
        "median_point_error_px": median_error(sparse_dir / "points3D.bin"),
        "total_selected_images": total_selected,
        "registered_images": n_reg,
        "registration_ratio": round(n_reg / max(total_selected, 1), 4),
        "camera_models": n_cams,
        "sparse_points3d": n_pts3d,
        "restored_from_ckpt": restored,
        "sparse_dir": str(sparse_dir),
    }
    (DRIVE_OUT_DIR / "colmap_stats.json").write_text(
        json.dumps(stats, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    print("=" * 60)
    print(f"相机内参组数  : {n_cams}")
    print(f"成功注册影像数: {n_reg} / {total_selected} ({stats['registration_ratio']*100:.1f}%)")
    print(f"稀疏 3D 点数  : {n_pts3d:,}")
    print(f"Drive 断点文件: {CKPT_PATH} ({CKPT_PATH.stat().st_size / 1e6:.1f} MB)")
    print("=" * 60)
    pulse("colmap_complete", registered=n_reg)
except BaseException:
    failure = traceback.format_exc()
    print(failure)
    try:
        pulse("failed", traceback=failure)
        (logs / (run_id + ".error.txt")).write_text(failure)
        os.sync()
    finally:
        if CONFIG.get("auto_disconnect", True):
            try:
                from google.colab import runtime
                time.sleep(10)
                runtime.unassign()
            except Exception as exc:
                print("请手动释放 GPU", exc)
    raise

'''


CELL_06_MD = """
## 第 6 步：静态人群双层抑噪 + 遮罩加权 `gsplat` 3DGS 训练
> 训练时排除天空和人车。缺少地面标注时禁用 Telea，完全遮挡区域留待 Blender 修复。
"""

CELL_06_CODE = r'''
#@title 6. 遮罩感知 + 稳健抑噪 gsplat 3DGS 训练与点云导出
import json
import math
import struct
import time
from pathlib import Path
import cv2
import numpy as np
import torch
import torch.nn.functional as F
from gsplat import export_splats, rasterization
from gsplat.strategy import DefaultStrategy
from scipy.spatial import cKDTree

WORK_DIR = Path("/content/work")
CONFIG = json.loads((WORK_DIR / "config.json").read_text(encoding="utf-8"))
DRIVE_OUT_DIR = Path(CONFIG["drive_out_dir"])
UNDIST_DIR = WORK_DIR / "undistorted"

C0 = 0.28209479177387814

CAMERA_MODEL_NUM_PARAMS = {
    0: 3,   # SIMPLE_PINHOLE
    1: 4,   # PINHOLE
    2: 4,   # SIMPLE_RADIAL
    3: 5,   # RADIAL
    4: 8,   # OPENCV
    5: 8,   # OPENCV_FISHEYE
    6: 12,  # FULL_OPENCV
    7: 5,   # FOV
    8: 4,   # SIMPLE_RADIAL_FISHEYE
    9: 5,   # RADIAL_FISHEYE
    10: 12, # THIN_PRISM_FISHEYE
}


def qvec2rotmat(qvec):
    qw, qx, qy, qz = [float(v) for v in qvec]
    n = math.sqrt(qw * qw + qx * qx + qy * qy + qz * qz)
    if n > 0:
        qw, qx, qy, qz = qw / n, qx / n, qy / n, qz / n
    return np.array([
        [1.0 - 2.0 * qy * qy - 2.0 * qz * qz, 2.0 * qx * qy - 2.0 * qz * qw, 2.0 * qx * qz + 2.0 * qy * qw],
        [2.0 * qx * qy + 2.0 * qz * qw, 1.0 - 2.0 * qx * qx - 2.0 * qz * qz, 2.0 * qy * qz - 2.0 * qx * qw],
        [2.0 * qx * qz - 2.0 * qy * qw, 2.0 * qy * qz + 2.0 * qx * qw, 1.0 - 2.0 * qx * qx - 2.0 * qy * qy],
    ], dtype=np.float64)


def _read_next_bytes(fid, num_bytes, format_char_sequence, endian_character="<"):
    data = fid.read(num_bytes)
    return struct.unpack(endian_character + format_char_sequence, data)


def read_cameras_binary(path: Path):
    cameras = {}
    with open(path, "rb") as fid:
        num_cameras = _read_next_bytes(fid, 8, "Q")[0]
        for _ in range(num_cameras):
            camera_id, model_id, width, height = _read_next_bytes(fid, 24, "iiQQ")
            num_params = CAMERA_MODEL_NUM_PARAMS.get(model_id, 4)
            params = np.array(_read_next_bytes(fid, 8 * num_params, "d" * num_params), dtype=np.float64)
            if model_id in (0, 2, 3, 8, 9):
                fx = fy = params[0]
                cx, cy = params[1], params[2]
            else:
                fx, fy, cx, cy = params[0], params[1], params[2], params[3]
            K = np.array([
                [fx, 0.0, cx],
                [0.0, fy, cy],
                [0.0, 0.0, 1.0],
            ], dtype=np.float64)
            cameras[int(camera_id)] = {
                "model_id": int(model_id),
                "width": int(width),
                "height": int(height),
                "params": params,
                "K": K,
            }
    return cameras


def read_images_binary(path: Path):
    images = {}
    with open(path, "rb") as fid:
        num_reg_images = _read_next_bytes(fid, 8, "Q")[0]
        for _ in range(num_reg_images):
            props = _read_next_bytes(fid, 64, "idddddddi")
            image_id = int(props[0])
            qvec = np.array(props[1:5], dtype=np.float64)
            tvec = np.array(props[5:8], dtype=np.float64)
            camera_id = int(props[8])
            name_bytes = bytearray()
            while True:
                ch = fid.read(1)
                if ch == b"\x00" or ch == b"":
                    break
                name_bytes.extend(ch)
            image_name = name_bytes.decode("utf-8")
            num_points2d = _read_next_bytes(fid, 8, "Q")[0]
            fid.seek(num_points2d * 24, 1)

            R = qvec2rotmat(qvec)
            w2c = np.eye(4, dtype=np.float64)
            w2c[:3, :3] = R
            w2c[:3, 3] = tvec
            c2w = np.linalg.inv(w2c)
            images[image_id] = {
                "qvec": qvec,
                "tvec": tvec,
                "camera_id": camera_id,
                "name": image_name,
                "w2c": w2c,
                "c2w": c2w,
            }
    return images


def read_points3d_binary(path: Path):
    with open(path, "rb") as fid:
        num_points = _read_next_bytes(fid, 8, "Q")[0]
        xyz = np.empty((num_points, 3), dtype=np.float32)
        rgb = np.empty((num_points, 3), dtype=np.uint8)
        for idx in range(num_points):
            p_props = _read_next_bytes(fid, 43, "QdddBBBd")
            xyz[idx] = p_props[1:4]
            rgb[idx] = p_props[4:7]
            track_len = _read_next_bytes(fid, 8, "Q")[0]
            fid.seek(track_len * 8, 1)
    return xyz, rgb


def save_3dgs_ply_manual(
    out_path: Path,
    means: np.ndarray,
    scales: np.ndarray,
    quats: np.ndarray,
    opacities: np.ndarray,
    sh0: np.ndarray,
    shN: np.ndarray,
):
    """Write standard binary little-endian 3DGS PLY compatible with SuperSplat / PostShot / Blender."""
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    n = int(means.shape[0])
    xyz = np.asarray(means, dtype=np.float32).reshape(n, 3)
    normals = np.zeros((n, 3), dtype=np.float32)
    f_dc = np.asarray(sh0, dtype=np.float32).reshape(n, 3)
    shn_arr = np.asarray(shN, dtype=np.float32)
    if shn_arr.ndim == 3:
        f_rest = np.transpose(shn_arr, (0, 2, 1)).reshape(n, -1)
    else:
        f_rest = shn_arr.reshape(n, -1)
    op = np.asarray(opacities, dtype=np.float32).reshape(n, 1)
    sc = np.asarray(scales, dtype=np.float32).reshape(n, 3)
    rot = np.asarray(quats, dtype=np.float32).reshape(n, 4)

    n_rest = f_rest.shape[1]
    prop_names = (
        ["x", "y", "z", "nx", "ny", "nz"]
        + [f"f_dc_{i}" for i in range(3)]
        + [f"f_rest_{i}" for i in range(n_rest)]
        + ["opacity"]
        + [f"scale_{i}" for i in range(3)]
        + [f"rot_{i}" for i in range(4)]
    )

    dtype_list = [(name, "<f4") for name in prop_names]
    payload = np.empty(n, dtype=dtype_list)
    combined = np.concatenate([xyz, normals, f_dc, f_rest, op, sc, rot], axis=1)
    for col_idx, name in enumerate(prop_names):
        payload[name] = combined[:, col_idx]

    header_lines = [
        "ply",
        "format binary_little_endian 1.0",
        f"element vertex {n}",
        *[f"property float {name}" for name in prop_names],
        "end_header\n",
    ]
    with open(out_path, "wb") as f:
        f.write("\n".join(header_lines).encode("ascii"))
        payload.tofile(f)


def export_3dgs_ply(out_path: Path, means, scales, quats, opacities, sh0, shN, fmt="ply"):
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with torch.no_grad():
        m_t = means.detach().cpu().float()
        s_t = scales.detach().cpu().float()
        q_t = quats.detach().cpu().float()
        q_t = q_t / (q_t.norm(dim=-1, keepdim=True) + 1e-8)
        o_t = opacities.detach().cpu().float().reshape(-1)
        sh0_t = sh0.detach().cpu().float()
        shn_t = shN.detach().cpu().float()
    if fmt == "ply":
        save_3dgs_ply_manual(
            out_path,
            m_t.numpy(),
            s_t.numpy(),
            q_t.numpy(),
            o_t.numpy(),
            sh0_t.numpy(),
            shn_t.numpy(),
        )
        return
    try:
        export_splats(
            means=m_t,
            scales=s_t,
            quats=q_t,
            opacities=o_t,
            sh0=sh0_t,
            shN=shn_t,
            format=fmt,
            save_to=str(out_path),
        )
    except Exception as exc:
        print(f"export_splats(format={fmt}) 跳过 ({exc})")


def _gaussian_window_1d(window_size: int, sigma: float, device, dtype):
    coords = torch.arange(window_size, device=device, dtype=dtype) - window_size // 2
    g = torch.exp(-(coords ** 2) / (2.0 * sigma * sigma))
    return g / g.sum()


def static_weights(keep, sky):
    return ((keep > 127) & (sky <= 127)).unsqueeze(-1).float()


def ssim_2d(img1: torch.Tensor, img2: torch.Tensor, weights, window_size: int = 11) -> torch.Tensor:
    """Pure PyTorch 2D SSIM over [H, W, 3] tensors in [0, 1]."""
    x = img1.permute(2, 0, 1).unsqueeze(0)
    y = img2.permute(2, 0, 1).unsqueeze(0)
    c = x.shape[1]
    w1d = _gaussian_window_1d(window_size, 1.5, x.device, x.dtype)
    w2d = (w1d[:, None] @ w1d[None, :]).unsqueeze(0).unsqueeze(0).expand(c, 1, window_size, window_size)
    pad = window_size // 2
    mu1 = F.conv2d(x, w2d, padding=pad, groups=c)
    mu2 = F.conv2d(y, w2d, padding=pad, groups=c)
    mu1_sq = mu1 * mu1
    mu2_sq = mu2 * mu2
    mu12 = mu1 * mu2
    sigma1_sq = F.conv2d(x * x, w2d, padding=pad, groups=c) - mu1_sq
    sigma2_sq = F.conv2d(y * y, w2d, padding=pad, groups=c) - mu2_sq
    sigma12 = F.conv2d(x * y, w2d, padding=pad, groups=c) - mu12
    c1 = 0.01 ** 2
    c2 = 0.03 ** 2
    num = (2.0 * mu12 + c1) * (2.0 * sigma12 + c2)
    den = (mu1_sq + mu2_sq + c1) * (sigma1_sq + sigma2_sq + c2)
    # Only score windows fully inside the static region. Use the weakest
    # robust weight in each window to avoid fitting high-residual neighbors.
    w = -F.max_pool2d(-weights.permute(2, 0, 1)[None], window_size, 1, pad)
    score = (num / (den + 1e-8)).mean(dim=1, keepdim=True)
    return 1.0 - ((1 - score) * w).sum() / w.sum().clamp_min(1.0)


sparse_dir = UNDIST_DIR / "sparse"
if (sparse_dir / "0").is_dir() and not (sparse_dir / "cameras.bin").exists():
    sparse_dir = sparse_dir / "0"

cameras = read_cameras_binary(sparse_dir / "cameras.bin")
images_meta = read_images_binary(sparse_dir / "images.bin")
pts_xyz, pts_rgb = read_points3d_binary(sparse_dir / "points3D.bin")

if len(images_meta) < 10 or len(pts_xyz) < 100:
    raise RuntimeError(f"稀疏点云过少（images={len(images_meta)}, pts={len(pts_xyz)}），无法训练 3DGS。")

cam_centers_raw = np.stack([m["c2w"][:3, 3] for m in images_meta.values()], axis=0)
scene_center = np.median(cam_centers_raw, axis=0).astype(np.float64)
cam_radius = float(np.percentile(np.linalg.norm(cam_centers_raw - scene_center, axis=1), 80))
scene_scale = 10.0
norm_scale = scene_scale / max(cam_radius, 1e-3)

pts_norm = ((pts_xyz.astype(np.float64) - scene_center) * norm_scale).astype(np.float32)

views = []
img_root = UNDIST_DIR / "images"
dyn_mask_root = UNDIST_DIR / "masks_dyn"
sky_mask_root = UNDIST_DIR / "masks_sky"

for img_id in sorted(images_meta.keys()):
    meta = images_meta[img_id]
    img_path = img_root / meta["name"]
    if not img_path.exists():
        raise FileNotFoundError(img_path)
    bgr = cv2.imread(str(img_path), cv2.IMREAD_COLOR)
    if bgr is None:
        raise ValueError(img_path)
    rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
    h_img, w_img = rgb.shape[:2]

    cam = cameras[meta["camera_id"]].copy()
    K = cam["K"].copy()
    if cam["width"] != w_img or cam["height"] != h_img:
        K[0, :] *= w_img / float(cam["width"])
        K[1, :] *= h_img / float(cam["height"])

    dyn_path = dyn_mask_root / (meta["name"] + ".png")
    sky_path = sky_mask_root / (meta["name"] + ".png")
    dyn_keep_u8 = cv2.imread(str(dyn_path), cv2.IMREAD_GRAYSCALE)
    sky_u8 = cv2.imread(str(sky_path), cv2.IMREAD_GRAYSCALE)
    for mask in (dyn_keep_u8, sky_u8):
        if mask is None or mask.shape != (h_img, w_img):
            raise ValueError(f"缺少有效去畸变遮罩: {img_path}")

    c2w_n = meta["c2w"].copy()
    c2w_n[:3, 3] = (c2w_n[:3, 3] - scene_center) * norm_scale
    w2c_n = np.linalg.inv(c2w_n)

    views.append({
        "name": meta["name"],
        "W": int(w_img),
        "H": int(h_img),
        "K": torch.from_numpy(K.astype(np.float32)),
        "w2c": torch.from_numpy(w2c_n.astype(np.float32)),
        "c2w": torch.from_numpy(c2w_n.astype(np.float32)),
        "rgb_u8": torch.from_numpy(rgb),
        "dyn_keep_u8": torch.from_numpy(dyn_keep_u8),
        "sky_u8": torch.from_numpy(sky_u8),
        "dyn_mask_path": str(dyn_path) if dyn_path.exists() else "",
        "sky_mask_path": str(sky_path) if sky_path.exists() else "",
    })

print(
    f"成功加载 {len(views)} 个去畸变视角，"
    f"初始稀疏点 {len(pts_norm):,} 个 (norm_scale={norm_scale:.5f})"
)

tree = cKDTree(pts_norm)
dists, _ = tree.query(pts_norm, k=min(4, len(pts_norm)))
mean_nn_dist = np.clip(np.mean(dists[:, 1:], axis=1), 1e-4, 1.0).astype(np.float32)
init_scales = np.log(np.repeat(mean_nn_dist[:, None], 3, axis=1))

device = torch.device("cuda")
n_init = len(pts_norm)
sh0_init = ((pts_rgb.astype(np.float32) / 255.0 - 0.5) / C0).reshape(n_init, 1, 3)

params = torch.nn.ParameterDict({
    "means": torch.nn.Parameter(torch.from_numpy(pts_norm).to(device)),
    "scales": torch.nn.Parameter(torch.from_numpy(init_scales).to(device)),
    "quats": torch.nn.Parameter(torch.tensor([1.0, 0.0, 0.0, 0.0], device=device).expand(n_init, 4).clone()),
    "opacities": torch.nn.Parameter(torch.logit(torch.full((n_init,), 0.1, device=device))),
    "sh0": torch.nn.Parameter(torch.from_numpy(sh0_init).to(device)),
    "shN": torch.nn.Parameter(torch.zeros((n_init, 15, 3), dtype=torch.float32, device=device)),
})

STEPS = int(CONFIG["steps"])
lrs = {
    "means": 1.6e-4 * scene_scale,
    "scales": 5e-3,
    "quats": 1e-3,
    "opacities": 5e-2,
    "sh0": 2.5e-3,
    "shN": 2.5e-3 / 20.0,
}
optimizers = {
    k: torch.optim.Adam([{"params": params[k], "lr": lr, "name": k}], eps=1e-15)
    for k, lr in lrs.items()
}
means_scheduler = torch.optim.lr_scheduler.ExponentialLR(
    optimizers["means"], gamma=0.01 ** (1.0 / max(STEPS, 1))
)

strategy = DefaultStrategy(
    verbose=True,
    absgrad=True,
    refine_start_iter=500,
    refine_stop_iter=int(CONFIG["refine_stop_iter"]),
    reset_every=3000,
    refine_every=100,
    pause_refine_after_reset=min(len(views), 400),
)
strategy.check_sanity(params, optimizers)
strategy_state = strategy.initialize_state(scene_scale=scene_scale)

rng = np.random.default_rng(42)
# Hold out interleaved images within each clip for appearance validation.
held = []
for clip in sorted({v["name"].split("/")[0] for v in views}):
    ids = sorted((i for i,v in enumerate(views) if v["name"].split("/")[0] == clip),
                 key=lambda i: views[i]["name"])
    held.extend(ids[5::10])
if not held:
    held = [len(views) // 2]
train_ids = np.setdiff1d(np.arange(len(views)), held)
order = rng.permutation(train_ids)
ptr = 0
batch_info.clear()
pulse("training_setup", steps=STEPS)
t0 = time.time()

for step in range(STEPS):
    if ptr >= len(order):
        order = rng.permutation(train_ids)
        ptr = 0
    v = views[int(order[ptr])]
    ptr += 1

    gt = v["rgb_u8"].to(device=device, dtype=torch.float32) / 255.0
    m_static = static_weights(v["dyn_keep_u8"].to(device), v["sky_u8"].to(device))
    w2c = v["w2c"].to(device)
    K = v["K"].to(device)
    cur_sh = min(step // 1000, 3)

    render_colors, _, info = rasterization(
        means=params["means"],
        quats=params["quats"],
        scales=torch.exp(params["scales"]),
        opacities=torch.sigmoid(params["opacities"]),
        colors=torch.cat([params["sh0"], params["shN"]], dim=1),
        viewmats=w2c[None],
        Ks=K[None],
        width=v["W"],
        height=v["H"],
        sh_degree=cur_sh,
        packed=True,
        absgrad=True,
        rasterize_mode="antialiased",
        render_mode="RGB",
    )
    pred = render_colors[0].clamp(0.0, 1.0)
    strategy.step_pre_backward(params=params, optimizers=optimizers, state=strategy_state, step=step, info=info)

    # Self-supervised transient outlier suppression after step 3000
    if step >= 3000:
        with torch.no_grad():
            err = (pred.detach() - gt).abs().mean(dim=-1, keepdim=True)
            def smooth(t):
                return F.avg_pool2d(t.permute(2,0,1)[None], 9, 1, 4)[0].permute(1,2,0)
            err_s = smooth(err * m_static) / smooth(m_static).clamp_min(1e-6)
            static_vals = err_s[m_static > 0.5]
            if static_vals.numel() > 100:
                med = static_vals.median()
                mad = (static_vals - med).abs().median() + 1e-4
                q88 = torch.quantile(static_vals, 0.88)
                thresh = torch.maximum(med + 2.8 * mad, q88)
                w_robust = torch.where(err_s > thresh, 0.10, 1.0)
            else:
                w_robust = torch.ones_like(m_static)
    else:
        w_robust = torch.ones_like(m_static)

    w_eff = m_static * w_robust
    l1 = ((pred - gt).abs() * w_eff).sum() / (w_eff.sum() * 3.0 + 1e-6)
    ssim_val = ssim_2d(pred, gt, w_eff)


    # Scale regularizer to suppress oversized sky/ground floaters
    scale_reg = 1e-3 * torch.relu(torch.exp(params["scales"]).max(dim=-1).values - 0.5).mean()

    loss = 0.8 * l1 + 0.2 * (1.0 - ssim_val) + scale_reg
    loss.backward()
    for opt in optimizers.values():
        opt.step()
        opt.zero_grad(set_to_none=True)
    means_scheduler.step()

    strategy.step_post_backward(
        params=params,
        optimizers=optimizers,
        state=strategy_state,
        step=step,
        info=info,
        packed=True,
    )

    if step == 0 or (step + 1) % 1000 == 0 or step == STEPS - 1:
        with torch.no_grad():
            mse_m = (((pred - gt) ** 2) * m_static).sum() / (m_static.sum() * 3.0 + 1e-6)
            psnr = float(-10.0 * torch.log10(mse_m + 1e-8))
        elapsed = time.time() - t0
        pulse("training", step=step+1, steps=STEPS, training_seconds=round(elapsed),
              points=len(params["means"]), masked_psnr=round(psnr, 3))
        print(
            f"[step {step + 1:5d}/{STEPS}] loss={loss.item():.4f} | "
            f"masked_PSNR={psnr:.2f} dB | GS={len(params['means']):,} | {elapsed:.0f}s"
        )

# Render GT vs 3DGS comparison grid (picking up to 3 diverse views)
train_preview = list(train_ids[np.linspace(0, len(train_ids)-1, 3, dtype=int)])
preview_indices = train_preview + held
held_scores = {}
rows = []
with torch.no_grad():
    for idx in preview_indices:
        v = views[int(idx)]
        render_colors, _, _ = rasterization(
            means=params["means"],
            quats=params["quats"],
            scales=torch.exp(params["scales"]),
            opacities=torch.sigmoid(params["opacities"]),
            colors=torch.cat([params["sh0"], params["shN"]], dim=1),
            viewmats=v["w2c"].to(device)[None],
            Ks=v["K"].to(device)[None],
            width=v["W"],
            height=v["H"],
            sh_degree=3,
            packed=True,
            rasterize_mode="antialiased",
            render_mode="RGB",
        )
        pred_rgb = (render_colors[0].clamp(0, 1).cpu().numpy() * 255).astype(np.uint8)
        gt_rgb = v["rgb_u8"].numpy()
        if idx in held:
            keep = (v["dyn_keep_u8"].numpy() > 127) & (v["sky_u8"].numpy() <= 127)
            if keep.any():
                mse = np.mean((pred_rgb[keep].astype(float) - gt_rgb[keep]) ** 2)
                held_scores[v["name"]] = float(10*np.log10(255**2 / max(mse, 1e-8)))
            if idx not in held[:6]:
                continue
        pair = np.hstack([cv2.cvtColor(gt_rgb, cv2.COLOR_RGB2BGR), cv2.cvtColor(pred_rgb, cv2.COLOR_RGB2BGR)])
        ph, pw = pair.shape[:2]
        target_w = 1280
        pair = cv2.resize(pair, (target_w, max(1, int(round(ph * target_w / pw)))), interpolation=cv2.INTER_AREA)
        cv2.putText(pair, f"GT vs 3DGS | {v['name']}", (16, 34), cv2.FONT_HERSHEY_SIMPLEX, 0.85, (255, 255, 255), 2)
        rows.append(pair)

if rows:
    cv2.imwrite(str(DRIVE_OUT_DIR / "3dgs_preview_grid.jpg"), np.vstack(rows[:3]), [cv2.IMWRITE_JPEG_QUALITY, 92])
    cv2.imwrite(str(DRIVE_OUT_DIR / "heldout_preview_grid.jpg"), np.vstack(rows[3:]))
    (DRIVE_OUT_DIR / "heldout_psnr.json").write_text(json.dumps(held_scores, indent=2))

ply_out = DRIVE_OUT_DIR / "zhangbei_3dgs.ply"
ply_cmp_out = DRIVE_OUT_DIR / "zhangbei_3dgs_compressed.ply"
export_3dgs_ply(
    ply_out,
    params["means"],
    params["scales"],
    params["quats"],
    params["opacities"],
    params["sh0"],
    params["shN"],
    fmt="ply",
)
export_3dgs_ply(
    ply_cmp_out,
    params["means"],
    params["scales"],
    params["quats"],
    params["opacities"],
    params["sh0"],
    params["shN"],
    fmt="ply_compressed",
)

ckpt_splats = {
    "means": params["means"].detach().cpu(),
    "scales": params["scales"].detach().cpu(),
    "quats": params["quats"].detach().cpu(),
    "opacities": params["opacities"].detach().cpu(),
    "sh0": params["sh0"].detach().cpu(),
    "shN": params["shN"].detach().cpu(),
    "pts_norm": torch.from_numpy(pts_norm),
    "norm_info": {
        "scene_center": scene_center.tolist(),
        "norm_scale": float(norm_scale),
        "scene_scale": float(scene_scale),
    },
    "views_meta": [
        {
            "name": v["name"],
            "W": v["W"],
            "H": v["H"],
            "K": v["K"].numpy(),
            "w2c": v["w2c"].numpy(),
            "c2w": v["c2w"].numpy(),
            "dyn_mask_path": v["dyn_mask_path"],
            "sky_mask_path": v["sky_mask_path"],
        }
        for v in views
    ],
}
torch.save(ckpt_splats, WORK_DIR / "splats_final.pt")

print("=" * 60)
print(f"3DGS 训练完成，最终高斯数: {len(params['means']):,}")
print(f"标准 3DGS 点云: {ply_out} ({ply_out.stat().st_size / 1e6:.1f} MB)")
if ply_cmp_out.exists():
    print(f"压缩 3DGS 点云: {ply_cmp_out} ({ply_cmp_out.stat().st_size / 1e6:.1f} MB)")
print("=" * 60)
'''


CELL_07_MD = """
## 第 7 步：RANSAC 调平 + 校园聚焦粗模 `.glb`（Z-up）+ 正射底图 & 覆盖热图
> 说明：先用 RANSAC 将地面调平到 `Z=0`；再结合**调平后的稀疏点与相机轨迹紧包围盒**将 TSDF 体素与正射视野精准聚焦在张北一中校内（剔除远方城景、天空和行人），导出 `zhangbei_rough_mesh.glb`、`campus_orthophoto.png` 以及相机俯视覆盖图 `camera_coverage_topdown.png`。
"""

CELL_07_CODE = r'''
#@title 7. 地面调平 + 校园聚焦 TSDF 粗模 (.glb) + 正射底图 + 覆盖热图
import json
from pathlib import Path
import cv2
import numpy as np
import open3d as o3d
import torch
import trimesh
from gsplat import rasterization

WORK_DIR = Path("/content/work")
CONFIG = json.loads((WORK_DIR / "config.json").read_text(encoding="utf-8"))
DRIVE_OUT_DIR = Path(CONFIG["drive_out_dir"])

assert "save_3dgs_ply_manual" in globals(), "请先运行第 6 步（或依次全部运行）。"


def rotation_matrix_from_vectors(vec_a: np.ndarray, vec_b: np.ndarray) -> np.ndarray:
    """Return proper 3x3 rotation matrix R (det=+1) mapping unit(vec_a) -> unit(vec_b)."""
    a = np.asarray(vec_a, dtype=np.float64)
    b = np.asarray(vec_b, dtype=np.float64)
    a = a / (np.linalg.norm(a) + 1e-12)
    b = b / (np.linalg.norm(b) + 1e-12)
    v = np.cross(a, b)
    c = float(np.clip(np.dot(a, b), -1.0, 1.0))
    if c > 1.0 - 1e-8:
        return np.eye(3, dtype=np.float64)
    if c < -1.0 + 1e-8:
        axis = np.array([1.0, 0.0, 0.0], dtype=np.float64)
        if abs(np.dot(a, axis)) > 0.9:
            axis = np.array([0.0, 1.0, 0.0], dtype=np.float64)
        u = axis - np.dot(axis, a) * a
        u /= np.linalg.norm(u)
        return 2.0 * np.outer(u, u) - np.eye(3, dtype=np.float64)
    s = float(np.linalg.norm(v))
    vx = np.array([
        [0.0, -v[2], v[1]],
        [v[2], 0.0, -v[0]],
        [-v[1], v[0], 0.0],
    ], dtype=np.float64)
    return np.eye(3, dtype=np.float64) + vx + (vx @ vx) * ((1.0 - c) / (s * s))


def rotmat_to_quat_wxyz(R: np.ndarray) -> np.ndarray:
    """Convert 3x3 rotation matrix to unit wxyz quaternion."""
    m = np.asarray(R, dtype=np.float64)
    tr = float(np.trace(m))
    if tr > 0.0:
        s = 2.0 * np.sqrt(tr + 1.0)
        qw = 0.25 * s
        qx = (m[2, 1] - m[1, 2]) / s
        qy = (m[0, 2] - m[2, 0]) / s
        qz = (m[1, 0] - m[0, 1]) / s
    elif m[0, 0] > m[1, 1] and m[0, 0] > m[2, 2]:
        s = 2.0 * np.sqrt(1.0 + m[0, 0] - m[1, 1] - m[2, 2])
        qw = (m[2, 1] - m[1, 2]) / s
        qx = 0.25 * s
        qy = (m[0, 1] + m[1, 0]) / s
        qz = (m[0, 2] + m[2, 0]) / s
    elif m[1, 1] > m[2, 2]:
        s = 2.0 * np.sqrt(1.0 + m[1, 1] - m[0, 0] - m[2, 2])
        qw = (m[0, 2] - m[2, 0]) / s
        qx = (m[0, 1] + m[1, 0]) / s
        qy = 0.25 * s
        qz = (m[1, 2] + m[2, 1]) / s
    else:
        s = 2.0 * np.sqrt(1.0 + m[2, 2] - m[0, 0] - m[1, 1])
        qw = (m[1, 0] - m[0, 1]) / s
        qx = (m[0, 2] + m[2, 0]) / s
        qy = (m[1, 2] + m[2, 1]) / s
        qz = 0.25 * s
    q = np.array([qw, qx, qy, qz], dtype=np.float64)
    return q / (np.linalg.norm(q) + 1e-12)


def quat_mul(q1: np.ndarray, q2: np.ndarray) -> np.ndarray:
    """Multiply wxyz quaternions, supporting q1 shape (4,) or (N,4) with q2 shape (N,4)."""
    q1 = np.asarray(q1, dtype=np.float64)
    q2 = np.asarray(q2, dtype=np.float64)
    w1, x1, y1, z1 = q1[..., 0], q1[..., 1], q1[..., 2], q1[..., 3]
    w2, x2, y2, z2 = q2[..., 0], q2[..., 1], q2[..., 2], q2[..., 3]
    out = np.stack([
        w1 * w2 - x1 * x2 - y1 * y2 - z1 * z2,
        w1 * x2 + x1 * w2 + y1 * z2 - z1 * y2,
        w1 * y2 - x1 * z2 + y1 * w2 + z1 * x2,
        w1 * z2 + x1 * y2 - y1 * x2 + z1 * w2,
    ], axis=-1)
    norms = np.linalg.norm(out, axis=-1, keepdims=True)
    return out / np.maximum(norms, 1e-12)


def fit_ground_plane_ransac(
    pts: np.ndarray,
    cam_centers: np.ndarray,
    n_iter: int = 2000,
    dist_thresh: float = 0.15,
    lower_quantile: float = 0.65,
    seed: int = 42,
):
    """Estimate upward ground plane normal and inlier points using drone-above prior + RANSAC."""
    pts = np.asarray(pts, dtype=np.float64)
    cams = np.asarray(cam_centers, dtype=np.float64)
    up_hint = cams.mean(axis=0) - np.median(pts, axis=0)
    norm_up = np.linalg.norm(up_hint)
    up_hint = up_hint / norm_up if norm_up > 1e-6 else np.array([0.0, 0.0, 1.0], dtype=np.float64)

    proj = pts @ up_hint
    band_pts = pts[proj <= np.quantile(proj, lower_quantile)]
    if len(band_pts) < 10:
        band_pts = pts

    rng = np.random.default_rng(seed)
    best_inliers = None
    best_count = -1
    n_pts = len(band_pts)
    # Reward broad, low planes over dense rooftop patches.
    spread = max(np.linalg.norm(np.ptp(band_pts, axis=0)), 1e-6)
    sample = band_pts[rng.choice(n_pts, min(3000, n_pts), replace=False)]
    for _ in range(n_iter):
        idx = rng.choice(n_pts, size=3, replace=False)
        p0, p1, p2 = band_pts[idx[0]], band_pts[idx[1]], band_pts[idx[2]]
        n = np.cross(p1 - p0, p2 - p0)
        ln = np.linalg.norm(n)
        if ln < 1e-8:
            continue
        n /= ln
        if abs(n @ up_hint) < 0.70:
            continue
        if n @ up_hint < 0:
            n = -n
        signed = (sample - p0) @ n
        local = sample[np.abs(signed) <= dist_thresh]
        if len(local) < 3:
            continue
        coverage = np.linalg.norm(local.std(axis=0)) / spread
        below = np.mean(signed < -2 * dist_thresh)
        score = np.sqrt(len(local) / len(sample)) * coverage / (1 + 8 * below)
        if score > best_count:
            best_count = score
            best_inliers = band_pts[np.abs((band_pts - p0) @ n) <= dist_thresh]

    if best_inliers is None or len(best_inliers) < 3:
        raise ValueError("未能估计地面，请检查相机和点云分布")

    centered = best_inliers - best_inliers.mean(axis=0)
    _, _, vt = np.linalg.svd(centered, full_matrices=False)
    n_refined = vt[-1]
    n_refined /= np.linalg.norm(n_refined) + 1e-12
    if np.dot(n_refined, up_hint) < 0.0:
        n_refined = -n_refined

    all_dists = np.abs((pts - best_inliers.mean(axis=0)) @ n_refined)
    final_inliers = pts[all_dists <= dist_thresh * 1.5]
    if len(final_inliers) < 3:
        final_inliers = best_inliers
    return n_refined, final_inliers


def compute_leveling_transform(pts: np.ndarray, cam_centers: np.ndarray, dist_thresh: float = 0.15):
    n_ground, inliers = fit_ground_plane_ransac(pts, cam_centers, dist_thresh=dist_thresh)
    R_level = rotation_matrix_from_vectors(n_ground, np.array([0.0, 0.0, 1.0], dtype=np.float64))
    q_level = rotmat_to_quat_wxyz(R_level)
    inliers_rot = inliers @ R_level.T
    xy_center = np.median(inliers_rot[:, :2], axis=0)
    z_ground = float(np.median(inliers_rot[:, 2]))
    t_level = np.array([-xy_center[0], -xy_center[1], -z_ground], dtype=np.float64)
    T_level = np.eye(4, dtype=np.float64)
    T_level[:3, :3] = R_level
    T_level[:3, 3] = t_level
    return R_level, t_level, q_level, T_level, n_ground


pulse("mesh_setup", backend=CONFIG["mesh_backend"])
# Load trained splats from Cell 6
ckpt = torch.load(WORK_DIR / "splats_final.pt", map_location="cpu", weights_only=False)
means = ckpt["means"].numpy().astype(np.float64)
scales_log = ckpt["scales"].numpy().astype(np.float32)
quats = ckpt["quats"].numpy().astype(np.float64)
quats = quats / np.maximum(np.linalg.norm(quats, axis=1, keepdims=True), 1e-12)
opacities_logit = ckpt["opacities"].numpy().astype(np.float32)
sh0 = ckpt["sh0"].numpy().astype(np.float32)
shN = ckpt["shN"].numpy().astype(np.float32)
views_meta = ckpt["views_meta"]
pts_norm_sfm = ckpt["pts_norm"].numpy().astype(np.float64) if "pts_norm" in ckpt else means

opa_prob = 1.0 / (1.0 + np.exp(-np.clip(opacities_logit, -20.0, 20.0)))
confident_pts = means[opa_prob > 0.25]
if len(confident_pts) > 120000:
    sub_idx = np.random.default_rng(42).choice(len(confident_pts), size=120000, replace=False)
    sample_pts = confident_pts[sub_idx]
else:
    sample_pts = confident_pts if len(confident_pts) >= 50 else means

cam_centers = np.stack([v["c2w"][:3, 3] for v in views_meta], axis=0)
R_level, t_level, q_level, T_level, n_ground = compute_leveling_transform(sample_pts, cam_centers, dist_thresh=0.15)
ground_z = (sample_pts @ R_level.T + t_level)[:, 2]
ground_diag = {"normal": n_ground.tolist(), "distance_threshold_normalized": 0.15,
               "near_plane_fraction": float(np.mean(np.abs(ground_z) <= 0.15)),
               "below_plane_fraction": float(np.mean(ground_z < -0.30))}
(DRIVE_OUT_DIR / "ground_plane_diagnostics.json").write_text(json.dumps(ground_diag, indent=2))

means_lvl = (means @ R_level.T + t_level).astype(np.float32)
quats_lvl = quat_mul(q_level, quats).astype(np.float32)
pts_sfm_lvl = (pts_norm_sfm @ R_level.T + t_level).astype(np.float64)

views_lvl = []
for v in views_meta:
    c2w_lvl = T_level @ v["c2w"].astype(np.float64)
    w2c_lvl = np.linalg.inv(c2w_lvl)
    views_lvl.append({**v, "c2w": c2w_lvl, "w2c": w2c_lvl})

leveled_ply = DRIVE_OUT_DIR / "zhangbei_3dgs_leveled.ply"
save_3dgs_ply_manual(leveled_ply, means_lvl, scales_log, quats_lvl, opacities_logit, sh0, shN)
print(f"地面自动调平完成 | 原法线={np.round(n_ground, 3)} | 已保存 {leveled_ply.name}")

# Compute tight campus XY bounding box from leveled SfM points unioned with camera footprint
lvl_conf = means_lvl[opa_prob > 0.25] if (opa_prob > 0.25).sum() > 50 else means_lvl
pts_bounds_src = pts_sfm_lvl if len(pts_sfm_lvl) >= 50 else lvl_conf
p05 = np.percentile(pts_bounds_src[:, :2], 5, axis=0)
p95 = np.percentile(pts_bounds_src[:, :2], 95, axis=0)
cam_xy_lvl = np.stack([v["c2w"][:2, 3] for v in views_lvl], axis=0)
raw_xmin, raw_ymin = np.minimum(p05, cam_xy_lvl.min(axis=0))
raw_xmax, raw_ymax = np.maximum(p95, cam_xy_lvl.max(axis=0))
raw_span = float(max(raw_xmax - raw_xmin, raw_ymax - raw_ymin, 1.0))
pad_xy = 0.18 * raw_span
cx_w = 0.5 * (float(raw_xmin) + float(raw_xmax))
cy_w = 0.5 * (float(raw_ymin) + float(raw_ymax))
campus_span = raw_span + 2.0 * pad_xy
xmin, xmax = cx_w - 0.5 * campus_span, cx_w + 0.5 * campus_span
ymin, ymax = cy_w - 0.5 * campus_span, cy_w + 0.5 * campus_span

(DRIVE_OUT_DIR / "scene_transform.json").write_text(
    json.dumps({
        "pipeline_version": "v2.3",
        "norm_info": ckpt["norm_info"],
        "ground_normal_before_level": n_ground.tolist(),
        "R_level": R_level.tolist(),
        "t_level": t_level.tolist(),
        "T_level": T_level.tolist(),
        "campus_bounds_xy": {"xmin": xmin, "xmax": xmax, "ymin": ymin, "ymax": ymax, "span": campus_span},
    }, indent=2, ensure_ascii=False),
    encoding="utf-8",
)

# Upload leveled Gaussians to CUDA
device = torch.device("cuda")
means_t = torch.from_numpy(means_lvl).to(device)
scales_t = torch.exp(torch.from_numpy(scales_log).to(device))
quats_t = torch.from_numpy(quats_lvl).to(device)
opacities_t = torch.sigmoid(torch.from_numpy(opacities_logit).to(device))
colors_t = torch.cat([torch.from_numpy(sh0).to(device), torch.from_numpy(shN).to(device)], dim=1)

# 2. Campus-Focused Multi-View RGB+ED Depth Fusion -> Open3D TSDF -> Blender Z-up .glb
voxel_length = max(campus_span / float(CONFIG["tsdf_voxel_div"]), 0.015)
sdf_trunc = voxel_length * 4.5
depth_trunc = campus_span * 2.2

volume = None if CONFIG["mesh_backend"] == "poisson" else o3d.pipelines.integration.ScalableTSDFVolume(
    voxel_length=voxel_length,
    sdf_trunc=sdf_trunc,
    color_type=o3d.pipelines.integration.TSDFVolumeColorType.RGB8,
)

n_fuse = min(len(views_lvl), int(CONFIG["tsdf_max_views"]))
fuse_indices = np.linspace(0, len(views_lvl) - 1, n_fuse, dtype=int)
tsdf_long = int(CONFIG["tsdf_long_edge"])

cloud_xyz_parts = []
cloud_rgb_parts = []

def ortho_pixel_to_xy(uv, bounds):
    if bounds["projection_type"] != "orthographic":
        raise ValueError("Perspective fallback requires depth")
    return np.array([bounds["xmin"], bounds["ymax"]]) + (
        np.asarray(uv) + 0.5) * bounds["units_per_px"] * np.array([1, -1])


def depth_votes(world, w2c, K, depth_map, voxel):
    """Project N world points. Occluded and unknown pixels cast no vote."""
    p = world @ w2c[:3, :3].T + w2c[:3, 3]
    z = p[:, 2]
    uv = np.rint((p @ K.T)[:, :2] / np.maximum(z[:, None], 1e-6)).astype(np.int64)
    x, y = uv.T
    h, w = depth_map.shape
    inside = (z > 0) & (x >= 0) & (x < w) & (y >= 0) & (y < h)
    d = np.zeros_like(z)
    d[inside] = depth_map[y[inside], x[inside]]
    tolerance = np.maximum(2 * voxel, 0.02 * z)
    visible = inside & np.isfinite(d) & (d > 0) & (d >= z - tolerance)
    return visible, visible & (np.abs(d - z) <= tolerance)


def support_mask(available, support):
    low = available < 2
    return low, (support >= 2) | (low & (available == support))


def count_cells(grid, xy, xmin, ymax, span):
    # Count each camera at most once per XY bin, regardless of pixel density.
    n = grid.shape[0]
    u = np.floor((xy[:, 0] - xmin) * n / span).astype(int)
    v = np.floor((ymax - xy[:, 1]) * n / span).astype(int)
    grid.flat[np.unique(v.clip(0,n-1)*n + u.clip(0,n-1))] += 1


cache = WORK_DIR / "fusion_cache"
cache.mkdir(exist_ok=True)
records = []
visibility = np.zeros((512,512), np.uint16)
low_visibility = np.zeros_like(visibility)


with torch.no_grad():
    for step_i, v_idx in enumerate(fuse_indices):
        v = views_lvl[int(v_idx)]
        w0, h0 = v["W"], v["H"]
        scale = tsdf_long / float(max(w0, h0))
        ws, hs = max(1, int(round(w0 * scale))), max(1, int(round(h0 * scale)))
        K_s = v["K"].astype(np.float64).copy()
        K_s[0, :] *= ws / float(w0)
        K_s[1, :] *= hs / float(h0)

        render_out, render_alpha, _ = rasterization(
            means=means_t,
            quats=quats_t,
            scales=scales_t,
            opacities=opacities_t,
            colors=colors_t,
            viewmats=torch.from_numpy(v["w2c"].astype(np.float32)).to(device)[None],
            Ks=torch.from_numpy(K_s.astype(np.float32)).to(device)[None],
            width=ws,
            height=hs,
            sh_degree=3,
            packed=True,
            rasterize_mode="antialiased",
            render_mode="RGB+ED",
        )
        rgb = (render_out[0, ..., :3].clamp(0.0, 1.0).cpu().numpy() * 255.0).astype(np.uint8)
        depth = render_out[0, ..., 3].cpu().numpy().astype(np.float32)
        alpha = render_alpha[0, ..., 0].cpu().numpy().astype(np.float32)

        valid = (alpha >= 0.85) & np.isfinite(depth) & (depth > 0.05) & (depth <= depth_trunc)
        if v.get("dyn_mask_path"):
            dm_raw = cv2.imread(v["dyn_mask_path"], cv2.IMREAD_GRAYSCALE)
            if dm_raw is not None:
                dm_s = cv2.resize(dm_raw, (ws, hs), interpolation=cv2.INTER_NEAREST)
                valid &= (dm_s > 127)
        if v.get("sky_mask_path"):
            sm_raw = cv2.imread(v["sky_mask_path"], cv2.IMREAD_GRAYSCALE)
            if sm_raw is not None:
                sm_s = cv2.resize(sm_raw, (ws, hs), interpolation=cv2.INTER_NEAREST)
                valid &= (sm_s <= 127)

        # Project all valid depths to world coords and clamp strictly to campus bounding box
        ys, xs = np.mgrid[0:hs, 0:ws]
        x_cam = (xs - K_s[0, 2]) * depth / K_s[0, 0]
        y_cam = (ys - K_s[1, 2]) * depth / K_s[1, 1]
        pts_cam = np.stack([x_cam, y_cam, depth], axis=-1)
        R_c2w = v["c2w"][:3, :3]
        t_c2w = v["c2w"][:3, 3]
        pts_world = pts_cam @ R_c2w.T + t_c2w

        in_campus = (
            (pts_world[..., 0] >= xmin) & (pts_world[..., 0] <= xmax)
            & (pts_world[..., 1] >= ymin) & (pts_world[..., 1] <= ymax)
            & (pts_world[..., 2] >= -2.0) & (pts_world[..., 2] <= 6.0)
        )
        valid &= in_campus
        depth[~valid] = 0.0
        # Keep depth and RGB on local disk, independent of GPU memory.
        stem = cache / str(step_i)
        np.save(str(stem) + "_d.npy", depth)
        np.save(str(stem) + "_rgb.npy", rgb)
        records.append((v, K_s, stem))

    centers = np.stack([r[0]["c2w"][:3,3] for r in records])
    for step_i, (v, K_s, stem) in enumerate(records):
        depth = np.load(str(stem) + "_d.npy")
        rgb = np.load(str(stem) + "_rgb.npy")
        hs, ws = depth.shape
        valid = depth > 0
        yy, xx = np.nonzero(valid)
        rays = np.stack([xx, yy, np.ones_like(xx)], axis=1) @ np.linalg.inv(K_s).T
        xyz = (rays * depth[valid, None]) @ v["c2w"][:3,:3].T + centers[step_i]
        pts_world = np.zeros((hs,ws,3), np.float32)
        pts_world[valid] = xyz
        if CONFIG["depth_consistency"]:
            distance = np.linalg.norm(centers - centers[step_i], axis=1)
            near = [j for j in np.argsort(distance) if distance[j] > 2*voxel_length
                    and records[j][0]["c2w"][:3,2] @ v["c2w"][:3,2] > 0.5][:4]
            available = np.zeros(len(xyz), np.uint8)
            support = np.zeros_like(available)
            for j in near:
                other, K_j, path_j = records[j]
                other_depth = np.load(str(path_j) + "_d.npy", mmap_mode="r")
                for start in range(0, len(xyz), 65536):
                    section = slice(start, start+65536)
                    obs, agree = depth_votes(xyz[section], other["w2c"], K_j, other_depth, voxel_length)
                    available[section] += obs
                    support[section] += agree
            # Retain unobserved regions but reject contradicted samples.
            low, keep = support_mask(available, support)
            count_cells(low_visibility, xyz[low & keep, :2], xmin, ymax, campus_span)
            valid[yy, xx] = keep
            depth[~valid] = 0
        count_cells(visibility, pts_world[valid][:,:2], xmin, ymax, campus_span)
        if not np.any(valid):
            continue

        if volume is not None:
            rgbd = o3d.geometry.RGBDImage.create_from_color_and_depth(
                o3d.geometry.Image(np.ascontiguousarray(rgb)),
                o3d.geometry.Image(np.ascontiguousarray(depth)),
                depth_scale=1.0,
                depth_trunc=depth_trunc,
                convert_rgb_to_intensity=False,
            )
            intrinsic = o3d.camera.PinholeCameraIntrinsic(ws, hs, K_s[0, 0], K_s[1, 1], K_s[0, 2], K_s[1, 2])
            volume.integrate(rgbd, intrinsic, v["w2c"].astype(np.float64))

        sub_valid = valid[::6, ::6]
        if np.any(sub_valid):
            cloud_xyz_parts.append(pts_world[::6, ::6][sub_valid].astype(np.float32))
            cloud_rgb_parts.append(rgb[::6, ::6][sub_valid].astype(np.uint8))

        if (step_i + 1) % 30 == 0 or (step_i + 1) == n_fuse:
            pulse("depth_filter", view=step_i+1, total=n_fuse)
            print(f"  融合进度: {step_i + 1}/{n_fuse}")

palette = np.array([[0,0,255], [0,140,255], [0,255,255], [0,180,0], [255,100,0]], np.uint8)
cv2.imwrite(str(DRIVE_OUT_DIR / "visibility_heatmap.png"), palette[np.digitize(visibility, [1,2,4,8])])
np.savez_compressed(DRIVE_OUT_DIR / "visibility_counts.npz", views=visibility, low=low_visibility)
for _, _, stem in records:
    for suffix in ("_d.npy", "_rgb.npy"):
        Path(str(stem) + suffix).unlink(missing_ok=True)

if cloud_xyz_parts:
    ref_xyz = np.concatenate(cloud_xyz_parts, axis=0)
    ref_rgb = np.concatenate(cloud_rgb_parts, axis=0)
else:
    ref_xyz = lvl_conf.astype(np.float32)
    ref_rgb = np.full((len(ref_xyz), 3), 180, dtype=np.uint8)

if len(ref_xyz) > 1500000:
    keep = np.random.default_rng(42).choice(len(ref_xyz), size=1500000, replace=False)
    ref_xyz, ref_rgb = ref_xyz[keep], ref_rgb[keep]

ref_pcd = o3d.geometry.PointCloud()
ref_pcd.points = o3d.utility.Vector3dVector(ref_xyz.astype(np.float64))
ref_pcd.colors = o3d.utility.Vector3dVector(ref_rgb.astype(np.float64) / 255.0)
o3d.io.write_point_cloud(str(DRIVE_OUT_DIR / "zhangbei_ref_cloud.ply"), ref_pcd)

pulse("mesh_extraction", backend=CONFIG["mesh_backend"])
mesh = volume.extract_triangle_mesh() if volume is not None else o3d.geometry.TriangleMesh()
print(f"TSDF 原始提取网格: {len(mesh.vertices):,} 顶点 / {len(mesh.triangles):,} 三角面")

used_poisson = len(mesh.vertices) < 1000 or not len(mesh.triangles)
if used_poisson:
    print("使用 Screened Poisson 重建网格")
    if len(ref_xyz) < 100 or not cloud_xyz_parts:
        raise RuntimeError("有效多视角点不足，停止导出")
    ref_pcd.estimate_normals(search_param=o3d.geometry.KDTreeSearchParamHybrid(radius=voxel_length * 6.0, max_nn=30))
    ref_pcd.orient_normals_to_align_with_direction(np.array([0.0, 0.0, 1.0]))
    mesh, densities = o3d.geometry.TriangleMesh.create_from_point_cloud_poisson(ref_pcd, depth=9)
    dens = np.asarray(densities)
    mesh.remove_vertices_by_mask(dens < np.quantile(dens, 0.05))

# Clamp mesh vertices strictly inside campus XY bounds before cleanup
if len(mesh.vertices) > 0:
    mv = np.asarray(mesh.vertices)
    out_of_bounds = (
        (mv[:, 0] < xmin) | (mv[:, 0] > xmax)
        | (mv[:, 1] < ymin) | (mv[:, 1] > ymax)
        | (mv[:, 2] < -2.0) | (mv[:, 2] > 6.0)
    )
    if np.any(out_of_bounds) and not np.all(out_of_bounds):
        mesh.remove_vertices_by_mask(out_of_bounds)

if len(mesh.triangles) > 0:
    tri_clusters, cluster_n_tris, _ = mesh.cluster_connected_triangles()
    tri_clusters = np.asarray(tri_clusters)
    cluster_n_tris = np.asarray(cluster_n_tris)
    if len(cluster_n_tris) > 1 and int(cluster_n_tris.max()) >= 300:
        mesh.remove_triangles_by_mask(cluster_n_tris[tri_clusters] < 300)
        mesh.remove_unreferenced_vertices()

target_tris = int(CONFIG["mesh_target_tris"])
if len(mesh.triangles) > target_tris:
    mesh = mesh.simplify_quadric_decimation(target_number_of_triangles=target_tris)
mesh.compute_vertex_normals()

if not len(mesh.vertices) or not len(mesh.triangles) or not np.isfinite(np.asarray(mesh.vertices)).all():
    raise RuntimeError("清理后网格为空或包含非法坐标")
verts_zup = np.asarray(mesh.vertices, dtype=np.float64)
faces = np.asarray(mesh.triangles, dtype=np.int64)
if mesh.has_vertex_colors():
    vcols = np.clip(np.asarray(mesh.vertex_colors) * 255.0, 0, 255).astype(np.uint8)
    vcols_rgba = np.column_stack([vcols, np.full(len(vcols), 255, dtype=np.uint8)])
else:
    vcols_rgba = None

tm = trimesh.Trimesh(vertices=verts_zup, faces=faces, vertex_colors=vcols_rgba, process=False)
M_Z2Y = np.array([
    [1.0, 0.0, 0.0, 0.0],
    [0.0, 0.0, 1.0, 0.0],
    [0.0, -1.0, 0.0, 0.0],
    [0.0, 0.0, 0.0, 1.0],
], dtype=np.float64)
tm.apply_transform(M_Z2Y)
glb_out = DRIVE_OUT_DIR / "zhangbei_rough_mesh.glb"
tm.export(str(glb_out), file_type="glb")
print(f"粗模已导出 (Blender Z-up 对齐): {glb_out.name} ({len(faces):,} 三角面)")

# 3. Campus-Focused High-Res Top-Down Orthophoto Render
z_max = float(np.percentile(lvl_conf[:, 2], 99))
ORTHO_RES = int(CONFIG["ortho_res"])
R_ortho = np.diag([1.0, -1.0, -1.0])  # det=+1: +X right, +Y up in image, -Z look down
z_top = z_max + campus_span * 2.0
cam_pos_o = np.array([cx_w, cy_w, z_top], dtype=np.float64)
w2c_ortho = np.eye(4, dtype=np.float64)
w2c_ortho[:3, :3] = R_ortho
w2c_ortho[:3, 3] = -R_ortho @ cam_pos_o
K_ortho = np.array([
    [ORTHO_RES / campus_span, 0.0, ORTHO_RES * 0.5],
    [0.0, ORTHO_RES / campus_span, ORTHO_RES * 0.5],
    [0.0, 0.0, 1.0],
], dtype=np.float64)

projection_type = "orthographic"
with torch.no_grad():
    try:
        ortho_col, _, _ = rasterization(
            means=means_t,
            quats=quats_t,
            scales=scales_t,
            opacities=opacities_t,
            colors=colors_t,
            viewmats=torch.from_numpy(w2c_ortho.astype(np.float32)).to(device)[None],
            Ks=torch.from_numpy(K_ortho.astype(np.float32)).to(device)[None],
            width=ORTHO_RES,
            height=ORTHO_RES,
            sh_degree=0,
            packed=True,
            camera_model="ortho",
            far_plane=campus_span * 10.0,
            rasterize_mode="antialiased",
            render_mode="RGB",
        )
    except Exception as exc:
        print(f"正交相机回退到高空超长焦针孔 ({exc})...")
        projection_type = "perspective_approx"
        z_pin = z_max + campus_span * 20.0
        w2c_pin = np.eye(4, dtype=np.float64)
        w2c_pin[:3, :3] = R_ortho
        w2c_pin[:3, 3] = -R_ortho @ np.array([cx_w, cy_w, z_pin], dtype=np.float64)
        f_pin = ORTHO_RES * 20.0
        K_pin = np.array([
            [f_pin, 0.0, ORTHO_RES * 0.5],
            [0.0, f_pin, ORTHO_RES * 0.5],
            [0.0, 0.0, 1.0],
        ], dtype=np.float64)
        ortho_col, _, _ = rasterization(
            means=means_t,
            quats=quats_t,
            scales=scales_t,
            opacities=opacities_t,
            colors=colors_t,
            viewmats=torch.from_numpy(w2c_pin.astype(np.float32)).to(device)[None],
            Ks=torch.from_numpy(K_pin.astype(np.float32)).to(device)[None],
            width=ORTHO_RES,
            height=ORTHO_RES,
            sh_degree=0,
            packed=True,
            camera_model="pinhole",
            far_plane=campus_span * 40.0,
            rasterize_mode="antialiased",
            render_mode="RGB",
        )

ortho_img = (ortho_col[0].clamp(0.0, 1.0).cpu().numpy() * 255.0).astype(np.uint8)
ortho_path = DRIVE_OUT_DIR / "campus_orthophoto.png"
cv2.imwrite(str(ortho_path), cv2.cvtColor(ortho_img, cv2.COLOR_RGB2BGR))

bounds_info = {
    "projection_type": projection_type,
    "camera_matrix": (K_ortho if projection_type == "orthographic" else K_pin).tolist(),
    "world_to_camera": (w2c_ortho if projection_type == "orthographic" else w2c_pin).tolist(),
    "pixel_center_convention": "u+0.5, v+0.5 from upper left",
    "metric_scale_known": False, "north_aligned": False,
    "xmin": xmin,
    "xmax": xmax,
    "ymin": ymin,
    "ymax": ymax,
    "span": campus_span,
    "width_px": ORTHO_RES,
    "height_px": ORTHO_RES,
    "units_per_px": campus_span / float(ORTHO_RES) if projection_type == "orthographic" else None,
}
(DRIVE_OUT_DIR / "orthophoto_bounds.json").write_text(
    json.dumps(bounds_info, indent=2, ensure_ascii=False), encoding="utf-8"
)
print(f"高清正射底图完成: {ortho_path.name} ({ORTHO_RES}x{ORTHO_RES} px)")

# 4. Render Top-Down Camera Coverage Map for auditing school-wide multi-view overlap
cov_vis = cv2.resize(cv2.cvtColor(ortho_img, cv2.COLOR_RGB2BGR), (1600, 1600), interpolation=cv2.INTER_AREA)
clip_palette = {
    "DJI_0106": (0, 220, 255),   # Yellow-Gold
    "DJI_0108": (0, 255, 100),   # Bright Green
    "DJI_0109": (255, 190, 0),   # Cyan-Blue
    "DJI_0138": (255, 100, 255), # Magenta
    "DJI_0142": (80, 130, 255),  # Orange-Red
}
for v in views_lvl:
    clip_id = v["name"].split("/")[0] if "/" in v["name"] else "other"
    col_bgr = clip_palette.get(clip_id, (255, 255, 255))
    cam_pos = v["c2w"][:3, 3]
    fwd = v["c2w"][:3, :3] @ np.array([0.0, 0.0, 1.0])
    # Map world XY to 1600x1600 orthophoto pixels (+X right, +Y up, not georeferenced)
    u = int(round((cam_pos[0] - xmin) / campus_span * 1600.0))
    vp = int(round((ymax - cam_pos[1]) / campus_span * 1600.0))
    fxy = np.array([fwd[0], -fwd[1]])
    fl = float(np.linalg.norm(fxy))
    if 0 <= u < 1600 and 0 <= vp < 1600:
        if fl > 1e-4:
            fxy = fxy / fl * 26.0
            cv2.arrowedLine(cov_vis, (u, vp), (int(round(u + fxy[0])), int(round(vp + fxy[1]))), col_bgr, 2, tipLength=0.35)
        cv2.circle(cov_vis, (u, vp), 5, col_bgr, -1)

y_leg = 34
for c_name, col_bgr in clip_palette.items():
    cv2.circle(cov_vis, (26, y_leg - 6), 7, col_bgr, -1)
    cv2.putText(cov_vis, c_name, (42, y_leg), cv2.FONT_HERSHEY_SIMPLEX, 0.75, (255, 255, 255), 2)
    y_leg += 30

cov_path = DRIVE_OUT_DIR / "camera_coverage_topdown.png"
cv2.imwrite(str(cov_path), cov_vis)
print(f"相机覆盖俯视图完成: {cov_path.name}")
'''


CELL_08_MD = """
## 第 8 步：验证 Drive 产出文件 & 自动断开释放 GPU（省算力点）
> 说明：刷新并核验所有 v2.3 关键结果均已安全写入 Google Drive 后，等待 15 秒完成云端同步并自动断开释放 GPU，避免空挂浪费计算单元。
"""

CELL_08_CODE = r'''
#@title 8. 验证 Drive v2.3 产出文件并自动断开释放 GPU
import json
import os
import time
from pathlib import Path

WORK_DIR = Path("/content/work")
CONFIG = json.loads((WORK_DIR / "config.json").read_text(encoding="utf-8"))
DRIVE_OUT_DIR = Path(CONFIG["drive_out_dir"])
AUTO_DISCONNECT = bool(CONFIG.get("auto_disconnect", True))

if hasattr(os, "sync"):
    os.sync()

required_files = [
    "west_gate_mask_preview.jpg", "mask_preview_grid.jpg", "colmap_stats.json", "3dgs_preview_grid.jpg",
    "heldout_preview_grid.jpg", "heldout_psnr.json", "ground_plane_diagnostics.json",
    "visibility_heatmap.png", "visibility_counts.npz", "scene_transform.json",
    "zhangbei_3dgs.ply",
    "zhangbei_3dgs_leveled.ply",
    "zhangbei_rough_mesh.glb",
    "campus_orthophoto.png",
    "orthophoto_bounds.json",
    "camera_coverage_topdown.png",
]

print("=" * 68)
print(f"Google Drive v2.3 输出清单: {DRIVE_OUT_DIR}")
print("-" * 68)
all_files = sorted([p for p in DRIVE_OUT_DIR.iterdir() if p.is_file()])
for p in all_files:
    size_mb = p.stat().st_size / (1024 * 1024)
    tag = "[必需]" if p.name in required_files else "[附加]"
    print(f"  {tag} {p.name:<36} {size_mb:>8.2f} MB")

missing = [
    name for name in required_files
    if not (DRIVE_OUT_DIR / name).exists() or (DRIVE_OUT_DIR / name).stat().st_size == 0
]
print("-" * 68)
issues = []
for name in required_files:
    if name in missing:
        continue
    path = DRIVE_OUT_DIR / name
    try:
        if path.suffix == ".json":
            if not json.loads(path.read_text()):
                raise ValueError("empty metadata")
        elif path.suffix in (".jpg", ".png"):
            if cv2.imread(str(path)) is None:
                raise ValueError("unreadable image")
        elif path.suffix == ".glb":
            check_mesh = trimesh.load(str(path), force="mesh")
            if not len(check_mesh.faces) or not np.isfinite(check_mesh.vertices).all():
                raise ValueError("empty or nonfinite mesh")
        elif path.suffix == ".ply":
            with path.open("rb") as f:
                if not f.read(4).startswith(b"ply"):
                    raise ValueError("invalid header")
        elif path.suffix == ".npz":
            with np.load(path) as data:
                if not data["views"].any():
                    raise ValueError("no coverage")
    except Exception as exc:
        missing.append(f"{name}: {exc}")

if used_poisson:
    issues.append("使用 Poisson 重建，请复核屋顶、墙面和空洞")
if stats["registration_ratio"] < 0.85:
    issues.append("注册率低于 85%")
issues.extend(k for k, v in stats["segments"].items() if v["ratio"] < 0.70)
if len(stats["model_counts"]) > 1:
    issues.append("多个稀疏子模型，检查覆盖")
if stats["median_point_error_px"] is None or stats["median_point_error_px"] > 1.5:
    issues.append("稀疏点误差需复核")
if projection_type != "orthographic":
    issues.append("长焦近似底图不可用于精确标定")
if ground_diag["below_plane_fraction"] > 0.1:
    issues.append("地面下方点过多，请检查屋顶误选")
report = {"mesh_backend": "poisson" if used_poisson else "tsdf", "invalid": missing, "review": issues, "colmap": stats,
          "heldout_psnr": held_scores, "projection": projection_type,
          "manual_review_required": True}
(DRIVE_OUT_DIR / "qa_report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False))
(DRIVE_OUT_DIR / "runtime_stats.json").write_text(json.dumps({
    "elapsed_s": time.time()-RUN_STARTED, "peak_torch_bytes": torch.cuda.max_memory_allocated(),
    "versions": {"torch": str(torch.__version__), "open3d": o3d.__version__,
                 "gsplat": getattr(gsplat, "__version__", "unknown"), "ultralytics": ultralytics.__version__},
    "config": CONFIG}, indent=2))
if hasattr(os, "sync"):
    os.sync()
pulse("invalid_outputs" if missing else "outputs_ready", invalid=missing, review=issues)
print("需检查的文件:", missing, "需人工复核:", issues)
if missing and not AUTO_DISCONNECT:
    raise RuntimeError(str(missing))

if AUTO_DISCONNECT:
    print("等待 15 秒确保 Google Drive 后台完全同步后，自动释放 GPU 运行时...")
    time.sleep(15)
    try:
        from google.colab import runtime
        runtime.unassign()
    except Exception as exc:
        print(f"自动断开接口提示 ({exc})：请手动点击 菜单栏 -> 代码执行程序 -> 断开连接并删除运行时。")
'''


def build_notebook() -> Dict[str, Any]:
    cells = [
        make_markdown_cell("cell_00_intro", INTRO_MD),
        make_markdown_cell("cell_01_hdr", CELL_01_MD),
        make_code_cell("cell_01_code", CELL_01_CODE),
        make_markdown_cell("cell_02_hdr", CELL_02_MD),
        make_code_cell("cell_02_code", CELL_02_CODE),
        make_markdown_cell("cell_03_hdr", CELL_03_MD),
        make_code_cell("cell_03_code", CELL_03_CODE),
        make_markdown_cell("cell_04_hdr", CELL_04_MD),
        make_code_cell("cell_04_code", CELL_04_CODE),
        make_markdown_cell("cell_05_hdr", CELL_05_MD),
        make_code_cell("cell_05_code", CELL_05_CODE),
        make_markdown_cell("cell_06_hdr", CELL_06_MD),
        make_code_cell("cell_06_code", CELL_06_CODE),
        make_markdown_cell("cell_07_hdr", CELL_07_MD),
        make_code_cell("cell_07_code", CELL_07_CODE),
        make_markdown_cell("cell_08_hdr", CELL_08_MD),
        make_code_cell("cell_08_code", CELL_08_CODE),
    ]
    return {
        "nbformat": 4,
        "nbformat_minor": 5,
        "metadata": {
            "colab": {
                "provenance": [],
                "gpuType": "A100",
                "machine_shape": "hm",
            },
            "kernelspec": {
                "name": "python3",
                "display_name": "Python 3",
            },
            "language_info": {
                "name": "python",
            },
            "accelerator": "GPU",
            "gpuClass": "premium",
        },
        "cells": cells,
    }


def main() -> None:
    OUT_NB_PATH.parent.mkdir(parents=True, exist_ok=True)
    nb = build_notebook()
    OUT_NB_PATH.write_text(
        json.dumps(nb, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    print(f"Generated notebook: {OUT_NB_PATH} ({len(nb['cells'])} cells)")


if __name__ == "__main__":
    main()
