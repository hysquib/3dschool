import * as THREE from 'three';
import { CAMPUS_POLYGON } from '../data/campusData.js';
import {
  createAsphaltTexture,
  createBrickWalkwayTexture,
  createCloudSpriteTexture,
  createGrassTexture,
  createMedallionTexture,
  createParkingLotTexture,
  createPlazaTexture,
  createSignTexture,
} from './textures.js';

// Map world (x, z) -> 2D Shape (x, -z) before rotation.x = -Math.PI / 2
function shapeFromXZ(pts) {
  const shape = new THREE.Shape();
  pts.forEach(([x, z], i) => {
    if (i === 0) shape.moveTo(x, -z);
    else shape.lineTo(x, -z);
  });
  shape.closePath();
  return shape;
}

// Re-scale ShapeGeometry UVs from world meters into UV tile space
function scaleShapeUVs(geo, scaleU = 0.05, scaleV = 0.05) {
  const uv = geo.attributes.uv;
  for (let i = 0; i < uv.count; i++) {
    uv.setXY(i, uv.getX(i) * scaleU, uv.getY(i) * scaleV);
  }
  uv.needsUpdate = true;
}

function addFlatPlane(parent, w, d, x, y, z, mat, rotY = 0, receiveShadow = true) {
  const geo = new THREE.PlaneGeometry(w, d);
  geo.rotateX(-Math.PI / 2);
  const mesh = new THREE.Mesh(geo, mat);
  mesh.position.set(x, y, z);
  mesh.rotation.y = rotY;
  mesh.receiveShadow = receiveShadow;
  parent.add(mesh);
  return mesh;
}

function addRoadStrip(parent, x1, z1, x2, z2, width, y, mat, dashed = true) {
  const dx = x2 - x1;
  const dz = z2 - z1;
  const len = Math.hypot(dx, dz);
  const angle = Math.atan2(dx, dz);
  const cx = (x1 + x2) * 0.5;
  const cz = (z1 + z2) * 0.5;

  const group = new THREE.Group();
  const roadGeo = new THREE.PlaneGeometry(width, len);
  roadGeo.rotateX(-Math.PI / 2);
  const roadMesh = new THREE.Mesh(roadGeo, mat);
  roadMesh.receiveShadow = true;
  group.add(roadMesh);

  if (dashed) {
    const dashCount = Math.floor(len / 12);
    const dashGeo = new THREE.PlaneGeometry(0.28, 5.2);
    dashGeo.rotateX(-Math.PI / 2);
    const dashMat = new THREE.MeshStandardMaterial({
      color: 0xf1e8c8,
      roughness: 0.75,
    });
    const inst = new THREE.InstancedMesh(dashGeo, dashMat, Math.max(1, dashCount));
    const dummy = new THREE.Object3D();
    for (let i = 0; i < dashCount; i++) {
      const zOff = -len * 0.5 + 6 + i * 12;
      dummy.position.set(0, 0.015, zOff);
      dummy.updateMatrix();
      inst.setMatrixAt(i, dummy.matrix);
    }
    group.add(inst);
  }

  group.position.set(cx, y, cz);
  group.rotation.y = angle;
  parent.add(group);
  return group;
}

/**
 * Sky dome with shader gradient, drifting cloud layer, and night starfield.
 */
