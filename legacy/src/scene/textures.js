import * as THREE from 'three';

const cache = new Map();

function makeCanvas(w, h) {
  const canvas = document.createElement('canvas');
  canvas.width = w;
  canvas.height = h;
  return canvas;
}

function finalizeTexture(canvas, { repeatX = 1, repeatY = 1, srgb = true, anisotropy = 8 } = {}) {
  const tex = new THREE.CanvasTexture(canvas);
  tex.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace;
  tex.wrapS = THREE.RepeatWrapping;
  tex.wrapT = THREE.RepeatWrapping;
  tex.repeat.set(repeatX, repeatY);
  tex.anisotropy = anisotropy;
  tex.needsUpdate = true;
  return tex;
}

// Deterministic pseudo-random helper so night lit windows look natural & consistent
function hash2d(x, y, seed = 17) {
  const n = Math.sin(x * 127.1 + y * 311.7 + seed * 74.7) * 43758.5453;
  return n - Math.floor(n);
}

/**
 * Teaching & Lab building 5-story facade texture matching Zhangbei No. 1 High School:
 * Off-white stucco walls, dark charcoal pilasters, golden-ochre horizontal floor bands,
 * white 3-pane window frames with dark reflective glass, plus warm night emissive map.
 */
export function createTeachingFacadeTextures({ cols = 8, floors = 5, warmBand = true, seed = 11 } = {}) {
  const key = `teach_${cols}_${floors}_${warmBand}_${seed}`;
  if (cache.has(key)) return cache.get(key);

  const w = 1024;
  const h = 1024;
  const mapCanvas = makeCanvas(w, h);
  const emCanvas = makeCanvas(w, h);
  const roughCanvas = makeCanvas(w, h);
  const bumpCanvas = makeCanvas(w, h);
  const ctx = mapCanvas.getContext('2d');
  const ectx = emCanvas.getContext('2d');
  const rctx = roughCanvas.getContext('2d');
  const bctx = bumpCanvas.getContext('2d');

  // Base off-white stucco (matte roughness ~0.88, mid bump)
  ctx.fillStyle = '#ece9e1';
  ctx.fillRect(0, 0, w, h);
  ectx.fillStyle = '#000000';
  ectx.fillRect(0, 0, w, h);
  rctx.fillStyle = '#e2e2e2';
  rctx.fillRect(0, 0, w, h);
  bctx.fillStyle = '#909090';
  bctx.fillRect(0, 0, w, h);

  // Subtle stucco grain
  for (let i = 0; i < 3600; i++) {
    const gx = hash2d(i, 1, seed) * w;
    const gy = hash2d(i, 2, seed) * h;
    ctx.fillStyle = i % 2 === 0 ? 'rgba(0,0,0,0.025)' : 'rgba(255,255,255,0.035)';
    ctx.fillRect(gx, gy, 3, 3);
    bctx.fillStyle = i % 2 === 0 ? '#868686' : '#9a9a9a';
    bctx.fillRect(gx, gy, 3, 3);
  }

  const colW = w / cols;
  const floorH = h / floors;

  for (let f = 0; f < floors; f++) {
    const y0 = f * floorH;
    const isGround = f === floors - 1; // top-down canvas: last row is ground floor

    // Horizontal spandrel band under/between windows
    if (isGround) {
      ctx.fillStyle = '#484e57';
      ctx.fillRect(0, y0 + floorH * 0.68, w, floorH * 0.32);
      ctx.fillStyle = '#d8d4cb';
      ctx.fillRect(0, y0 + floorH * 0.65, w, floorH * 0.04);
      bctx.fillStyle = '#b4b4b4';
      bctx.fillRect(0, y0 + floorH * 0.65, w, floorH * 0.05);
    } else if (warmBand) {
      ctx.fillStyle = '#cc933b';
      ctx.fillRect(0, y0 + floorH * 0.72, w, floorH * 0.24);
      ctx.fillStyle = '#3d434c';
      ctx.fillRect(0, y0 + floorH * 0.69, w, floorH * 0.035);
      bctx.fillStyle = '#b0b0b0';
      bctx.fillRect(0, y0 + floorH * 0.69, w, floorH * 0.04);
    } else {
      ctx.fillStyle = '#c49b5a';
      ctx.fillRect(0, y0 + floorH * 0.73, w, floorH * 0.22);
    }

    // Thin top cornice band per floor
    ctx.fillStyle = '#3c424b';
    ctx.fillRect(0, y0, w, floorH * 0.05);
    bctx.fillStyle = '#c4c4c4';
    bctx.fillRect(0, y0, w, floorH * 0.05);

    // Windows per bay
    for (let c = 0; c < cols; c++) {
      const x0 = c * colW;

      // Vertical white pier & charcoal pilaster every 2 bays
      ctx.fillStyle = '#3c424b';
      if (c % 2 === 0) {
        ctx.fillRect(x0, y0, colW * 0.075, floorH);
        bctx.fillStyle = '#d2d2d2';
        bctx.fillRect(x0, y0, colW * 0.075, floorH);
      } else {
        ctx.fillStyle = '#ece9e1';
        ctx.fillRect(x0, y0, colW * 0.075, floorH);
      }

      // Window opening
      const wx = x0 + colW * 0.12;
      const ww = colW * 0.76;
      const wy = y0 + floorH * 0.12;
      const wh = floorH * 0.52;

      // Outer white frame + recessed window sill shadow
      ctx.fillStyle = 'rgba(0,0,0,0.22)';
      ctx.fillRect(wx - 4, wy - 4, ww + 8, wh + 8);
      ctx.fillStyle = '#f5f4ef';
      ctx.fillRect(wx - 2, wy - 2, ww + 4, wh + 4);

      // Recessed bump for window cavity & raised sill
      bctx.fillStyle = '#282828';
      bctx.fillRect(wx, wy, ww, wh);
      bctx.fillStyle = '#dcdcdc';
      bctx.fillRect(wx - 3, wy + wh + 2, ww + 6, 5);

      // Glossy low-roughness glass surface
      rctx.fillStyle = '#1e1e1e';
      rctx.fillRect(wx, wy, ww, wh);

      // Glass gradient
      const grad = ctx.createLinearGradient(wx, wy, wx, wy + wh);
      grad.addColorStop(0, '#2a3d52');
      grad.addColorStop(0.55, '#1b2735');
      grad.addColorStop(1, '#334b61');
      ctx.fillStyle = grad;
      ctx.fillRect(wx, wy, ww, wh);

      // Subtle interior curtain/ceiling hints for photorealism up close
      ctx.fillStyle = 'rgba(215, 224, 232, 0.09)';
      ctx.fillRect(wx + 2, wy + 2, ww - 4, wh * 0.25);

      // Subtle diagonal sky sheen
      ctx.fillStyle = 'rgba(185, 218, 248, 0.16)';
      ctx.beginPath();
      ctx.moveTo(wx, wy);
      ctx.lineTo(wx + ww * 0.55, wy);
      ctx.lineTo(wx + ww * 0.2, wy + wh);
      ctx.lineTo(wx, wy + wh);
      ctx.closePath();
      ctx.fill();

      // White mullions (3 vertical panes + upper transom)
      ctx.fillStyle = '#f2f1ec';
      ctx.fillRect(wx + ww * 0.33 - 1.5, wy, 3, wh);
      ctx.fillRect(wx + ww * 0.66 - 1.5, wy, 3, wh);
      ctx.fillRect(wx, wy + wh * 0.28, ww, 3);
      rctx.fillStyle = '#cfcfcf';
      rctx.fillRect(wx + ww * 0.33 - 1.5, wy, 3, wh);
      rctx.fillRect(wx + ww * 0.66 - 1.5, wy, 3, wh);
      rctx.fillRect(wx, wy + wh * 0.28, ww, 3);

      // Night classroom lights (about 52% lit with warm variation)
      const r = hash2d(c, f, seed);
      if (r > 0.44) {
        const warmth = r > 0.78 ? '#ffd68a' : '#ffbe5c';
        ectx.fillStyle = warmth;
        ectx.fillRect(wx + 2, wy + 2, ww - 4, wh - 4);
        ectx.fillStyle = '#181208';
        ectx.fillRect(wx + ww * 0.33 - 1.5, wy, 3, wh);
        ectx.fillRect(wx + ww * 0.66 - 1.5, wy, 3, wh);
        ectx.fillRect(wx, wy + wh * 0.28, ww, 3);
      }
    }

    // Right edge pilaster
    ctx.fillStyle = '#3c424b';
    ctx.fillRect(w - colW * 0.05, y0, colW * 0.05, floorH);
  }

  const result = {
    map: finalizeTexture(mapCanvas, { srgb: true }),
    emissiveMap: finalizeTexture(emCanvas, { srgb: true }),
    roughnessMap: finalizeTexture(roughCanvas, { srgb: false }),
    bumpMap: finalizeTexture(bumpCanvas, { srgb: false }),
  };
  cache.set(key, result);
  return result;
}

