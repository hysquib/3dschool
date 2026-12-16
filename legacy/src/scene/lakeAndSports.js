import * as THREE from 'three';
import {
  createBasketballCourtsTexture,
  createBrickWalkwayTexture,
  createGrassTexture,
  createRockTexture,
  createSECourtsTexture,
  createTrackAndPitchTexture,
  createWaterBumpTexture,
} from './textures.js';

/**
 * Analytical terrain elevation for the landscaped hill beside Siyuan Lake
 * (used by hill mesh, boulders, trees, and the controllable character).
 */
export function getTerrainHeightAt(x, z) {
  // Main hill peak on SE-East bank of Siyuan Lake (216, 16), height ~9.2 m
  const dx1 = (x - 216) / 22;
  const dz1 = (z - 16) / 26;
  const r1 = dx1 * dx1 + dz1 * dz1;
  const h1 = r1 < 1.3 ? 9.2 * Math.pow(Math.max(0, 1 - r1 / 1.3), 1.8) : 0;

  // Secondary northern ridge knoll (222, -16), height ~5.4 m
  const dx2 = (x - 222) / 17;
  const dz2 = (z + 16) / 20;
  const r2 = dx2 * dx2 + dz2 * dz2;
  const h2 = r2 < 1.3 ? 5.4 * Math.pow(Math.max(0, 1 - r2 / 1.3), 1.8) : 0;

  return Math.max(h1, h2);
}

function tagBuilding(root, buildingId) {
  root.traverse((obj) => {
    if (obj.isMesh) {
      obj.userData.buildingId = buildingId;
    }
  });
}

/**
 * Converts a closed loop of world [x, z] points into a smooth THREE.Shape mapped (x, -z)
 * for rotation.x = -Math.PI / 2.
 */
function smoothShapeFromXZ(ptsXZ, samples = 72) {
  const vecs = ptsXZ.map(([x, z]) => new THREE.Vector2(x, -z));
  const curve = new THREE.SplineCurve(vecs);
  // Closed loop spline
  const sampled = [];
  const closedCurve = new THREE.SplineCurve([...vecs, vecs[0]]);
  for (let i = 0; i < samples; i++) {
    const t = i / samples;
    sampled.push(closedCurve.getPointAt(t));
  }
  const shape = new THREE.Shape();
  sampled.forEach((p, idx) => {
    if (idx === 0) shape.moveTo(p.x, p.y);
    else shape.lineTo(p.x, p.y);
  });
  shape.closePath();
  return { shape, sampled };
}

