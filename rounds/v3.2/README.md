# v3.2 实景中轴线 · 3DGS 筛选试片
Codex · 2026-12-16 14:04 北京时间

以 v2.3 调平高斯和 COLMAP 位姿为准。DJI_0106_0005、0031、0052 从西门向塔心接近，相机中心位于旧轴的正半轴。纠正 v3.0 的反向约定，不沿用旧门距、v3.1 立面选点或几何构件。axis.py 的局部纵向正方向指向校园内部，未测真北及米制比例。

使用独立空目录，备好 transfer_parts 下原始分卷、两份 SHA256SUMS 清单、v2.3 的 scene_transform.json。SRC 指向本轮源码。Python 3.11+、NumPy、SciPy、Pillow、GNU tar、G++ C++17 OpenMP。数据仅保存在私有云盘。

```sh
python "$SRC/join.py"
python "$SRC/cameras.py"
g++ -std=c++17 -O3 -march=native -fopenmp "$SRC/render.cpp" -o render
python "$SRC/clean.py" zhangbei_3dgs_leveled.ply
python "$SRC/batch.py"
tar xzf colmap_undistorted_v2_ckpt.tar.gz --wildcards 'images/DJI_0106/*_0005.jpg' 'images/DJI_0106/*_0031.jpg' 'images/DJI_0106/*_0052.jpg' 'images/DJI_0106/*_0071.jpg'
python "$SRC/qa.py"
```

快速恢复可将私有 axis_delta.zip 解压到含 zhangbei_3dgs_leveled.ply 的目录执行 python restore.py。输出 axis_restored.ply，输入和输出均校验哈希。保留已有文件。完整流程中 join、clean 和渲染在新目录运行以免覆盖之前的实验。

23 卷与 3 份整文件通过 SHA256。377 台相机位姿。用相对空间范围、高度、尺度和 0005 局部投影移除部分人车残影和高处浮点。模型从 7948994 条裁到 3803683 条，包括裁掉样板区以外的点。保留记录逐字节一致。相机平移在相机局部坐标进行，偏移量和变焦见 batch.py。CPU 近似投影协方差、三阶球谐及前向透明混合，未覆盖区域用灰蓝色背景。原始与筛选使用相同渲染器，分辨率 宽 1280 像素，高度依相机比例。

| 视角 | 原始 PSNR dB | 筛选 PSNR dB |
|---|---:|---:|
| 0005 西门 | 17.24 | 17.18 |
| 0031 中轴 | 22.82 | 20.71 |
| 0052 钟楼 | 22.35 | 21.43 |
| 0071 侧视 | 21.40 | 18.46 |

全帧 RGB 对去畸变原图，包含天空、人车和外围背景。四张均下降，不能宣称保真度提高。入口地面缺失、行人残影、部分屋檐和边缘拉伸仍需修复。下一步应缩小裁剪范围，以多帧投影共识保护远景并识别动态物体。未重新训练，未生成闭合网格。