/**
 * 5-story Dormitory facade with crisp recessed balcony/window rhythm and warm night windows.
 */
export function createDormFacadeTextures({ cols = 10, floors = 5, seed = 43 } = {}) {
  return createTeachingFacadeTextures({ cols, floors, warmBand: false, seed });
}

/**
 * Dark tinted glass curtain-wall grid (used on Observatory tower & teaching end stairwell bays).
 */
export function createCurtainWallTextures({ cols = 5, rows = 4, seed = 71 } = {}) {
  const key = `curtain_${cols}_${rows}_${seed}`;
  if (cache.has(key)) return cache.get(key);

  const w = 512;
  const h = 512;
  const mapCanvas = makeCanvas(w, h);
  const emCanvas = makeCanvas(w, h);
  const ctx = mapCanvas.getContext('2d');
  const ectx = emCanvas.getContext('2d');

  ctx.fillStyle = '#2d3540';
  ctx.fillRect(0, 0, w, h);
  ectx.fillStyle = '#000000';
  ectx.fillRect(0, 0, w, h);

  const cw = w / cols;
  const ch = h / rows;

  for (let r = 0; r < rows; r++) {
    for (let c = 0; c < cols; c++) {
      const x = c * cw + 4;
      const y = r * ch + 4;
      const gw = cw - 8;
      const gh = ch - 8;

      const grad = ctx.createLinearGradient(x, y, x + gw, y + gh);
      grad.addColorStop(0, '#2a4158');
      grad.addColorStop(0.5, '#1d2b3a');
      grad.addColorStop(1, '#36526d');
      ctx.fillStyle = grad;
      ctx.fillRect(x, y, gw, gh);

      // Subtle glare reflection
      ctx.fillStyle = 'rgba(200, 225, 250, 0.16)';
      ctx.fillRect(x + 2, y + 2, gw * 0.35, gh - 4);

      if (hash2d(c, r, seed) > 0.35) {
        ectx.fillStyle = '#ffd280';
        ectx.fillRect(x + 2, y + 2, gw - 4, gh - 4);
      }
    }
  }

  const res = {
    map: finalizeTexture(mapCanvas, { srgb: true }),
    emissiveMap: finalizeTexture(emCanvas, { srgb: true }),
  };
  cache.set(key, res);
  return res;
}