function buildSiyuanLake(parent) {
  const g = new THREE.Group();

  // Organic kidney/butterfly shoreline around (+159, -8) matching satellite imagery
  const lakePts = [
    [122, -24],
    [136, -38],
    [158, -42],
    [179, -46],
    [198, -32],
    [200, -8],
    [186, 12],
    [182, 30],
    [162, 33],
    [142, 27],
    [128, 12],
    [122, -4],
  ];

  // Outer lakeside brick walkway offset outward ~6m from center (161, -6)
  const cx = 161;
  const cz = -6;
  const walkPts = lakePts.map(([x, z]) => [
    cx + (x - cx) * 1.18,
    cz + (z - cz) * 1.18,
  ]);
  const stoneRimPts = lakePts.map(([x, z]) => [
    cx + (x - cx) * 1.04,
    cz + (z - cz) * 1.04,
  ]);

  const { shape: walkShape } = smoothShapeFromXZ(walkPts, 72);
  const { shape: rimShape } = smoothShapeFromXZ(stoneRimPts, 72);
  const { shape: waterShape } = smoothShapeFromXZ(lakePts, 72);

  // Brick lakeside promenade ring (y = 0.06)
  const walkGeo = new THREE.ShapeGeometry(walkShape);
  const uv = walkGeo.attributes.uv;
  for (let i = 0; i < uv.count; i++) {
    uv.setXY(i, uv.getX(i) * 0.08, uv.getY(i) * 0.08);
  }
  walkGeo.rotateX(-Math.PI / 2);
  const walkMesh = new THREE.Mesh(
    walkGeo,
    new THREE.MeshStandardMaterial({
      map: createBrickWalkwayTexture(1, 1),
      roughness: 0.86,
    })
  );
  walkMesh.position.y = 0.06;
  walkMesh.receiveShadow = true;
  g.add(walkMesh);

  // Raised stone lake rim curb (y = 0.0..0.32)
  const rimGeo = new THREE.ExtrudeGeometry(rimShape, { depth: 0.28, bevelEnabled: false });
  rimGeo.rotateX(-Math.PI / 2);
  const rimMesh = new THREE.Mesh(
    rimGeo,
    new THREE.MeshStandardMaterial({ color: 0xc2bcb0, roughness: 0.85 })
  );
  rimMesh.position.y = 0.04;
  rimMesh.receiveShadow = true;
  g.add(rimMesh);

  // Dark teal lake bed (y = 0.33? Wait: put water ABOVE rimMesh? No, water inner shape cuts above bed!)
  // Wait: let's place rimMesh at y=0.04 (height 0.28 -> top 0.32) ONLY as a hollow ring or keep water above 0.34!
  // Better: make rimShape have waterShape as a hole so rim NEVER overlaps water!
  const { shape: waterHoleShape } = smoothShapeFromXZ(lakePts, 72);
  rimShape.holes.push(waterHoleShape);
  const hollowRimGeo = new THREE.ExtrudeGeometry(rimShape, { depth: 0.32, bevelEnabled: false });
  hollowRimGeo.rotateX(-Math.PI / 2);
  // Replace solid rimMesh with hollow rim
  g.remove(rimMesh);
  const hollowRim = new THREE.Mesh(
    hollowRimGeo,
    new THREE.MeshStandardMaterial({ color: 0xc4beb2, roughness: 0.85 })
  );
  hollowRim.position.y = 0.04;
  hollowRim.receiveShadow = true;
  g.add(hollowRim);

  // Dark teal lakebed (y = 0.09)
  const bedGeo = new THREE.ShapeGeometry(waterShape);
  bedGeo.rotateX(-Math.PI / 2);
  const bedMesh = new THREE.Mesh(
    bedGeo,
    new THREE.MeshStandardMaterial({ color: 0x1a4854, roughness: 0.9 })
  );
  bedMesh.position.y = 0.09;
  g.add(bedMesh);

  // Shimmering realistic water surface with animated ripple bump map (y = 0.24)
  const waterGeo = new THREE.ShapeGeometry(waterShape);
  waterGeo.rotateX(-Math.PI / 2);
  const waterBump = createWaterBumpTexture();
  const waterMat = new THREE.MeshStandardMaterial({
    color: 0x2e7fa3,
    roughness: 0.08,
    metalness: 0.35,
    bumpMap: waterBump,
    bumpScale: 0.16,
    transparent: true,
    opacity: 0.88,
  });
  const waterMesh = new THREE.Mesh(waterGeo, waterMat);
  waterMesh.position.y = 0.24;
  waterMesh.receiveShadow = true;
  g.add(waterMesh);

  // Broad Terraced Pale-Granite Stone Revetment Oval Island at (+158, -25) (IMG_5973)
  const ix = 158;
  const iz = -25;
  const stoneRevetMat = new THREE.MeshStandardMaterial({ color: 0xc8c0b0, roughness: 0.85 });
  const islandOuterSlope = new THREE.Mesh(
    new THREE.CylinderGeometry(8.6, 10.6, 0.72, 32),
    stoneRevetMat
  );
  islandOuterSlope.scale.set(1.18, 1, 0.92);
  islandOuterSlope.position.set(ix, 0.36, iz);
  islandOuterSlope.receiveShadow = true;

  const islandBrickRing = new THREE.Mesh(
    new THREE.CylinderGeometry(7.7, 7.9, 0.14, 32),
    new THREE.MeshStandardMaterial({ map: createBrickWalkwayTexture(4, 4), roughness: 0.86 })
  );
  islandBrickRing.scale.set(1.18, 1, 0.92);
  islandBrickRing.position.set(ix, 0.74, iz);
  islandBrickRing.receiveShadow = true;

  const islandLawn = new THREE.Mesh(
    new THREE.CylinderGeometry(6.3, 6.5, 0.16, 28),
    new THREE.MeshStandardMaterial({ map: createGrassTexture(2, 2, false), roughness: 0.9 })
  );
  islandLawn.scale.set(1.15, 1, 0.9);
  islandLawn.position.set(ix, 0.82, iz);
  islandLawn.receiveShadow = true;
  g.add(islandOuterSlope, islandBrickRing, islandLawn);

  // Arched wooden/stone pedestrian bridge connecting Island (+158, -25) to NW shore (+144, -37)
  const bridgeGroup = new THREE.Group();
  const bx1 = 152;
  const bz1 = -29;
  const bx2 = 138;
  const bz2 = -41;
  const bLen = Math.hypot(bx2 - bx1, bz2 - bz1);
  const bAng = Math.atan2(bx2 - bx1, bz2 - bz1);
  const woodMat = new THREE.MeshStandardMaterial({ color: 0x875434, roughness: 0.78 });
  const railMat = new THREE.MeshStandardMaterial({ color: 0x9e3229, roughness: 0.7 });

  const segs = 12;
  for (let i = 0; i < segs; i++) {
    const t = (i + 0.5) / segs - 0.5;
    const archY = 0.72 + (1 - (t * 2) ** 2) * 1.15;
    const plank = new THREE.Mesh(new THREE.BoxGeometry(2.8, 0.22, bLen / segs + 0.1), woodMat);
    plank.position.set(0, archY, t * bLen);
    plank.castShadow = true;
    bridgeGroup.add(plank);

    [-1.28, 1.28].forEach((rx) => {
      const post = new THREE.Mesh(new THREE.BoxGeometry(0.14, 0.95, 0.14), railMat);
      post.position.set(rx, archY + 0.48, t * bLen);
      bridgeGroup.add(post);
    });
  }
  bridgeGroup.position.set((bx1 + bx2) * 0.5, 0, (bz1 + bz2) * 0.5);
  bridgeGroup.rotation.y = bAng;
  g.add(bridgeGroup);

  // Authentic Square 4-Pillar Modern-Chinese Pavilion (IMG_5973):
  // 4 tapered sandy-beige stone pillars + dark blue-grey tiled pyramidal roof
  const pav = new THREE.Group();
  const stoneMat = new THREE.MeshStandardMaterial({ color: 0x9599a0, roughness: 0.8 });
  const sandPillarMat = new THREE.MeshStandardMaterial({ color: 0xcab296, roughness: 0.78 });
  const tileRoofMat = new THREE.MeshStandardMaterial({ color: 0x454e5d, roughness: 0.68 });

  const pavBase = new THREE.Mesh(new THREE.BoxGeometry(6.8, 0.52, 6.8), stoneMat);
  pavBase.position.y = 1.08;
  pavBase.receiveShadow = true;
  pav.add(pavBase);

  [
    [-2.35, -2.35],
    [2.35, -2.35],
    [-2.35, 2.35],
    [2.35, 2.35],
  ].forEach(([px, pz]) => {
    const pedestal = new THREE.Mesh(new THREE.BoxGeometry(1.15, 0.55, 1.15), stoneMat);
    pedestal.position.set(px, 1.55, pz);
    const pillar = new THREE.Mesh(new THREE.CylinderGeometry(0.32, 0.52, 3.15, 4), sandPillarMat);
    pillar.rotation.y = Math.PI / 4;
    pillar.position.set(px, 3.35, pz);
    pillar.castShadow = true;
    pav.add(pedestal, pillar);
  });

  const fasciaBeam = new THREE.Mesh(new THREE.BoxGeometry(6.4, 0.52, 6.4), new THREE.MeshStandardMaterial({ color: 0x5c3e32, roughness: 0.75 }));
  fasciaBeam.position.y = 5.05;
  const pyrRoof = new THREE.Mesh(new THREE.ConeGeometry(5.6, 2.25, 4), tileRoofMat);
  pyrRoof.rotation.y = Math.PI / 4;
  pyrRoof.position.y = 6.38;
  pyrRoof.castShadow = true;
  pav.add(fasciaBeam, pyrRoof);

  pav.position.set(ix, 0, iz);
  g.add(pav);

  tagBuilding(g, 'siyuan_lake');
  parent.add(g);

  return { waterMat };
}

