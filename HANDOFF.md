# 张北县第一中学（新校区）盛夏 3D 校园建模交接文档（HANDOFF）

> **本文档用途**：用于跨对话无缝交接。当前已完成 Blender 4.0 高细节盛夏 3D 外景首版构建、全 12 视角质检精修、`Cam_01`–`Cam_04` 高清成图与 `.blend`/`.glb`/`.fbx` 打包导出；下一对话在用户补充大量真实航拍图后，可基于本文档直接核对实景并开展精细化建模迭代。

---

## 一、项目核心目标与约束（Task Goals & Constraints）

1. **核心交付目标**：
   - 构建 **张北县第一中学（新校区）写实、精细的“盛夏”校园外景 3D 模型**，面向用户电脑端本地打开与实时渲染（不再以低模网页预览为重心；原网页 `src/` 代码仍保留于仓库中未改动）。
   - 同时输出打包好全部贴图的 **Blender 原生工程 `.blend`**、跨平台 **`.glb`（glTF 2.0）**、通用工业交换 **`.fbx`** 及多角度高清 Cycles 渲染图。
2. **季节与实时光照定位**：
   - 建模与材质 **仅专注盛夏**（绿树浓荫、草原晴空、鲜花湖水、清爽配色）。
   - 清晨、正午、黄昏或四季光影变化交由电脑端实时渲染器（Blender EEVEE / Cycles、D5、UE 等）调整太阳高度角与 Nishita 天空直接呈现。
3. **下一对话核心任务（投喂航拍图后）**：
   - 接收用户在新对话上传/提供的大量校园真实航拍图片，逐栋建筑与区域对比真实航拍进行精细度升级：校正体量比例、屋顶构筑物、女儿墙与老虎窗、立面分格与材质质感、花园路径、思源湖与南山山体地形等。
   - 重新生成贴图与 3D 模型（`.blend`/`.glb`/`.fbx`），并完成全部 12 视角 `1600×900` Cycles 高清渲染与全检交付。
4. **硬性约束与环境规则**：
   - **Google Drive 只读**：项目挂载网盘目录仅作参考素材读取（如曾用到的 `1azkZ5mXisUEI3O3vKBJ5LLe1UgX8RzVs`），禁止任何写入或覆盖操作。
   - **成品交付渠道**：GitHub 仓库提交代码/文档/渲染图，二进制模型通过 GitHub Release + 项目资源附件（`attach_project_resource`）交付。
   - **参考图黑名单提醒**：前期参考图包中存在混入其他学校的候选图，已确认 `A08` 非张北一中，严禁按 `A08` 建模；以用户新投喂的航拍图、已核实 `IMG_*` 及 `01-校门钟楼正面` 等真实图为准。

---

## 二、当前完成概况与已落实修改清单（Current Progress & Verified Fixes）

### 2.1 当前交付成品与验证结果
最新版本 **`v2.1-trees-photoreal`** 已在 `v2.0-summer-3d` 基础上完成两大专项精修与导出校验：
1. **全校树木与灌木高精度建模升级**（`blender/tree_builder.py`）：12 套多变体植物模型（杨树 3、垂柳 2、油松 3、绿/金叶灌木各 2），共 **334 株** 带微倾角实例化分布；4 套 2×2 `1024×1024` Alpha-Clip 叶片图集 + `512×512` 逐叶法线贴图（含 14 像素边缘扩色防黑边）+ 径向天空法线；平行传输弯曲树干（根部 `z=-0.45m`）与白粉杨 `0–1.55m` 涂白树皮；西南绿篱升级为无缝黄杨叶片纹理；Cycles `transparent_max_bounces = 24`；`.glb` 无头重导入校验通过（**509** 对象 / **33** 网格 / **107** 材质 / **64** 贴图 / 5 套双面 `CLIP` 叶片材质）。
2. **思源湖非破坏性写实光影管线**（`blender/render_siyuan_photoreal.py`）：解析东北东晨光（`sun_elev=24.5°`、`sun_rot=62.0°`）+ 1400m 坝上 Nishita 物理云层、纯介质 `Fresnel (IOR=1.333)` 湖面、叶片 `Translucent` 背光透射、草坪去泛白细节、`z=0.22–0.64m` 湿润岸石水线、波斯菊与浅水芦苇丛及山体岩石置换、合成器空气透视雾与柔光，输出 `SiyuanLake_Photoreal_Cam06.png` 与 `SiyuanLake_Photoreal_Waterfront.png`。