/**
 * Standing-seam / tile ribbed roof texture (dark charcoal or sky-blue).
 */
export function createRoofTexture(baseHex = '#373e47', ribHex = '#2a3038') {
  const key = `roof_${baseHex}_${ribHex}`;
  if (cache.has(key)) return cache.get(key);

  const w = 512;
  const h = 512;
  const canvas = makeCanvas(w, h);
  const ctx = canvas.getContext('2d');

  ctx.fillStyle = baseHex;
  ctx.fillRect(0, 0, w, h);

  // Standing seam ribs & horizontal tile courses
  const cols = 16;
  const rows = 12;
  for (let c = 0; c < cols; c++) {
    const x = (c / cols) * w;
    ctx.fillStyle = ribHex;
    ctx.fillRect(x, 0, 4, h);
    ctx.fillStyle = 'rgba(255,255,255,0.08)';
    ctx.fillRect(x + 4, 0, 2, h);
  }
  for (let r = 0; r < rows; r++) {
    const y = (r / rows) * h;
    ctx.fillStyle = 'rgba(0,0,0,0.12)';
    ctx.fillRect(0, y, w, 2);
  }

  const tex = finalizeTexture(canvas, { repeatX: 4, repeatY: 2, srgb: true });
  cache.set(key, tex);
  return tex;
}

/**
 * Brick-red vertical louver panel texture for Clock Tower central shaft bays.
 */
export function createClockTowerLouverTexture() {
  const key = 'clock_louver';
  if (cache.has(key)) return cache.get(key);

  const w = 256;
  const h = 256;
  const canvas = makeCanvas(w, h);
  const ctx = canvas.getContext('2d');

  ctx.fillStyle = '#7e2f2b';
  ctx.fillRect(0, 0, w, h);

  for (let x = 0; x < w; x += 12) {
    ctx.fillStyle = '#993d37';
    ctx.fillRect(x, 0, 6, h);
    ctx.fillStyle = '#4e1d1a';
    ctx.fillRect(x + 6, 0, 3, h);
  }
  ctx.strokeStyle = '#3a4048';
  ctx.lineWidth = 10;
  ctx.strokeRect(5, 5, w - 10, h - 10);

  const tex = finalizeTexture(canvas, { srgb: true });
  cache.set(key, tex);
  return tex;
}

/**
 * Crisp Chinese plaque / monument / motto sign generator.
 */