function buildFootballGoals(parent, centerX, centerZ) {
  const goalMat = new THREE.MeshStandardMaterial({ color: 0xf4f6f8, roughness: 0.4 });
  const netMat = new THREE.MeshStandardMaterial({
    color: 0xffffff,
    transparent: true,
    opacity: 0.28,
    side: THREE.DoubleSide,
  });

  [-1, 1].forEach((endSign) => {
    const gz = centerZ + endSign * 52.0;
    const gg = new THREE.Group();
    const postL = new THREE.Mesh(new THREE.CylinderGeometry(0.08, 0.08, 2.44, 8), goalMat);
    postL.position.set(-3.66, 1.22, 0);
    const postR = new THREE.Mesh(new THREE.CylinderGeometry(0.08, 0.08, 2.44, 8), goalMat);
    postR.position.set(3.66, 1.22, 0);
    const cross = new THREE.Mesh(new THREE.CylinderGeometry(0.08, 0.08, 7.48, 8), goalMat);
    cross.rotation.z = Math.PI / 2;
    cross.position.set(0, 2.44, 0);
    const net = new THREE.Mesh(new THREE.BoxGeometry(7.32, 2.4, 2.0), netMat);
    net.position.set(0, 1.2, endSign * 1.0);
    gg.add(postL, postR, cross, net);
    gg.position.set(centerX, 0.13, gz);
    parent.add(gg);
  });
}

