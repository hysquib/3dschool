// Ground-truth coordinate system for 张北县第一中学 (张北一中新校区)
// Origin (0, 0) = Center of Clock / Bell Tower (钟楼塔)
// +X = Campus East, -X = Campus West, -Z = Campus North, +Z = Campus South, +Y = Up (meters)

export const CAMPUS_INFO = {
  name: '张北县第一中学',
  shortName: '张北一中',
  subtitle: '河北省张家口市张北县 · 305亩 · 卫星实景三维模型',
  motto: '团结 严谨 求实 创新',
  coordinates: '41.1346° N, 114.7327° E',
};

// Clockwise campus fence boundary in (x, z) meters
export const CAMPUS_POLYGON = [
  [-228, -183], // NW: 中都大街 × 兴石路
  [390, -186],  // NE: 察哈尔大街 × 兴石路
  [408, 63],    // SE: 察哈尔大街 × 南山路
  [210, 114],   // S-East bend along 南山路
  [45, 152],    // S-Central East along 南山路
  [-50, 154],   // S-Central West along 南山路
  [-208, 159],  // SW: 中都大街 × 南山路
];

// Exclusion zones (AARects [minX, maxX, minZ, maxZ]) used by vegetation placer to avoid any overlaps
export const BUILDING_EXCLUSION_RECTS = [
  // Clock tower & central plaza axis
  [-12, 12, -12, 12],
  // Central pavilion
  [-13, 17, -60, -21],
  // 4 Teaching buildings
  [-92, -16, -48, -20],
  [-92, -16, 12, 40],
  [19, 95, -48, -20],
  [19, 95, 12, 40],
  // Observatory Lab (SW)
  [-190, -106, 22, 54],
  // North-Central Complex
  [-44, 48, -166, -102],
  // 4 Dormitories
  [-127, -49, -168, -142],
  [-127, -49, -113, -87],
  [52, 130, -168, -142],
  [52, 130, -113, -87],
  // NW Logistics & 5 Sheds
  [-202, -126, -164, -134],
  [-208, -126, -130, -68],
  // NE Canteen & Gym
  [152, 226, -164, -124],
  [149, 228, -116, -77],
  // West Gate & Lawn Monument
  [-234, -172, -30, 26],
  // West Sculpture Plaza
  [-150, -116, -40, -8],
  // South Gate Plaza & Medallion
  [-52, 54, 58, 162],
  // SW Formal Garden & Parking
  [-120, -50, 76, 146],
  [-212, -128, 72, 144],
  // Siyuan Lake area
  [105, 214, -60, 44],
  // Stadium track, grandstand, practice turf
  [258, 400, -138, 76],
  // NE 6 Basketball Courts
  [266, 382, -176, -126],
  // SE 2 Sports Courts
  [154, 228, 84, 126],
];

// Internal road strips [minX, maxX, minZ, maxZ] kept clear of trees
export const ROAD_EXCLUSION_RECTS = [
  [-222, 392, -74, -58], // Main E-W dividing avenue
  [-113, -96, -178, 72], // N-S west internal road
  [-218, -204, -176, 148], // West perimeter internal road
  [-218, 394, -179, -168], // North perimeter internal road
  [242, 256, -172, 88], // East-central N-S road west of stadium
  [-195, 20, -12, 8], // West-East ceremonial promenade
  [-16, 16, -104, 148], // South-North ceremonial axis
];