function buildSkyAndAtmosphere(scene) {
  const skyGeo = new THREE.SphereGeometry(1350, 32, 20);
  const skyUniforms = {
    uTopColor: { value: new THREE.Color('#2b6cb5') },
    uHorizonColor: { value: new THREE.Color('#c9e3f7') },
    uBottomColor: { value: new THREE.Color('#8e9c84') },
    uSunDir: { value: new THREE.Vector3(195, 295, 175).normalize() },
    uSunColor: { value: new THREE.Color('#fff4d8') },
    uSunGlow: { value: 0.75 },
  };

  const skyMat = new THREE.ShaderMaterial({
    uniforms: skyUniforms,
    side: THREE.BackSide,
    depthWrite: false,
    vertexShader: `
      varying vec3 vWorldPos;
      void main() {
        vec4 wp = modelMatrix * vec4(position, 1.0);
        vWorldPos = wp.xyz;
        gl_Position = projectionMatrix * viewMatrix * wp;
      }
    `,
    fragmentShader: `
      uniform vec3 uTopColor;
      uniform vec3 uHorizonColor;
      uniform vec3 uBottomColor;
      uniform vec3 uSunDir;
      uniform vec3 uSunColor;
      uniform float uSunGlow;
      varying vec3 vWorldPos;
      void main() {
        vec3 dir = normalize(vWorldPos);
        float h = dir.y;
        vec3 col = h >= 0.0
          ? mix(uHorizonColor, uTopColor, pow(clamp(h, 0.0, 1.0), 0.54))
          : mix(uHorizonColor, uBottomColor, pow(clamp(-h * 3.0, 0.0, 1.0), 0.7));

        // Atmospheric solar scattering & crisp solar disc
        float sunDot = max(dot(dir, normalize(uSunDir)), 0.0);
        float mie = pow(sunDot, 12.0) * 0.28 + pow(sunDot, 180.0) * 0.65;
        float disc = smoothstep(0.9991, 0.9996, sunDot) * 1.2;
        col += uSunColor * (mie + disc) * uSunGlow * smoothstep(-0.08, 0.08, h);

        gl_FragColor = vec4(col, 1.0);
      }
    `,
  });
  const skyMesh = new THREE.Mesh(skyGeo, skyMat);
  scene.add(skyMesh);

  // Soft photographic cumulus cloud sprites
  const cloudGroup = new THREE.Group();
  const cloudTex = createCloudSpriteTexture();
  const cloudMat = new THREE.SpriteMaterial({
    map: cloudTex,
    color: 0xffffff,
    transparent: true,
    opacity: 0.78,
    depthWrite: false,
  });

  const clouds = [];
  for (let i = 0; i < 20; i++) {
    const cg = new THREE.Group();
    const angle = (i / 20) * Math.PI * 2;
    const dist = 420 + (i % 4) * 155;
    cg.position.set(
      Math.cos(angle) * dist,
      275 + (i % 3) * 42,
      Math.sin(angle) * dist
    );
    const sp = new THREE.Sprite(cloudMat);
    const sw = 180 + (i % 4) * 55;
    sp.scale.set(sw, sw * 0.44, 1);
    cg.add(sp);
    cloudGroup.add(cg);
    clouds.push({ group: cg, speed: 1.4 + (i % 4) * 0.5 });
  }
  scene.add(cloudGroup);

  // Night starfield
  const starCount = 1100;
  const starPos = new Float32Array(starCount * 3);
  for (let i = 0; i < starCount; i++) {
    const theta = Math.random() * Math.PI * 2;
    const phi = Math.acos(0.12 + Math.random() * 0.88);
    const r = 1180;
    starPos[i * 3] = r * Math.sin(phi) * Math.cos(theta);
    starPos[i * 3 + 1] = r * Math.cos(phi);
    starPos[i * 3 + 2] = r * Math.sin(phi) * Math.sin(theta);
  }
  const starGeo = new THREE.BufferGeometry();
  starGeo.setAttribute('position', new THREE.BufferAttribute(starPos, 3));
  const starMat = new THREE.PointsMaterial({
    color: 0xf4f7ff,
    size: 3.4,
    transparent: true,
    opacity: 0,
    depthWrite: false,
  });
  const stars = new THREE.Points(starGeo, starMat);
  scene.add(stars);

  return {
    skyUniforms,
    cloudMat,
    starMat,
    update(dt) {
      clouds.forEach((c) => {
        c.group.position.x += c.speed * dt;
        if (c.group.position.x > 850) c.group.position.x = -850;
      });
    },
  };
}

/**
 * Perimeter brick stone piers & wrought-iron fence leaving openings at gates.
 */
