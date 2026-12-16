import * as THREE from 'three';
import {
  createClockTowerLouverTexture,
  createCurtainWallTextures,
  createDormFacadeTextures,
  createGrassTexture,
  createRoofTexture,
  createSignTexture,
  createTeachingFacadeTextures,
} from './textures.js';

function tagBuilding(root, buildingId) {
  root.traverse((obj) => {
    if (obj.isMesh) {
      obj.userData.buildingId = buildingId;
    }
  });
}

/**
 * Creates a pitched gabled roof (ridge along X) with crisp white overhanging eaves & gable fascia.
 */
function createGabledRoofGroup(width, depth, ridgeHeight, roofMat, trimMat, overhang = 0.9) {
  const g = new THREE.Group();
  const w = width + overhang * 2;
  const d = depth + overhang * 2;
  const hw = w * 0.5;
  const hd = d * 0.5;

  // White overhanging soffit / eave plate
  const eavePlate = new THREE.Mesh(new THREE.BoxGeometry(w, 0.42, d), trimMat);
  eavePlate.position.y = 0.21;
  eavePlate.castShadow = true;
  eavePlate.receiveShadow = true;
  g.add(eavePlate);

  // Custom triangular prism roof geometry (ridge along X from -hw to +hw)
  const positions = new Float32Array([
    // South slope
    -hw, 0.4, hd,   hw, 0.4, hd,   hw, ridgeHeight, 0,
    -hw, 0.4, hd,   hw, ridgeHeight, 0,  -hw, ridgeHeight, 0,
    // North slope
     hw, 0.4, -hd, -hw, 0.4, -hd, -hw, ridgeHeight, 0,
     hw, 0.4, -hd, -hw, ridgeHeight, 0,   hw, ridgeHeight, 0,
    // West gable triangle
    -hw, 0.4, -hd, -hw, 0.4, hd,  -hw, ridgeHeight, 0,
    // East gable triangle
     hw, 0.4, hd,   hw, 0.4, -hd,  hw, ridgeHeight, 0,
  ]);
  const uvs = new Float32Array([
    0, 0, 1, 0, 1, 1,  0, 0, 1, 1, 0, 1,
    0, 0, 1, 0, 1, 1,  0, 0, 1, 1, 0, 1,
    0, 0, 1, 0, 0.5, 1,
    0, 0, 1, 0, 0.5, 1,
  ]);
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.BufferAttribute(positions, 3));
  geo.setAttribute('uv', new THREE.BufferAttribute(uvs, 2));
  geo.computeVertexNormals();

  // Separate materials: slope roofMat (groups 0..11), gable walls trimMat (groups 12..17)
  geo.addGroup(0, 12, 0);
  geo.addGroup(12, 6, 1);

  const roofMesh = new THREE.Mesh(geo, [roofMat, trimMat]);
  roofMesh.castShadow = true;
  roofMesh.receiveShadow = true;
  g.add(roofMesh);

  // Ridge cap beam
  const ridgeCap = new THREE.Mesh(new THREE.BoxGeometry(w + 0.2, 0.28, 0.42), trimMat);
  ridgeCap.position.y = ridgeHeight + 0.08;
  g.add(ridgeCap);

  return g;
}

/**
 * Creates a pitched hipped roof (4 sloped sides) with crisp white eaves.
 */
function createHippedRoofGroup(width, depth, ridgeHeight, roofMat, trimMat, overhang = 0.85) {
  const g = new THREE.Group();
  const w = width + overhang * 2;
  const d = depth + overhang * 2;
  const hw = w * 0.5;
  const hd = d * 0.5;
  const ridgeHalf = Math.max(0.5, hw - hd * 0.85);

  const eavePlate = new THREE.Mesh(new THREE.BoxGeometry(w, 0.4, d), trimMat);
  eavePlate.position.y = 0.2;
  eavePlate.castShadow = true;
  g.add(eavePlate);

  const positions = new Float32Array([
    // South slope
    -hw, 0.38, hd,   hw, 0.38, hd,   ridgeHalf, ridgeHeight, 0,
    -hw, 0.38, hd,   ridgeHalf, ridgeHeight, 0,  -ridgeHalf, ridgeHeight, 0,
    // North slope
     hw, 0.38, -hd, -hw, 0.38, -hd, -ridgeHalf, ridgeHeight, 0,
     hw, 0.38, -hd, -ridgeHalf, ridgeHeight, 0,   ridgeHalf, ridgeHeight, 0,
    // West hip
    -hw, 0.38, -hd, -hw, 0.38, hd,  -ridgeHalf, ridgeHeight, 0,
    // East hip
     hw, 0.38, hd,   hw, 0.38, -hd,  ridgeHalf, ridgeHeight, 0,
  ]);
  const uvs = new Float32Array([
    0, 0, 1, 0, 0.85, 1,  0, 0, 0.85, 1, 0.15, 1,
    0, 0, 1, 0, 0.85, 1,  0, 0, 0.85, 1, 0.15, 1,
    0, 0, 1, 0, 0.5, 1,
    0, 0, 1, 0, 0.5, 1,
  ]);
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.BufferAttribute(positions, 3));
  geo.setAttribute('uv', new THREE.BufferAttribute(uvs, 2));
  geo.computeVertexNormals();

  const mesh = new THREE.Mesh(geo, roofMat);
  mesh.castShadow = true;
  mesh.receiveShadow = true;
  g.add(mesh);

  return g;
}

/**
 * Adds 5 white-trimmed triangular roof dormers per long slope (seen clearly on satellite & real photos).
 */
function addRoofDormers(roofGroup, count, spanW, slopeZSign, roofMat, trimMat, louverMat) {
  const step = spanW / (count + 0.5);
  const startX = -((count - 1) * step) * 0.5;
  for (let i = 0; i < count; i++) {
    const dx = startX + i * step;
    const dormer = new THREE.Group();
    const box = new THREE.Mesh(new THREE.BoxGeometry(2.6, 1.35, 2.2), trimMat);
    box.position.y = 0.68;
    const face = new THREE.Mesh(new THREE.BoxGeometry(2.0, 0.95, 0.12), louverMat);
    face.position.set(0, 0.66, slopeZSign * 1.12);
    const cap = new THREE.Mesh(new THREE.ConeGeometry(1.9, 0.95, 4), roofMat);
    cap.rotation.y = Math.PI / 4;
    cap.scale.set(1.05, 1, 0.95);
    cap.position.y = 1.78;
    dormer.add(box, face, cap);
    dormer.position.set(dx, 1.45, slopeZSign * 5.2);
    roofGroup.add(dormer);
  }
}