function buildStadiumAndCourts(parent) {
  const stadiumGroup = new THREE.Group();

  // 1. 400m Track & Green Football Pitch at (+334, -40)
  const trackMat = new THREE.MeshStandardMaterial({
    map: createTrackAndPitchTexture(),
    roughness: 0.84,
  });
  const trackGeo = new THREE.PlaneGeometry(116, 188);
  trackGeo.rotateX(-Math.PI / 2);
  const trackMesh = new THREE.Mesh(trackGeo, trackMat);
  trackMesh.position.set(334, 0.13, -40);
  trackMesh.receiveShadow = true;
  stadiumGroup.add(trackMesh);

  buildFootballGoals(stadiumGroup, 334, -40);

  // 2. West Grandstand at (+272, -42) with blue/red/white seating & 10-bay white tensile canopy
  const standGroup = new THREE.Group();
  const concreteMat = new THREE.MeshStandardMaterial({ color: 0xc9c4b9, roughness: 0.85 });
  const blueSeatMat = new THREE.MeshStandardMaterial({ color: 0x2669b5, roughness: 0.65 });
  const redSeatMat = new THREE.MeshStandardMaterial({ color: 0xbd3330, roughness: 0.65 });
  const whiteSteelMat = new THREE.MeshStandardMaterial({ color: 0xf1f4f8, roughness: 0.35, metalness: 0.25 });
  const membraneMat = new THREE.MeshStandardMaterial({
    color: 0xf7f9fc,
    roughness: 0.45,
    side: THREE.DoubleSide,
  });

  const standLen = 112;
  const baseBlock = new THREE.Mesh(new THREE.BoxGeometry(16, 1.2, standLen), concreteMat);
  baseBlock.position.set(-2, 0.6, 0);
  baseBlock.receiveShadow = true;
  standGroup.add(baseBlock);

  // 8 stepped bleacher tiers rising toward the West
  const tiers = 8;
  for (let t = 0; t < tiers; t++) {
    const tx = 5.5 - t * 1.65;
    const ty = 0.6 + t * 0.68;
    const riser = new THREE.Mesh(new THREE.BoxGeometry(1.65, 0.68, standLen - 2), concreteMat);
    riser.position.set(tx, ty, 0);
    riser.receiveShadow = true;
    standGroup.add(riser);

    // Bright blue seats with red center VIP block
    const seatBlueL = new THREE.Mesh(new THREE.BoxGeometry(0.9, 0.32, 38), blueSeatMat);
    seatBlueL.position.set(tx, ty + 0.45, -35);
    const seatBlueR = new THREE.Mesh(new THREE.BoxGeometry(0.9, 0.32, 38), blueSeatMat);
    seatBlueR.position.set(tx, ty + 0.45, 35);
    const seatRed = new THREE.Mesh(new THREE.BoxGeometry(0.9, 0.32, 28), redSeatMat);
    seatRed.position.set(tx, ty + 0.45, 0);
    standGroup.add(seatBlueL, seatBlueR, seatRed);
  }

  // Rear concrete wall under canopy
  const rearWall = new THREE.Mesh(new THREE.BoxGeometry(1.2, 6.4, standLen), concreteMat);
  rearWall.position.set(-9.2, 3.2, 0);
  rearWall.castShadow = true;
  standGroup.add(rearWall);

  // 10-bay Scalloped White Tensile-Membrane Arched Canopy (unmistakable landmark on satellite!)
  const bays = 10;
  const bayLen = standLen / bays;
  for (let b = 0; b < bays; b++) {
    const bz = -standLen * 0.5 + (b + 0.5) * bayLen;

    // Arched vaulted tensile shell (cylinder segment stretched across E-W canopy depth)
    const archGeo = new THREE.CylinderGeometry(
      bayLen * 0.49,
      bayLen * 0.49,
      20.5,
      14,
      1,
      true,
      0,
      Math.PI
    );
    archGeo.rotateZ(Math.PI / 2);
    archGeo.scale(1, 0.34, 1);
    const arch = new THREE.Mesh(archGeo, membraneMat);
    arch.position.set(0.2, 9.8, bz);
    arch.rotation.z = -0.11; // gentle upward tilt toward football pitch!
    arch.castShadow = true;
    arch.receiveShadow = true;
    standGroup.add(arch);

    // Support steel truss rib & rear column
    const post = new THREE.Mesh(new THREE.CylinderGeometry(0.22, 0.25, 9.6, 8), whiteSteelMat);
    post.position.set(-8.6, 4.8, bz - bayLen * 0.48);
    post.castShadow = true;
    const arm = new THREE.Mesh(new THREE.BoxGeometry(19.5, 0.24, 0.28), whiteSteelMat);
    arm.position.set(0.2, 9.5, bz - bayLen * 0.48);
    arm.rotation.z = -0.11;
    standGroup.add(post, arm);
  }
  // End column
  const endPost = new THREE.Mesh(new THREE.CylinderGeometry(0.22, 0.25, 9.6, 8), whiteSteelMat);
  endPost.position.set(-8.6, 4.8, standLen * 0.5);
  standGroup.add(endPost);

  standGroup.position.set(273, 0.1, -42);
  stadiumGroup.add(standGroup);

  // 3. 4 Stadium Floodlight Towers (illuminated in Night mode)
  const floodlightMeshes = [];
  const towerMat = new THREE.MeshStandardMaterial({ color: 0xd0d5dc, metalness: 0.65, roughness: 0.35 });
  const headMat = new THREE.MeshStandardMaterial({
    color: 0xffffff,
    emissive: new THREE.Color(0xfff1d0),
    emissiveIntensity: 0.1,
    roughness: 0.2,
  });
  floodlightMeshes.push(headMat);

  [
    [274, -122, 0.6],
    [274, 42, -0.6],
    [392, -122, -0.6],
    [392, 42, 0.6],
  ].forEach(([fx, fz, rotY]) => {
    const fg = new THREE.Group();
    const mast = new THREE.Mesh(new THREE.CylinderGeometry(0.28, 0.52, 24, 10), towerMat);
    mast.position.y = 12;
    mast.castShadow = true;
    const rack = new THREE.Mesh(new THREE.BoxGeometry(5.6, 2.2, 0.4), towerMat);
    rack.position.set(0, 24.2, 0);
    const panel = new THREE.Mesh(new THREE.BoxGeometry(5.2, 1.9, 0.16), headMat);
    panel.position.set(0, 24.2, fx < 334 ? 0.22 : -0.22);
    fg.add(mast, rack, panel);
    fg.position.set(fx, 0, fz);
    fg.rotation.y = rotY;
    stadiumGroup.add(fg);
  });

  // 4. SW Practice Turf Field at (+288, +52) (73 x 41 m)
  const pracTurf = new THREE.Mesh(
    new THREE.PlaneGeometry(73, 41).rotateX(-Math.PI / 2),
    new THREE.MeshStandardMaterial({ map: createGrassTexture(6, 4, true), roughness: 0.88 })
  );
  pracTurf.position.set(288, 0.12, 52);
  pracTurf.receiveShadow = true;
  stadiumGroup.add(pracTurf);

  // 4b. East Sideline 3-Flagpole Ceremonial Podium & Red/Cream Steps (IMG_5972)
  const flagPod = new THREE.Group();
  const podConcMat = new THREE.MeshStandardMaterial({ color: 0xd0cbc2, roughness: 0.84 });
  const redStepMat = new THREE.MeshStandardMaterial({ color: 0xc24a46, roughness: 0.78 });
  const poleMat = new THREE.MeshStandardMaterial({ color: 0xe6eaf0, metalness: 0.78, roughness: 0.22 });
  const podBase = new THREE.Mesh(new THREE.BoxGeometry(5.5, 1.1, 16), podConcMat);
  podBase.position.set(0, 0.55, 0);
  const redTier = new THREE.Mesh(new THREE.BoxGeometry(3.2, 0.65, 36), redStepMat);
  redTier.position.set(0.5, 0.35, 24);
  flagPod.add(podBase, redTier);
  [-3.2, 0, 3.2].forEach((fz, idx) => {
    const h = idx === 1 ? 16.5 : 14.2;
    const pole = new THREE.Mesh(new THREE.CylinderGeometry(0.08, 0.13, h, 8), poleMat);
    pole.position.set(0, 1.1 + h * 0.5, fz);
    pole.castShadow = true;
    flagPod.add(pole);
  });
  const eastFlag = new THREE.Mesh(
    new THREE.PlaneGeometry(3.2, 2.1),
    new THREE.MeshStandardMaterial({ color: 0xd91f1f, side: THREE.DoubleSide, roughness: 0.6 })
  );
  eastFlag.position.set(0, 15.6, -1.65);
  eastFlag.rotation.y = Math.PI / 2;
  flagPod.add(eastFlag);
  flagPod.position.set(394, 0.08, -40);
  stadiumGroup.add(flagPod);

  tagBuilding(stadiumGroup, 'stadium');
  parent.add(stadiumGroup);

  // 5. 6 NE Outdoor Basketball Courts at (+323, -151) (105 x 41 m)
  const bballGroup = new THREE.Group();
  const bballMat = new THREE.MeshStandardMaterial({
    map: createBasketballCourtsTexture(),
    roughness: 0.8,
  });
  const bballPlane = new THREE.Mesh(new THREE.PlaneGeometry(105, 41).rotateX(-Math.PI / 2), bballMat);
  bballPlane.position.set(323, 0.12, -151);
  bballPlane.receiveShadow = true;
  bballGroup.add(bballPlane);

  // Dark green perimeter chain-link fence around basketball complex
  const fenceMat = new THREE.MeshStandardMaterial({
    color: 0x264b3b,
    roughness: 0.6,
    transparent: true,
    opacity: 0.68,
    side: THREE.DoubleSide,
  });
  const f1 = new THREE.Mesh(new THREE.BoxGeometry(105, 3.6, 0.12), fenceMat);
  f1.position.set(323, 1.8, -171.5);
  const f2 = new THREE.Mesh(new THREE.BoxGeometry(105, 3.6, 0.12), fenceMat);
  f2.position.set(323, 1.8, -130.5);
  const f3 = new THREE.Mesh(new THREE.BoxGeometry(0.12, 3.6, 41), fenceMat);
  f3.position.set(270.5, 1.8, -151);
  const f4 = new THREE.Mesh(new THREE.BoxGeometry(0.12, 3.6, 41), fenceMat);
  f4.position.set(375.5, 1.8, -151);
  bballGroup.add(f1, f2, f3, f4);

  // 12 Basketball Hoops (2 per court)
  const hoopPoleMat = new THREE.MeshStandardMaterial({ color: 0xe6eaf0, metalness: 0.5, roughness: 0.4 });
  const boardMat = new THREE.MeshStandardMaterial({
    color: 0xdff2ff,
    transparent: true,
    opacity: 0.72,
    roughness: 0.15,
  });
  const rimMat = new THREE.MeshStandardMaterial({ color: 0xe25b2d, roughness: 0.4 });
  for (let i = 0; i < 6; i++) {
    const cx = 279 + i * 17.6;
    [-1, 1].forEach((side) => {
      const hz = -151 + side * 16.5;
      const pole = new THREE.Mesh(new THREE.CylinderGeometry(0.08, 0.1, 3.4, 6), hoopPoleMat);
      pole.position.set(cx, 1.7, hz);
      const board = new THREE.Mesh(new THREE.BoxGeometry(1.8, 1.05, 0.08), boardMat);
      board.position.set(cx, 3.35, hz - side * 0.6);
      const rim = new THREE.Mesh(new THREE.TorusGeometry(0.24, 0.03, 6, 12), rimMat);
      rim.rotation.x = Math.PI / 2;
      rim.position.set(cx, 3.05, hz - side * 0.92);
      bballGroup.add(pole, board, rim);
    });
  }

  tagBuilding(bballGroup, 'ne_basketball');
  parent.add(bballGroup);

  // 6. 2 SE Outdoor Sports Courts south of Siyuan Lake (+191, +105), rotated parallel to 南山路
  const seGroup = new THREE.Group();
  const sePlane = new THREE.Mesh(
    new THREE.PlaneGeometry(58, 28).rotateX(-Math.PI / 2),
    new THREE.MeshStandardMaterial({ map: createSECourtsTexture(), roughness: 0.8 })
  );
  sePlane.receiveShadow = true;
  seGroup.add(sePlane);
  seGroup.position.set(191, 0.12, 105);
  seGroup.rotation.y = 0.22;
  tagBuilding(seGroup, 'se_courts');
  parent.add(seGroup);

  return { floodlightMeshes };
}