function buildPerimeterFence(parent) {
  const pierPositions = [];
  const railSegments = [];

  const isGateOpening = (x, z, edgeIdx) => {
    // Edge 5 (-50,154)->(-208,159) or Edge 4 (45,152)->(-50,154): South Gate at X in [-36, +36]
    if ((edgeIdx === 4 || edgeIdx === 5) && Math.abs(x) < 38) return true;
    // Edge 6 (-208,159)->(-228,-183): West Gate at Z in [-25, +21]
    if (edgeIdx === 6 && z > -25 && z < 21) return true;
    // Edge 0 (-228,-183)->(390,-186): NW service entrance & NE service entrance
    if (edgeIdx === 0 && ((x > -176 && x < -156) || (x > 215 && x < 236))) return true;
    return false;
  };

  for (let e = 0; e < CAMPUS_POLYGON.length; e++) {
    const [x1, z1] = CAMPUS_POLYGON[e];
    const [x2, z2] = CAMPUS_POLYGON[(e + 1) % CAMPUS_POLYGON.length];
    const len = Math.hypot(x2 - x1, z2 - z1);
    const steps = Math.max(2, Math.round(len / 8));
    const angle = Math.atan2(x2 - x1, z2 - z1);

    for (let i = 0; i < steps; i++) {
      const t0 = i / steps;
      const t1 = (i + 1) / steps;
      const px = x1 + (x2 - x1) * t0;
      const pz = z1 + (z2 - z1) * t0;
      const mx = x1 + (x2 - x1) * ((t0 + t1) * 0.5);
      const mz = z1 + (z2 - z1) * ((t0 + t1) * 0.5);
      const segLen = len / steps;

      if (!isGateOpening(px, pz, e)) {
        pierPositions.push([px, pz]);
      }
      if (!isGateOpening(mx, mz, e)) {
        railSegments.push({ x: mx, z: mz, angle, len: segLen });
      }
    }
  }

  const dummy = new THREE.Object3D();

  // Dark grey stone fence piers
  const pierGeo = new THREE.BoxGeometry(0.65, 2.35, 0.65);
  const pierMat = new THREE.MeshStandardMaterial({ color: 0x5d626a, roughness: 0.85 });
  const pierInst = new THREE.InstancedMesh(pierGeo, pierMat, pierPositions.length);
  pierInst.castShadow = false;
  pierInst.receiveShadow = true;
  pierPositions.forEach(([x, z], idx) => {
    dummy.position.set(x, 1.175, z);
    dummy.rotation.set(0, 0, 0);
    dummy.scale.set(1, 1, 1);
    dummy.updateMatrix();
    pierInst.setMatrixAt(idx, dummy.matrix);
  });
  parent.add(pierInst);

  // Low stone plinth + wrought iron dark railing wall
  const baseGeo = new THREE.BoxGeometry(0.32, 0.65, 1);
  const baseMat = new THREE.MeshStandardMaterial({ color: 0x7a7e84, roughness: 0.85 });
  const baseInst = new THREE.InstancedMesh(baseGeo, baseMat, railSegments.length);
  baseInst.receiveShadow = true;

  const railGeo = new THREE.BoxGeometry(0.08, 1.45, 1);
  const railMat = new THREE.MeshStandardMaterial({
    color: 0x252a30,
    roughness: 0.5,
    metalness: 0.55,
    transparent: true,
    opacity: 0.82,
  });
  const railInst = new THREE.InstancedMesh(railGeo, railMat, railSegments.length);

  railSegments.forEach((seg, idx) => {
    dummy.position.set(seg.x, 0.325, seg.z);
    dummy.rotation.set(0, seg.angle, 0);
    dummy.scale.set(1, 1, seg.len);
    dummy.updateMatrix();
    baseInst.setMatrixAt(idx, dummy.matrix);

    dummy.position.set(seg.x, 1.38, seg.z);
    dummy.updateMatrix();
    railInst.setMatrixAt(idx, dummy.matrix);
  });
  parent.add(baseInst, railInst);
}

/**
 * Stylized surrounding Zhangbei context: Yuanzhongdu Museum (east across Chahar St) & northern residential blocks.
 */
