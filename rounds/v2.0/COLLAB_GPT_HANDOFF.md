# Antigravity × GPT Plus 双 AI 协同开发交接文档（张北一中 3D 校园重建）

> **文档定位**：本文档专门用于 **Antigravity** 与 **GPT Plus**（含 Codex / GitHub 联动或网页对话协同）共同推进「张北县第一中学（新校区）盛夏实景 3D 校园」建模项目。  
> **与 `HANDOFF.md` 的关系**：[`HANDOFF.md`](../../legacy/HANDOFF.md) 记录的是 Blender 4.0.2 程序化校园工程（`v2.1-trees-photoreal`）的建筑坐标、材质与渲染细节；本文档聚焦 **Colab 实景三维重建 + 双 AI 分工协同协议 + 待攻关算法议题 + 工程红线**。

---

## 一、项目目标与双 AI 分工（Antigravity × GPT Plus）

### 1.1 最终交付目标
构建 **张北县第一中学（新校区）写实、纯净（零行人、零社会车辆）、全校园覆盖的盛夏 3D 外景模型**（`.blend` / `.glb` / `.fbx` 及高清多视角渲染图），用于电脑端本地打开与实时光影漫游。  
当前技术路线采用 **两阶段混合管线**：
1. **阶段 A（Google Colab 云端实景重建）**：从航拍图中自动剔除行人车辆并重建真实 3DGS 点云、地面调平、TSDF 粗模 `.glb` 及高清俯视正射底图，锁定**绝对真实的校园比例、建筑轮廓、屋顶结构与色调**。
2. **阶段 B（Blender 4.0.2 建筑精修与死角补全）**：将 Colab 产出的 `.glb` 粗模与 `campus_orthophoto.png` 导入 Blender 对齐，对照真实实景精细重修各栋建筑立面、门窗、西门干净地面、西北宿舍背阴窄巷等航拍盲区，导出纯净高精度成品。

### 1.2 明确分工边界
| 角色 | 核心职责 | 专属优势 |
|---|---|---|
| **GPT Plus**<br>（算法顾问 / 视觉审图 / 架构师） | 审阅航拍原图、YOLO 遮罩网格图、3DGS 预览图、相机覆盖图与 Blender 渲染图；诊断重建缺陷，给出可执行算法改进方案（如 2DGS vs 3DGS 几何正则、密集静止人群消除、多视角深度融合、混合对齐精修策略） | 视觉诊断、前沿 3DGS/2DGS 算法选型、收敛性/正则化方案设计 |
| **Antigravity**<br>（工程执行 / Blender 引擎 / Git & Drive 调度） | 直接读写 GitHub 仓库、用 `gdrive` 拉取网盘输出、运行本地 Python 单元测试与无头 **Blender 4.0.2**；按确认方案落盘修改脚本、推送 `main`、下载 Colab 产出并执行 Blender 精修与 Cycles 成图 | 本地真实文件读写、Blender `bpy` 构建与校验、Git/Drive/Colab 笔记本自动化 |

### 1.3 防冲突提交规则
- **单一合入源**：由 **Antigravity** 作为向 `main` 分支合入代码的唯一执行者（每次仅精准 `git add` 目标文件并先过本地测试再推送）。
- 如在 GPT Plus / Codex 侧直接改动代码，建议推送到独立功能分支或 PR，交由 Antigravity 本地验证无冲突后再合并，**切忌未经核对直接覆盖 `main`**。

---

## 二、仓库现状、关键文件与云端资源速查

- **GitHub 仓库（Public）**：`https://github.com/hysquib/3dschool`（当前 `main` 最新提交：`c0fd623`）
- **一键打开 Colab 笔记本链接**：`https://colab.research.google.com/github/hysquib/3dschool/blob/main/notebooks/zhangbei_3dgs_colab.ipynb`