/**
 * Landscaped earth & granite rockery hill beside Siyuan Lake (思源湖畔山丘).
 * Uses getTerrainHeightAt(x, z) so trees and the controllable character walk smoothly up the slope.
 */
function buildSiyuanHill(parent) {
  const g = new THREE.Group();

  // Sculpted organic hill mesh covering X in [186..244], Z in [-42..50]
  const w = 58;
  const d = 92;
  const cx = 215;
  const cz = 4;
  const hillGeo = new THREE.PlaneGeometry(w, d, 34, 44);
  hillGeo.rotateX(-Math.PI / 2);
  const pos = hillGeo.attributes.position;
  for (let i = 0; i < pos.count; i++) {
    const wx = pos.getX(i) + cx;
    const wz = pos.getZ(i) + cz;
    const h = getTerrainHeightAt(wx, wz);
    // Slightly sink edges below y=0.0 so base blends seamlessly with campus grass
    pos.setY(i, h > 0.08 ? h : -0.05);
  }
  hillGeo.computeVertexNormals();

  const hillMat = new THREE.MeshStandardMaterial({
    map: createGrassTexture(8, 12, true),
    roughness: 0.92,
  });
  const hillMesh = new THREE.Mesh(hillGeo, hillMat);
  hillMesh.position.set(cx, 0, cz);
  hillMesh.receiveShadow = true;
  hillMesh.castShadow = true;
  g.add(hillMesh);

  // Natural granite rockery boulders embedded along the lake-facing western slope
  const rockMat = new THREE.MeshStandardMaterial({
    map: createRockTexture(),
    roughness: 0.88,
    flatShading: true,
  });
  const rockSpots = [
    [200, 12, 3.2, 2.2, 2.8],
    [203, 21, 2.8, 2.4, 2.4],
    [199, 26, 2.4, 1.8, 2.1],
    [206, 5, 3.5, 2.5, 2.6],
    [211, -12, 2.9, 2.0, 2.5],
    [207, -18, 2.5, 1.7, 2.2],
    [224, 28, 3.0, 2.1, 2.6],
    [226, 4, 2.6, 1.9, 2.4],
    [219, 19, 2.1, 1.4, 1.9],
  ];
  rockSpots.forEach(([rx, rz, sx, sy, sz], idx) => {
    const rock = new THREE.Mesh(new THREE.DodecahedronGeometry(1.0, 1), rockMat);
    const baseH = getTerrainHeightAt(rx, rz);
    rock.scale.set(sx, sy, sz);
    rock.position.set(rx, baseH + sy * 0.25, rz);
    rock.rotation.set(idx * 0.7, idx * 1.3, idx * 0.4);
    rock.castShadow = true;
    rock.receiveShadow = true;
    g.add(rock);
  });

  // Winding stone steps ascending from SW lakeside walkway (196, 24) to hilltop overlook (216, 16)
  const stepMat = new THREE.MeshStandardMaterial({ color: 0xc9c2b5, roughness: 0.82 });
  const stepCount = 18;
  for (let i = 0; i < stepCount; i++) {
    const t = i / (stepCount - 1);
    const sx = 197 + t * 18;
    const sz = 25 - t * 9 + Math.sin(t * Math.PI) * 3.0;
    const sy = getTerrainHeightAt(sx, sz);
    const step = new THREE.Mesh(new THREE.BoxGeometry(2.6, 0.35, 1.3), stepMat);
    step.position.set(sx, sy + 0.08, sz);
    step.rotation.y = 0.42;
    step.receiveShadow = true;
    g.add(step);
  }

  // Iconic yellow-tan & brick-red terraced mosaic retaining panels along lake-facing slope (IMG_5973)
  const mosaicYellowMat = new THREE.MeshStandardMaterial({ color: 0xd9b86c, roughness: 0.82 });
  const mosaicRedMat = new THREE.MeshStandardMaterial({ color: 0x994c48, roughness: 0.84 });
  [
    [199.5, -24, 15, mosaicYellowMat],
    [198.5, -7, 18, mosaicRedMat],
    [199.5, 10, 15, mosaicYellowMat],
  ].forEach(([mx, mz, len, mat]) => {
    const slopePanel = new THREE.Mesh(new THREE.BoxGeometry(5.5, 0.4, len), mat);
    slopePanel.position.set(mx, 2.3, mz);
    slopePanel.rotation.z = 0.42;
    slopePanel.receiveShadow = true;
    g.add(slopePanel);
  });

  // Hilltop granite viewing platform & stone bench at (216, 16)
  const peakY = getTerrainHeightAt(216, 16);
  const overlook = new THREE.Mesh(new THREE.CylinderGeometry(4.6, 5.0, 0.45, 24), stepMat);
  overlook.position.set(216, peakY + 0.06, 16);
  overlook.receiveShadow = true;
  const bench = new THREE.Mesh(
    new THREE.BoxGeometry(2.4, 0.52, 0.65),
    new THREE.MeshStandardMaterial({ color: 0x7a5234, roughness: 0.78 })
  );
  bench.position.set(218.2, peakY + 0.5, 16);
  bench.rotation.y = Math.PI / 2;
  bench.castShadow = true;
  g.add(overlook, bench);

  tagBuilding(g, 'siyuan_hill');
  parent.add(g);
}

export function buildLakeAndSports(scene) {
  const group = new THREE.Group();
  const { waterMat } = buildSiyuanLake(group);
  buildSiyuanHill(group);
  const { floodlightMeshes } = buildStadiumAndCourts(group);
  scene.add(group);

  return {
    group,
    floodlightMeshes,
    update(t) {
      // Gentle shimmering reflection & scrolling ripple bump on Siyuan Lake
      if (waterMat.bumpMap) {
        waterMat.bumpMap.offset.set(t * 0.018, t * 0.012);
      }
      waterMat.roughness = 0.08 + Math.sin(t * 1.4) * 0.025;
      waterMat.opacity = 0.87 + Math.sin(t * 0.9) * 0.02;
    },
  };
}

