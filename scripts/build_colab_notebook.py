#!/usr/bin/env python3
"""Generate the Google Colab (A100 / L4 / T4) 3DGS + TSDF rough mesh notebook.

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
# 张北一中 3D 校园航拍实景重建（Colab A100 / L4 / T4 一键流水线）

本笔记本会自动完成以下工作，并把结果存回你的 Google Drive（`MyDrive/3dschool/recon_v1/`）：
1. **自动检测显卡并匹配高精度参数**：优先支持 **A100（40/80 GB）**、**L4（24 GB）**，也能自动兼容免费版 **T4（16 GB）**。
2. **航拍素材精选**：从 `/content/drive/MyDrive/张北一中航拍` 选取 **7 个夏季阴天干净片段**，避开邻校误拍、人群方阵与秋季运动会，并按清晰度（Laplacian 方差）挑帧。
3. **YOLO 行人/车辆自动遮罩**：检测运动中的人/自行车/汽车/公交/卡车并写入 COLMAP 与 3DGS 静态掩码，消除鬼影和“路上行人”。
4. **COLMAP 空三重建 + `gsplat` 3DGS 训练**：自动保留断点压缩包到 Drive，训练 Antialiased + AbsGrad 3DGS 点云（`.ply`）。
5. **地面自动调平 + 粗模 `.glb` + 高清正射底图**：通过 RANSAC 调平地面、Open3D TSDF 融合成 Blender Z-up 对齐粗模 `zhangbei_rough_mesh.glb`，并生成俯视高清 `campus_orthophoto.png`，最后自动断开释放 GPU 节省计算单元。

### 新手 4 步运行法
1. 确认已用开通 **Google AI Pro**（或 Colab Pro）的账号打开本页面。
2. 点击顶部菜单 **代码执行程序 → 更改运行时类型 → 硬件加速器选择 `A100 GPU`**（高峰期连不上时选 **`L4 GPU`**）。
3. 点击顶部 **代码执行程序 → 全部运行（Run all）**，并在第 1 格弹窗点击允许挂载 Google Drive。
4. 等待跑完后（默认开启 `AUTO_DISCONNECT=True`，保存 Drive 后会自动断开释放算力点），回到对话回复 **「跑完了」**。

| 显卡档位 | 精选帧数 | 训练长边 | 训练步数 | 网格上限 | 正射底图 |
| --- | --- | --- | --- | --- | --- |
| **A100 (40/80 GB)** | 380 帧 | 1600 px | 30,000 步 | 350,000 三角面 | 4096×4096 |
| **L4 (24 GB)** | 320 帧 | 1440 px | 25,000 步 | 300,000 三角面 | 3072×3072 |
| **T4 (16 GB)** | 220 帧 | 1024 px | 18,000 步 | 220,000 三角面 | 2048×2048 |
"""


CELL_01_MD = """
## 第 1 步：挂载 Google Drive 并检测 GPU 档位（预计 15 秒）
> 说明：这一格会弹窗请求授权访问你的 Google Drive，并自动识别当前分配的是 A100、L4 还是 T4。
"""

CELL_01_CODE = r'''
#@title 1. 挂载 Google Drive 并检测 GPU 档位
import json
import os
from pathlib import Path
import torch

DRIVE_AERIAL_DIR = "/content/drive/MyDrive/张北一中航拍"  # @param {type:"string"}
DRIVE_OUT_DIR = "/content/drive/MyDrive/3dschool/recon_v1"  # @param {type:"string"}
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
        "max_frames": 380,
        "colmap_max_edge": 2048,
        "train_long_edge": 1600,
        "steps": 30000,
        "refine_stop_iter": 15000,
        "tsdf_long_edge": 960,
        "tsdf_max_views": 180,
        "tsdf_voxel_div": 380,
        "mesh_target_tris": 350000,
        "ortho_res": 4096,
    }
elif vram_gb >= 20.0:
    tier = "L4"
    CONFIG = {
        "tier": tier,
        "max_frames": 320,
        "colmap_max_edge": 1920,
        "train_long_edge": 1440,
        "steps": 25000,
        "refine_stop_iter": 13000,
        "tsdf_long_edge": 800,
        "tsdf_max_views": 150,
        "tsdf_voxel_div": 320,
        "mesh_target_tris": 300000,
        "ortho_res": 3072,
    }
else:
    tier = "T4"
    CONFIG = {
        "tier": tier,
        "max_frames": 220,
        "colmap_max_edge": 1600,
        "train_long_edge": 1024,
        "steps": 18000,
        "refine_stop_iter": 10000,
        "tsdf_long_edge": 640,
        "tsdf_max_views": 110,
        "tsdf_voxel_div": 240,
        "mesh_target_tris": 220000,
        "ortho_res": 2048,
    }

CONFIG.update({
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
for sub in ("images_raw", "masks_raw", "colmap/sparse", "undistorted"):
    (WORK_DIR / sub).mkdir(parents=True, exist_ok=True)
Path(DRIVE_OUT_DIR).mkdir(parents=True, exist_ok=True)

with open(WORK_DIR / "config.json", "w", encoding="utf-8") as f:
    json.dump(CONFIG, f, indent=2, ensure_ascii=False)

print("=" * 60)
print(f"GPU: {gpu_name} ({vram_gb:.1f} GB VRAM, Compute Capability {cuda_arch})")
print(f"已自动选择档位: {tier}")
print(f"航拍输入目录: {DRIVE_AERIAL_DIR}")
print(f"Drive 输出目录: {DRIVE_OUT_DIR}")
print(f"跑完自动断开释放 GPU: {AUTO_DISCONNECT}")
print("-" * 60)
for k in (
    "max_frames",
    "colmap_max_edge",
    "train_long_edge",
    "steps",
    "refine_stop_iter",
    "tsdf_long_edge",
    "tsdf_max_views",
    "tsdf_voxel_div",
    "mesh_target_tris",
    "ortho_res",
):
    print(f"  {k:<20}: {CONFIG[k]}")
print("=" * 60)
'''


