"""
Shared configuration, coordinates, materials palette, and terrain elevation
for 张北县第一中学 (新校区) Summer High-Detail 3D Model.

Blender Coordinate System (Z-Up, Right-Handed, Meters):
  Origin (0, 0, 0) = Center of Clock Tower (钟楼塔)
  +X = East, -X = West
  +Y = North, -Y = South
  +Z = Up
"""
import math

CAMPUS_INFO = {
    'name': '张北县第一中学',
    'short_name': '张北一中',
    'season': 'Summer (盛夏)',
    'area_mu': 305,
    'coordinates': (41.1346, 114.7327),
}

# Clock Tower 3-face vertical inscriptions (top to bottom)
# East face uses '卓越的一中' by default and can be edited directly here.
CLOCK_TOWER_INSCRIPTIONS = {
    'south': ['腾', '飞', '的', '一', '中'],
    'west': ['开', '拓', '的', '一', '中'],
    'east': ['卓', '越', '的', '一', '中'],
}

# Clockwise Campus Polygon in Blender (X, Y) meters
CAMPUS_POLYGON = [
    (-228.0, 183.0),   # NW: 中都大街 × 兴石路
    (390.0, 186.0),    # NE: 察哈尔大街 × 兴石路
    (408.0, -63.0),    # SE: 察哈尔大街 × 南山路
    (210.0, -114.0),   # S-East bend along 南山路
    (45.0, -152.0),    # S-Central East
    (-50.0, -154.0),   # S-Central West
    (-208.0, -159.0),  # SW: 中都大街 × 南山路
]

# Siyuan Lake boundary control points in Blender (X, Y) meters
# Carefully shaped to leave Southern Hill & North-Slope Mural bay on south bank
SIYUAN_LAKE_PTS = [
    (122.0, 22.0),
    (135.0, 38.0),
    (158.0, 43.0),
    (180.0, 45.0),
    (197.0, 31.0),
    (198.0, 8.0),
    (188.0, -10.0),
    (183.0, -25.0),
    (162.0, -28.0),
    (140.0, -23.0),
    (127.0, -10.0),
    (122.0, 4.0),
]
SIYUAN_LAKE_CENTER = (160.0, 8.0)

# SE Hilltop Pavilion summit coordinates (X, Y)
SE_PAVILION_POS = (210.0, -48.0)

# Building exclusion AABBs [minX, maxX, minY, maxY] in Blender coordinates
BUILDING_EXCLUSION_RECTS = [
    # Clock tower & central plaza
    (-14, 14, -14, 14),
    # Report hall
    (-14, 18, 18, 60),
    # 4 Teaching buildings + south staircases
    (-94, -15, 20, 48),
    (-94, -15, -47, -12),
    (18, 96, 20, 48),
    (18, 96, -47, -12),
    # Observatory Lab (SW) + north tower/stairs
    (-190, -106, -54, -14),
    # North-Central Complex (卓行楼)
    (-46, 48, 100, 166),
    # 4 Dormitories + outer connecting corridors
    (-130, -48, 86, 168),
    (48, 134, 86, 168),
    # NW Logistics & 5 E-bike sheds
    (-208, -126, 66, 164),
    # NE Canteen & Gym
    (148, 230, 76, 164),
    # West Gate & Lawn Monument + Canal
    (-234, -170, -26, 30),
    (-170, -46, -6, 10),
    # L-Shaped Glass Corridor & NW Garden plaza center
    (-144, -110, 12, 46),
    (-176, -152, 26, 50),
    # South Gate Plaza & Medallion
    (-52, 54, -164, -56),
    # SW Formal Garden & Parking
    (-120, -50, -146, -76),
    (-212, -128, -144, -72),
    # Siyuan Lake & Mural Cove
    (112, 206, -48, 52),
    # SE Hilltop Pavilion summit
    (200, 220, -58, -38),
    # Stadium track, grandstand, practice turf
    (258, 404, -76, 138),
    # NE 6 Basketball Courts
    (266, 382, 126, 176),
    # SE 2 Sports Courts
    (152, 230, -128, -82),
]

# Internal roads [minX, maxX, minY, maxY] kept clear of trees
ROAD_EXCLUSION_RECTS = [
    (-222, 392, 58, 74),     # Main E-W dividing avenue
    (-113, -96, -72, 178),   # N-S west internal road
    (-218, -203, -148, 176), # West perimeter internal road
    (-218, 394, 168, 179),   # North perimeter internal road
    (241, 257, -90, 172),    # East-central N-S road west of stadium
    (-196, 20, -9, 13),      # West-East ceremonial promenade
    (-16, 16, -148, 106),    # South-North ceremonial axis
]


def _smoothstep(edge0, edge1, x):
    t = max(0.0, min(1.0, (x - edge0) / (edge1 - edge0)))
    return t * t * (3.0 - 2.0 * t)


def _bump(x, y, cx, cy, rx, ry, height, plateau_r=0.0):
    d = math.hypot((x - cx) / rx, (y - cy) / ry)
    if d >= 1.0:
        return 0.0
    if plateau_r > 0.0:
        pr = plateau_r / max(rx, ry)
        if d <= pr:
            return height
        t = 1.0 - (d - pr) / (1.0 - pr)
    else:
        t = 1.0 - d
    return height * (t * t * (3.0 - 2.0 * t))