export function createSignTexture({
  text,
  width = 1024,
  height = 256,
  bg = '#dfd8cc',
  color = '#a61c1c',
  borderColor = null,
  vertical = false,
  woodSlats = false,
  fontSize = 110,
  fontFamily = '"Noto Serif CJK SC", "Songti SC", "STSong", "SimSun", serif',
  fontWeight = '700',
  letterSpacing = 12,
} = {}) {
  const key = `sign_${text}_${width}_${height}_${bg}_${color}_${vertical}_${woodSlats}_${fontSize}`;
  if (cache.has(key)) return cache.get(key);

  const canvas = makeCanvas(width, height);
  const ctx = canvas.getContext('2d');

  ctx.fillStyle = bg;
  ctx.fillRect(0, 0, width, height);

  if (woodSlats) {
    for (let x = 0; x < width; x += 18) {
      ctx.fillStyle = x % 36 === 0 ? 'rgba(0,0,0,0.16)' : 'rgba(255,255,255,0.05)';
      ctx.fillRect(x, 0, 6, height);
    }
  } else {
    // Subtle granite/stone speckle
    for (let i = 0; i < 600; i++) {
      ctx.fillStyle = i % 2 === 0 ? 'rgba(0,0,0,0.03)' : 'rgba(255,255,255,0.04)';
      ctx.fillRect(hash2d(i, 3) * width, hash2d(i, 4) * height, 3, 3);
    }
  }

  if (borderColor) {
    ctx.strokeStyle = borderColor;
    ctx.lineWidth = Math.max(6, Math.round(Math.min(width, height) * 0.04));
    ctx.strokeRect(
      ctx.lineWidth * 0.5,
      ctx.lineWidth * 0.5,
      width - ctx.lineWidth,
      height - ctx.lineWidth
    );
  }

  ctx.fillStyle = color;
  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';
  ctx.font = `${fontWeight} ${fontSize}px ${fontFamily}`;

  const chars = Array.from(text);
  if (vertical) {
    const stepY = (height * 0.82) / Math.max(1, chars.length);
    const startY = height * 0.5 - ((chars.length - 1) * stepY) * 0.5;
    chars.forEach((ch, idx) => {
      ctx.fillText(ch, width * 0.5, startY + idx * stepY);
    });
  } else {
    // Draw with subtle manual tracking for balanced Chinese inscription
    const metrics = chars.map((ch) => (ch === ' ' ? fontSize * 0.45 : ctx.measureText(ch).width));
    const totalW = metrics.reduce((a, b) => a + b, 0) + letterSpacing * Math.max(0, chars.length - 1);
    let cx = (width - totalW) * 0.5;
    chars.forEach((ch, idx) => {
      const cw = metrics[idx];
      if (ch !== ' ') {
        ctx.fillText(ch, cx + cw * 0.5, height * 0.53);
      }
      cx += cw + letterSpacing;
    });
  }

  const tex = finalizeTexture(canvas, { srgb: true });
  tex.wrapS = THREE.ClampToEdgeWrapping;
  tex.wrapT = THREE.ClampToEdgeWrapping;
  cache.set(key, tex);
  return tex;
}

/**
 * 2048x2048 standard 400m terracotta-red running track + two-tone green FIFA pitch.
 * Mapped onto a plane of size 116m (W) x 188m (D).
 */
export function createTrackAndPitchTexture() {
  const key = 'stadium_track_pitch';
  if (cache.has(key)) return cache.get(key);

  const w = 1024;
  const h = 1664;
  const canvas = makeCanvas(w, h);
  const ctx = canvas.getContext('2d');

  // Paved light-stone apron outside track oval
  ctx.fillStyle = '#9b978d';
  ctx.fillRect(0, 0, w, h);

  const cx = w * 0.5;
  const cy = h * 0.5;
  // Scale: w=1024 -> 116m (~8.827 px/m), h=1664 -> 188m (~8.851 px/m)
  const pxPerM = w / 116;

  // Standard track dimensions: straightaway ~84.4m, curve outer radius ~48.5m, inner pitch radius ~34m
  const straightHalf = 42.2 * pxPerM;
  const outerR = 49.0 * pxPerM;
  const innerR = 35.0 * pxPerM;

  function drawStadiumPath(r) {
    ctx.beginPath();
    ctx.arc(cx, cy - straightHalf, r, Math.PI, 0, false);
    ctx.lineTo(cx + r, cy + straightHalf);
    ctx.arc(cx, cy + straightHalf, r, 0, Math.PI, false);
    ctx.closePath();
  }

  // Outer white curb
  drawStadiumPath(outerR + 4);
  ctx.fillStyle = '#dcdad4';
  ctx.fill();

  // Terracotta-red synthetic track surface
  drawStadiumPath(outerR);
  ctx.fillStyle = '#b44d35';
  ctx.fill();

  // 8 crisp white running lanes
  ctx.strokeStyle = 'rgba(255, 255, 255, 0.85)';
  ctx.lineWidth = 2;
  const lanes = 8;
  for (let i = 1; i < lanes; i++) {
    const r = innerR + ((outerR - innerR) * i) / lanes;
    drawStadiumPath(r);
    ctx.stroke();
  }

  // Inner white track curb
  drawStadiumPath(innerR);
  ctx.lineWidth = 4;
  ctx.strokeStyle = '#eceae4';
  ctx.stroke();

  // Infield D-zones (concrete/green-teal apron around football pitch)
  drawStadiumPath(innerR - 2);
  ctx.fillStyle = '#367e43';
  ctx.fill();

  // Two-tone mowed green FIFA football pitch (68m x 105m)
  const pitchW = 68 * pxPerM;
  const pitchH = 104 * pxPerM;
  const px0 = cx - pitchW * 0.5;
  const py0 = cy - pitchH * 0.5;

  const stripes = 14;
  const stripeH = pitchH / stripes;
  for (let i = 0; i < stripes; i++) {
    ctx.fillStyle = i % 2 === 0 ? '#2f7f3d' : '#3a9149';
    ctx.fillRect(px0, py0 + i * stripeH, pitchW, stripeH + 1);
  }

  // Crisp white FIFA pitch markings
  ctx.strokeStyle = '#f3f5f0';
  ctx.lineWidth = 3.2;
  ctx.strokeRect(px0, py0, pitchW, pitchH);

  // Halfway line & center circle
  ctx.beginPath();
  ctx.moveTo(px0, cy);
  ctx.lineTo(px0 + pitchW, cy);
  ctx.stroke();
  ctx.beginPath();
  ctx.arc(cx, cy, 9.15 * pxPerM, 0, Math.PI * 2);
  ctx.stroke();
  ctx.fillStyle = '#f3f5f0';
  ctx.beginPath();
  ctx.arc(cx, cy, 4, 0, Math.PI * 2);
  ctx.fill();

  // North & South penalty boxes
  const penW = 40.3 * pxPerM;
  const penD = 16.5 * pxPerM;
  const goalW = 18.3 * pxPerM;
  const goalD = 5.5 * pxPerM;

  ctx.strokeRect(cx - penW * 0.5, py0, penW, penD);
  ctx.strokeRect(cx - goalW * 0.5, py0, goalW, goalD);
  ctx.strokeRect(cx - penW * 0.5, py0 + pitchH - penD, penW, penD);
  ctx.strokeRect(cx - goalW * 0.5, py0 + pitchH - goalD, goalW, goalD);

  // Track start/finish line on West straightaway
  ctx.strokeStyle = '#ffffff';
  ctx.lineWidth = 4;
  ctx.beginPath();
  ctx.moveTo(cx - outerR, cy + straightHalf * 0.5);
  ctx.lineTo(cx - innerR, cy + straightHalf * 0.5);
  ctx.stroke();

  const tex = finalizeTexture(canvas, { srgb: true });
  tex.wrapS = THREE.ClampToEdgeWrapping;
  tex.wrapT = THREE.ClampToEdgeWrapping;
  cache.set(key, tex);
  return tex;
}