CELL_02_MD = """
## 第 2 步：安装 COLMAP、gsplat、YOLO 与网格提取依赖（预计 2~4 分钟）
> 说明：自动安装系统版 COLMAP、`gsplat`、YOLO 分割模型库 `ultralytics`，以及用于深度融合导模的 `open3d` + `trimesh`。还会自动探测 COLMAP 参数命名以兼容不同 Ubuntu 版本。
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
try:
    run_cmd([sys.executable, "-m", "pip", "install", "-q", "open3d>=0.18.0,<0.20.0"])
except subprocess.CalledProcessError:
    print("open3d<0.20.0 未匹配当前 Python 滚轮，回退安装默认最新版 open3d（第 7 步自带 Poisson 兜底）...")
    run_cmd([sys.executable, "-m", "pip", "install", "-q", "open3d"])

# Detect COLMAP CLI flag prefixes dynamically
feat_help = subprocess.run(
    ["colmap", "feature_extractor", "--help"],
    capture_output=True,
    text=True,
    check=False,
).stdout
match_help = subprocess.run(
    ["colmap", "exhaustive_matcher", "--help"],
    capture_output=True,
    text=True,
    check=False,
).stdout

FEAT_PREFIX = "FeatureExtraction" if "FeatureExtraction.use_gpu" in feat_help else "SiftExtraction"
MATCH_PREFIX = "FeatureMatching" if "FeatureMatching.use_gpu" in match_help else "SiftMatching"

cfg_path = Path("/content/work/config.json")
CONFIG = json.loads(cfg_path.read_text(encoding="utf-8"))
CONFIG["colmap_feat_prefix"] = FEAT_PREFIX
CONFIG["colmap_match_prefix"] = MATCH_PREFIX
cfg_path.write_text(json.dumps(CONFIG, indent=2, ensure_ascii=False), encoding="utf-8")

import cv2
import gsplat
import open3d as o3d
import torch
import trimesh
import ultralytics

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
print(f"COLMAP flags: --{FEAT_PREFIX}.* / --{MATCH_PREFIX}.*")
print("=" * 60)
'''


CELL_03_MD = """
## 第 3 步：智能筛选航拍帧（7 段夏季阴天素材 + 清晰度择优，预计 1~2 分钟）
> 说明：只选取经过视觉审计的 7 段夏季阴天素材（严格截断 `DJI_0109 <= 75` 避免拍到隔壁红砖学校，跳过人群方阵和 2025 秋季运动会片段），在均匀时间分段内挑最清晰的帧缩放写入本地高速盘。
"""

CELL_03_CODE = r'''
#@title 3. 智能筛选夏季阴天航拍帧并拷贝到工作区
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

# Verified clean summer-overcast clips covering main campus buildings, lake & sports field.
# Format: (clip_folder, min_frame_idx, max_frame_idx, base_quota_for_320)
# Excluded intentionally:
# - DJI_0109 frames > 75 & all DJI_0113: pan onto the neighboring red-brick school
# - DJI_0140 / 0141 / 0146-0151: dense student formations
# - DJI_0204-0222: 2025 autumn sunny sports day (lighting/season mismatch)
CURATED_CLIPS = [
    ("DJI_0106", 1, 157, 45),
    ("DJI_0108", 1, 231, 85),
    ("DJI_0109", 1, 75, 45),
    ("DJI_0137", 1, 122, 40),
    ("DJI_0138", 1, 113, 45),
    ("DJI_0139", 1, 121, 35),
    ("DJI_0142", 1, 81, 25),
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
    "tier": CONFIG["tier"],
    "max_frames": CONFIG["max_frames"],
    "colmap_max_edge": CONFIG["colmap_max_edge"],
    "clips": [],
    "total_selected": 0,
}

print(f"{'片段':<12} {'允许范围':<12} {'目标帧数':>8} {'实选帧数':>8}")
print("-" * 48)
for (clip_name, min_i, max_i, _), q in zip(CURATED_CLIPS, quotas):
    clip_src = DRIVE_AERIAL_DIR / clip_name
    picked = select_sharp_frames_for_clip(clip_src, min_i, max_i, q)
    clip_records = []
    for f_idx, src_path, sharp in picked:
        dst_path = RAW_IMG_ROOT / clip_name / src_path.name
        out_w, out_h = save_downscaled_copy(src_path, dst_path, CONFIG["colmap_max_edge"])
        clip_records.append({
            "frame_idx": f_idx,
            "rel_path": f"{clip_name}/{src_path.name}",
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
## 第 4 步：YOLO 分割自动遮罩行人 / 车辆（预计 1~2 分钟）
> 说明：自动识别校园里走动的人、自行车、汽车等动态目标，并在原图同路径生成 `<原文件名>.png` 掩码图（白色 255 = 保留静态校园，黑色 0 = 忽略人车），输出预览拼图到 Drive 供核查。
"""

