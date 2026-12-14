#!/usr/bin/env python3
"""
Generate crisp high-resolution PBR textures, signage plaques, athletic court maps,
and the Southern Hill north-slope calligraphy/gold-relief mural for 张北县第一中学.
Run with /usr/bin/python3 (uses Pillow + NumPy + system Noto CJK fonts).
"""
import math
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'textures')
SERIF_FONT = '/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc'
SANS_FONT = '/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc'
os.makedirs(OUT_DIR, exist_ok=True)


def font(path, size):
    return ImageFont.truetype(path, size)


def save_img(img, name):
    p = os.path.join(OUT_DIR, name)
    img.save(p, 'PNG', optimize=True)
    return p


def add_noise_rgb(arr, amp=6, seed=1):
    rng = np.random.default_rng(seed)
    n = rng.integers(-amp, amp + 1, size=(arr.shape[0], arr.shape[1], 1), dtype=np.int16)
    out = np.clip(arr.astype(np.int16) + n, 0, 255).astype(np.uint8)
    return out


def make_tiled_noise(h, w, scale=8, seed=10):
    rng = np.random.default_rng(seed)
    small = rng.uniform(0.0, 1.0, (max(4, h // scale), max(4, w // scale))).astype(np.float32)
    img = Image.fromarray((small * 255).astype(np.uint8)).resize((w, h), Image.Resampling.BICUBIC)
    return np.asarray(img, dtype=np.float32) / 255.0


def generate_hill_mural():
    """
    4096x1024 panoramic mural matching IMG_20250822_143250.jpg / hill_mural_zoom.png:
      - Left golden sandstone tablet: vertical classical brush columns of 《劝学》
      - Center dark terracotta-brown stone tablet: gold relief auspicious clouds, sun, stars, cranes, arcs
      - Right golden sandstone tablet: vertical classical inspiring verse
      - Dark terracotta rustic stone border frame around perimeter
    """
    W, H = 4096, 1024
    # Base noise
    grain = make_tiled_noise(H, W, scale=6, seed=101)
    fine = make_tiled_noise(H, W, scale=2, seed=102)

    albedo = np.zeros((H, W, 3), dtype=np.float32)
    # Center / frame rustic dark reddish-brown stone
    albedo[..., 0] = 96 + grain * 32 + fine * 10
    albedo[..., 1] = 54 + grain * 18 + fine * 6
    albedo[..., 2] = 44 + grain * 14 + fine * 5

    # Ashlar horizontal & vertical stone joint lines across entire mural
    for y in range(0, H, 64):
        albedo[max(0, y - 2):min(H, y + 2), :, :] *= 0.68
    for row_idx, y in enumerate(range(0, H, 64)):
        offset = (row_idx % 2) * 90
        for x in range(offset, W, 180):
            albedo[y:min(H, y + 64), max(0, x - 2):min(W, x + 2), :] *= 0.72

    img = Image.fromarray(np.clip(albedo, 0, 255).astype(np.uint8), 'RGB')
    bump = Image.new('L', (W, H), 120)
    metal = Image.new('L', (W, H), 15)

    draw = ImageDraw.Draw(img)
    bdraw = ImageDraw.Draw(bump)
    mdraw = ImageDraw.Draw(metal)

    pad = 44
    inner_h = H - 2 * pad
    # Three zones inside border
    left_box = (pad, pad, int(W * 0.285), H - pad)
    mid_box = (int(W * 0.285), pad, int(W * 0.715), H - pad)
    right_box = (int(W * 0.715), pad, W - pad, H - pad)

    # Golden sandstone fill on Left and Right panels with mottled patina
    for box in (left_box, right_box):
        x0, y0, x1, y1 = box
        sub = np.zeros((y1 - y0, x1 - x0, 3), dtype=np.float32)
        g_sub = grain[y0:y1, x0:x1]
        f_sub = fine[y0:y1, x0:x1]
        sub[..., 0] = 216 + g_sub * 26 - f_sub * 10
        sub[..., 1] = 178 + g_sub * 24 - f_sub * 10
        sub[..., 2] = 104 + g_sub * 18 - f_sub * 8
        # Subtle stone block seams
        for yy in range(0, y1 - y0, 64):
            sub[max(0, yy - 1):yy + 2, :, :] *= 0.86
        img.paste(Image.fromarray(np.clip(sub, 0, 255).astype(np.uint8)), (x0, y0))
        bdraw.rectangle([x0, y0, x1, y1], fill=135)
        mdraw.rectangle([x0, y0, x1, y1], fill=35)

    # Left panel vertical calligraphy columns (right-to-left) - 《劝学》 + 书山有路
    f_cal = font(SERIF_FONT, 48)
    left_cols = [
        "君子曰学不可以已",
        "青取之于蓝而青于蓝",
        "冰水为之而寒于水",
        "故木受绳则直金就砺",
        "积土成山风雨兴焉",
        "积水成渊蛟龙生焉",
        "故不积跬步无以至",
        "千里不积小流无以成",
        "江海骐骥一跃不能十",
        "步驽马十驾功在不舍",
        "锲而舍之朽木不折",
        "锲而不舍金石可镂",
        "书山有路勤为径学海",
        "无涯苦作舟勉之哉",
    ]
    lx0, ly0, lx1, ly1 = left_box
    col_step = (lx1 - lx0 - 60) / len(left_cols)
    for ci, col_txt in enumerate(left_cols):
        cx = int(lx1 - 45 - ci * col_step)
        cy = ly0 + 36
        ch_step = (inner_h - 70) / max(1, len(col_txt))
        for ch in col_txt:
            draw.text((cx, int(cy)), ch, font=f_cal, fill=(58, 36, 22), anchor='mm')
            bdraw.text((cx, int(cy)), ch, font=f_cal, fill=80, anchor='mm')
            cy += ch_step

    # Right panel vertical inspiring classical text
    right_cols = [
        "天行健君子以自强不",
        "息地势坤君子以厚德",
        "载物少年易老学难成",
        "一寸光阴不可轻莫等",
        "闲白了少年头空悲切",
        "长风破浪会有时直挂",
        "云帆济沧海博学之审",
        "问之慎思之明辨之笃",
        "行之业精于勤荒于嬉",
        "行成于思毁于随立志",
        "成才报效家国张北一",
        "中学子奋发图强逐梦",
        "未来前程似锦",
    ]
    rx0, ry0, rx1, ry1 = right_box
    col_step_r = (rx1 - rx0 - 60) / len(right_cols)
    for ci, col_txt in enumerate(right_cols):
        cx = int(rx1 - 45 - ci * col_step_r)
        cy = ry0 + 36
        ch_step = (inner_h - 70) / max(1, len(col_txt))
        for ch in col_txt:
            draw.text((cx, int(cy)), ch, font=f_cal, fill=(58, 36, 22), anchor='mm')
            bdraw.text((cx, int(cy)), ch, font=f_cal, fill=80, anchor='mm')
            cy += ch_step

    # Center terracotta stone relief: bright gold carvings (clouds, sun, stars, cranes, arcs, rocket/emblem)
    mx0, my0, mx1, my1 = mid_box
    mw, mh = mx1 - mx0, my1 - my0
    mcx, mcy = (mx0 + mx1) // 2, (my0 + my1) // 2
    GOLD = (234, 194, 86)
    GOLD_HI = (246, 214, 120)

    def gold_stroke(draw_fn, rgb_col=GOLD):
        draw_fn(draw, rgb_col)
        draw_fn(bdraw, 235)
        draw_fn(mdraw, 220)

    # Sweeping golden celestial trajectory ribbons across center
    for off_y, amp, thick in [(190, 260, 18), (240, 210, 12), (-140, 180, 14)]:
        pts = []
        for t in range(45):
            u = t / 44.0
            px = mx0 + 60 + u * (mw - 120)
            py = mcy + off_y - math.sin(u * math.pi * 1.45) * amp
            pts.append((px, py))
        gold_stroke(lambda d, c, p=pts, w=thick: d.line(p, fill=c, width=w, joint='curve'))

    # Rising golden radiant sun at right-center (matching IMG_20250822_143250)
    sun_x, sun_y = mx1 - 240, my1 - 280
    gold_stroke(lambda d, c: d.ellipse([sun_x - 115, sun_y - 115, sun_x + 115, sun_y + 115], fill=c))
    for ang_deg in range(0, 360, 24):
        ang = math.radians(ang_deg)
        r0, r1 = 138, 225
        gold_stroke(lambda d, c, a=ang: d.line([sun_x + math.cos(a)*r0, sun_y + math.sin(a)*r0,
                                                sun_x + math.cos(a)*r1, sun_y + math.sin(a)*r1],
                                               fill=c, width=10), GOLD_HI)

    # Central sculpted torch / book / stylized emblem spire
    torch_x, torch_y = mcx + 40, mcy + 140
    gold_stroke(lambda d, c: d.polygon([(torch_x - 28, torch_y + 200), (torch_x + 28, torch_y + 200),
                                        (torch_x + 48, torch_y - 80), (torch_x - 48, torch_y - 80)], fill=c))
    gold_stroke(lambda d, c: d.ellipse([torch_x - 95, torch_y - 240, torch_x + 95, torch_y - 60],
                                       outline=c, width=18), GOLD_HI)
    gold_stroke(lambda d, c: d.polygon([(torch_x, torch_y - 310), (torch_x - 42, torch_y - 150),
                                        (torch_x + 42, torch_y - 150)], fill=c), GOLD_HI)

    # Diagonal stylized ascending scroll/book beam
    beam_x, beam_y = mx0 + 520, my0 + 260
    gold_stroke(lambda d, c: d.line([(beam_x - 190, beam_y - 120), (beam_x + 220, beam_y + 380)], fill=c, width=24))
    gold_stroke(lambda d, c: d.line([(beam_x - 150, beam_y - 150), (beam_x + 260, beam_y + 350)], fill=c, width=14), GOLD_HI)

    # 4-point shimmering stars scattered across the relief
    stars = [
        (mx0 + 210, my0 + 210, 62), (mx0 + 620, my0 + 180, 48),
        (mcx + 310, my0 + 200, 74), (mx0 + 360, my0 + 420, 44),
        (mcx + 120, my0 + 150, 52), (mx1 - 480, my0 + 300, 50),
    ]
    for sx, sy, sr in stars:
        spts = [
            (sx, sy - sr), (sx + sr * 0.24, sy - sr * 0.24),
            (sx + sr, sy), (sx + sr * 0.24, sy + sr * 0.24),
            (sx, sy + sr), (sx - sr * 0.24, sy + sr * 0.24),
            (sx - sr, sy), (sx - sr * 0.24, sy - sr * 0.24),
        ]
        gold_stroke(lambda d, c, pts=spts: d.polygon(pts, fill=c), GOLD_HI)

    # Traditional Chinese Auspicious Clouds (祥云) & soaring birds
    clouds = [(mx0 + 360, my1 - 240, 1.15), (mx1 - 310, my0 + 240, 1.3), (mcx - 80, my1 - 190, 1.0)]
    for cx, cy, sc in clouds:
        for dx, dy, rx, ry in [(0, 0, 105, 44), (-85, 18, 65, 32), (88, 22, 70, 32), (-30, -34, 58, 34), (42, -26, 52, 28)]:
            x0c = cx + (dx - rx) * sc
            y0c = cy + (dy - ry) * sc
            x1c = cx + (dx + rx) * sc
            y1c = cy + (dy + ry) * sc
            gold_stroke(lambda d, c, box=[x0c, y0c, x1c, y1c]: d.ellipse(box, outline=c, width=16))

    birds = [(mx0 + 250, my0 + 140), (mx0 + 380, my0 + 115), (mcx + 420, my0 + 290), (mcx + 540, my0 + 250)]
    for bx, by in birds:
        gold_stroke(lambda d, c, x=bx, y=by: d.arc([x - 55, y - 22, x, y + 28], 190, 355, fill=c, width=12), GOLD_HI)
        gold_stroke(lambda d, c, x=bx, y=by: d.arc([x, y - 22, x + 55, y + 28], 185, 350, fill=c, width=12), GOLD_HI)

    # Subtle bronze/stone top&bottom border fillet
    gold_stroke(lambda d, c: d.rectangle([pad - 6, pad - 6, W - pad + 6, H - pad + 6], outline=c, width=10), (186, 146, 70))

    save_img(img, 'hill_mural_albedo.png')
    save_img(bump.filter(ImageFilter.GaussianBlur(1.0)), 'hill_mural_bump.png')
    save_img(metal.filter(ImageFilter.GaussianBlur(0.8)), 'hill_mural_metal.png')


def make_stone_sign(filename, text, w=1024, h=256, bg=(224, 209, 180), fg=(164, 24, 24),
                    font_size=110, spacing=18, font_path=SERIF_FONT, border=None, seal_text=None):
    img = Image.new('RGB', (w, h), bg)
    arr = np.asarray(img, dtype=np.uint8)
    arr = add_noise_rgb(arr, amp=5, seed=abs(hash(filename)) % 9999)
    img = Image.fromarray(arr)
    d = ImageDraw.Draw(img)
    if border:
        d.rectangle([10, 10, w - 11, h - 11], outline=border, width=10)
    f = font(font_path, font_size)
    # Render spaced text centered
    total_chars = list(text)
    widths = [d.textlength(ch, font=f) for ch in total_chars]
    total_w = sum(widths) + spacing * max(0, len(total_chars) - 1)
    cx = (w - total_w) / 2.0 - (34 if seal_text else 0)
    cy = h / 2.0
    for ch, cw in zip(total_chars, widths):
        d.text((cx + cw * 0.5, cy), ch, font=f, fill=fg, anchor='mm')
        cx += cw + spacing
    if seal_text:
        sf = font(SERIF_FONT, 30)
        sx = w - 76
        sy = h * 0.36
        for sch in seal_text:
            d.text((sx, sy), sch, font=sf, fill=fg, anchor='mm')
            sy += 34
    save_img(img, filename)


def generate_signs_and_plaques():
    # West gate monument front & back
    make_stone_sign('sign_west_gate_front.png', '张北第一中学', w=1280, h=256,
                    bg=(224, 209, 180), fg=(164, 24, 24), font_size=114, spacing=30, seal_text='李')
    make_stone_sign('sign_west_gate_back.png', '张北一中', w=1280, h=256,
                    bg=(224, 209, 180), fg=(164, 24, 24), font_size=126, spacing=52)
    # South gate granite monument wall (IMG/01-校门钟楼正面.webp)
    make_stone_sign('sign_south_gate_wall.png', '张北一中', w=1280, h=280,
                    bg=(214, 217, 214), fg=(178, 22, 22), font_size=142, spacing=58, seal_text='才石')
    # Motto screen wall inside West Gate
    make_stone_sign('sign_motto.png', '团结  严谨  求实  创新', w=1280, h=256,
                    bg=(224, 213, 192), fg=(172, 24, 24), font_size=84, spacing=12, border=(122, 53, 48))
    # Chonghui Building
    make_stone_sign('sign_chonghui.png', '崇慧楼', w=640, h=180,
                    bg=(240, 238, 232), fg=(176, 26, 26), font_size=96, spacing=34)
    # Report Hall plaque (IMG_5971)
    make_stone_sign('sign_baogaoting.png', '报告厅', w=640, h=180,
                    bg=(24, 26, 30), fg=(236, 198, 102), font_size=96, spacing=34, border=(180, 144, 62))
    # Canteen LED banner (IMG_5970)
    make_stone_sign('sign_canteen_banner.png', '文明用餐 杜绝浪费 节约资源 健康生活', w=1280, h=160,
                    bg=(168, 26, 26), fg=(255, 242, 204), font_size=50, spacing=4, font_path=SANS_FONT)

    # Zhuoxing Building wood-slat plaque with golden fan frame (万图图11)
    w, h = 1024, 384
    zimg = Image.new('RGB', (w, h), (110, 71, 41))
    zd = ImageDraw.Draw(zimg)
    for sx in range(0, w, 24):
        zd.rectangle([sx, 0, sx + 4, h], fill=(78, 48, 27))
        zd.rectangle([sx + 5, 0, sx + 8, h], fill=(130, 86, 51))
    zd.rectangle([12, 12, w - 12, h - 12], outline=(218, 174, 62), width=8)
    # Outer golden fan/scroll border framing text cleanly
    zd.arc([90, 26, w - 90, h + 210], 210, 330, fill=(244, 204, 76), width=14)
    zd.arc([210, 240, w - 210, h + 300], 215, 325, fill=(244, 204, 76), width=12)
    zd.line([(146, 152), (255, 286)], fill=(244, 204, 76), width=12)
    zd.line([(w - 146, 152), (w - 255, 286)], fill=(244, 204, 76), width=12)
    f_zh = font(SERIF_FONT, 114)
    for i, ch in enumerate(['卓', '行', '楼']):
        zd.text((312 + i * 200, 152), ch, font=f_zh, fill=(248, 210, 90), anchor='mm')
    save_img(zimg, 'sign_zhuoxing.png')

    # Campus bulletin showcase boards (校园风采)
    for bi, (title, sub, tint) in enumerate([
        ('校园风采', '思源湖畔 · 崇德砺志', (214, 236, 245)),
        ('书院新貌', '团结严谨 · 求实创新', (224, 240, 214)),
    ], 1):
        bimg = Image.new('RGB', (640, 320), tint)
        bd = ImageDraw.Draw(bimg)
        bd.rectangle([0, 0, 639, 74], fill=(28, 92, 168))
        bd.rectangle([16, 88, 624, 304], fill=(248, 250, 248), outline=(54, 128, 86), width=4)
        # Decorative park illustration in bottom box
        bd.rectangle([28, 175, 612, 294], fill=(116, 176, 108))
        bd.rectangle([28, 224, 612, 294], fill=(64, 142, 178))
        bd.text((320, 38), title, font=font(SANS_FONT, 42), fill=(255, 255, 255), anchor='mm')
        bd.text((320, 126), sub, font=font(SANS_FONT, 30), fill=(38, 78, 52), anchor='mm')
        save_img(bimg, f'sign_bulletin_{bi}.png')

    # Clock Tower single-character white plaques (腾飞的一中 / 开拓的一中 / 卓越的一中)
    chars = set('腾飞的一中开拓卓越')
    f_tower = font(SERIF_FONT, 320)
    for idx, ch in enumerate(sorted(chars)):
        timg = Image.new('RGB', (512, 512), (235, 232, 224))
        tarr = add_noise_rgb(np.asarray(timg, dtype=np.uint8), amp=5, seed=500 + idx)
        timg = Image.fromarray(tarr)
        td = ImageDraw.Draw(timg)
        td.rectangle([8, 8, 503, 503], outline=(196, 192, 184), width=10)
        # Subtle relief shadow
        td.text((262, 260), ch, font=f_tower, fill=(95, 18, 18), anchor='mm')
        td.text((256, 254), ch, font=f_tower, fill=(178, 22, 22), anchor='mm')
        save_img(timg, f'tower_char_{ch}.png')

    # 4 Street name signs
    for sfile, sname in [
        ('street_zhongdu.png', '中都大街'),
        ('street_xingshi.png', '兴石路'),
        ('street_chahar.png', '察哈尔大街'),
        ('street_nanshan.png', '南山路'),
    ]:
        make_stone_sign(sfile, sname, w=640, h=160, bg=(26, 77, 144), fg=(255, 255, 255),
                        font_size=62, spacing=8, font_path=SANS_FONT, border=(220, 234, 248))

    # Red campus lamppost banners (video_20250822_140935)
    fimg = Image.new('RGB', (512, 768), (186, 26, 26))
    fd = ImageDraw.Draw(fimg)
    fd.rectangle([14, 14, 498, 754], outline=(238, 198, 78), width=10)
    fd.ellipse([176, 62, 336, 222], fill=(238, 198, 78))
    fd.ellipse([192, 78, 320, 206], fill=(186, 26, 26))
    fd.text((256, 142), '一中', font=font(SERIF_FONT, 52), fill=(255, 232, 140), anchor='mm')
    for ci, ch in enumerate('张北第一中学'):
        fd.text((256, 285 + ci * 74), ch, font=font(SERIF_FONT, 58), fill=(255, 238, 178), anchor='mm')
    save_img(fimg, 'lamppost_flag_red.png')


def generate_sports_and_ground_textures():
    # 1. 400m Track & Summer Football Pitch (2048x4096) - track_pitch_albedo.png
    W, H = 2048, 4096
    img = Image.new('RGB', (W, H), (54, 108, 46))
    d = ImageDraw.Draw(img)
    # Concrete / light grey outer apron corners
    d.rectangle([0, 0, W, H], fill=(176, 178, 172))
    cx, cy = W // 2, H // 2
    outer_rx = int(W * 0.455)
    straight_half = int(H * 0.245)
    # Draw stadium capsule helper
    def draw_capsule(rx, col, width=None):
        box_t = [cx - rx, cy - straight_half - rx, cx + rx, cy - straight_half + rx]
        box_b = [cx - rx, cy + straight_half - rx, cx + rx, cy + straight_half + rx]
        if width is None:
            d.ellipse(box_t, fill=col)
            d.ellipse(box_b, fill=col)
            d.rectangle([cx - rx, cy - straight_half, cx + rx, cy + straight_half], fill=col)
        else:
            d.arc(box_t, 180, 360, fill=col, width=width)
            d.arc(box_b, 0, 180, fill=col, width=width)
            d.line([(cx - rx, cy - straight_half), (cx - rx, cy + straight_half)], fill=col, width=width)
            d.line([(cx + rx, cy - straight_half), (cx + rx, cy + straight_half)], fill=col, width=width)

    # Terracotta red running track
    draw_capsule(outer_rx, (179, 68, 54))
    inner_rx = int(outer_rx * 0.67)
    draw_capsule(inner_rx, (52, 114, 46))

    # Crisp white lane lines (8 lanes)
    for i in range(9):
        rx = int(inner_rx + i * (outer_rx - inner_rx) / 8.0)
        draw_capsule(rx, (238, 240, 236), width=5)

    # Alternating dark/light summer grass mowed bands on central pitch
    px0, px1 = cx - inner_rx + 56, cx + inner_rx - 56
    py0, py1 = cy - straight_half - 110, cy + straight_half + 110
    n_stripes = 18
    stripe_h = (py1 - py0) / n_stripes
    for s in range(n_stripes):
        col = (68, 146, 52) if s % 2 == 0 else (48, 116, 38)
        d.rectangle([px0, int(py0 + s * stripe_h), px1, int(py0 + (s + 1) * stripe_h)], fill=col)

    # White pitch lines (touchlines, halfway line, center circle, penalty & 6-yard boxes)
    lw = 8
    d.rectangle([px0, py0, px1, py1], outline=(245, 247, 244), width=lw)
    d.line([(px0, cy), (px1, cy)], fill=(245, 247, 244), width=lw)
    cr = 155
    d.ellipse([cx - cr, cy - cr, cx + cr, cy + cr], outline=(245, 247, 244), width=lw)
    d.ellipse([cx - 12, cy - 12, cx + 12, cy + 12], fill=(245, 247, 244))
    pw, ph = int((px1 - px0) * 0.56), 270
    gw, gh = int((px1 - px0) * 0.28), 100
    d.rectangle([cx - pw // 2, py0, cx + pw // 2, py0 + ph], outline=(245, 247, 244), width=lw)
    d.rectangle([cx - gw // 2, py0, cx + gw // 2, py0 + gh], outline=(245, 247, 244), width=lw)
    d.rectangle([cx - pw // 2, py1 - ph, cx + pw // 2, py1], outline=(245, 247, 244), width=lw)
    d.rectangle([cx - gw // 2, py1 - gh, cx + gw // 2, py1], outline=(245, 247, 244), width=lw)
    arr = add_noise_rgb(np.asarray(img, dtype=np.uint8), amp=5, seed=71)
    save_img(Image.fromarray(arr), 'track_pitch_albedo.png')

    # 2. 6 NE Basketball Courts (2048x1024) & 2 SE Courts (1024x512)
    def make_courts(count, Wc, Hc, fname):
        cimg = Image.new('RGB', (Wc, Hc), (176, 66, 54))
        cd = ImageDraw.Draw(cimg)
        pad_x, pad_y = int(Wc * 0.03), int(Hc * 0.08)
        slot_w = (Wc - 2 * pad_x) / count
        for i in range(count):
            x0 = int(pad_x + i * slot_w + 14)
            x1 = int(pad_x + (i + 1) * slot_w - 14)
            y0, y1 = pad_y, Hc - pad_y
            mcx, mcy = (x0 + x1) // 2, (y0 + y1) // 2
            cd.rectangle([x0, y0, x1, y1], fill=(38, 118, 98), outline=(245, 247, 244), width=5)
            cd.line([(x0, mcy), (x1, mcy)], fill=(245, 247, 244), width=4)
            cd.ellipse([mcx - 36, mcy - 36, mcx + 36, mcy + 36], outline=(245, 247, 244), width=4)
            kw, kh = int((x1 - x0) * 0.34), int((y1 - y0) * 0.19)
            cd.rectangle([mcx - kw // 2, y0, mcx + kw // 2, y0 + kh], fill=(176, 66, 54), outline=(245, 247, 244), width=4)
            cd.rectangle([mcx - kw // 2, y1 - kh, mcx + kw // 2, y1], fill=(176, 66, 54), outline=(245, 247, 244), width=4)
            arx = int((x1 - x0) * 0.42)
            cd.arc([mcx - arx, y0 - arx + 40, mcx + arx, y0 + arx + 40], 12, 168, fill=(245, 247, 244), width=4)
            cd.arc([mcx - arx, y1 - arx - 40, mcx + arx, y1 + arx - 40], 192, 348, fill=(245, 247, 244), width=4)
        save_img(Image.fromarray(add_noise_rgb(np.asarray(cimg), amp=4, seed=72)), fname)

    make_courts(6, 2048, 1024, 'basketball_courts_6.png')
    make_courts(2, 1024, 512, 'se_courts_2.png')

    # 3. South Medallion Plaza Texture (2048x2048)
    M = 2048
    mimg = Image.new('RGB', (M, M), (206, 201, 190))
    md = ImageDraw.Draw(mimg)
    mc = M // 2
    # Light radial grid
    for g in range(0, M, 64):
        md.line([(g, 0), (g, M)], fill=(184, 179, 168), width=2)
        md.line([(0, g), (M, g)], fill=(184, 179, 168), width=2)
    rings = [(780, (176, 68, 56), 54), (620, (78, 84, 92), 42), (460, (226, 222, 212), 48),
             (310, (176, 68, 56), 40), (165, (78, 84, 92), 34)]
    for rr, rcol, rw in rings:
        md.ellipse([mc - rr, mc - rr, mc + rr, mc + rr], outline=rcol, width=rw)
    md.ellipse([mc - 95, mc - 95, mc + 95, mc + 95], fill=(176, 68, 56))
    for ang_deg in [45, 135, 225, 315]:
        a = math.radians(ang_deg)
        md.line([(mc + math.cos(a) * 160, mc + math.sin(a) * 160),
                 (mc + math.cos(a) * 800, mc + math.sin(a) * 800)], fill=(236, 232, 224), width=36)
    save_img(Image.fromarray(add_noise_rgb(np.asarray(mimg), amp=5, seed=73)), 'south_medallion.png')

    # 4. Siyuan Lake segmented red/charcoal/yellow curb (checker_curb.png)
    CW, CH = 1024, 256
    cimg = Image.new('RGB', (CW, CH), (204, 200, 192))
    cd = ImageDraw.Draw(cimg)
    palette = [(168, 68, 58), (58, 62, 70), (217, 179, 89), (168, 68, 58), (58, 62, 70), (217, 179, 89)]
    seg_w = CW / 12.0
    for i in range(12):
        x0, x1 = int(i * seg_w), int((i + 1) * seg_w)
        cd.rectangle([x0, 26, x1 - 4, CH - 26], fill=palette[i % len(palette)])
        cd.rectangle([x0, 0, x1, 24], fill=(198, 194, 184))
        cd.rectangle([x0, CH - 24, x1, CH], fill=(198, 194, 184))
    save_img(Image.fromarray(add_noise_rgb(np.asarray(cimg), amp=5, seed=74)), 'checker_curb.png')


def generate_surfaces():
    # Grass Summer (1024x1024)
    H = W = 1024
    g1 = make_tiled_noise(H, W, scale=32, seed=201)
    g2 = make_tiled_noise(H, W, scale=6, seed=202)
    g3 = make_tiled_noise(H, W, scale=2, seed=203)
    grass = np.zeros((H, W, 3), dtype=np.float32)
    grass[..., 0] = 56 + g1 * 28 + g2 * 22 + g3 * 12
    grass[..., 1] = 108 + g1 * 34 + g2 * 26 + g3 * 16
    grass[..., 2] = 40 + g1 * 14 + g2 * 12 + g3 * 6
    save_img(Image.fromarray(np.clip(grass, 0, 255).astype(np.uint8)), 'grass_summer_albedo.png')
    save_img(Image.fromarray(np.clip((g2 * 0.6 + g3 * 0.4) * 255, 0, 255).astype(np.uint8), 'L'), 'grass_summer_bump.png')

    # Asphalt (1024x1024)
    a1 = make_tiled_noise(H, W, scale=16, seed=211)
    a2 = make_tiled_noise(H, W, scale=2, seed=212)
    asph = np.zeros((H, W, 3), dtype=np.float32)
    v = 56 + a1 * 12 + a2 * 18
    asph[..., 0], asph[..., 1], asph[..., 2] = v, v + 2, v + 5
    save_img(Image.fromarray(np.clip(asph, 0, 255).astype(np.uint8)), 'asphalt_albedo.png')
    save_img(Image.fromarray(np.clip(a2 * 255, 0, 255).astype(np.uint8), 'L'), 'asphalt_bump.png')

    # Plaza granite tiles (1024x1024)
    pimg = Image.new('RGB', (W, H), (206, 202, 193))
    pd = ImageDraw.Draw(pimg)
    pb = Image.new('L', (W, H), 160)
    pbd = ImageDraw.Draw(pb)
    rng = np.random.default_rng(220)
    step = 64
    for r in range(H // step):
        for c in range(W // step):
            dv = int(rng.integers(-9, 10))
            pd.rectangle([c * step + 2, r * step + 2, (c + 1) * step - 2, (r + 1) * step - 2],
                         fill=(206 + dv, 202 + dv, 193 + dv))
            pbd.rectangle([c * step + 2, r * step + 2, (c + 1) * step - 2, (r + 1) * step - 2],
                          fill=175 + dv)
    save_img(Image.fromarray(add_noise_rgb(np.asarray(pimg), amp=4, seed=221)), 'plaza_granite_albedo.png')
    save_img(pb, 'plaza_granite_bump.png')

    # Brick walkway interlocking red & golden pavers (1024x1024, matching lv_0 panorama)
    bw, bh = 64, 32
    bimg = Image.new('RGB', (W, H), (146, 138, 130))
    bd = ImageDraw.Draw(bimg)
    bb = Image.new('L', (W, H), 90)
    bbd = ImageDraw.Draw(bb)
    for r in range(H // bh):
        off = (r % 2) * (bw // 2)
        for c in range(-1, W // bw + 1):
            x0, y0 = c * bw + off, r * bh
            is_gold = ((c + r) % 4 == 0) or ((c * 3 + r) % 7 == 0)
            dv = int(rng.integers(-10, 11))
            col = (196 + dv, 162 + dv, 96 + dv) if is_gold else (164 + dv, 78 + dv, 68 + dv)
            bd.rectangle([x0 + 2, y0 + 2, x0 + bw - 2, y0 + bh - 2], fill=col)
            bbd.rectangle([x0 + 2, y0 + 2, x0 + bw - 2, y0 + bh - 2], fill=185 + dv)
    save_img(Image.fromarray(add_noise_rgb(np.asarray(bimg), amp=5, seed=225)), 'brick_walkway_albedo.png')
    save_img(bb, 'brick_walkway_bump.png')

    # Roof dark slate ribbed & Roof cerulean blue ribbed (1024x1024)
    for fname, bname, base, ridge in [
        ('roof_slate_albedo.png', 'roof_slate_bump.png', (52, 58, 68), (34, 38, 46)),
        ('roof_blue_albedo.png', 'roof_blue_bump.png', (58, 134, 212), (38, 108, 184)),
    ]:
        rimg = Image.new('RGB', (W, H), base)
        rd = ImageDraw.Draw(rimg)
        rb = Image.new('L', (W, H), 128)
        rbd = ImageDraw.Draw(rb)
        for x in range(0, W, 32):
            rd.rectangle([x, 0, x + 6, H], fill=ridge)
            rbd.rectangle([x, 0, x + 6, H], fill=215)
        for y in range(0, H, 64):
            rd.line([(0, y), (W, y)], fill=ridge, width=3)
            rbd.line([(0, y), (W, y)], fill=85, width=3)
        save_img(Image.fromarray(add_noise_rgb(np.asarray(rimg), amp=4, seed=230)), fname)
        save_img(rb, bname)

    # Museum warm sandy ashlar stone (1024x1024, IMG_5972)
    mimg = Image.new('RGB', (W, H), (212, 190, 152))
    md = ImageDraw.Draw(mimg)
    mb = Image.new('L', (W, H), 140)
    mbd = ImageDraw.Draw(mb)
    for r in range(H // 48):
        off = (r % 2) * 48
        for c in range(-1, W // 96 + 1):
            x0, y0 = c * 96 + off, r * 48
            dv = int(rng.integers(-8, 9))
            md.rectangle([x0 + 2, y0 + 2, x0 + 94, y0 + 46], fill=(214 + dv, 192 + dv, 154 + dv))
            mbd.rectangle([x0 + 2, y0 + 2, x0 + 94, y0 + 46], fill=175 + dv)
    save_img(Image.fromarray(add_noise_rgb(np.asarray(mimg), amp=5, seed=235)), 'museum_stone_albedo.png')
    save_img(mb, 'museum_stone_bump.png')

    # Fine stucco bump (512x512)
    st = make_tiled_noise(512, 512, scale=2, seed=240)
    save_img(Image.fromarray(np.clip(st * 255, 0, 255).astype(np.uint8), 'L'), 'stucco_bump.png')

    # Water normal map (512x512)
    wn1 = make_tiled_noise(512, 512, scale=14, seed=245)
    wn2 = make_tiled_noise(512, 512, scale=5, seed=246)
    hmap = wn1 * 0.65 + wn2 * 0.35
    gx = np.roll(hmap, -1, axis=1) - np.roll(hmap, 1, axis=1)
    gy = np.roll(hmap, -1, axis=0) - np.roll(hmap, 1, axis=0)
    nmap = np.zeros((512, 512, 3), dtype=np.uint8)
    nmap[..., 0] = np.clip(128 + gx * 240, 0, 255)
    nmap[..., 1] = np.clip(128 + gy * 240, 0, 255)
    nmap[..., 2] = 248
    save_img(Image.fromarray(nmap), 'water_normal.png')

    # Tree bark + whitewashed lower trunk bark (512x512, IMG_5976)
    bn = make_tiled_noise(512, 512, scale=4, seed=250)
    bark = np.zeros((512, 512, 3), dtype=np.float32)
    for x in range(512):
        stripe = math.sin(x * 0.25) * 10
        bark[:, x, 0] = 94 + bn[:, x] * 36 + stripe
        bark[:, x, 1] = 80 + bn[:, x] * 30 + stripe * 0.8
        bark[:, x, 2] = 66 + bn[:, x] * 24 + stripe * 0.6
    save_img(Image.fromarray(np.clip(bark, 0, 255).astype(np.uint8)), 'bark_albedo.png')

    ww_bark = bark.copy()
    # Bottom 38% (V near 0 => bottom rows of image in PIL are y in [318..512])
    cutoff = 318
    for y in range(cutoff, 512):
        alpha = np.clip((y - cutoff) / 14.0 + bn[y, :] * 0.35, 0.0, 1.0)
        ww_bark[y, :, 0] = bark[y, :, 0] * (1.0 - alpha) + 232.0 * alpha
        ww_bark[y, :, 1] = bark[y, :, 1] * (1.0 - alpha) + 230.0 * alpha
        ww_bark[y, :, 2] = bark[y, :, 2] * (1.0 - alpha) + 224.0 * alpha
    save_img(Image.fromarray(np.clip(ww_bark, 0, 255).astype(np.uint8)), 'bark_whitewash_albedo.png')

    # SW Parking lot asphalt with white stalls (1024x1024)
    p_asph = Image.fromarray(np.clip(asph, 0, 255).astype(np.uint8))
    pad_d = ImageDraw.Draw(p_asph)
    for ry in [170, 512, 854]:
        pad_d.line([(60, ry), (W - 60, ry)], fill=(238, 240, 236), width=6)
        for sx in range(80, W - 60, 86):
            pad_d.line([(sx, ry - 95), (sx, ry + 95)], fill=(238, 240, 236), width=5)
    save_img(p_asph, 'parking_lot_albedo.png')


def main():
    print('Generating PBR textures into', OUT_DIR)
    generate_hill_mural()
    generate_signs_and_plaques()
    generate_sports_and_ground_textures()
    generate_surfaces()
    files = sorted(os.listdir(OUT_DIR))
    print(f'Generated {len(files)} texture PNG files successfully.')


if __name__ == '__main__':
    main()