/**
 * 6 side-by-side N-S outdoor basketball courts matching NE aerial view.
 */
export function createBasketballCourtsTexture() {
  const key = 'ne_bball_6';
  if (cache.has(key)) return cache.get(key);

  const w = 1024;
  const h = 448;
  const canvas = makeCanvas(w, h);
  const ctx = canvas.getContext('2d');

  // Outer surround apron
  ctx.fillStyle = '#385852';
  ctx.fillRect(0, 0, w, h);

  const courts = 6;
  const marginX = 28;
  const marginY = 38;
  const gap = 16;
  const cw = (w - marginX * 2 - gap * (courts - 1)) / courts;
  const ch = h - marginY * 2;

  for (let i = 0; i < courts; i++) {
    const x = marginX + i * (cw + gap);
    const y = marginY;

    // Teal/blue-green acrylic court surface
    ctx.fillStyle = '#2b7778';
    ctx.fillRect(x, y, cw, ch);

    // Terracotta painted center jump circle & keys
    ctx.fillStyle = '#b4543d';
    ctx.beginPath();
    ctx.arc(x + cw * 0.5, y + ch * 0.5, cw * 0.16, 0, Math.PI * 2);
    ctx.fill();

    // Top & bottom keys
    const keyW = cw * 0.34;
    const keyH = ch * 0.19;
    ctx.fillRect(x + (cw - keyW) * 0.5, y, keyW, keyH);
    ctx.fillRect(x + (cw - keyW) * 0.5, y + ch - keyH, keyW, keyH);

    // Crisp white lines
    ctx.strokeStyle = '#f2f3ee';
    ctx.lineWidth = 2.4;
    ctx.strokeRect(x, y, cw, ch);
    ctx.beginPath();
    ctx.moveTo(x, y + ch * 0.5);
    ctx.lineTo(x + cw, y + ch * 0.5);
    ctx.stroke();

    ctx.beginPath();
    ctx.arc(x + cw * 0.5, y + ch * 0.5, cw * 0.16, 0, Math.PI * 2);
    ctx.stroke();

    // 3-point arcs
    ctx.beginPath();
    ctx.arc(x + cw * 0.5, y + ch * 0.05, cw * 0.39, 0.15 * Math.PI, 0.85 * Math.PI);
    ctx.stroke();
    ctx.beginPath();
    ctx.arc(x + cw * 0.5, y + ch * 0.95, cw * 0.39, 1.15 * Math.PI, 1.85 * Math.PI);
    ctx.stroke();
  }

  const tex = finalizeTexture(canvas, { srgb: true });
  tex.wrapS = THREE.ClampToEdgeWrapping;
  tex.wrapT = THREE.ClampToEdgeWrapping;
  cache.set(key, tex);
  return tex;
}

/**
 * 2 side-by-side SE sports courts south of Siyuan Lake.
 */