CELL_04_CODE = r'''
#@title 4. YOLO 分割遮罩行人/车辆并生成检查预览图
import json
import shutil
from pathlib import Path
import cv2
import numpy as np
from ultralytics import YOLO

WORK_DIR = Path("/content/work")
CONFIG = json.loads((WORK_DIR / "config.json").read_text(encoding="utf-8"))
DRIVE_OUT_DIR = Path(CONFIG["drive_out_dir"])

# COCO dynamic classes: 0=person, 1=bicycle, 2=car, 3=motorcycle, 5=bus, 7=truck
DYNAMIC_CLASSES = (0, 1, 2, 3, 5, 7)


def generate_dynamic_masks(
    img_root: Path,
    mask_root: Path,
    yolo_model,
    dynamic_classes=DYNAMIC_CLASSES,
    conf: float = 0.22,
    imgsz: int = 1280,
    dilate_px: int = 15,
):
    img_root = Path(img_root)
    mask_root = Path(mask_root)
    if mask_root.exists():
        shutil.rmtree(mask_root)
    mask_root.mkdir(parents=True, exist_ok=True)

    exts = {".jpg", ".jpeg", ".png"}
    img_paths = sorted(
        [p for p in img_root.rglob("*") if p.is_file() and p.suffix.lower() in exts]
    )
    if not img_paths:
        raise RuntimeError(f"在 {img_root} 未找到任何图像文件。")

    kernel = cv2.getStructuringElement(
        cv2.MORPH_ELLIPSE, (2 * dilate_px + 1, 2 * dilate_px + 1)
    )
    masked_frames = 0
    pct_list = []
    preview_candidates = []

    for idx, img_path in enumerate(img_paths):
        img = cv2.imread(str(img_path), cv2.IMREAD_COLOR)
        if img is None:
            continue
        h, w = img.shape[:2]

        dyn_union = np.zeros((h, w), dtype=np.uint8)
        results = yolo_model.predict(
            source=img,
            conf=conf,
            imgsz=imgsz,
            classes=list(dynamic_classes),
            retina_masks=True,
            verbose=False,
        )
        res0 = results[0] if results else None
        if (
            res0 is not None
            and res0.masks is not None
            and res0.boxes is not None
            and len(res0.masks.data) > 0
        ):
            cls_ids = res0.boxes.cls.detach().cpu().numpy().astype(int)
            raw_masks = res0.masks.data.detach().cpu().numpy()
            for m_idx, cls_id in enumerate(cls_ids):
                if int(cls_id) not in dynamic_classes:
                    continue
                m = raw_masks[m_idx]
                if m.shape[0] != h or m.shape[1] != w:
                    m = cv2.resize(m.astype(np.float32), (w, h), interpolation=cv2.INTER_NEAREST)
                dyn_union[m > 0.5] = 255

        if np.any(dyn_union):
            dyn_dilated = cv2.dilate(dyn_union, kernel)
            keep_mask = np.where(dyn_dilated > 0, 0, 255).astype(np.uint8)
            masked_frames += 1
        else:
            keep_mask = np.full((h, w), 255, dtype=np.uint8)

        masked_pct = float((keep_mask == 0).mean() * 100.0)
        pct_list.append(masked_pct)

        rel = img_path.relative_to(img_root)
        # COLMAP mask naming rule: append ".png" to the original relative filename
        mask_path = mask_root / (str(rel) + ".png")
        mask_path.parent.mkdir(parents=True, exist_ok=True)
        cv2.imwrite(str(mask_path), keep_mask)

        preview_candidates.append((masked_pct, img_path, mask_path))
        if (idx + 1) % 60 == 0 or (idx + 1) == len(img_paths):
            print(f"  掩码进度: {idx + 1}/{len(img_paths)}")

    return {
        "total": len(img_paths),
        "masked_frames": masked_frames,
        "avg_masked_pct": float(np.mean(pct_list)) if pct_list else 0.0,
        "top_samples": sorted(preview_candidates, key=lambda x: x[0], reverse=True)[:6],
    }


def save_mask_preview_grid(top_samples, out_path: Path):
    if not top_samples:
        return
    tiles = []
    tile_w, tile_h = 640, 360
    for pct, img_path, mask_path in top_samples[:6]:
        img = cv2.imread(str(img_path), cv2.IMREAD_COLOR)
        mask = cv2.imread(str(mask_path), cv2.IMREAD_GRAYSCALE)
        if img is None or mask is None:
            continue
        vis = img.copy()
        ignore = mask == 0
        red = np.zeros_like(vis)
        red[:, :, 2] = 255
        vis[ignore] = (0.45 * vis[ignore] + 0.55 * red[ignore]).astype(np.uint8)
        vis = cv2.resize(vis, (tile_w, tile_h), interpolation=cv2.INTER_AREA)
        cv2.putText(
            vis,
            f"{img_path.name} (masked {pct:.2f}%)",
            (12, 30),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (255, 255, 255),
            2,
        )
        tiles.append(vis)

    while len(tiles) < 6:
        tiles.append(np.zeros((tile_h, tile_w, 3), dtype=np.uint8))

    row1 = np.hstack(tiles[:3])
    row2 = np.hstack(tiles[3:6])
    grid = np.vstack([row1, row2])
    out_path.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(out_path), grid, [cv2.IMWRITE_JPEG_QUALITY, 92])


try:
    yolo_model = YOLO("yolo11l-seg.pt")
    print("已加载模型: yolo11l-seg.pt")
except Exception as exc:
    print(f"yolo11l-seg.pt 加载失败 ({exc})，回退到 yolov8l-seg.pt...")
    yolo_model = YOLO("yolov8l-seg.pt")

mask_stats = generate_dynamic_masks(
    WORK_DIR / "images_raw",
    WORK_DIR / "masks_raw",
    yolo_model,
)
preview_path = DRIVE_OUT_DIR / "mask_preview_grid.jpg"
save_mask_preview_grid(mask_stats["top_samples"], preview_path)

print("=" * 60)
print(f"总帧数        : {mask_stats['total']}")
print(f"检测到人车帧数: {mask_stats['masked_frames']}")
print(f"平均遮罩面积占比: {mask_stats['avg_masked_pct']:.3f}%")
print(f"预览图已保存  : {preview_path}")
print("=" * 60)
'''


