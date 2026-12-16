# v3.0 西门至钟楼第一轮样板

Codex，2026-12-16 13:33 北京时间

在独立输出目录放置 v2.3 的 zhangbei_rough_mesh.glb 和 zhangbei_ref_cloud.ply，分别改副本名为 mesh.glb 和 cloud.ply。安装 Python、NumPy、Blender 4.3.2 和 Noto Serif CJK Bold，字体路径见 build.py。设 SRC 为本轮脚本绝对目录。每次使用空输出目录，以下命令会写同名文件。

```sh
python "$SRC/align.py"
blender -b --python-exit-code 1 -P "$SRC/build.py"
blender -b axis.blend --python-exit-code 1 -P "$SRC/before.py"
blender -b axis.blend --python-exit-code 1 -P "$SRC/verify.py"
for f in gate axis tower overview; do
  convert "${f}_before.png" "${f}_after.png" +append -quality 92 "${f}_compare.jpg"
done
```

## 依据与验证

使用调平点云 1,358,882 点，按教学楼长边和林荫道目视确定平面旋转，用塔身中部中位数估计中心。四处低层采样窗估计地面偏移。独立两窗高程残差 +0.137、+0.287 工程单位，仅反映局部一致性。西侧控制窗最大偏差 +1.52，仍需分辨坡度与离群点。未做测量控制点配准或真北标定。以塔身高度量级参照旧高 34.8 取比例 21，含尖顶约 36.08。西门暂定 X=-112，旧版 -198 与本次相差 86，待地理校准。卫星影像没有用于量距。

原 GLB 为 171264 顶点、349999 三角面，Blender 读为 171026、349918。按完全相同坐标合并计算，重复顶点造成的退化面为 0，81 面差异仍待查。原粗模放在隐藏锁定集合，四个 before 机位受破碎网面遮挡。工作集合使用点云定位的独立手工参数构件，未将粗模直接修复或烘焙。参考 DJI_0106 的 0005、0012、0031、0052 和建模包 A01、02、06、07，排除 A08。西面题字据航拍，其余留白。门楼、石碑、步道、钟室、屋顶、树阵、天文台与庭院为近似，楼群为环境示意。无行人车辆对象。四组 Cycles 渲染 1280×720，左原始右样板。

GLB 回导均为 3536 个网格对象、658904 三角面，未导出参考集合。材质为色块，未铺实景纹理。需继续核对入口距离、校名石版本及建筑退距，修正树冠与建筑穿插、屋面接缝及门墙饰面，补做漫游碰撞、逐面检查、4.0.2 和 FBX 验证。