| 产出文件 | 路径 / 发行版位置 | 实测大小与内容指标 |
|---|---|---|
| Blender 主工程 | `output/zhangbei_yizhong_summer.blend` | **35 MB**（Blender 4.0.2，已 `pack_all` 内嵌全部 **64 张** PBR/文字贴图、334 株高精度树木与 12 机位） |
| glTF 2.0 模型 | `output/zhangbei_yizhong_summer.glb` | **51 MB**（`53,082,428` bytes，**509** 对象，**33** 网格，**107** 材质，**64** 贴图，**12** 相机；Blender 无头重导入校验通过，耗时 1.83s） |
| FBX 通用模型 | `output/zhangbei_yizhong_summer.fbx` | **34 MB**（已嵌入贴图，适配 D5 / UE / Unity / 3ds Max） |
| `v2.1` 高清预览图集 | `renders/` & `zhangbei_yizhong_summer_v2.1_previews.zip` | **19 MB**（含 `Cam_01`–`Cam_04`、`Cam_06` 与思源湖 2 张写实光影共 7 张 `1600×900` Cycles 成图） |

**直链下载（`models-v2.1` 分支 & Release 汇总页，上一版本 [`v2.0-summer-3d`](https://github.com/hysquib/3dschool/releases/tag/v2.0-summer-3d) 仍保留存档）**：
- Release 汇总页：https://github.com/hysquib/3dschool/releases/tag/v2.1-trees-photoreal
- `zhangbei_yizhong_summer.blend`（35 MB）：https://github.com/hysquib/3dschool/raw/models-v2.1/zhangbei_yizhong_summer.blend
- `zhangbei_yizhong_summer.glb`（51 MB）：https://github.com/hysquib/3dschool/raw/models-v2.1/zhangbei_yizhong_summer.glb
- `zhangbei_yizhong_summer.fbx`（34 MB）：https://github.com/hysquib/3dschool/raw/models-v2.1/zhangbei_yizhong_summer.fbx
- `zhangbei_yizhong_summer_v2.1_previews.zip`（19 MB）：https://github.com/hysquib/3dschool/raw/models-v2.1/zhangbei_yizhong_summer_v2.1_previews.zip

> **渲染暂停说明**：`Cam_01`–`Cam_04` 与 `Cam_06` 已完成新版高精度树木的 `1600×900` Cycles 重渲染，思源湖另含两张非破坏性写实光影预览成图；其余 `Cam_05`、`Cam_07`–`Cam_12` 的 `1600×900` 批量出图待用户提供真实航拍图并精修建筑/景观细节后统一输出全套 12 张高清成品图。

### 2.2 用户已提需求与 10 项结构修正落实情况

| 序号 | 用户需求 / 修正点 | 当前落实状态 | 代码实现位置 |
|---|---|---|---|
| 1 | 不做低模网页预览，做精细电脑端盛夏 3D 模型 | **已落实**（全面转向 `bpy` 程序化精细建模与 PBR 渲染） | `blender/*.py` |
| 2 | **宿舍楼靠外一侧用一层连廊连起来** | **已落实**（西北侧 `X=-123.2`、东北侧 `X=+126.2` 各建 5.4m 宽×4.3m 高带坡顶与落地玻璃门的一层连廊） | `blender/build_living_nw_east.py` |
| 3 | **建模西北边白色部分是停电动车的地方（白色棚子）** | **已落实**（西北区 `X∈[-202..-134], Y∈[+73..+113]` 建 5 列平行白色拱顶半透明停车棚，内停放约 94 辆彩色电动车） | `blender/build_living_nw_east.py`、`build_vegetation_props.py` |
| 4 | **钟楼三面有字且各不相同（`xx的一中`）** | **已落实**（南面 `腾飞的一中`、西面 `开拓的一中`、东面暂定 `卓越的一中`、北面无字，3×3 炭灰钢架+红百叶） | `blender/config.py` (`CLOCK_TOWER_INSCRIPTIONS`)、`build_gates_clock.py` |
| 5 | **南门太粗糙，需精细重做** | **已落实**（重建两侧各 5 孔圆拱柱廊、独立尖顶瓦冠、镂空铁艺栏杆、内侧对称门卫亭、中央花岗岩校名墙及无重叠双弧面草坪花坛） | `blender/build_gates_clock.py` |
| 6 | **思源湖南边也有山，靠近东南方向山顶有凉亭** | **已落实**（地形函数围绕思源湖南/东侧隆起形成山体，并在东南峰顶 `(210, -48)`（高度 `11.5m`）建六角凉亭与 30 级上山石阶） | `blender/config.py` (`get_terrain_height`)、`build_lake_hill_sports.py` |
| 7 | **南面山北坡有字（不是另一边）** | **已落实**（面向思源湖的南山北坡建造弧形斜坡浮雕墙、长城垛口女儿墙与金色书法刻字壁画贴图 `hill_mural_albedo.png`） | `blender/build_lake_hill_sports.py`、`generate_textures.py` |
| 8 | **靠南两个教学楼南面有直通二楼的大楼梯** | **已落实**（西南教学楼 `(-54,-26)` 与东南教学楼 `(+57,-26)` 南立面均配置直通二楼平台（Z=3.70m）的 20 级宽大外置花岗岩楼梯与扶手） | `blender/build_academic_buildings.py` |
| 9 | **西门旁蓝色条错误，且玻璃连廊不延伸到教学楼** | **已落实**（已移除西门挑檐错误蓝玻璃条，并将独立透明玻璃连廊停在内部道路西侧 `X=-113.9`，距西北教学楼约 28m，未与教学楼相连） | `blender/build_gates_clock.py`、`build_living_nw_east.py` |
| 10 | **玻璃连廊西北空地错了，参考航拍重做** | **已落实**（参考 `IMG_5974` 将玻璃连廊翻转为位于西北花园东北角的 `┌` 形结构 `Leg A(Y=55.5) + Leg B(X=-116)`，花园中心重建红白雕塑圆广场与 6 条辐射白色弧形园路） | `blender/build_terrain_roads.py`、`build_living_nw_east.py` |

### 2.3 首轮 QA 后已完成修复的渲染细节
- 消除道路交叉口、广场地砖、SW 法式绿地、钟楼水平横梁节点、西门 L 型挑檐与天文台塔楼 `Z=17.6` 处的 Cycles 共面黑色 Z-fighting 闪烁。
- 将钟楼金字塔屋顶四条白色脊肋由仰角错位修复为沿坡面贴合下倾（`rot_y=+0.605`）。
- 宿舍主坡屋顶宽度收窄为 `w - 17.2`，两端楼梯间山墙横跨方向旋转 90°，消除斜脊穿帮。
- 全部杨树、柳树、松树与灌木叶片由 8 棱柱升级为 `subdivisions=2` 平滑有机聚簇树冠，并清理遮挡天文台台阶与湖心亭视线的树木、将误入湖中的灯柱移回西岸步道。
- 元中都博物馆四座斜坡方塔的深色长条侧窗按实际斜面倾角重新贴合。
- `Cam_10` 移出东北体育馆内部，改至广场人视低机位以清晰完整拍出食堂"文明用餐……"红色横幅与门廊。

---

## 三、工程架构、坐标系与核心坐标速查（Architecture & Coordinate Map）

### 3.1 坐标系定义
- **Blender 标准右手系（Z-Up，单位：米 `m`）**：
  - 原点 `(0, 0, 0)`：**钟楼塔中心**
  - `+X` = 正东（朝向思源湖、体育场、元中都博物馆），`-X` = 正西（朝向西大门、中都大街）
  - `+Y` = 正北（朝向报告厅、卓行楼、宿舍区），`-Y` = 正南（朝向南广场、南大门、南山路）
  - `+Z` = 竖直向上

### 3.2 `blender/` 代码模块清单
| 文件 | 核心职责 |
|---|---|
| `blender/config.py` | 全局校区边界多边形、思源湖控制点、`SE_PAVILION_POS`、3 面钟楼文字 `CLOCK_TOWER_INSCRIPTIONS`、`get_terrain_height(x,y)` 地形高程、植物防遮挡矩形 |
| `blender/generate_textures.py` | 生成 64 张高分 PBR 贴图至 `blender/textures/`（含 4 套 2×2 `1024×1024` Alpha 叶片图集、`512×512` 逐叶法线图、树皮/涂白树皮、无缝绿篱、地面、壁画及标牌） |
| `blender/materials.py` | 构建 107 个 Principled BSDF 材质库（含 `CLIP` 双面 Alpha 裁切枝叶材质、切线法线、透光玻璃、水波法线、金属穹顶等，兼容 glTF/FBX 导出） |
| `blender/tree_builder.py` | `TreeBMesh` 程序化高精度植物建模（平行传输弯曲锥管树干、12 套杨树/垂柳/油松/灌木变体、弧形 3D 枝叶面片、径向天空自定义法线） |
| `blender/geo_utils.py` | `BMeshBuilder` 几何构建器、3D 内凹窗墙 `add_recessed_facade`、坡屋顶/老虎窗 `add_pitched_roof`、外楼梯 `add_exterior_staircase`、球形穹顶、中式凉亭 |
| `blender/build_terrain_roads.py` | 校园外围四条市政道路、路名牌、校内沥青路网、石材广场、西南花坛与黄杨绿篱、西北花园中心圆广场与 6 条辐射弧形园路、校园围栏 |
| `blender/build_gates_clock.py` | 西大门（纪念墙、L 型挑檐、校训影壁、思源水渠）、南大门（双弧花坛、5 孔拱廊、门卫亭、校名墙）、国旗台、34.8m 钟楼 |
| `blender/build_academic_buildings.py` | 4 栋教学楼（南侧两栋含直通二楼南楼梯、西南栋附"崇慧楼"门廊）、实验楼天文台（银色网格穹顶+北向大楼梯）、学术报告厅（双 V 楼梯）、卓行楼及"校园风采"展板 |
| `blender/build_living_nw_east.py` | 4 栋蓝顶宿舍楼 + 外侧一层连廊、东北食堂（门廊+横幅+屋顶太阳能阵）、东北体育馆、西北后勤楼、西北花园 `┌` 形玻璃连廊、5 座白色电动车棚 |
| `blender/build_lake_hill_sports.py` | 思源湖、湖心岛与方亭红桥、南山北坡壁画刻字与长城垛口、东南山顶六角凉亭与石阶、400m 塑胶跑道足球场、10 跨白色张拉膜西看台、6 片篮球场、东南 2 片球场、元中都博物馆及北区公寓 |
| `blender/build_vegetation_props.py` | 334 株白粉杨/垂柳/油松/灌木多变体实例、33 盏双红旗路灯、湖畔太阳能庭院灯、17 辆小轿车、94 辆电动车 |
| `blender/build_campus.py` | 主组装脚本：Nishita 夏季晴空与太阳光照 Rig、EEVEE/Cycles 配置（`transparent_max_bounces = 24`）、12 机位、纹理打包及 `.blend`/`.glb`/`.fbx` 导出 |
| `blender/render_views.py` | 无头 Cycles 渲染脚本（`--qa` `800×450 @ 16 samples`；`--final` `1600×900 @ 48 samples`；支持 `--cams` 指定前缀分批） |
| `blender/render_siyuan_photoreal.py` | 思源湖非破坏性写实光影外观开发与渲染脚本（物理晨光与云层、菲涅尔湖面、透光叶片、湿润岸石、波斯菊与芦苇细节，输出 `Cam_06` 与 `Waterfront` 视角） |

### 3.3 核心建筑与景观坐标速查表
- **西大门主轴**：`张北第一中学` 纪念墙 `(-218.5, 2)`，门房 `(-198, 2 ± 17.6)`，校训影壁 `(-178, 2)`，中轴思源水渠 `X∈[-166..-50], Y=2`
- **南大门与中轴广场**：南门中心门壁 `(0, -143.5)`，双曲花坛/拱廊 `(±12..±38.5, -142..-152)`，国旗台 `(0, -72)`，地面校徽图案 `(0, -102)`
- **钟楼**：`(0, 0)`，总高约 `34.8 m`
- **4 栋 5 层教学楼**：`nw (-54, 34)`、`sw (-54, -26)`（含南二楼楼梯 + 崇慧楼）、`ne (+57, 34)`、`se (+57, -26)`（含南二楼楼梯）
- **实验楼天文台**：主楼 `(-148, -38)`，北突观测塔与银色穹顶 `(-152, -25)`，北向大楼梯朝 `+Y`
- **学术报告厅与卓行楼**：报告厅 `(2, 40)`；卓行楼 `(2, 134)`（木格栅扇形 `"卓行楼"` 牌匾于 `(2, 124.24, 8.4)`）
- **4 栋宿舍及外侧连廊**：`nw1 (-88, 155)`、`nw2 (-88, 100)`（西外连廊 `X=-123.2`）；`ne1 (91, 155)`、`ne2 (91, 100)`（东外连廊 `X=126.2`）
- **西北花园、玻璃连廊与电动车棚**：圆广场 `(-164, 36)`；`┌` 玻璃连廊 `Leg A(Y=55.5, X∈[-144..-118.1]) + Leg B(X=-116, Y∈[22..57.6])`；5 座白车棚 `X∈[-202..-134], Y∈[73..113]`；后勤楼 `(-168, 148)`
- **东北食堂与体育馆**：食堂 `(189, 144)`（中心主体 `185, 144`）；体育馆 `(188, 96)`（中心主体 `182, 96`）
- **思源湖与南/东山**：湖心 `(160, 8)`，湖心岛 `(158, 25)`，北坡壁画 `X∈[136..192], Y≈-29..-40`，东南山顶凉亭 `(210, -48)`（Z=`11.5 m`）
- **体育区与外围地标**：400m 操场 `(334, 40)`、看台 `(273, 42)`、6 篮球场 `(323, 151)`、东南 2 球场 `(191, -105)`、西南练习草坪 `(288, -52)`、元中都博物馆 `(495, 62)`

### 3.4 12 个预设相机（可在 `build_campus.py` 查看与微调）
1. `Cam_01_Overview` — 全校鸟瞰（`1600×900` 已按新版树木重渲染）
2. `Cam_02_WestGate_Axis` — 西大门中轴看水渠、钟楼（`开拓的一中`）与天文台（`1600×900` 已按新版树木重渲染）
3. `Cam_03_NW_Garden_Corridor_Sheds` — 西北花园、5 座白车棚、`┌` 玻璃连廊与宿舍外连廊俯瞰（`1600×900` 已按新版树木重渲染）
4. `Cam_04_ClockTower_SouthStairs` — 南轴看钟楼（`腾飞的一中`）、两栋南教学楼南二楼楼梯与报告厅（`1600×900` 已出图）
5. `Cam_05_SouthGate_Plaza` — 南大门弧形拱廊、花坛与校名墙正面（QA 图已过）
6. `Cam_06_SiyuanLake_Mural_HillPavilion` — 思源湖望湖心岛方亭、南山北坡刻字壁画与东南山顶凉亭（`1600×900` 已出图，另附 `SiyuanLake_Photoreal_Cam06` 与 `Waterfront` 写实预览）
7. `Cam_07_Dorms_OuterCorridor` — 宿舍外侧一层连廊与蓝顶细节（QA 图已过）
8. `Cam_08_Stadium_Museum` — 操场、10 跨白色看台、3 旗杆台、6 篮球场与元中都博物馆（QA 图已过）
9. `Cam_09_ReportHall_Zhuoxing` — 学术报告厅双 V 楼梯与卓行楼木格栅扇形牌（QA 图已过）
10. `Cam_10_Canteen_Portrait` — 东北食堂南门廊与“文明用餐”横幅（QA 图已过）
11. `Cam_11_Observatory_Portrait` — 天文台观测塔、银色穹顶与北台阶（QA 图已过）
12. `Cam_12_East_ClockTower` — 钟楼东立面（`卓越的一中`）与教学楼群（QA 图已过）

---

## 四、下一对话（投喂航拍图后）建议优先核对与精修清单

收到用户的航拍实景照片后，建议新对话的 Agent 按以下优先级逐项对图校准：
1. **核实钟楼东面大字**：确认现实中钟楼东立面 5 个竖排大字具体内容，直接在 `blender/config.py` 修改 `CLOCK_TOWER_INSCRIPTIONS['east']` 后重跑贴图与组装脚本即可自动更新。
2. **校准整体建筑平面尺度与间距**：对照正射/高空斜拍航拍，微调教学楼、实验楼、报告厅、卓行楼、4 栋宿舍、食堂与体育馆的长宽高比例与楼间距，检查各建筑屋顶细节（设备机房、空调外机位、女儿墙收边、老虎窗造型、食堂光伏/太阳能集热器排列密度）。
3. **精修西门、南门及西北区细节**：对照航拍精细化西大门通道宽度与门房窗格；复核南大门拱廊弧度、翼墙角度、花坛形状与入口广场铺装纹样；核对西北花园弯道曲率、`┌` 形玻璃连廊起止点与 5 座白色电动车棚尺寸。
4. **精修思源湖、南山地形与两座凉亭**：按航拍真实岸线优化 `SIYUAN_LAKE_PTS` 与湖心岛方位/桥型；精修南山等高线及东南山顶凉亭位置与形态、南山北坡刻字壁画内容/配色与岩石驳岸过渡。
5. **精修体育区与周边环境**：对比航拍校准西看台两端弧形台阶、跑道外侧附属设施、篮球场围网与灯光、校园围栏门岗、南山路/中都大街路面标线与树种分布，进一步打磨真实度；最后统一渲染全部 12 视角 `1600×900` Cycles 成品图。

---

## 五、电脑端打开指南、重建命令与环境避坑事项

### 5.1 如何在自己电脑上打开与实时渲染
- **方式 A（推荐，支持自由调光照与材质）：Blender 4.0+**
  - 直接双击或用 Blender 打开 `zhangbei_yizhong_summer.blend`（全部 51 张贴图已内嵌，可自由移动文件位置）。
  - 在右上角切换视口着色至 **Material Preview** 或 **Rendered（切换至 EEVEE 即可实时流畅漫游）**。
  - 在大纲视图选中 `Summer_Sun` 或修改世界环境中的 Nishita Sky（太阳高度/方位角），即可在电脑上**实时呈现盛夏清晨、正午、傍晚乃至其他季节感的光影效果**。
- **方式 B（快速看 3D）：Windows 3D 查看器 / macOS / 在线 glTF 查看器**
  - 双击打开 `zhangbei_yizhong_summer.glb`，支持鼠标旋转缩放与 12 个预设相机视角切换。
- **方式 C（接入工程渲染器）：D5 渲染器 / Unreal Engine / Unity / 3ds Max**
  - 直接导入 `zhangbei_yizhong_summer.fbx`（已设置 `path_mode='COPY'` 与 `embed_textures=True`）。

### 5.2 云端沙盒一键重建与渲染命令
若在新对话启动时系统未预装 Blender/Pillow，先检查并安装（已在当前容器预装过）：
```bash
sudo apt-get update && sudo apt-get install -y blender python3-pil python3-numpy
```
重新生成贴图 + 构建场景与导出（约 3.5 分钟）：
```bash
/usr/bin/python3 /home/antigravity/hysquib/3dschool/blender/generate_textures.py
blender --background --python-exit-code 1 --python /home/antigravity/hysquib/3dschool/blender/build_campus.py
```
渲染视图：
```bash
# 快速质检 800x450 @ 16 samples（建议按 6 个一批跑）
blender --background --python-exit-code 1 /home/antigravity/hysquib/3dschool/output/zhangbei_yizhong_summer.blend --python /home/antigravity/hysquib/3dschool/blender/render_views.py -- --qa --cams Cam_01 Cam_02 Cam_03 Cam_04 Cam_05 Cam_06

# 全高清成图 1600x900 @ 48 samples
blender --background --python-exit-code 1 /home/antigravity/hysquib/3dschool/output/zhangbei_yizhong_summer.blend --python /home/antigravity/hysquib/3dschool/blender/render_views.py -- --final --cams Cam_01
```

### 5.3 关键环境避坑清单（下一 Agent 必读）
1. **Ubuntu 24.04 官方源 Blender 4.0.2 限制**：
   - 未打包 OpenImageDenoise (`OPENIMAGEDENOISE` 枚举为空)，也未带 `libextern_draco.so`。`build_campus.py` 与 `render_views.py` 已安全查询 `denoiser.enum_items` 并关闭 glTF Draco 压缩，**切勿强行启用 OIDN 或 `export_draco_mesh_compression_enable=True`**，否则会直接报错退出。
2. **后台任务 600 秒硬超时与并行 CPU 争抢**：
   - 单张 `1600×900 @ 48 samples` Cycles CPU 渲染约需 **210–360 秒**（例如实测 `Cam_01`: 266.5s、`Cam_02`: 239.7s、`Cam_03`: 358.6s、`Cam_04`: 345.3s）。
   - **禁止**在一次命令中连渲 4 张高清图（必超 600s 被强杀），也**禁止同时并发启动 2 个 Cycles 渲染进程**（争抢 CPU 核导致双双超时）。高耗时单图务必使用 `--cams Cam_XX` **逐张顺序渲染**。
3. **Cycles 共面黑块（Z-fighting）铁律**：
   - 两个实体若在相同坐标系面上共面（哪怕只是端头横梁与柱面贴齐），Cycles 会渲染成纯黑噪点块。新增道路、广场、花坛、挑檐与框架交接处务必预留 `0.005–0.04 m` 错层或将横梁/边框内缩在主柱之内。
4. **中文与字库路径**：
   - `generate_textures.py` 依赖系统安装的中文字体 `/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc` 与 `NotoSansCJK-Bold.ttc`。
5. **GitHub 大文件交付方式（重要）**：
   - 当前云端环境中 `uploads.github.com`（用于 Release 二进制附件上传）未注入凭据交换，直接携带文件调用 `gh release create` 会报 `HTTP 401: Bad credentials`；同时 `attach_project_resource` 存在单文件 `8 MB`（`8,388,608 bytes`）上限。
   - 而 `github.com`（`git push`）与 `api.github.com`（纯 API 发布 Release）均正常授权。因此对于 `< 50 MB` 的成品 `.blend`/`.glb`/`.fbx` 与图集包，**标准做法是将文件推送至独立孤儿分支（如 `models-v2.0`）提供永久 raw 直链，并用不带二进制附件参数的 `gh release create` 在 Release 说明中汇总一键下载链接**。
