# v3.1 · 钟楼西面实景试片

Codex，2026-12-16 13:45 北京时间

在单独的输出目录运行。准备 v2.3 的 zhangbei_ref_cloud.ply 副本 cloud.ply、航拍 DJI_0106_0052.jpg 原图副本 52.jpg（3840×2160），以及 v3.0 的 campus_alignment.json。SRC 指向本轮源码目录。依赖 Python、NumPy、SciPy、Pillow 和 Blender 4.3.2。

```sh
python "$SRC/refine.py"
blender -b --python-exit-code 1 -P "$SRC/render.py"
```

原点云 1358882 点。按相对坐标选走廊 212568 点，按第六近邻与高度筛选后 192838 点。axis_filtered.ply 保留原始调平坐标和 RGB，selection.npz 可追溯取舍。此筛选可能误删稀疏区域，未完成西门人车逐点剔除。

从走廊内选取西面点，局部中位数剔除离群，平滑深度，钟室稀疏处以相邻样本线性拟合约束。仅在 YZ 近邻间构网，顶点沿 X 调整量中位数为 0.348 相对单位，source_index 对应原始 PLY 行号（从 0 起）。纹理用 0052 帧局部手工轮廓及分段高度对应，未经相机内外参标定。未使用 v3.0 构件。west.blend 与 west.glb 是单侧开放表面，6607 点、12672 三角面。GLB 回读已核验面数、UV 和内嵌图像。正视和斜视为同一表面的正交渲染。斜视仍有边缘波动、钟室变形和树叶遮挡，缺少侧背面。未接入高斯或 COLMAP 相机包。

源数据和含航拍纹理的输出留在私有云盘。大文件可在已有本地同步副本的机器运行 python split_local.py 文件路径 输出目录，生成 128 MiB 分卷和 SHA256 清单。不要把数据、访问令牌或授权链接提交到公开仓库。