export function createSECourtsTexture() {
  const key = 'se_courts_2';
  if (cache.has(key)) return cache.get(key);

  const w = 512;
  const h = 256;
  const canvas = makeCanvas(w, h);
  const ctx = canvas.getContext('2d');

  ctx.fillStyle = '#395a54';
  ctx.fillRect(0, 0, w, h);

  const gap = 16;
  const cw = (w - 40 - gap) / 2;
  const ch = h - 36;
  for (let i = 0; i < 2; i++) {
    const x = 20 + i * (cw + gap);
    const y = 18;
    ctx.fillStyle = '#2d7677';
    ctx.fillRect(x, y, cw, ch);
    ctx.fillStyle = '#b4543d';
    ctx.fillRect(x + cw * 0.15, y + ch * 0.18, cw * 0.7, ch * 0.64);
    ctx.strokeStyle = '#f2f3ee';
    ctx.lineWidth = 2.5;
    ctx.strokeRect(x, y, cw, ch);
    ctx.beginPath();
    ctx.moveTo(x + cw * 0.5, y);
    ctx.lineTo(x + cw * 0.5, y + ch);
    ctx.stroke();
  }

  const tex = finalizeTexture(canvas, { srgb: true });
  tex.wrapS = THREE.ClampToEdgeWrapping;
  tex.wrapT = THREE.ClampToEdgeWrapping;
  cache.set(key, tex);
  return tex;
}

/**
 * South Ceremonial Plaza circular stone medallion (seen clearly in satellite view).
 */
export function createMedallionTexture() {
  const key = 'south_medallion';
  if (cache.has(key)) return cache.get(key);

  const size = 512;
  const canvas = makeCanvas(size, size);
  const ctx = canvas.getContext('2d');
  const c = size * 0.5;

  ctx.clearRect(0, 0, size, size);

  const rings = [
    { r: 250, fill: '#b8b2a6' },
    { r: 232, fill: '#7f7a72' },
    { r: 200, fill: '#d6d1c6' },
    { r: 162, fill: '#6c6862' },
    { r: 128, fill: '#cbc5b9' },
    { r: 92, fill: '#8b463d' },
    { r: 58, fill: '#dcd7cd' },
  ];
  rings.forEach((ring) => {
    ctx.beginPath();
    ctx.arc(c, c, ring.r, 0, Math.PI * 2);
    ctx.fillStyle = ring.fill;
    ctx.fill();
  });

  // Radial granite joint lines
  ctx.strokeStyle = 'rgba(70, 68, 64, 0.35)';
  ctx.lineWidth = 2;
  for (let a = 0; a < 16; a++) {
    const ang = (a / 16) * Math.PI * 2;
    ctx.beginPath();
    ctx.moveTo(c + Math.cos(ang) * 58, c + Math.sin(ang) * 58);
    ctx.lineTo(c + Math.cos(ang) * 250, c + Math.sin(ang) * 250);
    ctx.stroke();
  }

  const tex = finalizeTexture(canvas, { srgb: true });
  tex.wrapS = THREE.ClampToEdgeWrapping;
  tex.wrapT = THREE.ClampToEdgeWrapping;
  cache.set(key, tex);
  return tex;
}

/**
 * Granite plaza paving slab grid.
 */
export function createPlazaTexture(repeatX = 12, repeatY = 12) {
  const key = `plaza_${repeatX}_${repeatY}`;
  if (cache.has(key)) return cache.get(key);

  const s = 512;
  const canvas = makeCanvas(s, s);
  const ctx = canvas.getContext('2d');

  ctx.fillStyle = '#cfcbc2';
  ctx.fillRect(0, 0, s, s);

  const cells = 8;
  const step = s / cells;
  for (let y = 0; y < cells; y++) {
    for (let x = 0; x < cells; x++) {
      const shade = 198 + Math.floor(hash2d(x, y, 5) * 18);
      ctx.fillStyle = `rgb(${shade}, ${shade - 3}, ${shade - 9})`;
      ctx.fillRect(x * step + 1, y * step + 1, step - 2, step - 2);
    }
  }

  const tex = finalizeTexture(canvas, { repeatX, repeatY, srgb: true });
  cache.set(key, tex);
  return tex;
}

/**
 * Interlocking terracotta & tan brick walkway texture (Siyuan Lake & North Complex forecourt).
 */
export function createBrickWalkwayTexture(repeatX = 8, repeatY = 8) {
  const key = `brick_walk_${repeatX}_${repeatY}`;
  if (cache.has(key)) return cache.get(key);

  const s = 512;
  const canvas = makeCanvas(s, s);
  const ctx = canvas.getContext('2d');

  ctx.fillStyle = '#9c6c5d';
  ctx.fillRect(0, 0, s, s);

  const bw = 32;
  const bh = 16;
  for (let row = 0; row < s / bh; row++) {
    const offset = (row % 2) * (bw * 0.5);
    for (let col = -1; col < s / bw + 1; col++) {
      const n = hash2d(col, row, 29);
      ctx.fillStyle = n > 0.65 ? '#b37a67' : n > 0.3 ? '#9f6b5a' : '#8d6458';
      ctx.fillRect(col * bw + offset + 1, row * bh + 1, bw - 2, bh - 2);
    }
  }

  const tex = finalizeTexture(canvas, { repeatX, repeatY, srgb: true });
  cache.set(key, tex);
  return tex;
}

