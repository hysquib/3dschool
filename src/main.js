import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import './styles.css';
import { BUILDINGS, CAMERA_PRESETS } from './data/campusData.js';
import { buildEnvironment } from './scene/environment.js';
import { buildAllBuildings } from './scene/buildings.js';
import { buildLakeAndSports } from './scene/lakeAndSports.js';
import { buildVegetationAndProps } from './scene/vegetation.js';
import { setupLighting } from './scene/lighting.js';
import { createCampusCharacter } from './scene/character.js';
import { createMinimap } from './ui/minimap.js';
import { createHud } from './ui/hud.js';

const canvas = document.getElementById('campus-canvas');

// Renderer setup
const renderer = new THREE.WebGLRenderer({
  canvas,
  antialias: true,
  preserveDrawingBuffer: true,
  powerPreference: 'high-performance',
});

// Detect software WebGL rasterizers (e.g. headless SwiftShader / llvmpipe)
const gl = renderer.getContext();
const dbgExt = gl.getExtension('WEBGL_debug_renderer_info');
const gpuName = dbgExt
  ? gl.getParameter(dbgExt.UNMASKED_RENDERER_WEBGL)
  : gl.getParameter(gl.RENDERER);
const isSoftwareGL = /swiftshader|llvmpipe|software|mesa/i.test(String(gpuName || ''));

renderer.setPixelRatio(isSoftwareGL ? 1 : Math.min(window.devicePixelRatio || 1, 1.5));
renderer.setSize(window.innerWidth, window.innerHeight);
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFShadowMap;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.06;

// Scene & Camera
const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(46, window.innerWidth / window.innerHeight, 0.35, 2200);
const initialPreset = CAMERA_PRESETS[0];
camera.position.set(...initialPreset.pos);

// Orbit Controls
const controls = new OrbitControls(camera, canvas);
controls.enableDamping = true;
controls.dampingFactor = 0.08;
controls.target.set(...initialPreset.target);
controls.maxPolarAngle = Math.PI * 0.488;
controls.minDistance = 8;
controls.maxDistance = 680;
controls.update();

// Build 3D Campus World
const { sky } = buildEnvironment(scene);
const { nightMaterials, update: updateBuildings } = buildAllBuildings(scene);
const { floodlightMeshes, update: updateLake } = buildLakeAndSports(scene);
const { lampHeadMat } = buildVegetationAndProps(scene);
const character = createCampusCharacter(scene);
const lighting = setupLighting(scene, renderer, {
  sky,
  nightMaterials,
  lampHeadMat,
  floodlightMeshes,
  shadowSize: isSoftwareGL ? 1024 : 1536,
});

// Demand-driven render scheduler
let rafId = null;
let needsRender = true;
let uiDirty = true;
let lastRenderEndMs = 0;
let lastRenderCostMs = 16;

function scheduleTick() {
  if (rafId === null) {
    rafId = requestAnimationFrame(animate);
  }
}

function requestRender(withUi = false) {
  needsRender = true;
  if (withUi) uiDirty = true;
  scheduleTick();
}

controls.addEventListener('start', () => {
  flyAnim = null;
  requestRender(true);
});
controls.addEventListener('change', () => {
  requestRender(true);
});

// Smooth Camera Fly-To Transition
let flyAnim = null;
function flyTo(posArr, targetArr, duration = 0.9) {
  flyAnim = {
    startPos: camera.position.clone(),
    startTarget: controls.target.clone(),
    endPos: new THREE.Vector3(...posArr),
    endTarget: new THREE.Vector3(...targetArr),
    elapsed: 0,
    duration,
  };
  requestRender(true);
}

// Navigation State ('orbit' | 'walk' third-person / close-up character mode)
let navMode = 'orbit';
let camYaw = -Math.PI / 2;   // camera azimuth looking East (+X)
let camPitch = 0.2;          // gentle downward orbit pitch
let followDist = 7.2;        // wheel-adjustable from 1.2m (1st-person close-up) to 22m
let isDraggingCharCam = false;
let prevMouseX = 0;
let prevMouseY = 0;
const keysPressed = new Set();

function positionFollowCamera() {
  const charPos = character.state.pos;
  const focusY = charPos.y + 1.55;
  // Scroll in < 1.9m switches cleanly to first-person close-up inspection
  const isFirstPerson = followDist < 1.9;
  character.root.visible = !isFirstPerson;

  if (isFirstPerson) {
    camera.position.set(charPos.x, charPos.y + 1.68, charPos.z);
    const lookDir = new THREE.Vector3(
      -Math.sin(camYaw) * Math.cos(camPitch),
      -Math.sin(camPitch),
      -Math.cos(camYaw) * Math.cos(camPitch)
    );
    camera.lookAt(
      camera.position.x + lookDir.x * 10,
      camera.position.y + lookDir.y * 10,
      camera.position.z + lookDir.z * 10
    );
  } else {
    const horiz = Math.cos(camPitch) * followDist;
    const vert = Math.sin(camPitch) * followDist;
    const cx = charPos.x + Math.sin(camYaw) * horiz;
    const cz = charPos.z + Math.cos(camYaw) * horiz;
    const cy = Math.max(charPos.y + 0.8, focusY + vert);
    camera.position.set(cx, cy, cz);
    camera.lookAt(charPos.x, focusY, charPos.z);
  }
}

