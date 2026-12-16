import { CAMPUS_POLYGON } from '../data/campusData.js';

const WORLD_MIN_X = -250;
const WORLD_MAX_X = 430;
const WORLD_MIN_Z = -205;
const WORLD_MAX_Z = 180;

export function createMinimap({ canvas, onTeleport }) {
  const ctx = canvas.getContext('2d');
  const w = canvas.width;
  const h = canvas.height;

  function worldToMap(x, z) {
    const pad = 10;
    const mx = pad + ((x - WORLD_MIN_X) / (WORLD_MAX_X - WORLD_MIN_X)) * (w - pad * 2);
    const my = pad + ((z - WORLD_MIN_Z) / (WORLD_MAX_Z - WORLD_MIN_Z)) * (h - pad * 2);
    return [mx, my];
  }

  function mapToWorld(mx, my) {
    const pad = 10;
    const x = WORLD_MIN_X + ((mx - pad) / (w - pad * 2)) * (WORLD_MAX_X - WORLD_MIN_X);
    const z = WORLD_MIN_Z + ((my - pad) / (h - pad * 2)) * (WORLD_MAX_Z - WORLD_MIN_Z);
    return [x, z];
  }

  canvas.addEventListener('click', (e) => {
    const rect = canvas.getBoundingClientRect();
    const mx = ((e.clientX - rect.left) / rect.width) * w;
    const my = ((e.clientY - rect.top) / rect.height) * h;
    const [wx, wz] = mapToWorld(mx, my);
    onTeleport(wx, wz);
  });

  function drawRect(x, z, rw, rd, color) {
    const [x0, y0] = worldToMap(x - rw * 0.5, z - rd * 0.5);
    const [x1, y1] = worldToMap(x + rw * 0.5, z + rd * 0.5);
    ctx.fillStyle = color;
    ctx.fillRect(x0, y0, x1 - x0, y1 - y0);
  }

  function draw(cameraPos, targetPos, selectedId) {
    ctx.clearRect(0, 0, w, h);

    // Background
    ctx.fillStyle = '#15202e';
    ctx.fillRect(0, 0, w, h);

    // Campus trapezoidal lawn
    ctx.beginPath();
    CAMPUS_POLYGON.forEach(([x, z], idx) => {
      const [mx, my] = worldToMap(x, z);
      if (idx === 0) ctx.moveTo(mx, my);
      else ctx.lineTo(mx, my);
    });
    ctx.closePath();
    ctx.fillStyle = '#2d4b37';
    ctx.fill();
    ctx.strokeStyle = 'rgba(255,255,255,0.22)';
    ctx.lineWidth = 1;
    ctx.stroke();

    // Plazas & axes
    drawRect(-98, -2, 196, 18, 'rgba(215, 210, 198, 0.35)');
    drawRect(0, 44, 22, 168, 'rgba(215, 210, 198, 0.35)');

    // Siyuan Lake & East-bank Hill
    const [lx, ly] = worldToMap(159, -8);
    ctx.fillStyle = '#4a98ba';
    ctx.beginPath();
    ctx.ellipse(lx, ly, 14, 14, 0, 0, Math.PI * 2);
    ctx.fill();
    const [hx, hy] = worldToMap(216, 16);
    ctx.fillStyle = selectedId === 'siyuan_hill' ? '#ffd166' : '#4a7a48';
    ctx.beginPath();
    ctx.ellipse(hx, hy, 8, 10, 0, 0, Math.PI * 2);
    ctx.fill();

    // West Gate Left-Side Glass Corridor
    drawRect(-145, -18, 54, 7, selectedId === 'glass_corridor' ? '#ffd166' : '#9ed4f0');

    // 400m Track & Football pitch
    const [tx, ty] = worldToMap(334, -40);
    ctx.fillStyle = '#b4533c';
    ctx.beginPath();
    ctx.roundRect(tx - 16, ty - 29, 32, 58, 14);
    ctx.fill();
    ctx.fillStyle = '#368044';
    ctx.fillRect(tx - 10, ty - 17, 20, 34);

    // NE 6 Basketball Courts
    drawRect(323, -151, 105, 41, '#2b7778');

    // Buildings
    const darkRoof = '#8e96a3';
    const blueRoof = '#6fa4d8';
    drawRect(-54, -34, 68, 20, selectedId === 'teaching_nw' ? '#ffd166' : darkRoof);
    drawRect(-54, 26, 68, 20, selectedId === 'teaching_sw' ? '#ffd166' : darkRoof);
    drawRect(57, -34, 68, 20, selectedId === 'teaching_ne' ? '#ffd166' : darkRoof);
    drawRect(57, 26, 68, 20, selectedId === 'teaching_se' ? '#ffd166' : darkRoof);
    drawRect(-148, 38, 76, 21, selectedId === 'observatory_lab' ? '#ffd166' : darkRoof);
    drawRect(2, -40, 22, 34, blueRoof);
    drawRect(2, -134, 82, 48, selectedId === 'north_complex' ? '#ffd166' : blueRoof);

    // 4 Blue Dorms
    drawRect(-88, -155, 70, 18, selectedId === 'dorm_nw1' ? '#ffd166' : blueRoof);
    drawRect(-88, -100, 70, 18, selectedId === 'dorm_nw2' ? '#ffd166' : blueRoof);
    drawRect(91, -155, 70, 18, selectedId === 'dorm_ne1' ? '#ffd166' : blueRoof);
    drawRect(91, -100, 70, 18, selectedId === 'dorm_ne2' ? '#ffd166' : blueRoof);

    // Logistics, Sheds, Canteen, Gym
    drawRect(-164, -149, 68, 20, darkRoof);
    drawRect(-168, -99, 72, 48, '#cbd4df');
    drawRect(189, -144, 66, 28, darkRoof);
    drawRect(188, -96, 70, 28, darkRoof);

    // Clock Tower center marker
    const [cx, cy] = worldToMap(0, 0);
    ctx.fillStyle = '#e05548';
    ctx.beginPath();
    ctx.arc(cx, cy, 3.2, 0, Math.PI * 2);
    ctx.fill();

    // Camera position & viewing direction cone
    const clampedX = Math.max(WORLD_MIN_X, Math.min(WORLD_MAX_X, cameraPos.x));
    const clampedZ = Math.max(WORLD_MIN_Z, Math.min(WORLD_MAX_Z, cameraPos.z));
    const [camX, camY] = worldToMap(clampedX, clampedZ);
    const [tgtX, tgtY] = worldToMap(targetPos.x, targetPos.z);
    const ang = Math.atan2(tgtY - camY, tgtX - camX);

    ctx.fillStyle = 'rgba(96, 165, 250, 0.28)';
    ctx.beginPath();
    ctx.moveTo(camX, camY);
    ctx.arc(camX, camY, 22, ang - 0.45, ang + 0.45);
    ctx.closePath();
    ctx.fill();

    ctx.fillStyle = '#60a5fa';
    ctx.strokeStyle = '#ffffff';
    ctx.lineWidth = 1.5;
    ctx.beginPath();
    ctx.arc(camX, camY, 4, 0, Math.PI * 2);
    ctx.fill();
    ctx.stroke();
  }

  return { draw };
}