CELL_05_MD = """
## 第 5 步：COLMAP 带遮罩空三重建 + 去畸变 + 二次遮罩 + 断点保存（预计 10~20 分钟）
> 说明：如果开启了 `RESUME_FROM_COLMAP_CKPT` 且 Drive 已有 `colmap_undistorted_ckpt.tar.gz`，会自动秒级恢复；否则执行完整带掩码特征提取与空三重建，去畸变后再次生成匹配尺度的遮罩，并把断点备份回 Drive。
"""

CELL_05_CODE = r'''
#@title 5. COLMAP 带遮罩 SfM 重建 + 去畸变 + 二次遮罩
import json
import shutil
import struct
import subprocess
import tarfile
from pathlib import Path

WORK_DIR = Path("/content/work")
CONFIG = json.loads((WORK_DIR / "config.json").read_text(encoding="utf-8"))
DRIVE_OUT_DIR = Path(CONFIG["drive_out_dir"])
FEAT_PREFIX = CONFIG.get("colmap_feat_prefix", "SiftExtraction")
MATCH_PREFIX = CONFIG.get("colmap_match_prefix", "SiftMatching")
RESUME_FROM_COLMAP_CKPT = bool(CONFIG.get("resume_from_colmap_ckpt", True))

CKPT_PATH = DRIVE_OUT_DIR / "colmap_undistorted_ckpt.tar.gz"
UNDIST_DIR = WORK_DIR / "undistorted"


def _run_colmap(args):
    cmd = ["colmap", *args]
    print("+", " ".join(cmd))
    subprocess.run(cmd, check=True)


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


restored = False
if RESUME_FROM_COLMAP_CKPT and CKPT_PATH.exists() and CKPT_PATH.stat().st_size > 1024:
    print(f"检测到 Drive 断点包: {CKPT_PATH}，正在恢复...")
    if UNDIST_DIR.exists():
        shutil.rmtree(UNDIST_DIR)
    UNDIST_DIR.mkdir(parents=True, exist_ok=True)
    with tarfile.open(CKPT_PATH, "r:gz") as tar:
        tar.extractall(UNDIST_DIR)
    try:
        sparse_dir = _find_sparse_dir(UNDIST_DIR)
        n_imgs_files = len(list((UNDIST_DIR / "images").rglob("*")))
        n_mask_files = len(list((UNDIST_DIR / "masks").rglob("*.png"))) if (UNDIST_DIR / "masks").exists() else 0
        if n_mask_files == 0 and n_imgs_files > 0:
            print("断点缺少 masks 目录，正在补全去畸变二次遮罩...")
            if "yolo_model" not in globals():
                from ultralytics import YOLO
                try:
                    yolo_model = YOLO("yolo11l-seg.pt")
                except Exception:
                    yolo_model = YOLO("yolov8l-seg.pt")
            generate_dynamic_masks(UNDIST_DIR / "images", UNDIST_DIR / "masks", yolo_model)
        restored = True
        print(f"恢复成功！已注册稀疏模型位于: {sparse_dir}")
    except Exception as exc:
        print(f"断点恢复校验失败 ({exc})，将重新运行 COLMAP...")
        restored = False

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

    print("1/4 COLMAP 带掩码特征提取 (CPU SIFT)...")
    _run_colmap([
        "feature_extractor",
        "--database_path", str(db_path),
        "--image_path", str(img_raw),
        "--ImageReader.mask_path", str(mask_raw),
        "--ImageReader.camera_model", "SIMPLE_RADIAL",
        "--ImageReader.single_camera_per_folder", "1",
        f"--{FEAT_PREFIX}.use_gpu", "0",
        f"--{FEAT_PREFIX}.max_num_features", "8192",
    ])

    print("2/4 COLMAP 穷举特征匹配...")
    _run_colmap([
        "exhaustive_matcher",
        "--database_path", str(db_path),
        f"--{MATCH_PREFIX}.use_gpu", "0",
    ])

    print("3/4 COLMAP 增量空三解算 (Mapper)...")
    _run_colmap([
        "mapper",
        "--database_path", str(db_path),
        "--image_path", str(img_raw),
        "--output_path", str(colmap_dir / "sparse"),
        "--Mapper.ba_refine_focal_length", "1",
        "--Mapper.ba_refine_principal_point", "0",
        "--Mapper.ba_refine_extra_params", "1",
    ])

    submodels = [
        d for d in sorted((colmap_dir / "sparse").iterdir())
        if d.is_dir() and (d / "images.bin").exists()
    ]
    if not submodels:
        raise RuntimeError("COLMAP mapper 未能重建任何稀疏模型！请检查第 3 步航拍帧重叠度。")
    best_model = max(submodels, key=lambda d: (d / "images.bin").stat().st_size)
    print(f"选择最大稀疏子模型: {best_model}")

    print("4/4 COLMAP 图像去畸变...")
    _run_colmap([
        "image_undistorter",
        "--image_path", str(img_raw),
        "--input_path", str(best_model),
        "--output_path", str(UNDIST_DIR),
        "--output_type", "COLMAP",
        "--max_image_size", str(CONFIG["train_long_edge"]),
    ])

    print("关键步骤：对去畸变后的图像重新生成对应尺度的 YOLO 遮罩...")
    if "yolo_model" not in globals():
        from ultralytics import YOLO
        try:
            yolo_model = YOLO("yolo11l-seg.pt")
        except Exception:
            yolo_model = YOLO("yolov8l-seg.pt")
    undist_mask_stats = generate_dynamic_masks(
        UNDIST_DIR / "images", UNDIST_DIR / "masks", yolo_model
    )
    print(
        f"去畸变二次遮罩完成: {undist_mask_stats['total']} 张，"
        f"含人车 {undist_mask_stats['masked_frames']} 张"
    )

    print("打包 COLMAP 断点备份到 Google Drive...")
    tmp_ckpt = WORK_DIR / "colmap_undistorted_ckpt.tar.gz"
    with tarfile.open(tmp_ckpt, "w:gz") as tar:
        for sub in ("sparse", "images", "masks"):
            sub_path = UNDIST_DIR / sub
            if sub_path.exists():
                tar.add(sub_path, arcname=sub)
    shutil.copy2(tmp_ckpt, CKPT_PATH)
    tmp_ckpt.unlink(missing_ok=True)

sparse_dir = _find_sparse_dir(UNDIST_DIR)
n_cams, n_reg, n_pts3d = _count_bin_records(sparse_dir)
sf_path = DRIVE_OUT_DIR / "selected_frames.json"
selected_manifest = json.loads(sf_path.read_text(encoding="utf-8")) if sf_path.exists() else {}
total_selected = int(selected_manifest.get("total_selected", n_reg))
stats = {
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
'''