### 2.1 仓库关键文件
| 文件路径 | 当前状态 & 作用 |
|---|---|
| `scripts/build_colab_notebook.py` | 生成 Colab 笔记本的纯标准库脚本（无需外部 `nbformat`），支持本地提取函数做 AST 与单元测试 |
| `notebooks/zhangbei_3dgs_colab.ipynb` | **v2 实景重建笔记本**（17 格 / 8 代码格，nbformat 4.5），已在本地通过 Blender 4.0.2 内置 NumPy 单元测试 |
| `HANDOFF.md` | Blender v2.1 工程坐标原点（钟楼 `(0,0,0)`）、`blender/*.py` 模块说明、12 个预设相机及环境避坑说明 |
| `blender/*.py` 与 `blender/textures/` | `main` 分支为 `v2.1-trees-photoreal`。**注意**：Antigravity 本地工作区尚有一份未提交的 `v3.0` 程序化贴图/模型草稿，目前已刻意保留在工作区未提交，等待 Colab 实景底模跑完后一并融合精修 |

### 2.2 Google Drive 资源与用户算力
- **用户算力条件**：**Google AI Pro（每月 200 计算单元）**，Colab 中可开 **A100（40/80 GB）** 与 **L4（24 GB）**（高峰期 A100 偶尔排队失败时 L4 可稳定连接）。
- **原始航拍网盘目录**：`MyDrive/张北一中航拍`（Folder ID：`1bMgnd301_zA-go1X51CRqr7tr1p01UAc`），共 **23 个视频切片文件夹（2,376 帧 JPEG）** + `DJI_0137.MP4`（`727.4 MB`）。
- **输出根目录**：`MyDrive/3dschool/`（Folder ID：`1S87-Bj1XTgSU0gC0gbZS0v3UnYsrAdRg`）。
  - `recon_v1/`（Folder ID：`1B8_TTZGw4ncMELokS46byOu3joMR7XYP`）：首次 L4 试跑仅运行到第 4 步并已人工审图复盘，内含 `selected_frames.json` 与 `mask_preview_grid.jpg`。
  - **`recon_v2/`（v2 默认输出目录）**：用户下一次重跑将全新写入 `/content/drive/MyDrive/3dschool/recon_v2`，完全隔离旧测试数据。

---

## 三、全部 23 个航拍片段审计结论（避免重复踩坑）

经过人工逐图核查 23 个片段，真实可用性与禁区已经完全摸清：

### 3.1 当前 v2 选用的 6 段全校园清洁夏季阴天片段
| 片段目录 | 帧范围 | 基础权重 | 覆盖内容与注意事项 |
|---|---|---|---|
| `DJI_0106` | `1..157` | `95` | 西大门广场（门外护栏处有密集静止家长/电动车）→ 中央水系轴线 → 钟楼近景 → 高空校园全景 |
| `DJI_0108` | `1..231` | `135` | 围绕钟楼与核心区 360° 环拍：4 栋教学楼、蓝顶中心厅、南门弧形柱廊、思源湖、北侧宿舍与食堂 |
| `DJI_0109` | `1..82` | `68` | **`1..20` 是全库 23 个片段中唯一 100% 空场的足球场与西看台**；`21..82` 掠过思源湖 → 核心区 → 西大门及西北白车棚区。**严格截断 `<= 82`，超过 82 帧镜头转向马路对面红砖邻校** |
| `DJI_0138` | `33..87` | `42` | 高空扫过思源湖 + 全校园 + **全部 5 栋蓝顶宿舍楼 + 双翼食堂 + 东侧带光伏顶宿舍**（避开了 `1..32` 操场黑压压队列和 `88..97` 校外住宅区） |
| `DJI_0138` | `98..105` | `8` | 东北角 **4 片篮球场** 与校园东边界 |
| `DJI_0142` | `52..81` | `12` | 干净体育场西看台座席近景（仅零星约 10 名坐着的工作人员，极易遮罩清除） |