export const BUILDINGS = [
  {
    id: 'clock_tower',
    name: '钟楼塔',
    zone: '校园中轴核心',
    floors: '7层塔身 + 钟亭（总高约 34 m）',
    specs: '7.2 m × 7.2 m · 校园精神地标',
    description:
      '矗立于东西迎宾轴与南北礼仪轴交汇处。深灰四角框架配白色层间腰线、砖红百叶立面与“腾飞的一中”竖向题字，顶部三层出挑白檐托起四柱敞亭与古铜大钟。',
    position: [0, 0],
    labelAnchor: { x: 0, y: 36, z: 0 },
    cameraFocus: { pos: [-14, 14, 46], target: [0, 15, 0] },
  },
  {
    id: 'west_gate',
    name: '西大门（中都大街主入口）',
    zone: '西侧礼仪门户',
    floors: '对称门卫楼 2层（高 6.8 m）',
    specs: '中都大街东侧 · 迎宾绿岛 + 校训照壁',
    description:
      '面向中都大街的主入口景观：门前椭圆形绿地坐落“张北县第一中学”汉白玉石碑，两侧米白石材悬挑L形门楼对称展开，门内矗立“团结 严谨 求实 创新”校训照壁并直通钟楼。',
    position: [-198, -2],
    labelAnchor: { x: -198, y: 8.5, z: -18 },
    cameraFocus: { pos: [-262, 13.5, -2], target: [-140, 4.5, -2] },
  },
  {
    id: 'south_gate',
    name: '南大门（南山路礼仪广场）',
    zone: '南侧礼仪门户',
    floors: '半圆形入口广场 · 18 m 国旗杆',
    specs: '南山路北侧 · 86 m × 38 m 广场',
    description:
      '位于南山路北侧的半圆形礼仪入口广场，内接同心圆石雕地徽广场、迎风飘扬的国旗杆及南北中轴大道，遥望钟楼与图书艺术综合楼。',
    position: [0, 142],
    labelAnchor: { x: 0, y: 12, z: 142 },
    cameraFocus: { pos: [0, 15, 190], target: [0, 12, 20] },
  },
  {
    id: 'observatory_lab',
    name: '办公实验楼（天文观测台）',
    zone: '西南教学科研区',
    floors: '5层主体 + 顶部银色测地线天文穹顶',
    specs: '76 m × 21 m · 塔楼高约 30 m',
    description:
      '位于西大门南侧的五层综合实验办公楼，白墙、深灰立柱与暖金黄腰线呼应校园统一书院风貌，北侧挑出深灰玻璃塔楼，顶端设有标志性银灰金属网壳天文观测球体。',
    position: [-148, 38],
    labelAnchor: { x: -148, y: 34, z: 30 },
    cameraFocus: { pos: [-196, 22, -26], target: [-148, 17, 34] },
  },
  {
    id: 'teaching_sw',
    name: '崇慧楼（南西教学楼）',
    zone: '核心教学区（2×2组团）',
    floors: '5层坡屋顶教学楼（高约 22.2 m）',
    specs: '68 m × 20 m · 每坡 5 座老虎窗',
    description:
      '校园核心教学区四栋对称五层教学楼之一，门廊悬“崇慧楼”红字匾额。白墙灰柱配暖黄横带，深灰坡顶点缀白边三角老虎窗，东端设通高暗色玻璃幕墙与室外大台阶。',
    position: [-54, 26],
    labelAnchor: { x: -54, y: 24, z: 26 },
    cameraFocus: { pos: [-85, 22, 72], target: [-54, 10, 26] },
  },
  {
    id: 'teaching_nw',
    name: '北西教学楼',
    zone: '核心教学区（2×2组团）',
    floors: '5层坡屋顶教学楼（高约 22.2 m）',
    specs: '68 m × 20 m · 每坡 5 座老虎窗',
    description:
      '位于钟楼西北侧的五层教学楼，与其余三栋教学楼共同围合出秩序井然的十字形书院庭院。',
    position: [-54, -34],
    labelAnchor: { x: -54, y: 24, z: -34 },
    cameraFocus: { pos: [-102, 24, -4], target: [-54, 10, -34] },
  },
  {
    id: 'teaching_ne',
    name: '北东教学楼',
    zone: '核心教学区（2×2组团）',
    floors: '5层坡屋顶教学楼（高约 22.2 m）',
    specs: '68 m × 20 m · 每坡 5 座老虎窗',
    description:
      '位于钟楼东北侧的五层教学楼，东望思源湖湿地园林，建筑风貌与西侧教学楼群严整对称。',
    position: [57, -34],
    labelAnchor: { x: 57, y: 24, z: -34 },
    cameraFocus: { pos: [108, 24, -4], target: [57, 10, -34] },
  },
  {
    id: 'teaching_se',
    name: '南东教学楼',
    zone: '核心教学区（2×2组团）',
    floors: '5层坡屋顶教学楼（高约 22.2 m）',
    specs: '68 m × 20 m · 每坡 5 座老虎窗',
    description:
      '位于钟楼东南侧的五层教学楼，紧邻思源湖畔与南大门礼仪广场，窗景开阔。',
    position: [57, 26],
    labelAnchor: { x: 57, y: 24, z: 26 },
    cameraFocus: { pos: [105, 22, 68], target: [57, 10, 26] },
  },
  {
    id: 'central_pavilion',
    name: '学术报告厅',
    zone: '核心教学区中轴',
    floors: '2层天蓝四坡顶建筑（高约 11 m）',
    specs: '22 m × 34 m · 钟楼北侧连廊大厅',
    description:
      '坐落于东西两排教学楼北翼之间、紧邻钟楼北侧，采用天蓝色四坡屋顶与白色挑檐，承担集会与学术讲座功能。',
    position: [2, -40],
    labelAnchor: { x: 2, y: 15, z: -40 },
    cameraFocus: { pos: [-30, 18, -62], target: [2, 6, -40] },
  },
  {
    id: 'north_complex',
    name: '图书艺术综合楼（卓行楼）',
    zone: '行政与图书艺术中心',
    floors: '4层U形对称合院建筑（高约 19.5 m）',
    specs: '82 m × 54 m · 天蓝双山墙坡屋顶',
    description:
      '位于校园南北中轴北端核心，呈庄重的双翼对称合院布局：两侧天蓝坡顶山墙翼楼夹拥中间通高玻璃门厅、三角门廊及木栅“卓行楼”匾额。',
    position: [2, -134],
    labelAnchor: { x: 2, y: 23, z: -134 },
    cameraFocus: { pos: [2, 22, -78], target: [2, 9, -134] },
  },
  {
    id: 'dorm_nw1',
    name: '学生宿舍 1号楼（西北北）',
    zone: '北区学生生活区',
    floors: '5层天蓝坡屋顶公寓（高约 21.3 m）',
    specs: '70 m × 18 m · 蓝顶书院公寓',
    description:
      '北区四栋学生公寓之一，采用校园统一的素白与深灰立面配以明快的天蓝色坡屋顶，阳光充足、采光通风良好。',
    position: [-88, -155],
    labelAnchor: { x: -88, y: 23, z: -155 },
    cameraFocus: { pos: [-135, 34, -195], target: [-88, 10, -130] },
  },
  {
    id: 'dorm_nw2',
    name: '学生宿舍 2号楼（西北南）',
    zone: '北区学生生活区',
    floors: '5层天蓝坡屋顶公寓（高约 21.3 m）',
    specs: '70 m × 18 m · 蓝顶书院公寓',
    description:
      '西北组团南侧学生宿舍楼，与1号楼平行排列，南临东西向生活分隔主干道，步行直达教学区。',
    position: [-88, -100],
    labelAnchor: { x: -88, y: 23, z: -100 },
    cameraFocus: { pos: [-140, 26, -72], target: [-88, 10, -100] },
  },
  {
    id: 'dorm_ne1',
    name: '学生宿舍 3号楼（东北北）',
    zone: '北区学生生活区',
    floors: '5层天蓝坡屋顶公寓（高约 21.3 m）',
    specs: '70 m × 18 m · 蓝顶书院公寓',
    description:
      '东北组团北侧学生宿舍楼，邻近学生餐厅与东北篮球场区，蓝白坡顶在坝上蓝天下格外醒目。',
    position: [91, -155],
    labelAnchor: { x: 91, y: 23, z: -155 },
    cameraFocus: { pos: [140, 34, -195], target: [91, 10, -130] },
  },
  {
    id: 'dorm_ne2',
    name: '学生宿舍 4号楼（东北南）',
    zone: '北区学生生活区',
    floors: '5层天蓝坡屋顶公寓（高约 21.3 m）',
    specs: '70 m × 18 m · 蓝顶书院公寓',
    description:
      '东北组团南侧学生宿舍楼，紧邻体育馆与思源湖景观区，形成安静舒适的住宿庭院。',
    position: [91, -100],
    labelAnchor: { x: 91, y: 23, z: -100 },
    cameraFocus: { pos: [145, 26, -72], target: [91, 10, -100] },
  },
  {
    id: 'ne_canteen',
    name: '学生餐厅（餐饮洗浴中心）',
    zone: '东北生活后勤区',
    floors: '3层阶梯式综合食堂（高约 12 m）',
    specs: '66 m × 30 m · 屋顶太阳能集热阵列',
    description:
      '位于宿舍区东侧、篮球场西北侧的综合学生食堂，建筑呈阶梯L形体量，屋面整齐排布多列白色太阳能热水集热板。',
    position: [189, -144],
    labelAnchor: { x: 189, y: 16, z: -144 },
    cameraFocus: { pos: [248, 30, -182], target: [189, 7, -140] },
  },
  {
    id: 'ne_gym',
    name: '体育馆 · 大礼堂',
    zone: '东北文体区',
    floors: '大跨度高空间场馆（高约 15 m）',
    specs: '70 m × 30 m · 紧邻田径场与思源湖',
    description:
      '位于餐厅南侧、运动场西看台西北方的室内体育馆与礼堂综合体，深灰拱顶大跨主体配以东侧附楼。',
    position: [188, -96],
    labelAnchor: { x: 188, y: 18, z: -96 },
    cameraFocus: { pos: [245, 28, -62], target: [188, 8, -96] },
  },
  {
    id: 'nw_logistics',
    name: '后勤服务楼与学生车棚',
    zone: '西北后勤服务区',
    floors: '3层后勤楼 + 5排曲顶白色车棚',
    specs: '占地约 75 m × 90 m · 邻兴石路',
    description:
      '西北角后勤保障与停车服务区，包含北侧三层后勤服务楼、沥青停车坪以及南侧五排整齐的半透明白色拱顶非机动车棚。',
    position: [-166, -120],
    labelAnchor: { x: -166, y: 16, z: -138 },
    cameraFocus: { pos: [-225, 36, -150], target: [-166, 6, -118] },
  },
  {
    id: 'siyuan_lake',
    name: '思源湖 · 湖心亭',
    zone: '东南园林景观区',
    floors: '重檐六角中式湖心亭 + 拱桥',
    specs: '86 m × 84 m 生态湿地湖面',
    description:
      '校园东侧标志性园林景观：自然曲岸人工湖环抱湖心石岛，西北侧以拱桥连通岸边砖砌环湖步道，岛上矗立六柱红柱灰瓦重檐中式凉亭，垂柳与松柏映水成趣。',
    position: [159, -8],
    labelAnchor: { x: 158, y: 13, z: -25 },
    cameraFocus: { pos: [96, 18, 52], target: [160, 4, -18] },
  },
  {
    id: 'stadium',
    name: '400米标准田径场 · 膜结构看台',
    zone: '东侧体育运动区',
    floors: '十跨白色张拉膜拱顶看台',
    specs: '400m红塑跑道 + 足球场 + 蓝白阶梯坐席',
    description:
      '校园东翼核心运动区：南北向标准8道砖红塑胶跑道环抱双色人造草坪足球场，西侧建有十跨标志性白色张拉膜拱形雨棚看台，南端另设矩形草坪训练副场。',
    position: [320, -40],
    labelAnchor: { x: 315, y: 18, z: -40 },
    cameraFocus: { pos: [210, 68, 102], target: [322, 2, -42] },
  },
  {
    id: 'glass_corridor',
    name: '西大门玻璃长廊',
    zone: '西侧景观游廊',
    floors: '通透钢架玻璃阳光长廊（长 54 m）',
    specs: '西大门内北侧 · 可步行穿行',
    description:
      '位于西大门进入后的左侧（北侧）林荫旁，采用深灰钢结构框架、通透反光玻璃幕墙与人字形采光玻璃顶，内置休憩木椅与夜景灯带，切换角色漫游可直接步入长廊穿行。',
    position: [-145, -18],
    labelAnchor: { x: -145, y: 8.5, z: -18 },
    cameraFocus: { pos: [-184, 7.5, -6], target: [-138, 3.2, -18] },
  },
  {
    id: 'siyuan_hill',
    name: '思源湖畔山丘',
    zone: '东南园林景观区',
    floors: '生态假山观景丘（高约 9.2 m）',
    specs: '思源湖东岸 · 景石叠翠 + 登顶石阶',
    description:
      '紧邻思源湖东侧的园林假山土丘，坡面点缀自然花岗岩景石与常青松柏，沿西坡石阶拾级而上可达山顶观景平台，俯瞰湖心亭与校园东翼全景。',
    position: [216, 16],
    labelAnchor: { x: 216, y: 13.5, z: 16 },
    cameraFocus: { pos: [162, 16, 56], target: [214, 5.5, 14] },
  },
  {
    id: 'ne_basketball',
    name: '东北室外篮球场区（6片）',
    zone: '东北体育运动区',
    floors: '6片标准蓝绿/红褐丙烯酸球场',
    specs: '105 m × 41 m · 围网球场组团',
    description:
      '位于田径场北侧、东北门角内侧的六片并排标准室外篮球场，采用青绿场地与砖红三秒区配色，配备12副钢化玻璃篮球架与墨绿围网。',
    position: [323, -151],
    labelAnchor: { x: 323, y: 10, z: -151 },
    cameraFocus: { pos: [262, 34, -195], target: [323, 2, -151] },
  },
];