/**
 * Lush campus grass / Bashang lawn texture.
 */
export function createGrassTexture(repeatX = 28, repeatY = 20, darkTone = false) {
  const key = `grass_${repeatX}_${repeatY}_${darkTone}`;
  if (cache.has(key)) return cache.get(key);

  const s = 512;
  const canvas = makeCanvas(s, s);
  const ctx = canvas.getContext('2d');

  ctx.fillStyle = darkTone ? '#476e37' : '#578242';
  ctx.fillRect(0, 0, s, s);

  for (let i = 0; i < 4500; i++) {
    const x = hash2d(i, 1, 91) * s;
    const y = hash2d(i, 2, 91) * s;
    const r = hash2d(i, 3, 91);
    ctx.fillStyle = r > 0.5 ? 'rgba(130, 178, 86, 0.16)' : 'rgba(42, 74, 30, 0.16)';
    ctx.fillRect(x, y, 4, 4);
  }

  const tex = finalizeTexture(canvas, { repeatX, repeatY, srgb: true });
  cache.set(key, tex);
  return tex;
}

/**
 * Clean campus asphalt texture.
 */
export function createAsphaltTexture(repeatX = 20, repeatY = 20) {
  const key = `asphalt_${repeatX}_${repeatY}`;
  if (cache.has(key)) return cache.get(key);

  const s = 256;
  const canvas = makeCanvas(s, s);
  const ctx = canvas.getContext('2d');

  ctx.fillStyle = '#40454d';
  ctx.fillRect(0, 0, s, s);
  for (let i = 0; i < 2000; i++) {
    ctx.fillStyle = i % 2 === 0 ? 'rgba(255,255,255,0.04)' : 'rgba(0,0,0,0.08)';
    ctx.fillRect(hash2d(i, 5, 3) * s, hash2d(i, 6, 3) * s, 2, 2);
  }

  const tex = finalizeTexture(canvas, { repeatX, repeatY, srgb: true });
  cache.set(key, tex);
  return tex;
}

/**
 * SW Parking lot asphalt texture with crisp painted parking spaces.
 */
export function createParkingLotTexture() {
  const key = 'parking_lot';
  if (cache.has(key)) return cache.get(key);

  const w = 512;
  const h = 512;
  const canvas = makeCanvas(w, h);
  const ctx = canvas.getContext('2d');

  ctx.fillStyle = '#3f444c';
  ctx.fillRect(0, 0, w, h);

  ctx.strokeStyle = '#e8e6dc';
  ctx.lineWidth = 3;

  // 3 rows of vertical parking bays
  const rowYs = [45, 220, 395];
  rowYs.forEach((ry) => {
    ctx.beginPath();
    ctx.moveTo(40, ry);
    ctx.lineTo(w - 40, ry);
    ctx.stroke();
    for (let x = 40; x <= w - 40; x += 36) {
      ctx.beginPath();
      ctx.moveTo(x, ry);
      ctx.lineTo(x, ry + 56);
      ctx.stroke();
    }
  });

  const tex = finalizeTexture(canvas, { srgb: true });
  tex.wrapS = THREE.ClampToEdgeWrapping;
  tex.wrapT = THREE.ClampToEdgeWrapping;
  cache.set(key, tex);
  return tex;
}

/**
 * Procedural organic foliage cluster alpha-cutout texture for realistic trees.
 */
export function createFoliageTexture(kind = 'poplar') {
  const key = `foliage_${kind}`;
  if (cache.has(key)) return cache.get(key);

  const s = 256;
  const canvas = makeCanvas(s, s);
  const ctx = canvas.getContext('2d');
  ctx.clearRect(0, 0, s, s);

  const palettes = {
    spruce: ['#1c3d22', '#264f2d', '#316137', '#17331c'],
    poplar: ['#345c2a', '#447234', '#56873f', '#2b4d22'],
    willow: ['#426f32', '#56883e', '#6da14c', '#365e28'],
  };
  const colors = palettes[kind] || palettes.poplar;

  const count = kind === 'spruce' ? 320 : 240;
  for (let i = 0; i < count; i++) {
    const ang = hash2d(i, 1, 7) * Math.PI * 2;
    const rad = Math.sqrt(hash2d(i, 2, 7)) * (s * 0.44);
    const lx = s * 0.5 + Math.cos(ang) * rad;
    const ly = s * 0.5 + Math.sin(ang) * rad;
    ctx.fillStyle = colors[i % colors.length];
    ctx.save();
    ctx.translate(lx, ly);
    ctx.rotate(hash2d(i, 3, 7) * Math.PI * 2);
    ctx.beginPath();
    if (kind === 'spruce') {
      ctx.ellipse(0, 0, 12, 3.5, 0, 0, Math.PI * 2);
    } else if (kind === 'willow') {
      ctx.ellipse(0, 0, 15, 5.2, 0, 0, Math.PI * 2);
    } else {
      ctx.ellipse(0, 0, 11, 7.5, 0, 0, Math.PI * 2);
    }
    ctx.fill();
    ctx.restore();
  }

  const tex = finalizeTexture(canvas, { srgb: true });
  tex.wrapS = THREE.ClampToEdgeWrapping;
  tex.wrapT = THREE.ClampToEdgeWrapping;
  cache.set(key, tex);
  return tex;
}