### 3.2 明确剔除的片段（严禁盲目重新加入）
- **邻校误拍（非张北一中）**：`DJI_0113`（全部 `112` 帧）及 `DJI_0109 (>82)` —— 画面主体为马路对面红砖建筑学校。
- **重度人群队列片段**：`DJI_0137 (122)`、`DJI_0139 (121)`、`DJI_0138 (1..32)`、`DJI_0140 (64)`、`DJI_0141 (169)`、`DJI_0142 (1..51)`、`DJI_0146–0151` —— 全部为操场军训大队列或集合人群，强行加入会浪费海量配额并在草坪/跑道残留大片黑点。
- **跨季节/强阴影活动片段**：`DJI_0204–0222`（2025 年秋季晴天运动会，共 8 个片段）—— 黄叶强日光长阴影、挂满横幅、看台满员，与夏季阴天主素材光照/季节严重冲突。

### 3.3 对原始航拍覆盖短板的诚实评估
- **实景极强区**：西大门、中轴水景、钟楼、4 栋教学楼正侧面、思源湖及湖心岛、空场操场与白色张拉膜看台、全校平面相对尺寸。
- **航拍先天短板区**：北侧几栋蓝顶宿舍与食堂多为中高空俯斜拍，背阴面与楼间窄巷缺乏低空贴脸角度；`DJI_0106` 西大门正下方护栏旁在多数正面视角中均有静止等待人群。因此 **单靠航拍重建不可能完美消融所有楼间死角，必须靠阶段 B 在 Blender 内结合实景底模补全立面与铺装**。

---

## 四、当前 Colab v2 实景重建流水线架构（8 个代码格摘要）

1. **Cell 1（Drive 挂载与 GPU 自适应分档）**：
   - `A100 (>=38 GB)`：`400` 帧 / COLMAP `2048px` / `5120` 特征 / 训练 `1600px` `30,000` 步 / TSDF `960px`（`350k` 面）/ `4096` 正射图
   - `L4 (20–37 GB)`：`340` 帧 / COLMAP `1920px` / `4096` 特征 / 训练 `1440px` `25,000` 步 / TSDF `800px`（`300k` 面）/ `3072` 正射图
   - `T4 (<20 GB)`：`240` 帧 / COLMAP `1600px` / `3072` 特征 / 训练 `1024px` `18,000` 步 / TSDF `640px`（`220k` 面）/ `2048` 正射图
   - 自动固定 `TORCH_CUDA_ARCH_LIST` 加速 JIT 编译，默认写入 `MyDrive/3dschool/recon_v2`。
2. **Cell 2（环境依赖与 COLMAP 参数探测）**：
   - 安装 `colmap`、`gsplat`、`ultralytics`、`trimesh` 等；**显式钉选 `open3d>=0.18.0,<0.20.0`**（避开 Open3D `0.20.0` 已确认的 `ScalableTSDFVolume` float32 深度空几何 Bug `#7592`）；动态探测 COLMAP `--FeatureExtraction.*` vs `--SiftExtraction.*`、`guided_matching` 与 `num_threads`。
3. **Cell 3（全校园 6 片段按时间桶 + Laplacian 清晰度挑帧）**：
   - 使用最大余数配比分配配额，每个时间桶挑选最清晰帧缩放到 `colmap_max_edge` 写入 `/content/work/images_raw/<clip>/`，输出 `selected_frames.json`。
4. **Cell 4（`YOLO11x-seg` + SAHI `3×2` 切片人车遮罩 + 阴天天空分离）**：
   - 整图 `conf=0.16, imgsz=1280` + **`3×2`（`overlap=0.20`）重叠切片批量推理 `conf=0.12, imgsz=960`**，覆盖 COCO `{0,1,3,24,25,26,28}`（人/两轮车/背包伞具）与 `{2,5,7}`（汽车/公交/卡车）。
   - 对人车掩码做 **密集人群闭运算封团（`~27 px`）+ 径向膨胀 + 向下阴影平移扩张**。
   - 保守提取顶部连通低饱和平滑阴天天空（`masks_sky`），分别保存 `masks_raw`（供 COLMAP 过滤动态与天空特征）、`masks_dyn`（供 3DGS）、`masks_sky`，生成跨片段 6 格抽样图 `mask_preview_grid.jpg`。