CELL_06_MD = """
## 第 6 步：遮罩感知 `gsplat` 3DGS 训练 + 对比图 + PLY 导出（预计 15~30 分钟）
> 说明：解析去畸变相机姿态与稀疏点云、归一化场景尺度后，使用 `gsplat` 进行渐进球谐（SH 0→3）训练；人物与车辆掩码像素在 L1 与 SSIM Loss 中均不参与梯度反向传播，最终导出标准 `.ply` 与压缩 `.ply`。
"""

CELL_06_CODE = r'''
#@title 6. gsplat 遮罩感知 3DGS 训练与点云导出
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

# COLMAP camera model parameter counts
CAMERA_MODEL_NUM_PARAMS = {
    0: 3,   # SIMPLE_PINHOLE: f, cx, cy
    1: 4,   # PINHOLE: fx, fy, cx, cy
    2: 4,   # SIMPLE_RADIAL: f, cx, cy, k
    3: 5,   # RADIAL: f, cx, cy, k1, k2
    4: 8,   # OPENCV: fx, fy, cx, cy, k1, k2, p1, p2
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
            # Each point2D is (x: float64, y: float64, point3D_id: int64) = 24 bytes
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
            # Each track element is (image_id: int32, point2D_idx: int32) = 8 bytes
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
        # Inria 3DGS PLY orders f_rest channel-major: [N, 3, K] -> [N, 3*K]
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
        # Manual writer guarantees exact Inria/SuperSplat log-scale & logit-opacity conventions across gsplat versions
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


def ssim_2d(img1: torch.Tensor, img2: torch.Tensor, window_size: int = 11) -> torch.Tensor:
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
    return (num / (den + 1e-8)).mean()


sparse_dir = UNDIST_DIR / "sparse"
if (sparse_dir / "0").is_dir() and not (sparse_dir / "cameras.bin").exists():
    sparse_dir = sparse_dir / "0"

cameras = read_cameras_binary(sparse_dir / "cameras.bin")
images_meta = read_images_binary(sparse_dir / "images.bin")
pts_xyz, pts_rgb = read_points3d_binary(sparse_dir / "points3D.bin")

if len(images_meta) < 10 or len(pts_xyz) < 100:
    raise RuntimeError(f"稀疏点云过少（images={len(images_meta)}, pts={len(pts_xyz)}），无法训练 3DGS。")

# Scene normalization to scene_scale ~= 10.0
cam_centers_raw = np.stack([m["c2w"][:3, 3] for m in images_meta.values()], axis=0)
scene_center = np.median(cam_centers_raw, axis=0).astype(np.float64)
cam_radius = float(np.percentile(np.linalg.norm(cam_centers_raw - scene_center, axis=1), 80))
scene_scale = 10.0
norm_scale = scene_scale / max(cam_radius, 1e-3)

pts_norm = ((pts_xyz.astype(np.float64) - scene_center) * norm_scale).astype(np.float32)

views = []
img_root = UNDIST_DIR / "images"
mask_root = UNDIST_DIR / "masks"
for img_id in sorted(images_meta.keys()):
    meta = images_meta[img_id]
    img_path = img_root / meta["name"]
    if not img_path.exists():
        continue
    bgr = cv2.imread(str(img_path), cv2.IMREAD_COLOR)
    if bgr is None:
        continue
    rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
    h_img, w_img = rgb.shape[:2]

    cam = cameras[meta["camera_id"]].copy()
    K = cam["K"].copy()
    if cam["width"] != w_img or cam["height"] != h_img:
        sx = w_img / float(cam["width"])
        sy = h_img / float(cam["height"])
        K[0, :] *= sx
        K[1, :] *= sy

    mask_path = mask_root / (meta["name"] + ".png")
    if mask_path.exists():
        m_raw = cv2.imread(str(mask_path), cv2.IMREAD_GRAYSCALE)
        if m_raw is not None and (m_raw.shape[0] != h_img or m_raw.shape[1] != w_img):
            m_raw = cv2.resize(m_raw, (w_img, h_img), interpolation=cv2.INTER_NEAREST)
        static_u8 = (m_raw > 127).astype(np.uint8) * 255 if m_raw is not None else np.full((h_img, w_img), 255, dtype=np.uint8)
    else:
        static_u8 = np.full((h_img, w_img), 255, dtype=np.uint8)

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
        "rgb_u8": torch.from_numpy(rgb),          # CPU uint8 to save GPU/RAM
        "mask_u8": torch.from_numpy(static_u8),   # CPU uint8
        "mask_path": str(mask_path) if mask_path.exists() else "",
    })

print(f"成功加载 {len(views)} 个去畸变训练视角，初始稀疏点 {len(pts_norm):,} 个 (norm_scale={norm_scale:.5f})")

# KNN initial scale estimation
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
order = rng.permutation(len(views))
ptr = 0
t0 = time.time()

for step in range(STEPS):
    if ptr >= len(order):
        order = rng.permutation(len(views))
        ptr = 0
    v = views[int(order[ptr])]
    ptr += 1

    gt = v["rgb_u8"].to(device=device, dtype=torch.float32) / 255.0
    mask = (v["mask_u8"].to(device=device, dtype=torch.float32) > 127.5).unsqueeze(-1).float()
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

    # Zero out gradient on dynamic person/car regions for both L1 and SSIM
    l1 = ((pred - gt).abs() * mask).sum() / (mask.sum() * 3.0 + 1e-6)
    pred_masked = pred * mask + gt * (1.0 - mask)
    ssim_val = ssim_2d(pred_masked, gt)
    loss = 0.8 * l1 + 0.2 * (1.0 - ssim_val)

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
            mse_m = (((pred - gt) ** 2) * mask).sum() / (mask.sum() * 3.0 + 1e-6)
            psnr = float(-10.0 * torch.log10(mse_m + 1e-8))
        elapsed = time.time() - t0
        print(
            f"[step {step + 1:5d}/{STEPS}] loss={loss.item():.4f} | "
            f"masked_PSNR={psnr:.2f} dB | GS={len(params['means']):,} | {elapsed:.0f}s"
        )

# Render 2x3 preview comparison grid (GT vs 3DGS Render)
preview_indices = np.linspace(0, len(views) - 1, min(3, len(views)), dtype=int)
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
        pair = np.hstack([cv2.cvtColor(gt_rgb, cv2.COLOR_RGB2BGR), cv2.cvtColor(pred_rgb, cv2.COLOR_RGB2BGR)])
        ph, pw = pair.shape[:2]
        target_w = 1280
        pair = cv2.resize(pair, (target_w, max(1, int(round(ph * target_w / pw)))), interpolation=cv2.INTER_AREA)
        cv2.putText(pair, f"GT vs 3DGS | {v['name']}", (16, 34), cv2.FONT_HERSHEY_SIMPLEX, 0.85, (255, 255, 255), 2)
        rows.append(pair)

if rows:
    cv2.imwrite(str(DRIVE_OUT_DIR / "3dgs_preview_grid.jpg"), np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 92])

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
            "mask_path": v["mask_path"],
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
## 第 7 步：RANSAC 地面调平 + RGB-D 粗模 `.glb`（Z-up）+ 正射底图（预计 3~8 分钟）
> 说明：利用无人机位置向上方这一几何先验做 RANSAC 地面平面拟合，将整个校园旋转调平到 `Z=0` 水平面；然后用 3DGS 渲染 `RGB+ED` 深度图喂给 Open3D `ScalableTSDFVolume` 提取粗模并转成 Blender 可直接对齐的 Z-up `.glb`，同时渲染一张高清俯视正射底图。
"""

CELL_07_CODE = r'''
#@title 7. 地面调平 + RGB-D TSDF 粗模 (.glb) + 高清正射底图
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