function buildSurroundingContext(parent) {
  const ctxGroup = new THREE.Group();

  // 元中都博物馆 (across 察哈尔大街 to the east, X ~ +495, Z ~ -60, IMG_5972 warm sandy-ochre battered fortress)
  const museumMat = new THREE.MeshStandardMaterial({ color: 0xd4c09b, roughness: 0.86 });
  const museumDarkMat = new THREE.MeshStandardMaterial({ color: 0x454a52, roughness: 0.8 });
  const museumBase = new THREE.Mesh(new THREE.BoxGeometry(92, 1.4, 90), museumDarkMat);
  museumBase.position.set(495, 0.4, -62);
  ctxGroup.add(museumBase);

  // Battered trapezoidal fortress corner pavilions & central hall visible from the football pitch (IMG_5972)
  const batteredGeo = new THREE.CylinderGeometry(16, 20, 18, 4);
  batteredGeo.rotateY(Math.PI / 4);
  [
    [474, 9, -86, 1.1, 1.0, 1.1],
    [474, 9, -38, 1.1, 1.15, 1.1],
    [516, 9, -86, 1.1, 0.95, 1.1],
    [516, 9, -38, 1.1, 1.0, 1.1],
    [495, 11, -62, 1.4, 1.2, 1.4],
  ].forEach(([x, y, z, sx, sy, sz]) => {
    const m = new THREE.Mesh(batteredGeo, museumMat);
    m.scale.set(sx, sy, sz);
    m.position.set(x, y, z);
    m.castShadow = true;
    m.receiveShadow = true;
    ctxGroup.add(m);
  });

  // Distant residential blocks north of 兴石路 (Z = -245 & -295)
  const aptWallMat = new THREE.MeshStandardMaterial({ color: 0xc2bdb3, roughness: 0.92 });
  const aptRoofMat = new THREE.MeshStandardMaterial({ color: 0x825951, roughness: 0.88 });
  const aptGeo = new THREE.BoxGeometry(58, 16, 14);
  const aptRoofGeo = new THREE.BoxGeometry(59, 2.2, 15);
  const xs = [-170, -85, 0, 85, 170, 255];
  const zs = [-240, -292];
  const dummy = new THREE.Object3D();
  const aptInst = new THREE.InstancedMesh(aptGeo, aptWallMat, xs.length * zs.length);
  const roofInst = new THREE.InstancedMesh(aptRoofGeo, aptRoofMat, xs.length * zs.length);
  let idx = 0;
  zs.forEach((z) => {
    xs.forEach((x) => {
      dummy.position.set(x, 8.5, z);
      dummy.updateMatrix();
      aptInst.setMatrixAt(idx, dummy.matrix);
      dummy.position.set(x, 18.5, z);
      dummy.updateMatrix();
      roofInst.setMatrixAt(idx, dummy.matrix);
      idx++;
    });
  });
  ctxGroup.add(aptInst, roofInst);

  parent.add(ctxGroup);
}

/**
 * SW Parking Lot with painted stalls & stylized parked cars + SW Formal Parterre Garden.
 */