function enterWalkMode() {
  navMode = 'walk';
  flyAnim = null;
  controls.enabled = false;
  character.root.visible = true;

  // Spawn character at current focus target if inside campus, otherwise right inside West Gate looking toward Glass Corridor & Clock Tower!
  let tx = controls.target.x;
  let tz = controls.target.z;
  const dxLake = (tx - 161) / 38;
  const dzLake = (tz + 6) / 36;
  const inLake = dxLake * dxLake + dzLake * dzLake < 1.05;
  if (inLake) {
    // Snap cleanly onto the dry SW lakeside walkway facing the pavilion & hill
    tx = 132;
    tz = 34;
  }

  if (camera.position.y > 120 || tx < -240 || tx > 400 || tz < -190 || tz > 170) {
    character.setPosition(-186, -2);
    character.state.facingYaw = -Math.PI / 2;
    camYaw = -Math.PI / 2;
    camPitch = 0.16;
  } else {
    character.setPosition(tx, tz);
    const dx = camera.position.x - tx;
    const dz = camera.position.z - tz;
    camYaw = Math.atan2(dx, dz);
    camPitch = 0.18;
  }
  followDist = 7.2;
  positionFollowCamera();
  requestRender(true);
}

function enterOrbitMode() {
  navMode = 'orbit';
  character.root.visible = false;
  controls.enabled = true;
  controls.target.set(character.state.pos.x, character.state.pos.y + 2.0, character.state.pos.z);
  camera.position.set(
    character.state.pos.x + Math.sin(camYaw) * 24,
    character.state.pos.y + 18,
    character.state.pos.z + Math.cos(camYaw) * 24
  );
  controls.update();
  requestRender(true);
}

// HUD & Minimap
const minimap = createMinimap({
  canvas: document.getElementById('minimap-canvas'),
  onTeleport: (wx, wz) => {
    if (navMode === 'walk') {
      character.setPosition(wx, wz);
      positionFollowCamera();
      requestRender(true);
    } else {
      flyTo([wx - 48, 52, wz + 62], [wx, 4, wz], 0.85);
    }
  },
});

function selectBuildingById(id, fly = false) {
  const b = BUILDINGS.find((item) => item.id === id) || null;
  hud.showBuildingDetail(b);
  uiDirty = true;
  if (b && fly) {
    if (navMode === 'walk') {
      hud.setNavMode('orbit');
    }
    flyTo(b.cameraFocus.pos, b.cameraFocus.target, 0.9);
  } else {
    scheduleTick();
  }
}

const hud = createHud({
  onPresetSelect: (preset) => {
    if (navMode === 'walk') {
      hud.setNavMode('orbit');
    }
    flyTo(preset.pos, preset.target, 0.9);
  },
  onTimeSelect: (timeKey) => {
    lighting.applyPreset(timeKey);
    requestRender(false);
  },
  onModeChange: (mode) => {
    if (mode === 'walk' && navMode !== 'walk') enterWalkMode();
    if (mode === 'orbit' && navMode !== 'orbit') enterOrbitMode();
  },
  onBuildingSelect: (id, shouldFly) => selectBuildingById(id, shouldFly),
  onFocusBuilding: (b) => selectBuildingById(b.id, true),
});

document.getElementById('btn-toggle-labels').addEventListener('click', () => {
  requestRender(true);
});

// Pointer & Wheel interaction
const raycaster = new THREE.Raycaster();
const pointerDownPos = { x: 0, y: 0 };

canvas.addEventListener('pointerdown', (e) => {
  pointerDownPos.x = e.clientX;
  pointerDownPos.y = e.clientY;
  if (navMode === 'walk') {
    isDraggingCharCam = true;
    prevMouseX = e.clientX;
    prevMouseY = e.clientY;
  }
});

canvas.addEventListener('pointermove', (e) => {
  if (navMode === 'walk' && isDraggingCharCam) {
    const dx = e.clientX - prevMouseX;
    const dy = e.clientY - prevMouseY;
    prevMouseX = e.clientX;
    prevMouseY = e.clientY;
    camYaw -= dx * 0.0045;
    camPitch = Math.max(-0.28, Math.min(0.85, camPitch + dy * 0.0038));
    positionFollowCamera();
    requestRender(true);
  }
});

canvas.addEventListener(
  'wheel',
  (e) => {
    if (navMode === 'walk') {
      e.preventDefault();
      followDist = Math.max(1.2, Math.min(22, followDist + e.deltaY * 0.012));
      positionFollowCamera();
      requestRender(true);
    }
  },
  { passive: false }
);

