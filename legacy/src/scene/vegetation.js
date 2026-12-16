import * as THREE from 'three';
import {
  BUILDING_EXCLUSION_RECTS,
  CAMPUS_POLYGON,
  ROAD_EXCLUSION_RECTS,
} from '../data/campusData.js';
import { getTerrainHeightAt } from './lakeAndSports.js';
import { createBarkTexture, createFoliageTexture } from './textures.js';

function seededRand(i, seed = 42) {
  const n = Math.sin(i * 12.9898 + seed * 78.233) * 43758.5453;
  return n - Math.floor(n);
}

function pointInPolygon(x, z, poly) {
  let inside = false;
  for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
    const [xi, zi] = poly[i];
    const [xj, zj] = poly[j];
    const intersect = zi > z !== zj > z && x < ((xj - xi) * (z - zi)) / (zj - zi) + xi;
    if (intersect) inside = !inside;
  }
  return inside;
}

function pointInRects(x, z, rects, pad = 0) {
  for (let i = 0; i < rects.length; i++) {
    const [x0, x1, z0, z1] = rects[i];
    if (x >= x0 - pad && x <= x1 + pad && z >= z0 - pad && z <= z1 + pad) {
      return true;
    }
  }
  return false;
}

// Keep West Gate L-shaped Glass Corridor & hill overlook clear of trees
const EXTRA_EXCLUSIONS = [
  [-176, -114, -24, -12], // Glass Corridor E-W leg
  [-126, -115, -49, -15], // Glass Corridor N-S leg (IMG_5974)
  [210, 222, 10, 22],     // Siyuan Hilltop overlook platform
];

function isClearLawnSpot(x, z, pad = 2.5) {
  if (!pointInPolygon(x, z, CAMPUS_POLYGON)) return false;
  if (
    !pointInPolygon(x + 4, z, CAMPUS_POLYGON) ||
    !pointInPolygon(x - 4, z, CAMPUS_POLYGON) ||
    !pointInPolygon(x, z + 4, CAMPUS_POLYGON) ||
    !pointInPolygon(x, z - 4, CAMPUS_POLYGON)
  ) {
    return false;
  }
  if (pointInRects(x, z, BUILDING_EXCLUSION_RECTS, pad)) return false;
  if (pointInRects(x, z, ROAD_EXCLUSION_RECTS, 1.5)) return false;
  if (pointInRects(x, z, EXTRA_EXCLUSIONS, 1.5)) return false;
  return true;
}

/**
 * Creates a crossed 3-plane organic foliage cluster geometry (6 faces, rich depth from all angles).
 */
function createLeafClusterGeometry(radius = 2.4) {
  const planes = [];
  const angles = [0, Math.PI / 3, (Math.PI * 2) / 3];
  angles.forEach((ang) => {
    const g = new THREE.PlaneGeometry(radius * 2, radius * 2);
    g.rotateY(ang);
    planes.push(g);
  });
  // Add a gently tilted horizontal crown cap so aerial bird's-eye views look lush & full
  const cap = new THREE.PlaneGeometry(radius * 1.9, radius * 1.9);
  cap.rotateX(-Math.PI / 2);
  cap.translate(0, radius * 0.2, 0);
  planes.push(cap);

  // Merge buffer geometries manually (all have position, normal, uv, index)
  let totalVerts = 0;
  let totalIdx = 0;
  planes.forEach((p) => {
    totalVerts += p.attributes.position.count;
    totalIdx += p.index.count;
  });

  const positions = new Float32Array(totalVerts * 3);
  const normals = new Float32Array(totalVerts * 3);
  const uvs = new Float32Array(totalVerts * 2);
  const indices = new Uint16Array(totalIdx);

  let vOffset = 0;
  let iOffset = 0;
  planes.forEach((p) => {
    positions.set(p.attributes.position.array, vOffset * 3);
    normals.set(p.attributes.normal.array, vOffset * 3);
    uvs.set(p.attributes.uv.array, vOffset * 2);
    const idx = p.index.array;
    for (let k = 0; k < idx.length; k++) {
      indices[iOffset + k] = idx[k] + vOffset;
    }
    vOffset += p.attributes.position.count;
    iOffset += idx.length;
    p.dispose();
  });

  const merged = new THREE.BufferGeometry();
  merged.setAttribute('position', new THREE.BufferAttribute(positions, 3));
  merged.setAttribute('normal', new THREE.BufferAttribute(normals, 3));
  merged.setAttribute('uv', new THREE.BufferAttribute(uvs, 2));
  merged.setIndex(new THREE.BufferAttribute(indices, 1));
  return merged;
}