# Reuse save_3dgs_ply_manual from Cell 6 if present, otherwise load definition cleanly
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
    for _ in range(n_iter):
        idx = rng.choice(n_pts, size=3, replace=False)
        p0, p1, p2 = band_pts[idx[0]], band_pts[idx[1]], band_pts[idx[2]]
        n = np.cross(p1 - p0, p2 - p0)
        ln = np.linalg.norm(n)
        if ln < 1e-8:
            continue
        n /= ln
        dists = np.abs((band_pts - p0) @ n)
        mask = dists <= dist_thresh
        cnt = int(mask.sum())
        if cnt > best_count:
            best_count = cnt
            best_inliers = band_pts[mask]

    if best_inliers is None or len(best_inliers) < 3:
        return up_hint, band_pts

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

opa_prob = 1.0 / (1.0 + np.exp(-np.clip(opacities_logit, -20.0, 20.0)))
confident_pts = means[opa_prob > 0.25]
if len(confident_pts) > 120000:
    sub_idx = np.random.default_rng(42).choice(len(confident_pts), size=120000, replace=False)
    sample_pts = confident_pts[sub_idx]
else:
    sample_pts = confident_pts if len(confident_pts) >= 50 else means

cam_centers = np.stack([v["c2w"][:3, 3] for v in views_meta], axis=0)
R_level, t_level, q_level, T_level, n_ground = compute_leveling_transform(sample_pts, cam_centers, dist_thresh=0.15)

means_lvl = (means @ R_level.T + t_level).astype(np.float32)
quats_lvl = quat_mul(q_level, quats).astype(np.float32)

views_lvl = []
for v in views_meta:
    c2w_lvl = T_level @ v["c2w"].astype(np.float64)
    w2c_lvl = np.linalg.inv(c2w_lvl)
    views_lvl.append({**v, "c2w": c2w_lvl, "w2c": w2c_lvl})