export function buildAllBuildings(scene) {
  const root = new THREE.Group();
  const nightMaterials = [];
  const warmAccentLights = [];

  // Shared Architectural Materials
  const stuccoMat = new THREE.MeshStandardMaterial({ color: 0xece8df, roughness: 0.85 });
  const trimWhiteMat = new THREE.MeshStandardMaterial({ color: 0xf1efe8, roughness: 0.78 });
  const charcoalMat = new THREE.MeshStandardMaterial({ color: 0x3b414a, roughness: 0.72 });
  const stoneBeigeMat = new THREE.MeshStandardMaterial({ color: 0xd9d2c4, roughness: 0.82 });
  const stonePlinthMat = new THREE.MeshStandardMaterial({ color: 0x515761, roughness: 0.84 });
  const ironGateMat = new THREE.MeshStandardMaterial({ color: 0x22262c, metalness: 0.6, roughness: 0.45 });

  const darkRoofMat = new THREE.MeshStandardMaterial({
    map: createRoofTexture('#373d46', '#262b32'),
    roughness: 0.72,
  });
  const blueRoofMat = new THREE.MeshStandardMaterial({
    map: createRoofTexture('#5e8bb8', '#466f98'),
    roughness: 0.68,
  });

  const curtainTex = createCurtainWallTextures({ cols: 5, rows: 4, seed: 71 });
  const curtainMat = new THREE.MeshStandardMaterial({
    map: curtainTex.map,
    emissiveMap: curtainTex.emissiveMap,
    emissive: new THREE.Color(0xffca70),
    emissiveIntensity: 0,
    roughness: 0.25,
    metalness: 0.5,
  });
  nightMaterials.push(curtainMat);

  function makeTeachingFacadeMat(seed, cols = 8) {
    const tex = createTeachingFacadeTextures({ cols, floors: 5, warmBand: true, seed });
    const mat = new THREE.MeshStandardMaterial({
      map: tex.map,
      emissiveMap: tex.emissiveMap,
      roughnessMap: tex.roughnessMap,
      bumpMap: tex.bumpMap,
      bumpScale: 0.14,
      emissive: new THREE.Color(0xffc966),
      emissiveIntensity: 0,
      roughness: 1.0,
      metalness: 0.14,
    });
    nightMaterials.push(mat);
    return mat;
  }

  function makeDormFacadeMat(seed, cols = 10) {
    const tex = createDormFacadeTextures({ cols, floors: 5, seed });
    const mat = new THREE.MeshStandardMaterial({
      map: tex.map,
      emissiveMap: tex.emissiveMap,
      roughnessMap: tex.roughnessMap,
      bumpMap: tex.bumpMap,
      bumpScale: 0.12,
      emissive: new THREE.Color(0xffc864),
      emissiveIntensity: 0,
      roughness: 1.0,
      metalness: 0.12,
    });
    nightMaterials.push(mat);
    return mat;
  }

  // =========================================================================
  // 1. WEST MAIN GATE (中都大街主入口 — exact match to final_step_63.png)
  // =========================================================================
  {
    const g = new THREE.Group();

    // Rounded-rect green lawn island in front of West Gate (-220, -2)
    const lawnShape = new THREE.Shape();
    const lw = 11.5;
    const ld = 22.0;
    const r = 4.2;
    lawnShape.moveTo(-lw * 0.5 + r, -ld * 0.5);
    lawnShape.lineTo(lw * 0.5 - r, -ld * 0.5);
    lawnShape.quadraticCurveTo(lw * 0.5, -ld * 0.5, lw * 0.5, -ld * 0.5 + r);
    lawnShape.lineTo(lw * 0.5, ld * 0.5 - r);
    lawnShape.quadraticCurveTo(lw * 0.5, ld * 0.5, lw * 0.5 - r, ld * 0.5);
    lawnShape.lineTo(-lw * 0.5 + r, ld * 0.5);
    lawnShape.quadraticCurveTo(-lw * 0.5, ld * 0.5, -lw * 0.5, ld * 0.5 - r);
    lawnShape.lineTo(-lw * 0.5, -ld * 0.5 + r);
    lawnShape.quadraticCurveTo(-lw * 0.5, -ld * 0.5, -lw * 0.5 + r, -ld * 0.5);

    const lawnGeo = new THREE.ExtrudeGeometry(lawnShape, { depth: 0.16, bevelEnabled: false });
    lawnGeo.rotateX(-Math.PI / 2);
    const lawnMesh = new THREE.Mesh(
      lawnGeo,
      new THREE.MeshStandardMaterial({ map: createGrassTexture(2, 3, true), roughness: 0.9 })
    );
    lawnMesh.position.set(-220, 0.08, -2);
    lawnMesh.receiveShadow = true;
    g.add(lawnMesh);

    // Warm sandy-cream stone sign monument matching IMG_5969: "张北第一中学"
    const gateSandMat = new THREE.MeshStandardMaterial({ color: 0xe0d2b6, roughness: 0.8 });
    const westSignTex = createSignTexture({
      text: '张北第一中学',
      width: 1024,
      height: 220,
      bg: '#e0d2b6',
      color: '#a81c1c',
      fontSize: 112,
      letterSpacing: 22,
    });
    const eastSignTex = createSignTexture({
      text: '张北一中',
      width: 1024,
      height: 220,
      bg: '#e0d2b6',
      color: '#a81c1c',
      fontSize: 120,
      letterSpacing: 34,
    });
    const monWestMat = new THREE.MeshStandardMaterial({ map: westSignTex, roughness: 0.72 });
    const monEastMat = new THREE.MeshStandardMaterial({ map: eastSignTex, roughness: 0.72 });

    const monumentPlinth = new THREE.Mesh(new THREE.BoxGeometry(1.7, 0.35, 14.2), stonePlinthMat);
    monumentPlinth.position.set(-218.5, 0.32, -2);
    const monumentBody = new THREE.Mesh(
      new THREE.BoxGeometry(1.25, 2.35, 13.6),
      [monEastMat, monWestMat, gateSandMat, gateSandMat, gateSandMat, gateSandMat]
    );
    monumentBody.position.set(-218.5, 1.62, -2);
    monumentBody.castShadow = true;
    monumentBody.receiveShadow = true;
    g.add(monumentPlinth, monumentBody);

    // Twin symmetrical L-shaped cantilevered sandy-cream stone gatehouses at X = -198 (IMG_5969)
    const gateWinTex = createCurtainWallTextures({ cols: 3, rows: 2, seed: 23 });
    const gateWinMat = new THREE.MeshStandardMaterial({
      map: gateWinTex.map,
      emissiveMap: gateWinTex.emissiveMap,
      emissive: new THREE.Color(0xffd080),
      emissiveIntensity: 0,
      roughness: 0.25,
      metalness: 0.45,
    });
    nightMaterials.push(gateWinMat);

    [-1, 1].forEach((sideZ) => {
      const zCenter = -2 + sideZ * 17.6;
      const gh = new THREE.Group();

      const plinth = new THREE.Mesh(new THREE.BoxGeometry(9.2, 0.7, 14.8), stonePlinthMat);
      plinth.position.y = 0.35;
      const body = new THREE.Mesh(new THREE.BoxGeometry(8.8, 5.7, 14.4), gateSandMat);
      body.position.y = 3.55;
      body.castShadow = true;
      body.receiveShadow = true;
      gh.add(plinth, body);

      // 2x3 separated windows matching IMG_5969 (tall bottom row + square upper row)
      for (let row = 0; row < 2; row++) {
        for (let col = 0; col < 3; col++) {
          const wz = -sideZ * 1.4 + (col - 1) * 2.35;
          const wh = row === 0 ? 2.05 : 1.15;
          const wy = row === 0 ? 1.75 : 4.25;
          const winW = new THREE.Mesh(new THREE.BoxGeometry(0.18, wh, 1.25), gateWinMat);
          winW.position.set(-4.42, wy, wz);
          const winE = new THREE.Mesh(new THREE.BoxGeometry(0.18, wh, 1.25), gateWinMat);
          winE.position.set(4.42, wy, wz);
          gh.add(winW, winE);
        }
      }

      // Cantilevered L-wing slab projecting inward toward driveway axis (Z = -2)
      const canti = new THREE.Mesh(new THREE.BoxGeometry(8.8, 1.85, 5.8), gateSandMat);
      canti.position.set(0, 5.5, -sideZ * 9.8);
      canti.castShadow = true;
      canti.receiveShadow = true;
      gh.add(canti);

      const innerPier = new THREE.Mesh(new THREE.BoxGeometry(1.1, 4.6, 0.8), stonePlinthMat);
      innerPier.position.set(-3.4, 2.3, -sideZ * 7.2);
      gh.add(innerPier);

      gh.position.set(-198, 0, zCenter);
      g.add(gh);
    });

    // Metal picket gate spanning between gatehouses
    for (let pz = -10.0; pz <= 6.0; pz += 0.65) {
      const bar = new THREE.Mesh(new THREE.BoxGeometry(0.08, 2.0, 0.08), ironGateMat);
      bar.position.set(-198, 1.1, pz);
      g.add(bar);
    }
    const gateRailTop = new THREE.Mesh(new THREE.BoxGeometry(0.14, 0.14, 16.5), ironGateMat);
    gateRailTop.position.set(-198, 2.05, -2);
    g.add(gateRailTop);

    // Red vertical welcome banners flanking West Gate plaza approach
    const bannerMat = new THREE.MeshStandardMaterial({ color: 0xb81f1f, roughness: 0.6 });
    [-14, 10].forEach((bz) => {
      const b = new THREE.Mesh(new THREE.BoxGeometry(0.45, 2.6, 0.9), bannerMat);
      b.position.set(-210, 1.3, bz);
      b.castShadow = true;
      g.add(b);
    });

    // Interior Motto Screen Wall ("团结 严谨 求实 创新") at X = -178, Z = -2
    const mottoTex = createSignTexture({
      text: '团结 严谨 求实 创新',
      width: 1024,
      height: 220,
      bg: '#e0d5c0',
      color: '#b01818',
      borderColor: '#7a3530',
      fontSize: 94,
      letterSpacing: 12,
    });
    const mottoFaceMat = new THREE.MeshStandardMaterial({ map: mottoTex, roughness: 0.7 });
    const mottoPlinth = new THREE.Mesh(new THREE.BoxGeometry(1.5, 0.55, 11.4), stonePlinthMat);
    mottoPlinth.position.set(-178, 0.28, -2);
    const mottoWall = new THREE.Mesh(
      new THREE.BoxGeometry(1.0, 2.25, 10.8),
      [mottoFaceMat, mottoFaceMat, gateSandMat, gateSandMat, gateSandMat, gateSandMat]
    );
    mottoWall.position.set(-178, 1.66, -2);
    mottoWall.castShadow = true;
    g.add(mottoPlinth, mottoWall);

    // Central Linear Reflecting Water Channel (中轴水景渠, IMG_5974 & IMG_5976) with flower urns
    const channelWaterMat = new THREE.MeshStandardMaterial({
      color: 0x2a667d,
      roughness: 0.08,
      metalness: 0.4,
    });
    const urnMat = new THREE.MeshStandardMaterial({ color: 0x9c6e55, roughness: 0.75 });
    const flowerMat = new THREE.MeshStandardMaterial({ color: 0xd44b3e, roughness: 0.8 });

    const basinOuter = new THREE.Mesh(new THREE.BoxGeometry(118, 0.52, 4.4), stonePlinthMat);
    basinOuter.position.set(-108, 0.26, -2);
    basinOuter.receiveShadow = true;
    const basinWater = new THREE.Mesh(new THREE.BoxGeometry(116.6, 0.14, 3.3), channelWaterMat);
    basinWater.position.set(-108, 0.5, -2);
    g.add(basinOuter, basinWater);

    // Decorative stone piers & flower urns at West & East ends of the reflecting channel (IMG_5976)
    [-166, -50].forEach((ux) => {
      [-1.7, 1.7].forEach((uz) => {
        const pier = new THREE.Mesh(new THREE.BoxGeometry(1.0, 1.25, 1.0), stonePlinthMat);
        pier.position.set(ux, 0.63, -2 + uz);
        const bowl = new THREE.Mesh(new THREE.CylinderGeometry(0.85, 0.45, 0.45, 12), urnMat);
        bowl.position.set(ux, 1.48, -2 + uz);
        const blooms = new THREE.Mesh(new THREE.SphereGeometry(0.62, 8, 6), flowerMat);
        blooms.scale.set(1.15, 0.55, 1.15);
        blooms.position.set(ux, 1.78, -2 + uz);
        g.add(pier, bowl, blooms);
      });
    });

    tagBuilding(g, 'west_gate');
    root.add(g);
  }

  // =========================================================================
  // 2. SOUTH MAIN GATE & ANIMATED FLAGPOLE (南山路礼仪入口)
  // =========================================================================
  let flagMesh = null;
  let flagBasePositions = null;
  {
    const g = new THREE.Group();

    // Curved stone wing walls along the semicircular South Gate apron
    const pierXs = [-34, -22, -10, 10, 22, 34];
    const pierZs = [150, 146, 143, 143, 146, 150];
    pierXs.forEach((px, i) => {
      const pz = pierZs[i];
      const h = Math.abs(px) === 10 ? 6.2 : 4.2;
      const pier = new THREE.Mesh(new THREE.BoxGeometry(2.4, h, 2.4), stoneBeigeMat);
      pier.position.set(px, h * 0.5, pz);
      pier.castShadow = true;
      pier.receiveShadow = true;
      const cap = new THREE.Mesh(new THREE.BoxGeometry(2.7, 0.35, 2.7), stonePlinthMat);
      cap.position.set(px, h + 0.17, pz);
      g.add(pier, cap);
    });

    // Horizontal lintel canopy spanning the inner South Gate piers
    const southSignTex = createSignTexture({
      text: '张北县第一中学',
      width: 1024,
      height: 200,
      bg: '#ded6c8',
      color: '#a31b1b',
      fontSize: 96,
      letterSpacing: 16,
    });
    const southSignMat = new THREE.MeshStandardMaterial({ map: southSignTex, roughness: 0.65 });
    const lintel = new THREE.Mesh(
      new THREE.BoxGeometry(22.6, 1.8, 2.2),
      [stoneBeigeMat, stoneBeigeMat, stoneBeigeMat, stoneBeigeMat, southSignMat, southSignMat]
    );
    lintel.position.set(0, 5.4, 143);
    lintel.castShadow = true;
    g.add(lintel);

    // Connecting curved low stone wall + iron railing between outer piers
    [-1, 1].forEach((s) => {
      const wing = new THREE.Mesh(new THREE.BoxGeometry(12, 1.5, 0.6), stoneBeigeMat);
      wing.position.set(s * 28, 0.75, 148);
      wing.rotation.y = -s * 0.25;
      g.add(wing);
    });

    // Ceremonial National Flagpole at (0, +72) on the South-North axis
    const polePlinth = new THREE.Mesh(new THREE.CylinderGeometry(2.2, 2.5, 0.8, 16), stoneBeigeMat);
    polePlinth.position.set(0, 0.4, 72);
    const poleMat = new THREE.MeshStandardMaterial({ color: 0xe6eaf0, metalness: 0.75, roughness: 0.25 });
    const pole = new THREE.Mesh(new THREE.CylinderGeometry(0.09, 0.16, 18.2, 12), poleMat);
    pole.position.set(0, 9.5, 72);
    pole.castShadow = true;
    const poleFinial = new THREE.Mesh(new THREE.SphereGeometry(0.22, 12, 10), new THREE.MeshStandardMaterial({ color: 0xe6b84c, metalness: 0.8, roughness: 0.25 }));
    poleFinial.position.set(0, 18.7, 72);
    g.add(polePlinth, pole, poleFinial);

    // Subdivided crimson flag mesh for smooth wind animation
    const flagGeo = new THREE.PlaneGeometry(3.6, 2.4, 16, 8);
    flagBasePositions = new Float32Array(flagGeo.attributes.position.array);
    const flagMat = new THREE.MeshStandardMaterial({
      color: 0xd61f1f,
      side: THREE.DoubleSide,
      roughness: 0.65,
    });
    flagMesh = new THREE.Mesh(flagGeo, flagMat);
    flagMesh.position.set(1.85, 17.0, 72);
    flagMesh.castShadow = true;
    g.add(flagMesh);

    tagBuilding(g, 'south_gate');
    root.add(g);
  }

  // =========================================================================
  // 3. CLOCK / BELL TOWER (钟楼塔 — hero landmark at (0, 0), height ~34m)
  // =========================================================================
  {
    const g = new THREE.Group();

    // Stepped stone podium
    const pod1 = new THREE.Mesh(new THREE.BoxGeometry(10.6, 0.6, 10.6), stonePlinthMat);
    pod1.position.y = 0.2;
    const pod2 = new THREE.Mesh(new THREE.BoxGeometry(8.8, 0.8, 8.8), stoneBeigeMat);
    pod2.position.y = 0.9;
    pod1.receiveShadow = true;
    pod2.receiveShadow = true;
    g.add(pod1, pod2);

    // Core brick-red louvered shaft
    const louverMat = new THREE.MeshStandardMaterial({
      map: createClockTowerLouverTexture(),
      roughness: 0.78,
    });
    const shaftCore = new THREE.Mesh(new THREE.BoxGeometry(5.6, 21.8, 5.6), louverMat);
    shaftCore.position.y = 12.1;
    shaftCore.castShadow = true;
    shaftCore.receiveShadow = true;
    g.add(shaftCore);

    // 4 Dark-charcoal corner piers (y = 1.2..23.2)
    [
      [-2.85, -2.85],
      [2.85, -2.85],
      [-2.85, 2.85],
      [2.85, 2.85],
    ].forEach(([px, pz]) => {
      const pier = new THREE.Mesh(new THREE.BoxGeometry(1.15, 22.0, 1.15), charcoalMat);
      pier.position.set(px, 12.2, pz);
      pier.castShadow = true;
      g.add(pier);
    });

    // 7 Horizontal white cornice rings along the shaft
    for (let i = 0; i < 7; i++) {
      const ry = 3.6 + i * 3.1;
      const ring = new THREE.Mesh(new THREE.BoxGeometry(7.2, 0.44, 7.2), trimWhiteMat);
      ring.position.y = ry;
      ring.castShadow = true;
      g.add(ring);
    }

    // Vertical "腾飞的一中" red character plaque on West & South central faces
    const towerSignTex = createSignTexture({
      text: '腾飞的一中',
      width: 220,
      height: 920,
      bg: '#ece8df',
      color: '#a81c1c',
      borderColor: '#3b414a',
      vertical: true,
      fontSize: 120,
    });
    const towerSignMat = new THREE.MeshStandardMaterial({ map: towerSignTex, roughness: 0.65 });
    const plaqueW = new THREE.Mesh(new THREE.BoxGeometry(0.18, 12.5, 2.3), towerSignMat);
    plaqueW.position.set(-2.9, 12.0, 0);
    const plaqueS = new THREE.Mesh(new THREE.BoxGeometry(2.3, 12.5, 0.18), towerSignMat);
    plaqueS.position.set(0, 12.0, 2.9);
    g.add(plaqueW, plaqueS);

    // 3 Stepped overhanging white cornice ledges above shaft (y = 23.3..25.1)
    [
      [7.6, 0.36, 23.35],
      [8.4, 0.36, 24.15],
      [9.2, 0.42, 24.95],
    ].forEach(([w, h, y]) => {
      const ledge = new THREE.Mesh(new THREE.BoxGeometry(w, h, w), trimWhiteMat);
      ledge.position.y = y;
      ledge.castShadow = true;
      g.add(ledge);
    });

    // Open 4-pillar white belfry (y = 25.1..29.0)
    [
      [-2.7, -2.7],
      [2.7, -2.7],
      [-2.7, 2.7],
      [2.7, 2.7],
    ].forEach(([px, pz]) => {
      const col = new THREE.Mesh(new THREE.BoxGeometry(0.75, 4.0, 0.75), trimWhiteMat);
      col.position.set(px, 27.0, pz);
      col.castShadow = true;
      g.add(col);
    });
    const belfryTopBeam = new THREE.Mesh(new THREE.BoxGeometry(7.2, 0.65, 7.2), trimWhiteMat);
    belfryTopBeam.position.y = 29.1;
    g.add(belfryTopBeam);

    // Hanging bronze bell inside open belfry (LatheGeometry)
    const bellPts = [
      new THREE.Vector2(0.0, 1.5),
      new THREE.Vector2(0.45, 1.4),
      new THREE.Vector2(0.65, 0.8),
      new THREE.Vector2(0.85, 0.25),
      new THREE.Vector2(1.12, 0.0),
    ];
    const bellGeo = new THREE.LatheGeometry(bellPts, 20);
    const bellMat = new THREE.MeshStandardMaterial({
      color: 0x3a2d24,
      metalness: 0.75,
      roughness: 0.35,
    });
    const bell = new THREE.Mesh(bellGeo, bellMat);
    bell.position.y = 26.2;
    bell.castShadow = true;
    g.add(bell);

    // 4-sided dark charcoal pyramidal roof + white finial spire (y = 29.4..34.4)
    const pyrGeo = new THREE.ConeGeometry(5.6, 3.8, 4);
    pyrGeo.rotateY(Math.PI / 4);
    const pyr = new THREE.Mesh(pyrGeo, darkRoofMat);
    pyr.position.y = 31.3;
    pyr.castShadow = true;
    const spire = new THREE.Mesh(new THREE.ConeGeometry(0.28, 1.6, 8), trimWhiteMat);
    spire.position.y = 33.8;
    g.add(pyr, spire);

    // Subtle warm uplight mesh strip inside belfry for night visual punch
    const belfryGlowMat = new THREE.MeshStandardMaterial({
      color: 0xffd78c,
      emissive: new THREE.Color(0xffb84d),
      emissiveIntensity: 0,
      roughness: 0.5,
    });
    nightMaterials.push(belfryGlowMat);
    const belfryGlow = new THREE.Mesh(new THREE.BoxGeometry(2.2, 0.2, 2.2), belfryGlowMat);
    belfryGlow.position.y = 28.7;
    g.add(belfryGlow);

    tagBuilding(g, 'clock_tower');
    root.add(g);
  }

  // =========================================================================
  // 4. 4 SYMMETRICAL 5-STORY TEACHING BUILDINGS (2x2 grid around Clock Tower)
  // =========================================================================
  const teachingConfigs = [
    { id: 'teaching_nw', x: -54, z: -34, innerDir: 1, plaque: null, seed: 11 },
    { id: 'teaching_sw', x: -54, z: 26, innerDir: 1, plaque: '崇慧楼', seed: 17 },
    { id: 'teaching_ne', x: 57, z: -34, innerDir: -1, plaque: null, seed: 23 },
    { id: 'teaching_se', x: 57, z: 26, innerDir: -1, plaque: null, seed: 31 },
  ];

  teachingConfigs.forEach((cfg) => {
    const g = new THREE.Group();
    const w = 68;
    const h = 18.0;
    const d = 20;

    // Foundation plinth seated below y=0
    const plinth = new THREE.Mesh(new THREE.BoxGeometry(w + 0.8, 0.6, d + 0.8), stonePlinthMat);
    plinth.position.y = 0.1;
    plinth.receiveShadow = true;
    g.add(plinth);

    const facadeMat = makeTeachingFacadeMat(cfg.seed, 10);
    const endMat = makeTeachingFacadeMat(cfg.seed + 5, 3);
    const body = new THREE.Mesh(
      new THREE.BoxGeometry(w, h, d),
      [endMat, endMat, stuccoMat, stuccoMat, facadeMat, facadeMat]
    );
    body.position.y = h * 0.5 + 0.2;
    body.castShadow = true;
    body.receiveShadow = true;
    g.add(body);

    // Projecting end stairwell bays & Clock-Tower-facing 5x4 dark glass curtain walls
    [-1, 1].forEach((endSign) => {
      const isInner = endSign === cfg.innerDir;
      const wing = new THREE.Mesh(new THREE.BoxGeometry(6.8, h + 0.8, d + 1.2), charcoalMat);
      wing.position.set(endSign * (w * 0.5 - 3.6), (h + 0.8) * 0.5, 0);
      wing.castShadow = true;
      wing.receiveShadow = true;
      g.add(wing);

      if (isInner) {
        // Large 5x4 dark glass curtain wall bay facing the Clock Tower axis
        const glass = new THREE.Mesh(new THREE.BoxGeometry(0.3, h - 2.6, d - 5.2), curtainMat);
        glass.position.set(endSign * (w * 0.5 - 0.12), h * 0.5 + 0.5, 0);
        g.add(glass);

        // Exterior wide concrete entry staircase facing Clock Tower
        for (let s = 0; s < 5; s++) {
          const step = new THREE.Mesh(
            new THREE.BoxGeometry(0.65, 0.22, 9.6 - s * 0.3),
            stoneBeigeMat
          );
          step.position.set(endSign * (w * 0.5 + 2.4 - s * 0.5), 0.15 + s * 0.22, 0);
          g.add(step);
        }
      }
    });

    // Dark charcoal pitched roof + white overhanging eaves + 5 triangular dormers per slope
    const roof = createHippedRoofGroup(w + 0.4, d + 1.2, 4.2, darkRoofMat, trimWhiteMat, 0.85);
    roof.position.y = h + 0.2;
    addRoofDormers(roof, 5, w - 14, 1, darkRoofMat, trimWhiteMat, charcoalMat);
    addRoofDormers(roof, 5, w - 14, -1, darkRoofMat, trimWhiteMat, charcoalMat);
    g.add(roof);

    // Optional projecting single-story white entrance canopy bearing red "崇慧楼" plaque
    if (cfg.plaque) {
      const canopy = new THREE.Mesh(new THREE.BoxGeometry(15.5, 0.8, 4.4), trimWhiteMat);
      canopy.position.set(0, 4.2, -d * 0.5 - 2.0);
      canopy.castShadow = true;
      const pTex = createSignTexture({
        text: cfg.plaque,
        width: 512,
        height: 140,
        bg: '#f2f0e8',
        color: '#b01c1c',
        fontSize: 78,
        letterSpacing: 16,
      });
      const pMat = new THREE.MeshStandardMaterial({ map: pTex, roughness: 0.6 });
      const plaqueBoard = new THREE.Mesh(new THREE.BoxGeometry(6.8, 1.5, 0.25), pMat);
      plaqueBoard.position.set(0, 5.1, -d * 0.5 - 4.0);
      [-6.8, 6.8].forEach((px) => {
        const pillar = new THREE.Mesh(new THREE.BoxGeometry(0.65, 4.2, 0.65), charcoalMat);
        pillar.position.set(px, 2.1, -d * 0.5 - 3.6);
        g.add(pillar);
      });
      g.add(canopy, plaqueBoard);
    }

    g.position.set(cfg.x, 0, cfg.z);
    tagBuilding(g, cfg.id);
    root.add(g);
  });

  // =========================================================================
  // 5. OBSERVATORY LAB BUILDING (办公实验楼 · 天文观测台 at (-148, +38))
  // =========================================================================
  {
    const g = new THREE.Group();
    const w = 76;
    const h = 18.0;
    const d = 21;

    const plinth = new THREE.Mesh(new THREE.BoxGeometry(w + 0.8, 0.6, d + 0.8), stonePlinthMat);
    plinth.position.y = 0.1;
    g.add(plinth);

    const facadeMat = makeTeachingFacadeMat(53, 11);
    const endMat = makeTeachingFacadeMat(59, 3);
    const body = new THREE.Mesh(
      new THREE.BoxGeometry(w, h, d),
      [endMat, endMat, stuccoMat, stuccoMat, facadeMat, facadeMat]
    );
    body.position.y = h * 0.5 + 0.2;
    body.castShadow = true;
    body.receiveShadow = true;
    g.add(body);

    const roof = createHippedRoofGroup(w + 0.4, d + 0.8, 4.2, darkRoofMat, trimWhiteMat, 0.85);
    roof.position.y = h + 0.2;
    addRoofDormers(roof, 5, w - 16, 1, darkRoofMat, trimWhiteMat, charcoalMat);
    addRoofDormers(roof, 5, w - 16, -1, darkRoofMat, trimWhiteMat, charcoalMat);
    g.add(roof);

    // Projecting dark-charcoal Observatory Tower on the North-Central face (clearly visible in final_step_63.png!)
    const towerX = -4.0;
    const towerZ = -d * 0.5 - 2.2;
    const towerW = 13.5;
    const towerD = 10.5;
    const towerH = 24.4;

    const obsTower = new THREE.Mesh(new THREE.BoxGeometry(towerW, towerH, towerD), charcoalMat);
    obsTower.position.set(towerX, towerH * 0.5, towerZ);
    obsTower.castShadow = true;
    obsTower.receiveShadow = true;
    g.add(obsTower);

    // Upper 5x4 dark reflective glass bay on North, West & East faces of Observatory Tower
    const towerGlassN = new THREE.Mesh(new THREE.BoxGeometry(towerW - 2.2, 16.5, 0.28), curtainMat);
    towerGlassN.position.set(towerX, 14.5, towerZ - towerD * 0.5);
    const towerGlassW = new THREE.Mesh(new THREE.BoxGeometry(0.28, 16.5, towerD - 2.4), curtainMat);
    towerGlassW.position.set(towerX - towerW * 0.5, 14.5, towerZ);
    const towerGlassE = new THREE.Mesh(new THREE.BoxGeometry(0.28, 16.5, towerD - 2.4), curtainMat);
    towerGlassE.position.set(towerX + towerW * 0.5, 14.5, towerZ);
    g.add(towerGlassN, towerGlassW, towerGlassE);

    // White parapet collar & cylindrical drum atop the tower
    const collar = new THREE.Mesh(new THREE.BoxGeometry(towerW + 0.8, 0.65, towerD + 0.8), trimWhiteMat);
    collar.position.set(towerX, towerH + 0.3, towerZ);
    const drum = new THREE.Mesh(new THREE.CylinderGeometry(5.5, 5.7, 1.8, 28), trimWhiteMat);
    drum.position.set(towerX, towerH + 1.3, towerZ);
    g.add(collar, drum);

    // Iconic silver-grey metallic faceted geodesic astronomical dome
    const domeGeo = new THREE.IcosahedronGeometry(5.45, 2);
    const domeMat = new THREE.MeshStandardMaterial({
      color: 0xd0d6de,
      metalness: 0.72,
      roughness: 0.28,
      flatShading: true,
    });
    const dome = new THREE.Mesh(domeGeo, domeMat);
    dome.position.set(towerX, towerH + 3.4, towerZ);
    dome.castShadow = true;
    g.add(dome);

    const wireGeo = new THREE.WireframeGeometry(domeGeo);
    const wireMat = new THREE.LineBasicMaterial({ color: 0x626b75, transparent: true, opacity: 0.65 });
    const domeWire = new THREE.LineSegments(wireGeo, wireMat);
    domeWire.position.copy(dome.position);
    domeWire.scale.setScalar(1.004);
    g.add(domeWire);

    // Exterior concrete entry steps on North face of Observatory Tower
    for (let s = 0; s < 5; s++) {
      const step = new THREE.Mesh(new THREE.BoxGeometry(10.5, 0.24, 0.7), stoneBeigeMat);
      step.position.set(towerX, 0.14 + s * 0.24, towerZ - towerD * 0.5 - 2.6 + s * 0.55);
      g.add(step);
    }

    g.position.set(-148, 0, 38);
    tagBuilding(g, 'observatory_lab');
    root.add(g);
  }

  // =========================================================================
  // 6. CENTRAL CONNECTOR PAVILION / LECTURE HALL (学术报告厅 at (2, -40))
  // =========================================================================
  // 6. CENTRAL CONNECTOR PAVILION / LECTURE HALL (学术报告厅, IMG_5971)
  // =========================================================================
  {
    const g = new THREE.Group();
    const w = 22;
    const h = 8.4;
    const d = 34;

    const facadeMat = makeTeachingFacadeMat(39, 4);
    const body = new THREE.Mesh(
      new THREE.BoxGeometry(w, h, d),
      [facadeMat, facadeMat, stuccoMat, stuccoMat, curtainMat, curtainMat]
    );
    body.position.y = h * 0.5;
    body.castShadow = true;
    body.receiveShadow = true;
    g.add(body);

    const roof = createHippedRoofGroup(w, d, 3.3, blueRoofMat, trimWhiteMat, 0.85);
    roof.position.y = h;
    g.add(roof);

    // Symmetrical double-flight exterior concrete staircase & 2nd-floor landing (IMG_5971) on South face
    const stairZ = d * 0.5 + 2.2;
    const landingBase = new THREE.Mesh(new THREE.BoxGeometry(8.8, 3.6, 4.4), trimWhiteMat);
    landingBase.position.set(0, 1.8, stairZ);
    landingBase.castShadow = true;
    landingBase.receiveShadow = true;
    g.add(landingBase);

    // Cantilevered white porch canopy on 2 dark-grey columns above 2nd-floor landing
    const canopyTop = new THREE.Mesh(new THREE.BoxGeometry(9.6, 0.65, 5.2), trimWhiteMat);
    canopyTop.position.set(0, 7.2, stairZ + 0.3);
    canopyTop.castShadow = true;
    [-3.4, 3.4].forEach((cx) => {
      const col = new THREE.Mesh(new THREE.BoxGeometry(0.65, 3.6, 0.65), charcoalMat);
      col.position.set(cx, 5.4, stairZ + 1.8);
      g.add(col);
    });
    g.add(canopyTop);

    // Black & gold "报告厅" plaque mounted on the 2nd-floor balcony parapet (IMG_5971)
    const hallSignTex = createSignTexture({
      text: '报告厅',
      width: 512,
      height: 160,
      bg: '#17191d',
      color: '#e8c468',
      borderColor: '#b59242',
      fontSize: 88,
      letterSpacing: 24,
    });
    const hallPlaque = new THREE.Mesh(
      new THREE.BoxGeometry(5.2, 1.35, 0.22),
      new THREE.MeshStandardMaterial({ map: hallSignTex, roughness: 0.45 })
    );
    hallPlaque.position.set(0, 4.25, stairZ + 2.3);
    g.add(hallPlaque);

    // Symmetrical left & right exterior stair flights with stainless-steel pipe railings
    const railMetal = new THREE.MeshStandardMaterial({ color: 0xcfd5de, metalness: 0.8, roughness: 0.25 });
    [-1, 1].forEach((side) => {
      const steps = 10;
      for (let s = 0; s < steps; s++) {
        const frac = s / (steps - 1);
        const sx = side * (4.6 + frac * 5.2);
        const sy = 3.4 - frac * 3.2;
        const step = new THREE.Mesh(new THREE.BoxGeometry(0.65, 0.35, 2.2), stoneBeigeMat);
        step.position.set(sx, sy, stairZ + 0.6);
        step.castShadow = true;
        g.add(step);
      }
      // Diagonal stainless handrail bar
      const rail = new THREE.Mesh(new THREE.BoxGeometry(6.2, 0.1, 0.1), railMetal);
      rail.position.set(side * 7.2, 2.7, stairZ + 1.65);
      rail.rotation.z = -side * 0.56;
      g.add(rail);
    });

    g.position.set(2, 0, -40);
    tagBuilding(g, 'central_pavilion');
    root.add(g);
  }

  // =========================================================================
  // 7. NORTH-CENTRAL GRAND COMPLEX (图书艺术综合楼 · 卓行楼 at (2, -134))
  // =========================================================================
  {
    const g = new THREE.Group();
    const wingFacade = makeTeachingFacadeMat(67, 6);
    const wingEnd = makeTeachingFacadeMat(69, 4);

    // Twin south-projecting sky-blue gabled wings (22 x 48 m)
    [-28, 28].forEach((wx) => {
      const w = 22;
      const h = 15.0;
      const d = 48;
      const wing = new THREE.Mesh(
        new THREE.BoxGeometry(w, h, d),
        [wingFacade, wingFacade, stuccoMat, stuccoMat, wingEnd, wingEnd]
      );
      wing.position.set(wx, h * 0.5, 2);
      wing.castShadow = true;
      wing.receiveShadow = true;
      g.add(wing);

      // Rotate gabled roof 90 deg so gable triangle faces South & North!
      const roof = createGabledRoofGroup(d, w, 4.4, blueRoofMat, trimWhiteMat, 0.85);
      roof.rotation.y = Math.PI / 2;
      roof.position.set(wx, h, 2);
      g.add(roof);
    });

    // Recessed 4-story glazed central hall joining the twin wings
    const centerHall = new THREE.Mesh(
      new THREE.BoxGeometry(36, 13.5, 22),
      [stuccoMat, stuccoMat, stuccoMat, stuccoMat, curtainMat, wingFacade]
    );
    centerHall.position.set(0, 6.75, -2);
    centerHall.castShadow = true;
    centerHall.receiveShadow = true;
    g.add(centerHall);

    const centerRoof = createHippedRoofGroup(36, 22, 3.6, blueRoofMat, trimWhiteMat, 0.7);
    centerRoof.position.set(0, 13.5, -2);
    g.add(centerRoof);

    // Northern courtyard cross-wing
    const northWing = new THREE.Mesh(
      new THREE.BoxGeometry(82, 14.5, 16),
      [wingEnd, wingEnd, stuccoMat, stuccoMat, wingFacade, wingFacade]
    );
    northWing.position.set(0, 7.25, -20);
    northWing.castShadow = true;
    g.add(northWing);
    const northRoof = createGabledRoofGroup(82, 16, 3.8, blueRoofMat, trimWhiteMat, 0.85);
    northRoof.position.set(0, 14.5, -20);
    g.add(northRoof);

    // Triangular entrance canopy & brown wood-slat "卓行楼" plaque on South atrium
    const portico = new THREE.Mesh(new THREE.BoxGeometry(16, 0.7, 5.5), trimWhiteMat);
    portico.position.set(0, 4.3, 11.5);
    portico.castShadow = true;
    const porticoRoof = new THREE.Mesh(new THREE.ConeGeometry(8.5, 2.2, 4), darkRoofMat);
    porticoRoof.rotation.y = Math.PI / 4;
    porticoRoof.scale.set(1.3, 1, 0.55);
    porticoRoof.position.set(0, 5.7, 11.5);

    const zhuoTex = createSignTexture({
      text: '卓行楼',
      width: 512,
      height: 160,
      bg: '#69442b',
      color: '#f2c968',
      woodSlats: true,
      fontSize: 82,
      letterSpacing: 14,
    });
    const zhuoMat = new THREE.MeshStandardMaterial({ map: zhuoTex, roughness: 0.6 });
    const zhuoBoard = new THREE.Mesh(new THREE.BoxGeometry(5.6, 1.8, 0.25), zhuoMat);
    zhuoBoard.position.set(0, 7.4, 9.2);
    g.add(portico, porticoRoof, zhuoBoard);

    g.position.set(2, 0, -134);
    tagBuilding(g, 'north_complex');
    root.add(g);
  }

  // =========================================================================
  // 8. 4 SKY-BLUE-ROOFED 5-STORY DORMITORY BUILDINGS
  // =========================================================================
  const dormConfigs = [
    { id: 'dorm_nw1', x: -88, z: -155, seed: 101 },
    { id: 'dorm_nw2', x: -88, z: -100, seed: 103 },
    { id: 'dorm_ne1', x: 91, z: -155, seed: 107 },
    { id: 'dorm_ne2', x: 91, z: -100, seed: 109 },
  ];

  dormConfigs.forEach((cfg) => {
    const g = new THREE.Group();
    const w = 70;
    const h = 17.4;
    const d = 18;

    const plinth = new THREE.Mesh(new THREE.BoxGeometry(w + 0.6, 0.5, d + 0.6), stonePlinthMat);
    plinth.position.y = 0.1;
    g.add(plinth);

    const facadeMat = makeDormFacadeMat(cfg.seed, 10);
    const endMat = makeDormFacadeMat(cfg.seed + 2, 3);
    const body = new THREE.Mesh(
      new THREE.BoxGeometry(w, h, d),
      [endMat, endMat, stuccoMat, stuccoMat, facadeMat, facadeMat]
    );
    body.position.y = h * 0.5 + 0.2;
    body.castShadow = true;
    body.receiveShadow = true;
    g.add(body);

    // Distinct bright sky-blue pitched gable roof (seen clearly in final_step_63.png & satellite)
    const roof = createGabledRoofGroup(w, d, 3.8, blueRoofMat, trimWhiteMat, 0.8);
    roof.position.y = h + 0.2;
    g.add(roof);

    g.position.set(cfg.x, 0, cfg.z);
    tagBuilding(g, cfg.id);
    root.add(g);
  });

  // =========================================================================
  // 9. NE CANTEEN (with solar panels) & NE GYMNASIUM / AUDITORIUM
  // =========================================================================
  {
    // Canteen (+189, -144)
    const g = new THREE.Group();
    const facadeMat = makeDormFacadeMat(131, 8);
    const mainHall = new THREE.Mesh(
      new THREE.BoxGeometry(52, 11.8, 28),
      [facadeMat, facadeMat, darkRoofMat, stuccoMat, facadeMat, facadeMat]
    );
    mainHall.position.set(-4, 5.9, 0);
    mainHall.castShadow = true;
    mainHall.receiveShadow = true;
    const annex = new THREE.Mesh(
      new THREE.BoxGeometry(18, 7.6, 18),
      [facadeMat, facadeMat, darkRoofMat, stuccoMat, facadeMat, facadeMat]
    );
    annex.position.set(24, 3.8, 4);
    annex.castShadow = true;
    g.add(mainHall, annex);

    // Rows of white/silver solar water-heater collectors on Canteen roof (visible in satellite!)
    const solarGeo = new THREE.BoxGeometry(5.6, 0.18, 1.9);
    const solarMat = new THREE.MeshStandardMaterial({
      color: 0xe3ebf2,
      metalness: 0.45,
      roughness: 0.25,
    });
    const rows = 5;
    const cols = 6;
    const solarInst = new THREE.InstancedMesh(solarGeo, solarMat, rows * cols);
    const dummy = new THREE.Object3D();
    let si = 0;
    for (let r = 0; r < rows; r++) {
      for (let c = 0; c < cols; c++) {
        dummy.position.set(-22 + c * 7.2, 12.45, -9.5 + r * 4.5);
        dummy.rotation.set(0.35, 0, 0);
        dummy.updateMatrix();
        solarInst.setMatrixAt(si++, dummy.matrix);
      }
    }
    g.add(solarInst);

    // Authentic South Entrance Portico (IMG_5970): wide white triangular gable on 4 grey columns + red banner
    const portZ = 15.8;
    const portSteps = new THREE.Mesh(new THREE.BoxGeometry(16.5, 0.55, 5.4), stoneBeigeMat);
    portSteps.position.set(-4, 0.28, portZ);
    g.add(portSteps);

    [-11.2, -9.2, 1.2, 3.2].forEach((px) => {
      const col = new THREE.Mesh(new THREE.BoxGeometry(0.65, 4.4, 0.65), charcoalMat);
      col.position.set(px, 2.75, portZ + 2.0);
      col.castShadow = true;
      g.add(col);
    });

    // Triangular pitched white canopy roof
    const gableRoof = createGabledRoofGroup(5.6, 16.8, 2.35, trimWhiteMat, trimWhiteMat, 0.45);
    gableRoof.rotation.y = Math.PI / 2;
    gableRoof.position.set(-4, 4.95, portZ);
    g.add(gableRoof);

    // Red banner "文明用餐 杜绝浪费 节约资源 健康生活" above glass entrance doors
    const canteenBannerTex = createSignTexture({
      text: '文明用餐 杜绝浪费 节约资源 健康生活',
      width: 1024,
      height: 160,
      bg: '#a81c1c',
      color: '#fff4d4',
      fontSize: 52,
      letterSpacing: 6,
      fontFamily: '"Noto Sans CJK SC", sans-serif',
    });
    const bannerBoard = new THREE.Mesh(
      new THREE.BoxGeometry(11.6, 1.15, 0.16),
      new THREE.MeshStandardMaterial({ map: canteenBannerTex, roughness: 0.55 })
    );
    bannerBoard.position.set(-4, 4.15, 14.12);
    const doorGlass = new THREE.Mesh(new THREE.BoxGeometry(11.4, 3.1, 0.15), curtainMat);
    doorGlass.position.set(-4, 2.05, 14.08);
    g.add(bannerBoard, doorGlass);

    g.position.set(189, 0, -144);
    tagBuilding(g, 'ne_canteen');
    root.add(g);
  }

  {
    // Gymnasium / Auditorium (+188, -96)
    const g = new THREE.Group();
    const facadeMat = makeTeachingFacadeMat(151, 6);
    const mainBody = new THREE.Mesh(
      new THREE.BoxGeometry(52, 13.2, 28),
      [facadeMat, facadeMat, darkRoofMat, stuccoMat, curtainMat, facadeMat]
    );
    mainBody.position.set(-6, 6.6, 0);
    mainBody.castShadow = true;
    mainBody.receiveShadow = true;
    g.add(mainBody);

    // Barrel-vaulted curved dark roof over main gym hall
    const vaultGeo = new THREE.CylinderGeometry(14.6, 14.6, 53, 20, 1, false, 0, Math.PI);
    vaultGeo.rotateZ(Math.PI / 2);
    vaultGeo.scale(1, 0.26, 1);
    const vault = new THREE.Mesh(vaultGeo, darkRoofMat);
    vault.position.set(-6, 13.2, 0);
    vault.castShadow = true;
    g.add(vault);

    // Eastern 2-story annex
    const eastWing = new THREE.Mesh(
      new THREE.BoxGeometry(18, 8.2, 24),
      [facadeMat, facadeMat, darkRoofMat, stuccoMat, facadeMat, facadeMat]
    );
    eastWing.position.set(27, 4.1, 1);
    eastWing.castShadow = true;
    g.add(eastWing);

    g.position.set(188, 0, -96);
    tagBuilding(g, 'ne_gym');
    root.add(g);
  }

  // =========================================================================
  // 10. NW LOGISTICS BUILDING & 5 PARALLEL CURVED-ROOF BICYCLE SHEDS
  // =========================================================================
  {
    const g = new THREE.Group();
    const facadeMat = makeDormFacadeMat(173, 8);

    // NW Logistics building at (-164, -149)
    const logi = new THREE.Mesh(
      new THREE.BoxGeometry(68, 10.5, 20),
      [facadeMat, facadeMat, stuccoMat, stuccoMat, facadeMat, facadeMat]
    );
    logi.position.set(-164, 5.25, -149);
    logi.castShadow = true;
    logi.receiveShadow = true;
    const logiRoof = createGabledRoofGroup(68, 20, 3.2, darkRoofMat, trimWhiteMat, 0.7);
    logiRoof.position.set(-164, 10.5, -149);
    g.add(logi, logiRoof);

    // 5 Parallel white translucent curved-roof bicycle sheds (-168, -99)
    const shedRoofMat = new THREE.MeshStandardMaterial({
      color: 0xedf2f7,
      roughness: 0.42,
      metalness: 0.1,
    });
    const postGeo = new THREE.CylinderGeometry(0.1, 0.1, 2.7, 6);
    const postInst = new THREE.InstancedMesh(postGeo, charcoalMat, 5 * 14);
    const dummy = new THREE.Object3D();
    let pi = 0;

    for (let s = 0; s < 5; s++) {
      const sz = -121 + s * 11.0;
      const arcGeo = new THREE.CylinderGeometry(3.8, 3.8, 72, 12, 1, true, -Math.PI * 0.35, Math.PI * 0.7);
      arcGeo.rotateZ(Math.PI / 2);
      arcGeo.scale(1, 0.32, 1);
      const shedTop = new THREE.Mesh(arcGeo, shedRoofMat);
      shedTop.material.side = THREE.DoubleSide;
      shedTop.position.set(-168, 2.1, sz);
      shedTop.castShadow = true;
      g.add(shedTop);

      for (let c = 0; c < 7; c++) {
        const px = -200 + c * 10.6;
        [-2.6, 2.6].forEach((dz) => {
          dummy.position.set(px, 1.35, sz + dz);
          dummy.updateMatrix();
          postInst.setMatrixAt(pi++, dummy.matrix);
        });
      }
    }
    g.add(postInst);

    tagBuilding(g, 'nw_logistics');
    root.add(g);
  }

  // =========================================================================
  // 11. WEST GATE LEFT-SIDE GLASS CORRIDOR (玻璃长廊) & SCULPTURE PLAZA
  // =========================================================================
  {
    const g = new THREE.Group();

    // Circular sculpture plaza at (-133, -34) north of the glass corridor
    const plazaMat = new THREE.MeshStandardMaterial({ color: 0xd0cbc0, roughness: 0.8 });
    const disc = new THREE.Mesh(new THREE.CylinderGeometry(10.0, 10.4, 0.25, 32), plazaMat);
    disc.position.set(-133, 0.14, -34);
    disc.receiveShadow = true;

    const spireBase = new THREE.Mesh(new THREE.CylinderGeometry(2.1, 2.5, 1.1, 16), stonePlinthMat);
    spireBase.position.set(-133, 0.7, -34);
    const needleMat = new THREE.MeshStandardMaterial({
      color: 0xe6eaef,
      metalness: 0.82,
      roughness: 0.2,
    });
    const needle = new THREE.Mesh(new THREE.ConeGeometry(0.58, 12.5, 12), needleMat);
    needle.position.set(-133, 7.4, -34);
    needle.castShadow = true;
    g.add(disc, spireBase, needle);

    // Walk-through Glass Corridor (玻璃长廊) along the LEFT (North) side entering West Gate:
    // Spans X = -172 to -118 (length 54m), Z = -18 (width 5.4m), height 4.4m
    const corr = new THREE.Group();
    const cLen = 54;
    const cW = 5.4;
    const cH = 3.85;
    const bays = 12;
    const bayW = cLen / bays;

    const steelMat = new THREE.MeshStandardMaterial({
      color: 0x303740,
      metalness: 0.65,
      roughness: 0.34,
    });
    const glassMat = new THREE.MeshPhysicalMaterial({
      color: 0xcbe4f5,
      roughness: 0.08,
      metalness: 0.1,
      transmission: 0.0,
      transparent: true,
      opacity: 0.36,
      side: THREE.DoubleSide,
    });
    const benchWoodMat = new THREE.MeshStandardMaterial({ color: 0x8f5d38, roughness: 0.72 });
    const ledStripMat = new THREE.MeshStandardMaterial({
      color: 0xfff3d4,
      emissive: new THREE.Color(0xffd27a),
      emissiveIntensity: 0.15,
      roughness: 0.3,
    });
    nightMaterials.push(ledStripMat);

    // Raised granite walkway floor slab (characters can walk straight through!)
    const floor = new THREE.Mesh(new THREE.BoxGeometry(cLen + 1.2, 0.24, cW + 0.8), stoneBeigeMat);
    floor.position.y = 0.12;
    floor.receiveShadow = true;
    corr.add(floor);

    // Structural steel portal frames (columns + arched roof ribs)
    for (let i = 0; i <= bays; i++) {
      const bx = -cLen * 0.5 + i * bayW;
      [-cW * 0.5, cW * 0.5].forEach((bz) => {
        const col = new THREE.Mesh(new THREE.BoxGeometry(0.22, cH, 0.22), steelMat);
        col.position.set(bx, 0.24 + cH * 0.5, bz);
        col.castShadow = true;
        corr.add(col);
      });
      // Top cross-tie & pitched skylight rib
      const tie = new THREE.Mesh(new THREE.BoxGeometry(0.18, 0.16, cW + 0.3), steelMat);
      tie.position.set(bx, 0.24 + cH, 0);
      corr.add(tie);

      const rafterL = new THREE.Mesh(new THREE.BoxGeometry(0.16, 0.14, cW * 0.56), steelMat);
      rafterL.position.set(bx, 0.24 + cH + 0.52, -cW * 0.26);
      rafterL.rotation.x = -0.36;
      const rafterR = new THREE.Mesh(new THREE.BoxGeometry(0.16, 0.14, cW * 0.56), steelMat);
      rafterR.position.set(bx, 0.24 + cH + 0.52, cW * 0.26);
      rafterR.rotation.x = 0.36;
      corr.add(rafterL, rafterR);
    }

    // Longitudinal ridge beam, eave purlins & warm overhead night LED light bar
    const ridge = new THREE.Mesh(new THREE.BoxGeometry(cLen + 0.6, 0.2, 0.2), steelMat);
    ridge.position.y = 0.24 + cH + 1.02;
    const ledBar = new THREE.Mesh(new THREE.BoxGeometry(cLen - 2, 0.1, 0.22), ledStripMat);
    ledBar.position.y = 0.24 + cH + 0.85;
    corr.add(ridge, ledBar);

    [-cW * 0.5, cW * 0.5].forEach((bz) => {
      const eave = new THREE.Mesh(new THREE.BoxGeometry(cLen + 0.6, 0.22, 0.22), steelMat);
      eave.position.set(0, 0.24 + cH, bz);
      const midMullion = new THREE.Mesh(new THREE.BoxGeometry(cLen, 0.12, 0.12), steelMat);
      midMullion.position.set(0, 1.5, bz);
      const lowCurb = new THREE.Mesh(new THREE.BoxGeometry(cLen, 0.52, 0.26), stonePlinthMat);
      lowCurb.position.set(0, 0.46, bz);
      corr.add(eave, midMullion, lowCurb);

      // Full-length reflective glass side wall
      const wallGlass = new THREE.Mesh(new THREE.PlaneGeometry(cLen, cH - 0.5), glassMat);
      wallGlass.position.set(0, 0.24 + 0.5 + (cH - 0.5) * 0.5, bz);
      corr.add(wallGlass);
    });

    // Dual pitched skylight glass roof planes meeting at the central ridge (^)
    [-1, 1].forEach((side) => {
      const roofGlass = new THREE.Mesh(new THREE.PlaneGeometry(cLen + 0.4, cW * 0.58), glassMat);
      roofGlass.position.set(0, 0.24 + cH + 0.54, side * cW * 0.26);
      roofGlass.rotation.x = -Math.PI / 2 + side * 0.36;
      corr.add(roofGlass);
    });

    // Interior resting benches along North glass wall
    for (let b = 0; b < 5; b++) {
      const bx = -20 + b * 10;
      const bench = new THREE.Mesh(new THREE.BoxGeometry(2.6, 0.45, 0.65), benchWoodMat);
      bench.position.set(bx, 0.48, -cW * 0.5 + 0.65);
      corr.add(bench);
    }

    corr.position.set(-145, 0, -18);
    g.add(corr);

    // Perpendicular North Wing forming the authentic L-shaped Glass Corridor seen in IMG_5974!
    // Extends North from the East end (-121, -18) to (-121, -44)
    const northLeg = new THREE.Group();
    const nLen = 26;
    const nBays = 6;
    const nBayW = nLen / nBays;

    const nFloor = new THREE.Mesh(new THREE.BoxGeometry(cW + 0.8, 0.24, nLen + 1.2), stoneBeigeMat);
    nFloor.position.y = 0.12;
    nFloor.receiveShadow = true;
    northLeg.add(nFloor);

    for (let i = 0; i <= nBays; i++) {
      const bz = -nLen * 0.5 + i * nBayW;
      [-cW * 0.5, cW * 0.5].forEach((bx) => {
        const col = new THREE.Mesh(new THREE.BoxGeometry(0.22, cH, 0.22), steelMat);
        col.position.set(bx, 0.24 + cH * 0.5, bz);
        col.castShadow = true;
        northLeg.add(col);
      });
      const tie = new THREE.Mesh(new THREE.BoxGeometry(cW + 0.3, 0.16, 0.18), steelMat);
      tie.position.set(0, 0.24 + cH, bz);
      northLeg.add(tie);
    }
    const nRidge = new THREE.Mesh(new THREE.BoxGeometry(0.2, 0.2, nLen + 0.6), steelMat);
    nRidge.position.y = 0.24 + cH + 1.02;
    northLeg.add(nRidge);
    [-cW * 0.5, cW * 0.5].forEach((bx) => {
      const wGlass = new THREE.Mesh(new THREE.PlaneGeometry(nLen, cH - 0.5), glassMat);
      wGlass.rotation.y = Math.PI / 2;
      wGlass.position.set(bx, 0.24 + 0.5 + (cH - 0.5) * 0.5, 0);
      northLeg.add(wGlass);
    });
    [-1, 1].forEach((side) => {
      const rGlass = new THREE.Mesh(new THREE.PlaneGeometry(cW * 0.58, nLen + 0.4), glassMat);
      rGlass.position.set(side * cW * 0.26, 0.24 + cH + 0.54, 0);
      rGlass.rotation.x = -Math.PI / 2;
      rGlass.rotation.y = side * 0.36;
      northLeg.add(rGlass);
    });
    northLeg.position.set(-120.7, 0, -33.5);
    g.add(northLeg);

    // Radial curving white stone garden paths radiating from the circular sculpture plaza (IMG_5974)
    const pathMat = new THREE.MeshStandardMaterial({ color: 0xe6e2d8, roughness: 0.84 });
    const radialDirs = [0.25, 1.3, 2.35, 3.45, 4.45, 5.45];
    radialDirs.forEach((ang, idx) => {
      const segs = 6;
      for (let s = 0; s < segs; s++) {
        const dist = 11.5 + s * 4.4;
        const wobble = Math.sin(s * 0.75 + idx) * 2.2;
        const px = -148 + Math.cos(ang) * dist - Math.sin(ang) * wobble;
        const pz = -38 + Math.sin(ang) * dist + Math.cos(ang) * wobble;
        if (px < -196 || px > -126 || pz < -58 || pz > -21) continue;
        const tile = new THREE.Mesh(new THREE.BoxGeometry(2.1, 0.08, 4.5), pathMat);
        tile.position.set(px, 0.07, pz);
        tile.rotation.y = -ang + Math.PI / 2;
        tile.receiveShadow = true;
        g.add(tile);
      }
    });

    tagBuilding(g, 'glass_corridor');
    root.add(g);
  }

  scene.add(root);

  return {
    root,
    nightMaterials,
    warmAccentLights,
    update(t) {
      if (flagMesh && flagBasePositions) {
        const pos = flagMesh.geometry.attributes.position;
        for (let i = 0; i < pos.count; i++) {
          const bx = flagBasePositions[i * 3];
          const by = flagBasePositions[i * 3 + 1];
          // Pin left edge (bx == -1.8), wave smoothly toward right
          const distFromPole = (bx + 1.8) / 3.6;
          const wave = Math.sin(bx * 2.2 - t * 4.5 + by * 0.6) * 0.28 * distFromPole;
          pos.setZ(i, wave);
        }
        pos.needsUpdate = true;
        flagMesh.geometry.computeVertexNormals();
      }
    },
  };
}