5. **Cell 5（3× 加速 COLMAP 空三 + 去畸变后二次 SAHI 遮罩 + 断点保存）**：
   - CPU SIFT 提取（`--ImageReader.single_camera_per_folder 1`）、`guided_matching`、`mapper`、`image_undistorter`；对去畸变图像**二次运行 SAHI 遮罩**，打包 `colmap_undistorted_v2_ckpt.tar.gz` 备份回 Drive，并立刻释放 YOLO 显存。
6. **Cell 6（静人抑制双层 Loss 3DGS 训练）**：
   - `gsplat.rasterization(..., packed=True, absgrad=True, rasterize_mode="antialiased")` + `DefaultStrategy`（`500..refine_stop_iter`）。
   - `step >= 3000` 启用 **自监督 `9×9` 平滑残差 MAD 降权**：平滑误差超过阈值区域权重降为 `0.10×`，抑制未检出静止行人/车辆。
   - 前半程对**非天空的被遮罩人群区域**施加轻量 **`0.04×` OpenCV Telea 路面先验**，外加 `1e-3` 大尺度悬浮球惩罚；导出 `zhangbei_3dgs.ply`、`zhangbei_3dgs_compressed.ply` 与对比图 `3dgs_preview_grid.jpg`。
7. **Cell 7（RANSAC 地面调平 + 校园聚焦 TSDF 粗模 `.glb` + 正射图 & 覆盖热图）**：
   - 利用相机位置高于地面这一先验过滤低处 65% 点云并做 2,000 次 RANSAC 地面法线拟合，旋转平移使地面齐平于 `Z=0` 并同步更新高斯 `means` / `quats` 与相机外参，导出 `zhangbei_3dgs_leveled.ply` 和 `scene_transform.json`。
   - 用调平后的稀疏点（5%–95% 分位）并上相机轨迹外接 18% 余量构成**紧校园 XY 包围盒**，渲染 `RGB+ED` 并过滤 `alpha < 0.85`、行人、天空及盒外远景后送入 Open3D TSDF（含 Screened Poisson `depth=9` 自动兜底），去浮岛、简模、`M_Z2Y` 旋转导出 Blender Z-up `zhangbei_rough_mesh.glb`，同时生成 `campus_orthophoto.png` 与 `camera_coverage_topdown.png`。
8. **Cell 8（Drive 校验证与自动断开释放 GPU）**：
   - `os.sync()` 校验必需产物后等待 15 秒执行 `runtime.unassign()`，保护用户的 200 计算单元余额。

---

## 五、当前最需要 GPT Plus 协同攻关的 4 个核心议题

1. **密集静止人群根除方案评估（西门广场 / 护栏 / 停放电动车）**：
   - 目前 v2 采用 `YOLO11x-seg` + SAHI `3×2` + 闭运算 + MAD 自监督降权 + `0.04×` Telea 路面先验；请共同评估明日 `recon_v2` 的 `mask_preview_grid.jpg` 与 `3dgs_preview_grid.jpg`，判断是否需要引入 Grounded-SAM2 提示词（如 `"crowd of people, parked scooters, spectators"`），还是直接在阶段 B 用 Blender 干净重铺西门广场地砖更划算。
2. **建筑棱角锐度升级：`3DGS + TSDF` vs `2DGS (rasterization_2dgs)` 对比论证**：
   - 标准 3D 高斯在无深度/法线约束时容易把白墙面或蓝屋顶建得略显蓬松；评估在 Colab L4/A100 显存与耗时预算内，是否值得升级为 `gsplat` 的 **`2DGS + 法线一致性（normal consistency）+ 深度畸变正则（depth distortion）`** 来获取更平直锋利的建筑体块粗模。
3. **阶段 B：实景底模与 Blender 工程高精度对齐工作流**：
   - Colab 输出 `zhangbei_rough_mesh.glb` 与 `campus_orthophoto.png` 处于归一化尺度且尚未以钟楼为原点、未必正北朝向 `+Y`；需共同设计最稳健的 **尺度标定（Scale）+ 平面旋转对齐（Z-rot Align to 钟楼 `(0,0,0)` & 中轴线沿 `±X`）+ 误差热图对比** 流程，用实景正射图/粗模精确修正每一栋教学楼、宿舍、南门、思源湖与山体的尺度及贴图色彩。