leveled_ply = DRIVE_OUT_DIR / "zhangbei_3dgs_leveled.ply"
save_3dgs_ply_manual(leveled_ply, means_lvl, scales_log, quats_lvl, opacities_logit, sh0, shN)
(DRIVE_OUT_DIR / "scene_transform.json").write_text(
    json.dumps({
        "norm_info": ckpt["norm_info"],
        "ground_normal_before_level": n_ground.tolist(),
        "R_level": R_level.tolist(),
        "t_level": t_level.tolist(),
        "T_level": T_level.tolist(),
    }, indent=2, ensure_ascii=False),
    encoding="utf-8",
)
print(f"地面自动调平完成 | 原法线={np.round(n_ground, 3)} | 已保存 {leveled_ply.name}")

# Upload leveled Gaussians to CUDA for RGB+ED rendering and orthophoto
device = torch.device("cuda")
means_t = torch.from_numpy(means_lvl).to(device)
scales_t = torch.exp(torch.from_numpy(scales_log).to(device))
quats_t = torch.from_numpy(quats_lvl).to(device)
opacities_t = torch.sigmoid(torch.from_numpy(opacities_logit).to(device))
colors_t = torch.cat([torch.from_numpy(sh0).to(device), torch.from_numpy(shN).to(device)], dim=1)

# 2. Multi-view RGB+ED Depth Fusion -> Open3D TSDF -> Blender Z-up .glb
lvl_conf = means_lvl[opa_prob > 0.25] if (opa_prob > 0.25).sum() > 50 else means_lvl
p02 = np.percentile(lvl_conf[:, :2], 2, axis=0)
p98 = np.percentile(lvl_conf[:, :2], 98, axis=0)
scene_xy_extent = float(max(p98[0] - p02[0], p98[1] - p02[1], 1.0))

voxel_length = max(scene_xy_extent / float(CONFIG["tsdf_voxel_div"]), 0.015)
sdf_trunc = voxel_length * 4.5
depth_trunc = scene_xy_extent * 2.5

volume = o3d.pipelines.integration.ScalableTSDFVolume(
    voxel_length=voxel_length,
    sdf_trunc=sdf_trunc,
    color_type=o3d.pipelines.integration.TSDFVolumeColorType.RGB8,
)

n_fuse = min(len(views_lvl), int(CONFIG["tsdf_max_views"]))
fuse_indices = np.linspace(0, len(views_lvl) - 1, n_fuse, dtype=int)
tsdf_long = int(CONFIG["tsdf_long_edge"])

cloud_xyz_parts = []
cloud_rgb_parts = []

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

        valid = (alpha >= 0.75) & np.isfinite(depth) & (depth > 0.05) & (depth <= depth_trunc)
        if v["mask_path"]:
            m_raw = cv2.imread(v["mask_path"], cv2.IMREAD_GRAYSCALE)
            if m_raw is not None:
                m_s = cv2.resize(m_raw, (ws, hs), interpolation=cv2.INTER_NEAREST)
                valid &= (m_s > 127)

        depth[~valid] = 0.0
        rgbd = o3d.geometry.RGBDImage.create_from_color_and_depth(
            o3d.geometry.Image(np.ascontiguousarray(rgb)),
            o3d.geometry.Image(np.ascontiguousarray(depth)),
            depth_scale=1.0,
            depth_trunc=depth_trunc,
            convert_rgb_to_intensity=False,
        )
        intrinsic = o3d.camera.PinholeCameraIntrinsic(ws, hs, K_s[0, 0], K_s[1, 1], K_s[0, 2], K_s[1, 2])
        volume.integrate(rgbd, intrinsic, v["w2c"].astype(np.float64))

        # Accumulate strided backprojected world points for ref cloud + Poisson fallback
        sub_mask = valid[::6, ::6]
        if np.any(sub_mask):
            ys, xs = np.mgrid[0:hs:6, 0:ws:6]
            z_sub = depth[::6, ::6][sub_mask]
            x_cam = (xs[sub_mask] - K_s[0, 2]) * z_sub / K_s[0, 0]
            y_cam = (ys[sub_mask] - K_s[1, 2]) * z_sub / K_s[1, 1]
            pts_cam = np.stack([x_cam, y_cam, z_sub], axis=1)
            R_c2w = v["c2w"][:3, :3]
            t_c2w = v["c2w"][:3, 3]
            pts_world = pts_cam @ R_c2w.T + t_c2w
            cloud_xyz_parts.append(pts_world.astype(np.float32))
            cloud_rgb_parts.append(rgb[::6, ::6][sub_mask].astype(np.uint8))

        if (step_i + 1) % 30 == 0 or (step_i + 1) == n_fuse:
            print(f"  TSDF 融合进度: {step_i + 1}/{n_fuse}")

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

mesh = volume.extract_triangle_mesh()
print(f"TSDF 原始提取网格: {len(mesh.vertices):,} 顶点 / {len(mesh.triangles):,} 三角面")

if len(mesh.vertices) < 1000:
    print("警告: TSDF 体素提取顶点过少（可能受 Open3D 版本限制），自动启用 Screened Poisson 重建兜底...")
    ref_pcd.estimate_normals(search_param=o3d.geometry.KDTreeSearchParamHybrid(radius=voxel_length * 6.0, max_nn=30))
    ref_pcd.orient_normals_to_align_with_direction(np.array([0.0, 0.0, 1.0]))
    mesh, densities = o3d.geometry.TriangleMesh.create_from_point_cloud_poisson(ref_pcd, depth=9)
    dens = np.asarray(densities)
    mesh.remove_vertices_by_mask(dens < np.quantile(dens, 0.05))