/**
 * Natural vertical tree bark texture.
 */
export function createBarkTexture() {
  const key = 'tree_bark';
  if (cache.has(key)) return cache.get(key);

  const s = 128;
  const canvas = makeCanvas(s, s);
  const ctx = canvas.getContext('2d');
  ctx.fillStyle = '#534132';
  ctx.fillRect(0, 0, s, s);
  for (let i = 0; i < 160; i++) {
    const x = hash2d(i, 1, 31) * s;
    const y = hash2d(i, 2, 31) * s;
    const h = 16 + hash2d(i, 3, 31) * 32;
    ctx.fillStyle = i % 2 === 0 ? 'rgba(28,18,12,0.4)' : 'rgba(135,112,92,0.22)';
    ctx.fillRect(x, y, 2.5, h);
  }
  const tex = finalizeTexture(canvas, { repeatX: 2, repeatY: 4, srgb: true });
  cache.set(key, tex);
  return tex;
}

/**
 * Water ripple bump map for realistic animated reflections on Siyuan Lake.
 */
export function createWaterBumpTexture() {
  const key = 'water_bump';
  if (cache.has(key)) return cache.get(key);

  const s = 256;
  const canvas = makeCanvas(s, s);
  const ctx = canvas.getContext('2d');
  const img = ctx.createImageData(s, s);
  for (let y = 0; y < s; y++) {
    for (let x = 0; x < s; x++) {
      const u = (x / s) * Math.PI * 2;
      const v = (y / s) * Math.PI * 2;
      const wave =
        Math.sin(u * 4 + Math.cos(v * 3)) * 0.45 +
        Math.cos(v * 6 - u * 2) * 0.35 +
        Math.sin((u + v) * 8) * 0.2;
      const val = Math.max(0, Math.min(255, Math.floor(128 + wave * 90)));
      const idx = (y * s + x) * 4;
      img.data[idx] = val;
      img.data[idx + 1] = val;
      img.data[idx + 2] = val;
      img.data[idx + 3] = 255;
    }
  }
  ctx.putImageData(img, 0, 0);
  const tex = finalizeTexture(canvas, { repeatX: 10, repeatY: 10, srgb: false });
  cache.set(key, tex);
  return tex;
}

/**
 * Granite rockery & earth texture for the hill beside Siyuan Lake.
 */
export function createRockTexture() {
  const key = 'granite_rock';
  if (cache.has(key)) return cache.get(key);

  const s = 256;
  const canvas = makeCanvas(s, s);
  const ctx = canvas.getContext('2d');
  ctx.fillStyle = '#7b7870';
  ctx.fillRect(0, 0, s, s);
  for (let i = 0; i < 2400; i++) {
    const x = hash2d(i, 1, 51) * s;
    const y = hash2d(i, 2, 51) * s;
    const sz = 2 + hash2d(i, 3, 51) * 6;
    const r = hash2d(i, 4, 51);
    ctx.fillStyle = r > 0.65 ? 'rgba(195,190,178,0.22)' : r > 0.3 ? 'rgba(72,68,62,0.28)' : 'rgba(110,104,92,0.25)';
    ctx.fillRect(x, y, sz, sz * 0.7);
  }
  const tex = finalizeTexture(canvas, { repeatX: 3, repeatY: 3, srgb: true });
  cache.set(key, tex);
  return tex;
}

/**
 * Soft realistic cumulus cloud puff sprite texture.
 */
export function createCloudSpriteTexture() {
  const key = 'cloud_sprite';
  if (cache.has(key)) return cache.get(key);

  const s = 256;
  const canvas = makeCanvas(s, s);
  const ctx = canvas.getContext('2d');
  ctx.clearRect(0, 0, s, s);

  const blobs = [
    [128, 134, 72, 0.55],
    [82, 146, 56, 0.45],
    [176, 144, 58, 0.45],
    [110, 108, 52, 0.5],
    [152, 112, 48, 0.45],
  ];
  blobs.forEach(([bx, by, r, alpha]) => {
    const g = ctx.createRadialGradient(bx, by, r * 0.1, bx, by, r);
    g.addColorStop(0, `rgba(255, 255, 255, ${alpha})`);
    g.addColorStop(0.55, `rgba(244, 248, 255, ${alpha * 0.55})`);
    g.addColorStop(1, 'rgba(240, 246, 255, 0)');
    ctx.fillStyle = g;
    ctx.beginPath();
    ctx.arc(bx, by, r, 0, Math.PI * 2);
    ctx.fill();
  });

  const tex = finalizeTexture(canvas, { srgb: true });
  tex.wrapS = THREE.ClampToEdgeWrapping;
  tex.wrapT = THREE.ClampToEdgeWrapping;
  cache.set(key, tex);
  return tex;
}