4. **明日 `recon_v2/` 联合验收标准（Joint QA Protocol）**：
   - 用户明日重跑完 Colab 并回复「跑完了」后，双方共同按以下清单查验 `MyDrive/3dschool/recon_v2/`：
     - `mask_preview_grid.jpg`：西门护栏队列、钟塔小人及看台人群是否被大面积标红，天空是否仅标浅青未误伤楼顶；
     - `colmap_stats.json`：注册率（建议 `>= 85%`）与稀疏 3D 点云规模；
     - `3dgs_preview_grid.jpg`：建筑窗格/文字清晰度，广场是否出现黑洞或悬浮云；
     - `camera_coverage_topdown.png` & `campus_orthophoto.png`：全校 5 大功能区视角覆盖有无断裂、正射底图畸变与色彩还原度；
     - `zhangbei_rough_mesh.glb`：在 Blender 4.0.2 中导入后的 Z-up 方向、三角面完整度与校内紧包围准确性。

---

## 六、标准化双 AI 协作接力模板（建议在 GPT Plus 对话中直接使用）

建议让 **GPT Plus** 在每次给出关键优化方案或审图结论时，末尾附一段固定格式的接力卡，方便用户一键复制发给 **Antigravity** 落地执行：

```text
[目标/问题]
（一句话说明本轮要解决的问题，例如：消除西门静止人群残影 / 升级 2DGS 法线正则 / 对齐 Blender 坐标）

[结论与方案]
（核心思路、关键参数取值、取舍理由及对 L4/A100 耗时的影响）

[给 Antigravity 的精确改动清单]
1. 修改文件：`scripts/build_colab_notebook.py`（或 `blender/build_*.py`）
2. 具体函数/参数调整：...
3. 注意不要触碰：...

[验收标准]
（本地单测检查点 / Colab 输出图像核查点 / Blender 渲染验证条件）
```

---

## 七、关键环境与避坑红线（双方必守）

1. **Open3D `0.20.0` TSDF 空模陷阱**：Open3D `0.20.0` 已知 Bug（#7592）会导致 `ScalableTSDFVolume` 对 `float32` 米制深度积分出空网格；必须保留 `open3d>=0.18.0,<0.20.0` 与 Screened Poisson fallback。
2. **COLMAP 遮罩命名与二次生成**：COLMAP 要求遮罩路径为 **在原相对文件名后追加 `.png`**（如 `DJI_0106/DJI_0106_0001.jpg.png`，绝不能把 `.jpg` 替换成 `.png`）；且 `colmap image_undistorter` 会重采样和裁剪边缘，**必须在去畸变之后重新跑一遍 YOLO/SAHI 生成对应尺寸遮罩**。
3. **glTF / `.glb` 的 Blender Z-up 朝向**：`trimesh` 直接导出会按 glTF Y-up 约定被 Blender 转倒 90°；Cell 7 导出 `zhangbei_rough_mesh.glb` 前的 `M_Z2Y`（`det=+1`）变换经过 Blender 4.0.2 实测验证，严禁删除。
4. **Antigravity 容器内无头 Blender 4.0.2 限制**：
   - 系统源 Blender 4.0.2 **无 OIDN 降噪器、无 Draco 压缩库（`libextern_draco.so`）**；
   - 沙盒仅有 2 核 CPU、无 GPU，单条命令硬超时 **600 秒**，渲染 `1600×900` 高清图必须用 `--cams Cam_XX` 逐视角串行；
   - 任何新几何体共面必现 Cycles 黑块（Z-fighting），结构交接处须留 `0.005–0.04 m` 错层。
5. **保护本地未提交工作区**：在 `recon_v2/` 跑完并启动阶段 B 之前，迭代 Colab 脚本时**绝不**将未验证的 `blender/*` 改动混入提交。