export function buildVegetationAndProps(scene) {
  const group = new THREE.Group();

  const spruces = []; // [x, z, scale]
  const poplars = []; // [x, z, scale]
  const willows = []; // [x, z, scale]
  const lamps = [];   // [x, z]

  // 1. Conical Bashang Spruces flanking West Gate & South Gate
  const gateSpruces = [
    [-204, -27, 1.15], [-206, -34, 0.95], [-204, -42, 1.05],
    [-204, 22, 1.15], [-206, 29, 1.0], [-204, 37, 0.9],
    [-192, -28, 0.95], [-192, 24, 0.95],
    [-40, 148, 1.1], [-48, 147, 1.0], [40, 148, 1.1], [48, 147, 1.0],
    [-26, 126, 0.95], [26, 126, 0.95],
  ];
  gateSpruces.forEach((s) => spruces.push(s));

  // Scenic Pines & Spruces growing organically on the slopes of Siyuan Lake Hill!
  const hillSpruces = [
    [208, 28, 1.05], [224, 24, 1.15], [228, 12, 1.0],
    [225, -4, 1.1], [218, -14, 1.0], [228, -22, 0.95],
    [212, 32, 0.9], [204, 1, 0.95], [231, 20, 1.05],
  ];
  hillSpruces.forEach((s) => spruces.push(s));

  // 2. Avenue Poplars lining West-East Ceremonial Promenade
  for (let x = -172; x <= -28; x += 12) {
    // Keep south side full; north side opens neatly around Glass Corridor
    if (x < -174 || x > -114) {
      poplars.push([x, -10.5, 0.85 + seededRand(x, 1) * 0.2]);
    }
    poplars.push([x, 6.5, 0.85 + seededRand(x, 2) * 0.2]);
  }

  // Avenue Poplars lining South-North Ceremonial Axis
  for (let z = 48; z <= 128; z += 13) {
    if (z > 76 && z < 122) continue;
    poplars.push([-13, z, 0.9]);
    poplars.push([13, z, 0.9]);
  }

  // Main E-W Dividing Avenue trees (Z = -73)
  for (let x = -190; x <= 238; x += 16) {
    if (Math.abs(x) < 42 || Math.abs(x + 104) < 12) continue;
    poplars.push([x, -73, 0.85 + seededRand(x, 3) * 0.25]);
  }

  // Dormitory & Teaching courtyard trees
  [-136, -38, 42, 142].forEach((x) => {
    [-128, -118].forEach((z) => {
      if (isClearLawnSpot(x, z, 0.5)) poplars.push([x, z, 0.85]);
    });
  });

  // 3. Weeping Willows ringing Siyuan Lake shoreline (+161, -6)
  for (let a = 0; a < 22; a++) {
    const ang = (a / 22) * Math.PI * 2;
    const dist = 48 + (a % 3) * 5.5;
    const wx = 161 + Math.cos(ang) * dist;
    const wz = -6 + Math.sin(ang) * (dist * 0.94);
    if (wx > 106 && wx < 236 && wz > -60 && wz < 72 && !pointInRects(wx, wz, EXTRA_EXCLUSIONS, 1.5)) {
      willows.push([wx, wz, 0.9 + seededRand(a, 7) * 0.3]);
    }
  }

  // 4. Deterministic campus lawn groves
  for (let i = 0; i < 650; i++) {
    const rx = -220 + seededRand(i, 11) * 620;
    const rz = -180 + seededRand(i, 12) * 335;
    if (!isClearLawnSpot(rx, rz, 3.5)) continue;
    if (rx > -100 && rx < -70 && rz > 96 && rz < 128) continue;

    const kind = seededRand(i, 13);
    const scale = 0.8 + seededRand(i, 14) * 0.45;
    if (kind < 0.45) {
      spruces.push([rx, rz, scale]);
    } else if (kind < 0.88) {
      poplars.push([rx, rz, scale]);
    } else {
      willows.push([rx, rz, scale]);
    }
  }

  // 5. Ornamental trees in 4 quadrants of SW Formal Garden (-85, +112)
  [
    [-101, 96], [-69, 96], [-101, 128], [-69, 128],
    [-101, 118], [-69, 118], [-101, 106], [-69, 106],
  ].forEach(([tx, tz], idx) => {
    if (idx % 2 === 0) spruces.push([tx, tz, 0.85]);
    else poplars.push([tx, tz, 0.82]);
  });

  // 6. Roadside street trees
  for (let z = -170; z <= 145; z += 22) {
    if (z > -28 && z < 24) continue;
    poplars.push([-229, z, 0.95]);
  }
  for (let x = -195; x <= 385; x += 24) {
    if (Math.abs(x) < 42) continue;
    const zRoad = x < 45 ? 160 : 160 - (x - 45) * 0.25;
    poplars.push([x, zRoad, 0.92]);
  }

  // =========================================================================
  // BUILD REALISTIC GPU-INSTANCED ORGANIC FOLIAGE TREES
  // =========================================================================
  const dummy = new THREE.Object3D();
  const trunkMat = new THREE.MeshStandardMaterial({
    map: createBarkTexture(),
    roughness: 0.92,
  });

  const spruceLeafMat = new THREE.MeshStandardMaterial({
    map: createFoliageTexture('spruce'),
    alphaTest: 0.42,
    side: THREE.DoubleSide,
    roughness: 0.86,
  });
  const poplarLeafMat = new THREE.MeshStandardMaterial({
    map: createFoliageTexture('poplar'),
    alphaTest: 0.42,
    side: THREE.DoubleSide,
    roughness: 0.84,
  });
  const willowLeafMat = new THREE.MeshStandardMaterial({
    map: createFoliageTexture('willow'),
    alphaTest: 0.42,
    side: THREE.DoubleSide,
    roughness: 0.86,
  });

  const leafClusterGeo = createLeafClusterGeometry(2.35);

  // Spruces (bark trunk + 3 tiered organic pine-needle foliage clusters)
  if (spruces.length > 0) {
    const tGeo = new THREE.CylinderGeometry(0.14, 0.26, 3.0, 7);
    const tInst = new THREE.InstancedMesh(tGeo, trunkMat, spruces.length);
    const i1 = new THREE.InstancedMesh(leafClusterGeo, spruceLeafMat, spruces.length);
    const i2 = new THREE.InstancedMesh(leafClusterGeo, spruceLeafMat, spruces.length);
    const i3 = new THREE.InstancedMesh(leafClusterGeo, spruceLeafMat, spruces.length);
    [i1, i2, i3].forEach((m) => {
      m.castShadow = true;
      m.receiveShadow = true;
    });

    spruces.forEach(([x, z, s], idx) => {
      const y0 = getTerrainHeightAt(x, z);
      const rot = seededRand(idx, 21) * 6.28;
      dummy.rotation.set(0, rot, 0);

      dummy.scale.set(s, s, s);
      dummy.position.set(x, y0 + 1.5 * s, z);
      dummy.updateMatrix();
      tInst.setMatrixAt(idx, dummy.matrix);

      dummy.scale.set(s * 0.95, s * 0.72, s * 0.95);
      dummy.position.set(x, y0 + 2.7 * s, z);
      dummy.updateMatrix();
      i1.setMatrixAt(idx, dummy.matrix);

      dummy.rotation.set(0, rot + 0.5, 0);
      dummy.scale.set(s * 0.72, s * 0.68, s * 0.72);
      dummy.position.set(x, y0 + 4.3 * s, z);
      dummy.updateMatrix();
      i2.setMatrixAt(idx, dummy.matrix);

      dummy.rotation.set(0, rot + 1.0, 0);
      dummy.scale.set(s * 0.46, s * 0.62, s * 0.46);
      dummy.position.set(x, y0 + 5.7 * s, z);
      dummy.updateMatrix();
      i3.setMatrixAt(idx, dummy.matrix);
    });
    group.add(tInst, i1, i2, i3);
  }

  // Poplars (tall bark trunk + lime-whitewashed lower collar [IMG_5976] + 2 layered organic crowns)
  if (poplars.length > 0) {
    const tGeo = new THREE.CylinderGeometry(0.15, 0.25, 4.4, 7);
    const limeGeo = new THREE.CylinderGeometry(0.24, 0.27, 1.25, 7);
    const limeMat = new THREE.MeshStandardMaterial({ color: 0xeceae2, roughness: 0.92 });
    const tInst = new THREE.InstancedMesh(tGeo, trunkMat, poplars.length);
    const limeInst = new THREE.InstancedMesh(limeGeo, limeMat, poplars.length);
    const i1 = new THREE.InstancedMesh(leafClusterGeo, poplarLeafMat, poplars.length);
    const i2 = new THREE.InstancedMesh(leafClusterGeo, poplarLeafMat, poplars.length);
    [i1, i2].forEach((m) => {
      m.castShadow = true;
      m.receiveShadow = true;
    });

    const color = new THREE.Color();
    poplars.forEach(([x, z, s], idx) => {
      const y0 = getTerrainHeightAt(x, z);
      const rot = seededRand(idx, 31) * 6.28;
      dummy.rotation.set(0, rot, 0);

      dummy.scale.set(s, s, s);
      dummy.position.set(x, y0 + 2.2 * s, z);
      dummy.updateMatrix();
      tInst.setMatrixAt(idx, dummy.matrix);

      dummy.position.set(x, y0 + 0.62 * s, z);
      dummy.updateMatrix();
      limeInst.setMatrixAt(idx, dummy.matrix);

      dummy.scale.set(s * 0.98, s * 1.12, s * 0.98);
      dummy.position.set(x, y0 + 5.1 * s, z);
      dummy.updateMatrix();
      i1.setMatrixAt(idx, dummy.matrix);

      dummy.rotation.set(0, rot + 0.7, 0);
      dummy.scale.set(s * 0.78, s * 0.95, s * 0.78);
      dummy.position.set(x, y0 + 6.9 * s, z);
      dummy.updateMatrix();
      i2.setMatrixAt(idx, dummy.matrix);

      const tint = 0.88 + seededRand(idx, 33) * 0.24;
      color.setRGB(tint, tint, tint);
      i1.setColorAt(idx, color);
      i2.setColorAt(idx, color);
    });
    if (i1.instanceColor) i1.instanceColor.needsUpdate = true;
    if (i2.instanceColor) i2.instanceColor.needsUpdate = true;
    group.add(tInst, limeInst, i1, i2);
  }

  // Weeping Willows (wide drooping organic willow canopies around Siyuan Lake)
  if (willows.length > 0) {
    const tGeo = new THREE.CylinderGeometry(0.2, 0.34, 3.2, 7);
    const tInst = new THREE.InstancedMesh(tGeo, trunkMat, willows.length);
    const cInst = new THREE.InstancedMesh(leafClusterGeo, willowLeafMat, willows.length);
    cInst.castShadow = true;
    cInst.receiveShadow = true;

    willows.forEach(([x, z, s], idx) => {
      const y0 = getTerrainHeightAt(x, z);
      dummy.rotation.set(0, seededRand(idx, 41) * 6.28, 0);
      dummy.scale.set(s, s, s);
      dummy.position.set(x, y0 + 1.6 * s, z);
      dummy.updateMatrix();
      tInst.setMatrixAt(idx, dummy.matrix);

      dummy.scale.set(s * 1.32, s * 1.28, s * 1.32);
      dummy.position.set(x, y0 + 4.1 * s, z);
      dummy.updateMatrix();
      cInst.setMatrixAt(idx, dummy.matrix);
    });
    group.add(tInst, cInst);
  }

  // Trimmed Dark-Green Boxwood Hedges in SW Formal Garden (-85, +112)
  const hedgeMat = new THREE.MeshStandardMaterial({ color: 0x2c5633, roughness: 0.9 });
  const hedgeGeo = new THREE.BoxGeometry(1, 0.85, 1);
  const hedges = [
    [-100, 97, 22, 1.2], [-70, 97, 22, 1.2],
    [-100, 127, 22, 1.2], [-70, 127, 22, 1.2],
    [-96, 100, 1.2, 18], [-74, 100, 1.2, 18],
    [-96, 124, 1.2, 18], [-74, 124, 1.2, 18],
  ];
  const hedgeInst = new THREE.InstancedMesh(hedgeGeo, hedgeMat, hedges.length);
  hedgeInst.castShadow = true;
  hedges.forEach(([hx, hz, hw, hd], idx) => {
    dummy.position.set(hx, 0.48, hz);
    dummy.rotation.set(0, 0, 0);
    dummy.scale.set(hw, 1, hd);
    dummy.updateMatrix();
    hedgeInst.setMatrixAt(idx, dummy.matrix);
  });
  group.add(hedgeInst);

  // =========================================================================
  // CAMPUS LAMP POSTS (glow warmly at Sunset & Night)
  // =========================================================================
  for (let x = -188; x <= -24; x += 22) {
    lamps.push([x, -11.5], [x, 7.5]);
  }
  for (let z = 36; z <= 136; z += 20) {
    lamps.push([-14, z], [14, z]);
  }
  for (let x = -180; x <= 230; x += 32) {
    lamps.push([x, -60]);
  }
  for (let a = 0; a < 10; a++) {
    const ang = (a / 10) * Math.PI * 2;
    lamps.push([161 + Math.cos(ang) * 44, -6 + Math.sin(ang) * 41]);
  }

  const poleGeo = new THREE.CylinderGeometry(0.08, 0.13, 4.4, 6);
  const headGeo = new THREE.SphereGeometry(0.32, 8, 6);
  const poleMat = new THREE.MeshStandardMaterial({ color: 0x2c323b, metalness: 0.55, roughness: 0.45 });
  const lampHeadMat = new THREE.MeshStandardMaterial({
    color: 0xf6eed8,
    emissive: new THREE.Color(0xffcf73),
    emissiveIntensity: 0.1,
    roughness: 0.25,
  });

  const lampPoleInst = new THREE.InstancedMesh(poleGeo, poleMat, lamps.length);
  const lampHeadInst = new THREE.InstancedMesh(headGeo, lampHeadMat, lamps.length);
  lamps.forEach(([lx, lz], idx) => {
    const y0 = getTerrainHeightAt(lx, lz);
    dummy.rotation.set(0, 0, 0);
    dummy.scale.set(1, 1, 1);
    dummy.position.set(lx, y0 + 2.2, lz);
    dummy.updateMatrix();
    lampPoleInst.setMatrixAt(idx, dummy.matrix);

    dummy.position.set(lx, y0 + 4.55, lz);
    dummy.updateMatrix();
    lampHeadInst.setMatrixAt(idx, dummy.matrix);
  });
  group.add(lampPoleInst, lampHeadInst);

  scene.add(group);
  return { group, lampHeadMat };
}