window.addEventListener('pointerup', (e) => {
  isDraggingCharCam = false;
  if (e.target !== canvas) return;
  const dist = Math.hypot(e.clientX - pointerDownPos.x, e.clientY - pointerDownPos.y);
  if (dist > 5) return;

  const ndc = new THREE.Vector2(
    (e.clientX / window.innerWidth) * 2 - 1,
    -(e.clientY / window.innerHeight) * 2 + 1
  );
  raycaster.setFromCamera(ndc, camera);
  const hits = raycaster.intersectObjects(scene.children, true);
  for (let i = 0; i < hits.length; i++) {
    const bid = hits[i].object.userData?.buildingId;
    if (bid) {
      selectBuildingById(bid, false);
      return;
    }
  }
});

window.addEventListener('keydown', (e) => {
  keysPressed.add(e.code);
  if (navMode === 'walk') {
    if (e.code === 'Space') {
      e.preventDefault();
      character.jump();
    }
    scheduleTick();
  }
});
window.addEventListener('keyup', (e) => {
  keysPressed.delete(e.code);
});

window.addEventListener('resize', () => {
  camera.aspect = window.innerWidth / window.innerHeight;
  camera.updateProjectionMatrix();
  renderer.setSize(window.innerWidth, window.innerHeight);
  requestRender(true);
});

// Main Animation Loop
const clock = new THREE.Clock();

function animate() {
  rafId = null;
  const dt = Math.min(clock.getDelta(), 0.05);
  const elapsed = clock.elapsedTime;

  let activeMotion = false;

  if (flyAnim) {
    flyAnim.elapsed += dt;
    const t = Math.min(1, flyAnim.elapsed / flyAnim.duration);
    const ease = t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;
    camera.position.lerpVectors(flyAnim.startPos, flyAnim.endPos, ease);
    controls.target.lerpVectors(flyAnim.startTarget, flyAnim.endTarget, ease);
    if (t >= 1) flyAnim = null;
    activeMotion = true;
    uiDirty = true;
  }

  if (navMode === 'walk') {
    let forwardInput = 0;
    let rightInput = 0;
    if (keysPressed.has('KeyW') || keysPressed.has('ArrowUp')) forwardInput += 1;
    if (keysPressed.has('KeyS') || keysPressed.has('ArrowDown')) forwardInput -= 1;
    if (keysPressed.has('KeyD') || keysPressed.has('ArrowRight')) rightInput += 1;
    if (keysPressed.has('KeyA') || keysPressed.has('ArrowLeft')) rightInput -= 1;

    const sprinting = keysPressed.has('ShiftLeft') || keysPressed.has('ShiftRight');
    // Forward direction of follow camera on XZ plane: (-sin(camYaw), -cos(camYaw))
    const fwdX = -Math.sin(camYaw);
    const fwdZ = -Math.cos(camYaw);
    const rgtX = Math.cos(camYaw);
    const rgtZ = -Math.sin(camYaw);

    const moveX = fwdX * forwardInput + rgtX * rightInput;
    const moveZ = fwdZ * forwardInput + rgtZ * rightInput;

    const isMoving = Math.abs(forwardInput) > 0 || Math.abs(rightInput) > 0 || !character.state.isGrounded;
    character.update(dt, moveX, moveZ, sprinting);
    positionFollowCamera();
    if (isMoving) {
      activeMotion = true;
      uiDirty = true;
    }
  } else {
    if (controls.update()) {
      activeMotion = true;
      uiDirty = true;
    }
  }

  const nowMs = performance.now();
  const ambientDue = !isSoftwareGL && nowMs - lastRenderEndMs >= Math.max(70, lastRenderCostMs * 5);

  if (needsRender || activeMotion || ambientDue) {
    const t0 = performance.now();
    sky.update(dt);
    updateBuildings(elapsed);
    updateLake(elapsed);
    renderer.render(scene, camera);
    const t1 = performance.now();
    lastRenderEndMs = t1;
    lastRenderCostMs = Math.min(600, t1 - t0);
    needsRender = false;
  }

  if (uiDirty) {
    hud.updateLabels(camera, window.innerWidth, window.innerHeight);
    const lookTarget =
      navMode === 'walk'
        ? new THREE.Vector3(
            character.state.pos.x - Math.sin(camYaw) * 40,
            character.state.pos.y,
            character.state.pos.z - Math.cos(camYaw) * 40
          )
        : controls.target;
    const mapPos = navMode === 'walk' ? character.state.pos : camera.position;
    minimap.draw(mapPos, lookTarget, hud.getSelectedId());
    uiDirty = false;
  }

  if (!isSoftwareGL || activeMotion || flyAnim || needsRender) {
    scheduleTick();
  }
}

scheduleTick();