# Filter small disconnected floating components
if len(mesh.triangles) > 0:
    tri_clusters, cluster_n_tris, _ = mesh.cluster_connected_triangles()
    tri_clusters = np.asarray(tri_clusters)
    cluster_n_tris = np.asarray(cluster_n_tris)
    if len(cluster_n_tris) > 1 and int(cluster_n_tris.max()) >= 300:
        remove_mask = cluster_n_tris[tri_clusters] < 300
        mesh.remove_triangles_by_mask(remove_mask)
        mesh.remove_unreferenced_vertices()

target_tris = int(CONFIG["mesh_target_tris"])
if len(mesh.triangles) > target_tris:
    mesh = mesh.simplify_quadric_decimation(target_number_of_triangles=target_tris)
mesh.compute_vertex_normals()

verts_zup = np.asarray(mesh.vertices, dtype=np.float64)
faces = np.asarray(mesh.triangles, dtype=np.int64)
if mesh.has_vertex_colors():
    vcols = np.clip(np.asarray(mesh.vertex_colors) * 255.0, 0, 255).astype(np.uint8)
    vcols_rgba = np.column_stack([vcols, np.full(len(vcols), 255, dtype=np.uint8)])
else:
    vcols_rgba = None

tm = trimesh.Trimesh(vertices=verts_zup, faces=faces, vertex_colors=vcols_rgba, process=False)
# Transform Z-up -> glTF Y-up (+1 det) so Blender import_scene.gltf restores exact upright Z-up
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

# 3. High-Res Top-Down Orthophoto Render
margin = 0.08 * scene_xy_extent
xmin, ymin = float(p02[0] - margin), float(p02[1] - margin)
xmax, ymax = float(p98[0] + margin), float(p98[1] + margin)
span = float(max(xmax - xmin, ymax - ymin))
cx_w, cy_w = 0.5 * (xmin + xmax), 0.5 * (ymin + ymax)
xmin, xmax = cx_w - 0.5 * span, cx_w + 0.5 * span
ymin, ymax = cy_w - 0.5 * span, cy_w + 0.5 * span
z_max = float(np.percentile(lvl_conf[:, 2], 99))

ORTHO_RES = int(CONFIG["ortho_res"])
R_ortho = np.diag([1.0, -1.0, -1.0])  # det=+1: +X right, +Y north-up in image, -Z look down
z_top = z_max + span * 2.0
cam_pos_o = np.array([cx_w, cy_w, z_top], dtype=np.float64)
w2c_ortho = np.eye(4, dtype=np.float64)
w2c_ortho[:3, :3] = R_ortho
w2c_ortho[:3, 3] = -R_ortho @ cam_pos_o
K_ortho = np.array([
    [ORTHO_RES / span, 0.0, ORTHO_RES * 0.5],
    [0.0, ORTHO_RES / span, ORTHO_RES * 0.5],
    [0.0, 0.0, 1.0],
], dtype=np.float64)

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
            far_plane=span * 10.0,
            rasterize_mode="antialiased",
            render_mode="RGB",
        )
    except Exception as exc:
        print(f"正交相机回退到高空超长焦针孔 ({exc})...")
        z_pin = z_max + span * 20.0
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
            far_plane=span * 40.0,
            rasterize_mode="antialiased",
            render_mode="RGB",
        )

ortho_img = (ortho_col[0].clamp(0.0, 1.0).cpu().numpy() * 255.0).astype(np.uint8)
ortho_path = DRIVE_OUT_DIR / "campus_orthophoto.png"
cv2.imwrite(str(ortho_path), cv2.cvtColor(ortho_img, cv2.COLOR_RGB2BGR))

bounds_info = {
    "xmin": xmin,
    "xmax": xmax,
    "ymin": ymin,
    "ymax": ymax,
    "span": span,
    "width_px": ORTHO_RES,
    "height_px": ORTHO_RES,
    "units_per_px": span / float(ORTHO_RES),
}
(DRIVE_OUT_DIR / "orthophoto_bounds.json").write_text(
    json.dumps(bounds_info, indent=2, ensure_ascii=False), encoding="utf-8"
)
print(f"高清正射底图完成: {ortho_path.name} ({ORTHO_RES}x{ORTHO_RES} px)")
'''


CELL_08_MD = """
## 第 8 步：验证 Drive 产出文件 & 自动断开释放 GPU（省算力点）
> 说明：刷新并核验所有关键结果均已安全写入 Google Drive 后，如果开启了 `AUTO_DISCONNECT=True`，会等待 15 秒让云端异步同步完成并自动断开释放 GPU，避免空挂机浪费计算单元。
"""

CELL_08_CODE = r'''
#@title 8. 验证 Drive 产出文件并自动断开释放 GPU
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
    "zhangbei_3dgs.ply",
    "zhangbei_3dgs_leveled.ply",
    "zhangbei_rough_mesh.glb",
    "campus_orthophoto.png",
    "orthophoto_bounds.json",
]

print("=" * 68)
print(f"Google Drive 输出清单: {DRIVE_OUT_DIR}")
print("-" * 68)
all_files = sorted([p for p in DRIVE_OUT_DIR.iterdir() if p.is_file()])
for p in all_files:
    size_mb = p.stat().st_size / (1024 * 1024)
    tag = "[必需]" if p.name in required_files else "[附加]"
    print(f"  {tag} {p.name:<34} {size_mb:>8.2f} MB")

missing = [
    name for name in required_files
    if not (DRIVE_OUT_DIR / name).exists() or (DRIVE_OUT_DIR / name).stat().st_size == 0
]
print("-" * 68)
if missing:
    raise RuntimeError(f"以下必需输出文件缺失或为空: {missing}")

print("全部必需产出校验通过！")
print("全部重建完成并已保存到 Google Drive！现在可以回到对话发一句「跑完了」，让我接手用 Blender 精修校园模型。")
print("=" * 68)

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