def _dist_to_lake_core(x, y):
    """Approximate signed distance outside the lake water + shoreline curb."""
    # Sample polygon distance roughly
    pts = SIYUAN_LAKE_PTS
    min_d2 = 1e9
    inside = False
    n = len(pts)
    j = n - 1
    for i in range(n):
        xi, yi = pts[i]
        xj, yj = pts[j]
        if ((yi > y) != (yj > y)) and (x < (xj - xi) * (y - yi) / ((yj - yi) or 1e-9) + xi):
            inside = not inside
        vx, vy = xj - xi, yj - yi
        l2 = vx * vx + vy * vy
        t = max(0.0, min(1.0, ((x - xi) * vx + (y - yi) * vy) / (l2 or 1e-9)))
        dx = x - (xi + t * vx)
        dy = y - (yi + t * vy)
        d2 = dx * dx + dy * dy
        if d2 < min_d2:
            min_d2 = d2
        j = i
    d = math.sqrt(min_d2)
    return -d if inside else d


def get_terrain_height(x, y):
    """
    Continuous summer terrain elevation for 展望山 wrapping SOUTH and EAST
    of Siyuan Lake (思源湖):
      - Southern wooded ridge (X in [118..224], Y in [-82..-31]): 8.5-10.2 m high
        with a smooth north-facing slope for the calligraphy/gold relief mural.
      - SE Summit (+210, -48): plateaued summit at Z = 11.5 m for the SE Hilltop Pavilion.
      - Eastern wooded ridge (X in [200..239], Y in [-40..+36]): 6.0-8.6 m high.
    Strictly returns 0.0 inside Siyuan Lake, roads, and SE courts.
    """
    # Quick bounding box check for the hill zone
    if x < 108.0 or x > 246.0 or y < -92.0 or y > 54.0:
        return 0.0

    # Lake water & immediate curb mask (stay 0 inside water + 1.8m rim)
    lake_d = _dist_to_lake_core(x, y)
    if lake_d <= 2.2:
        return 0.0
    shore_mask = _smoothstep(2.2, 6.0, lake_d)

    # Mask away from surrounding roads & SE courts & E-W avenue
    east_road_mask = _smoothstep(243.0, 232.0, x)
    south_courts_mask = _smoothstep(-88.0, -72.0, y)
    north_avenue_mask = _smoothstep(54.0, 40.0, y)
    west_teaching_mask = _smoothstep(110.0, 124.0, x)

    # 1. Main SE Summit plateau for the Hexagonal Hilltop Pavilion (+210, -48)
    h_se_peak = _bump(x, y, 210.0, -48.0, 28.0, 28.0, 11.5, plateau_r=5.8)

    # 2. Southern Hill ridge south of Siyuan Lake (north slope faces Siyuan Lake)
    h_south_west = _bump(x, y, 148.0, -56.0, 32.0, 24.0, 8.8)
    h_south_mid = _bump(x, y, 178.0, -54.0, 32.0, 24.0, 9.6)

    # 3. Eastern Hill ridge east of Siyuan Lake
    h_east_mid = _bump(x, y, 218.0, -12.0, 22.0, 30.0, 8.2)
    h_east_north = _bump(x, y, 222.0, 18.0, 19.0, 24.0, 5.8)

    raw_h = max(h_se_peak, h_south_west, h_south_mid, h_east_mid, h_east_north)

    # Preserve exact 11.5 m plateau around the SE pavilion center so it never tilts
    d_pav = math.hypot(x - SE_PAVILION_POS[0], y - SE_PAVILION_POS[1])
    if d_pav <= 5.5:
        return 11.5

    # Gentle natural surface undulation on mid-slopes (smoothly fades near plateau and edges)
    pav_blend = _smoothstep(5.5, 11.0, d_pav)
    noise = (math.sin(x * 0.14) * math.cos(y * 0.13) * 0.35 +
             math.sin((x + y) * 0.27) * 0.16) * pav_blend * min(1.0, raw_h / 4.0)

    final_h = max(0.0, raw_h + noise) * shore_mask * east_road_mask * south_courts_mask * north_avenue_mask * west_teaching_mask
    return final_h


def point_in_rect_list(x, y, rects, pad=0.0):
    for x0, x1, y0, y1 in rects:
        if (x0 - pad) <= x <= (x1 + pad) and (y0 - pad) <= y <= (y1 + pad):
            return True
    return False


def point_in_campus(x, y, inset=2.0):
    pts = CAMPUS_POLYGON
    inside = False
    n = len(pts)
    j = n - 1
    for i in range(n):
        xi, yi = pts[i]
        xj, yj = pts[j]
        if ((yi > y) != (yj > y)) and (x < (xj - xi) * (y - yi) / ((yj - yi) or 1e-9) + xi):
            inside = not inside
        j = i
    if not inside:
        return False
    if inset <= 0:
        return True
    for i in range(n):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % n]
        vx, vy = x2 - x1, y2 - y1
        l = math.hypot(vx, vy) or 1.0
        dist = abs((x - x1) * vy - (y - y1) * vx) / l
        if dist < inset:
            return False
    return True