function buildSWPlazasAndParking(parent) {
  // SW Parking Lot (-170, +109)
  const parkMat = new THREE.MeshStandardMaterial({
    map: createParkingLotTexture(),
    roughness: 0.85,
  });
  addFlatPlane(parent, 78, 62, -170, 0.06, 109, parkMat);

  // Stylized parked cars in SW lot
  const carColors = [0xd9dde2, 0x2f3742, 0x8c2d2d, 0x3b5c7d, 0xb8b2a6, 0x454b54];
  const bodyGeo = new THREE.BoxGeometry(1.9, 0.75, 4.1);
  const cabinGeo = new THREE.BoxGeometry(1.6, 0.55, 2.2);
  const carMat = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.35, metalness: 0.45 });
  const cabinMat = new THREE.MeshStandardMaterial({ color: 0x26323f, roughness: 0.2, metalness: 0.6 });

  const carSlots = [];
  const rowZs = [86, 109, 132];
  rowZs.forEach((rz, ri) => {
    for (let c = 0; c < 8; c++) {
      if ((ri + c) % 3 === 0) continue; // realistic partial occupancy
      carSlots.push([-198 + c * 7.6, rz]);
    }
  });

  const bodyInst = new THREE.InstancedMesh(bodyGeo, carMat, carSlots.length);
  const cabinInst = new THREE.InstancedMesh(cabinGeo, cabinMat, carSlots.length);
  bodyInst.castShadow = true;
  const dummy = new THREE.Object3D();
  const color = new THREE.Color();

  carSlots.forEach(([cx, cz], i) => {
    dummy.position.set(cx, 0.45, cz);
    dummy.rotation.set(0, 0, 0);
    dummy.updateMatrix();
    bodyInst.setMatrixAt(i, dummy.matrix);
    color.setHex(carColors[i % carColors.length]);
    bodyInst.setColorAt(i, color);

    dummy.position.set(cx, 1.02, cz - 0.1);
    dummy.updateMatrix();
    cabinInst.setMatrixAt(i, dummy.matrix);
  });
  if (bodyInst.instanceColor) bodyInst.instanceColor.needsUpdate = true;
  parent.add(bodyInst, cabinInst);

  // SW Formal Parterre Garden (-85, +112, 64x64m)
  const gardenPlazaMat = new THREE.MeshStandardMaterial({
    map: createBrickWalkwayTexture(8, 8),
    roughness: 0.86,
  });
  // Cross pathways & outer perimeter frame
  addFlatPlane(parent, 64, 6, -85, 0.09, 112, gardenPlazaMat);
  addFlatPlane(parent, 6, 64, -85, 0.09, 112, gardenPlazaMat);
  addFlatPlane(parent, 64, 4, -85, 0.09, 81, gardenPlazaMat);
  addFlatPlane(parent, 64, 4, -85, 0.09, 143, gardenPlazaMat);
  addFlatPlane(parent, 4, 64, -116, 0.09, 112, gardenPlazaMat);
  addFlatPlane(parent, 4, 64, -54, 0.09, 112, gardenPlazaMat);

  // Center circular granite ring + lawn inside SW parterre
  const ringMesh = new THREE.Mesh(
    new THREE.RingGeometry(8.5, 11.5, 36),
    gardenPlazaMat
  );
  ringMesh.rotation.x = -Math.PI / 2;
  ringMesh.position.set(-85, 0.1, 112);
  parent.add(ringMesh);
}

/**
 * Street name sign boards along the 4 perimeter streets.
 */
function buildStreetLabels(parent) {
  const signs = [
    { text: '中都大街', x: -236, z: 32, rotY: Math.PI / 2 },
    { text: '南山路', x: -120, z: 162, rotY: 0 },
    { text: '兴石路', x: 85, z: -192, rotY: 0 },
    { text: '察哈尔大街', x: 416, z: -60, rotY: -Math.PI / 2 },
  ];
  const postMat = new THREE.MeshStandardMaterial({ color: 0x3b4149, metalness: 0.5, roughness: 0.5 });

  signs.forEach((s) => {
    const tex = createSignTexture({
      text: s.text,
      width: 512,
      height: 128,
      bg: '#1c4d8d',
      color: '#ffffff',
      borderColor: '#d9e5f5',
      fontSize: 56,
      fontFamily: '"Noto Sans CJK SC", sans-serif',
      letterSpacing: 6,
    });
    const signMat = new THREE.MeshStandardMaterial({ map: tex, roughness: 0.45 });
    const g = new THREE.Group();
    const pole = new THREE.Mesh(new THREE.CylinderGeometry(0.12, 0.12, 3.8, 8), postMat);
    pole.position.y = 1.9;
    const board = new THREE.Mesh(new THREE.BoxGeometry(4.6, 1.15, 0.14), [
      postMat, postMat, postMat, postMat, signMat, signMat,
    ]);
    board.position.y = 3.5;
    g.add(pole, board);
    g.position.set(s.x, 0, s.z);
    g.rotation.y = s.rotY;
    parent.add(g);
  });
}