export const CAMERA_PRESETS = [
  {
    id: 'overview',
    label: '全景鸟瞰',
    pos: [-230, 210, 295],
    target: [55, 0, -25],
  },
  {
    id: 'west_gate',
    label: '西大门实景',
    pos: [-262, 13.5, -2],
    target: [-140, 4.5, -2],
  },
  {
    id: 'glass_corridor',
    label: '玻璃长廊',
    pos: [-184, 7.5, -6],
    target: [-138, 3.2, -18],
  },
  {
    id: 'south_gate',
    label: '南大门中轴',
    pos: [0, 14, 185],
    target: [0, 12, -10],
  },
  {
    id: 'clock_tower',
    label: '钟楼广场',
    pos: [-14, 14, 46],
    target: [0, 15, 0],
  },
  {
    id: 'siyuan_lake',
    label: '思源湖与山丘',
    pos: [108, 22, 68],
    target: [182, 5, -2],
  },
  {
    id: 'stadium',
    label: '田径操场',
    pos: [215, 72, 105],
    target: [322, 2, -45],
  },
  {
    id: 'dormitories',
    label: '宿舍生活区',
    pos: [-145, 58, -230],
    target: [25, 8, -118],
  },
  {
    id: 'observatory',
    label: '天文观测台',
    pos: [-194, 21, -24],
    target: [-148, 17, 34],
  },
];
