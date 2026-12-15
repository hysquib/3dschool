# 张北县第一中学（新校区）盛夏高精度 3D 校园模型

> 基于 Blender 4.0.2（`bpy` + Cycles/EEVEE）程序化构建的 **张北县第一中学（新校区）盛夏写实外景 3D 模型**，面向电脑端本地打开、漫游预览与实时光照渲染。

---

## 一、成品下载与交付说明

请在 GitHub Release **[`v2.1-trees-photoreal`](https://github.com/hysquib/3dschool/releases/tag/v2.1-trees-photoreal)** 页面或下方直链直接下载全部三维成品（二进制文件托管于独立分支 `models-v2.1`；上一版本为 [`v2.0-summer-3d`](https://github.com/hysquib/3dschool/releases/tag/v2.0-summer-3d)）：

- **[`zhangbei_yizhong_summer.blend`](https://github.com/hysquib/3dschool/raw/models-v2.1/zhangbei_yizhong_summer.blend)**（**35 MB**）：Blender 4.0 原生工程文件，**已内嵌打包全部 64 张贴图、334 株高精度多级枝干树木/灌木与 12 个预设机位**，可直接在电脑自由调整太阳与天空时段进行实时渲染。
- **[`zhangbei_yizhong_summer.glb`](https://github.com/hysquib/3dschool/raw/models-v2.1/zhangbei_yizhong_summer.glb)**（**51 MB**）：自包含 glTF 2.0 模型（509 对象、33 网格、107 材质、64 贴图、5 套双面 Alpha-Clip 叶片材质、12 相机），支持 Windows 3D 查看器、macOS 与在线 3D 预览直接打开。
- **[`zhangbei_yizhong_summer.fbx`](https://github.com/hysquib/3dschool/raw/models-v2.1/zhangbei_yizhong_summer.fbx)**（**34 MB**）：内嵌贴图的通用工业 FBX 模型，适配 D5 渲染器、Unreal Engine、Unity、3ds Max 等引擎。
- **[`zhangbei_yizhong_summer_v2.1_previews.zip`](https://github.com/hysquib/3dschool/raw/models-v2.1/zhangbei_yizhong_summer_v2.1_previews.zip)**（**19 MB**）：7 张 `1600×900` Cycles 高清成图包（含 `Cam_01`–`Cam_04`、`Cam_06` 与思源湖 2 张写实光影预览成图）。

> 👉 如需查看工程架构、坐标速查表及后续根据航拍图继续精修的完整规划，请参阅仓库根目录下的 **[HANDOFF.md](./HANDOFF.md)**。

---

## 二、电脑端打开与实时多时段渲染指南

1. **Blender 4.0+（推荐，可自由调节时段光影）**
   - 直接打开 `zhangbei_yizhong_summer.blend`。
   - 右上角切换着色模式至 **Material Preview** 或 **Rendered（将渲染引擎切换为 `EEVEE` 即可在普通显卡电脑上实时流畅漫游）**。
   - 在大纲中调整 `Summer_Sun` 方向角度，或在世界着色器（World）中调整 Nishita 天空太阳高度/方位角，即可实时预览清晨、正午、黄昏等任意时段效果。
2. **Windows 3D 查看器 / 网页预览**
   - 双击 `zhangbei_yizhong_summer.glb` 即可 360° 自由查看与切换预设视角。
3. **D5 渲染器 / Unreal / Unity**
   - 导入 `zhangbei_yizhong_summer.fbx` 即可自动带出完整贴图材质。

---

## 三、自定义修改与本地重建

- **修改钟楼三面刻字**：编辑 [`blender/config.py`](./blender/config.py) 中的 `CLOCK_TOWER_INSCRIPTIONS` 字典（默认南面 `腾飞的一中`、西面 `开拓的一中`、**东面暂定 `卓越的一中`**、北面无字）。
- **重新生成贴图与构建 3D 模型**（Ubuntu 24.04 + Blender 4.0.2 + Pillow + NumPy）：
  ```bash
  python3 blender/generate_textures.py
  blender --background --python-exit-code 1 --python blender/build_campus.py
  ```
- **渲染多视角图片**：
  ```bash
  # 快速质检 (800x450)
  blender --background --python-exit-code 1 output/zhangbei_yizhong_summer.blend --python blender/render_views.py -- --qa --cams Cam_01 Cam_02
  # 全高清成图 (1600x900)
  blender --background --python-exit-code 1 output/zhangbei_yizhong_summer.blend --python blender/render_views.py -- --final --cams Cam_01
  # 思源湖非破坏性写实光影预览（不修改原 .blend/.glb/.fbx）
  blender --background --python-exit-code 1 --python blender/render_siyuan_photoreal.py -- --final --cams Cam_06
  blender --background --python-exit-code 1 --python blender/render_siyuan_photoreal.py -- --final --cams Waterfront
  ```

---

## 四、目录结构

- `blender/` — Blender 程序化建模、高精度植物分支与叶片图集（64 张 PNG）、材质库与 Cycles 渲染脚本
- `renders/` — `1600×900` 高清渲染成图与思源湖写实预览（`renders/qa/` 为快速质检缓存目录，已配置 gitignore）
- `output/` — 导出生成的 `.blend` / `.glb` / `.fbx` 模型文件目录（大文件托管于 GitHub Release，不入库）
- `HANDOFF.md` — 跨对话交接文档（概况、已核实修复清单、坐标映射与下一阶段航拍精修计划）
- `src/` — 早期 Three.js 网页原型代码（保留存档）