export function buildEnvironment(scene) {
  const envGroup = new THREE.Group();

  // 1. Sky Dome, Clouds & Night Stars
  const sky = buildSkyAndAtmosphere(scene);

  // 2. Outer Bashang Plateau Ground (y = -0.18, gentle hills beyond r > 520m)
  const outerGeo = new THREE.PlaneGeometry(2400, 2400, 72, 72);
  outerGeo.rotateX(-Math.PI / 2);
  const pos = outerGeo.attributes.position;
  for (let i = 0; i < pos.count; i++) {
    const x = pos.getX(i);
    const z = pos.getZ(i);
    const r = Math.hypot(x - 80, z + 20);
    if (r > 520) {
      const hill =
        Math.sin(x * 0.008) * Math.cos(z * 0.007) * 16 +
        Math.sin((x + z) * 0.015) * 6;
      const blend = Math.min(1, (r - 520) / 360);
      pos.setY(i, Math.max(0, hill) * blend);
    }
  }
  outerGeo.computeVertexNormals();
  const outerMat = new THREE.MeshStandardMaterial({
    color: 0x89846b,
    roughness: 0.96,
  });
  const outerGround = new THREE.Mesh(outerGeo, outerMat);
  outerGround.position.y = -0.18;
  outerGround.receiveShadow = true;
  envGroup.add(outerGround);

  // 3. Surrounding 4 Boundary Asphalt Streets (y = -0.06)
  const asphaltMat = new THREE.MeshStandardMaterial({
    map: createAsphaltTexture(24, 24),
    roughness: 0.88,
  });
  const roadTrimMat = new THREE.MeshStandardMaterial({
    map: createAsphaltTexture(8, 8),
    roughness: 0.88,
  });

  // 中都大街 (West, N-S)
  addRoadStrip(envGroup, -242, -320, -220, 320, 22, -0.06, asphaltMat, true);
  // 兴石路 (North, E-W)
  addRoadStrip(envGroup, -360, -196, 560, -200, 18, -0.06, asphaltMat, true);
  // 察哈尔大街 (East, N-S)
  addRoadStrip(envGroup, 405, -320, 424, 240, 20, -0.06, asphaltMat, true);
  // 南山路 (South, gentle curve past South Gate up to SE)
  addRoadStrip(envGroup, -320, 174, 48, 164, 22, -0.06, asphaltMat, true);
  addRoadStrip(envGroup, 48, 164, 225, 124, 22, -0.06, asphaltMat, true);
  addRoadStrip(envGroup, 225, 124, 520, 48, 22, -0.06, asphaltMat, true);

  // 4. Exact Trapezoidal Campus Green Lawn (y = 0.00)
  const campusShape = shapeFromXZ(CAMPUS_POLYGON);
  const campusGeo = new THREE.ShapeGeometry(campusShape);
  scaleShapeUVs(campusGeo, 0.05, 0.05);
  campusGeo.rotateX(-Math.PI / 2);
  const campusGrassMat = new THREE.MeshStandardMaterial({
    map: createGrassTexture(1, 1, false),
    roughness: 0.92,
  });
  const campusGrass = new THREE.Mesh(campusGeo, campusGrassMat);
  campusGrass.position.y = 0.0;
  campusGrass.receiveShadow = true;
  envGroup.add(campusGrass);

  // 5. Internal Campus Asphalt Road Network (y = 0.05)
  // Main E-W dividing avenue between North dorm/admin zone and South teaching/lake zone
  addFlatPlane(envGroup, 608, 10, 86, 0.05, -66, roadTrimMat);
  // West perimeter internal road
  addRoadStrip(envGroup, -210, -174, -203, 146, 8.5, 0.05, roadTrimMat, false);
  // North perimeter internal road
  addRoadStrip(envGroup, -210, -174, 386, -176, 8.5, 0.05, roadTrimMat, false);
  // N-S west internal road (west of teaching wings)
  addFlatPlane(envGroup, 8.5, 242, -104, 0.05, -52, roadTrimMat);
  // N-S east internal road (west of track grandstand)
  addFlatPlane(envGroup, 9, 244, 249, 0.05, -48, roadTrimMat);
  // West Gate exterior turnaround loop driveway (matches satellite view!)
  addFlatPlane(envGroup, 28, 56, -222, 0.05, -2, roadTrimMat);
  // NW Logistics service lot
  addFlatPlane(envGroup, 84, 32, -166, 0.05, -162, roadTrimMat);

  // 6. Central Ceremonial Plazas & Brick Walkways (y = 0.09)
  const plazaMat = new THREE.MeshStandardMaterial({
    map: createPlazaTexture(10, 10),
    roughness: 0.82,
  });
  const smallPlazaMat = new THREE.MeshStandardMaterial({
    map: createPlazaTexture(4, 4),
    roughness: 0.82,
  });
  const brickMat = new THREE.MeshStandardMaterial({
    map: createBrickWalkwayTexture(10, 6),
    roughness: 0.86,
  });

  // West Gate entrance concrete apron (connecting seamlessly into 中都大街) & West-East Ceremonial Promenade
  addFlatPlane(envGroup, 58, 52, -214, 0.085, -2, smallPlazaMat);
  addFlatPlane(envGroup, 196, 18, -98, 0.09, -2, plazaMat);

  // Central Clock Tower Square
  addFlatPlane(envGroup, 44, 56, 0, 0.09, 0, smallPlazaMat);

  // South-North Ceremonial Axis & Square Plaza + Semicircular South Gate Apron
  addFlatPlane(envGroup, 22, 168, 0, 0.09, 44, plazaMat);
  addFlatPlane(envGroup, 62, 54, 0, 0.09, 106, smallPlazaMat);

  // Semicircular South Gate recessed entry apron + street-connecting apron into 南山路
  const southSemiGeo = new THREE.CircleGeometry(36, 36, 0, Math.PI);
  southSemiGeo.rotateX(-Math.PI / 2);
  const southSemi = new THREE.Mesh(southSemiGeo, smallPlazaMat);
  southSemi.position.set(0, 0.095, 152);
  southSemi.receiveShadow = true;
  envGroup.add(southSemi);
  addFlatPlane(envGroup, 44, 24, 0, 0.075, 157, smallPlazaMat);

  // North-Central Complex forecourt brick plaza (卓行楼)
  addFlatPlane(envGroup, 86, 26, 2, 0.09, -95, brickMat);
  // North-Central rear courtyard
  addFlatPlane(envGroup, 40, 32, 2, 0.09, -138, smallPlazaMat);

  // Teaching building forecourts & connector paths
  addFlatPlane(envGroup, 148, 12, 2, 0.09, -4, brickMat);
  addFlatPlane(envGroup, 72, 10, -54, 0.09, 44, smallPlazaMat);
  addFlatPlane(envGroup, 72, 10, 57, 0.09, 44, smallPlazaMat);

  // Dormitory courtyard walkways
  addFlatPlane(envGroup, 78, 34, -88, 0.09, -128, brickMat);
  addFlatPlane(envGroup, 78, 34, 91, 0.09, -128, brickMat);

  // 7. South Medallion (y = 0.14)
  const medallionMat = new THREE.MeshStandardMaterial({
    map: createMedallionTexture(),
    transparent: true,
    roughness: 0.78,
  });
  const medallion = new THREE.Mesh(new THREE.CircleGeometry(12.5, 48), medallionMat);
  medallion.rotation.x = -Math.PI / 2;
  medallion.position.set(0, 0.14, 102);
  medallion.receiveShadow = true;
  envGroup.add(medallion);

  // 8. SW Parking Lot & Formal Parterre Garden
  buildSWPlazasAndParking(envGroup);

  // 9. Perimeter Wall & Iron Railing
  buildPerimeterFence(envGroup);

  // 10. Street Name Signs & Distant Context
  buildStreetLabels(envGroup);
  buildSurroundingContext(envGroup);

  scene.add(envGroup);
  return { envGroup, sky };
}
