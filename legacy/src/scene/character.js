import * as THREE from 'three';
import { getTerrainHeightAt } from './lakeAndSports.js';

/**
 * Articulated, realistically proportioned 3D student character (~1.72m tall)
 * for close-up third-person campus exploration (WASD + Shift sprint + Space jump).
 */
export function createCampusCharacter(scene) {
  const root = new THREE.Group();
  root.visible = false;

  const skinMat = new THREE.MeshStandardMaterial({ color: 0xebd0b8, roughness: 0.72 });
  const hairMat = new THREE.MeshStandardMaterial({ color: 0x202226, roughness: 0.85 });
  const jacketNavyMat = new THREE.MeshStandardMaterial({ color: 0x1e3557, roughness: 0.75 });
  const jacketWhiteMat = new THREE.MeshStandardMaterial({ color: 0xf0f2f6, roughness: 0.72 });
  const pantsMat = new THREE.MeshStandardMaterial({ color: 0x262d38, roughness: 0.82 });
  const shoeMat = new THREE.MeshStandardMaterial({ color: 0xeaecef, roughness: 0.65 });
  const bagMat = new THREE.MeshStandardMaterial({ color: 0x3b4859, roughness: 0.78 });

  // Soft ground contact shadow disc
  const shadowDisc = new THREE.Mesh(
    new THREE.CircleGeometry(0.42, 20).rotateX(-Math.PI / 2),
    new THREE.MeshBasicMaterial({
      color: 0x000000,
      transparent: true,
      opacity: 0.28,
      depthWrite: false,
    })
  );
  shadowDisc.position.y = 0.04;
  root.add(shadowDisc);

  // Body pivot for walk bobbing & jump
  const body = new THREE.Group();
  root.add(body);

  // Torso (school uniform jacket: navy lower + crisp white chest stripe + collar)
  const torso = new THREE.Mesh(new THREE.BoxGeometry(0.42, 0.54, 0.24), jacketNavyMat);
  torso.position.y = 1.12;
  torso.castShadow = true;
  const chestStripe = new THREE.Mesh(new THREE.BoxGeometry(0.43, 0.16, 0.25), jacketWhiteMat);
  chestStripe.position.y = 1.24;
  const collar = new THREE.Mesh(new THREE.CylinderGeometry(0.1, 0.11, 0.08, 12), jacketWhiteMat);
  collar.position.y = 1.42;
  body.add(torso, chestStripe, collar);

  // Student Backpack
  const pack = new THREE.Mesh(new THREE.BoxGeometry(0.32, 0.42, 0.16), bagMat);
  pack.position.set(0, 1.14, 0.19);
  pack.castShadow = true;
  const packPocket = new THREE.Mesh(new THREE.BoxGeometry(0.26, 0.18, 0.05), jacketNavyMat);
  packPocket.position.set(0, 1.04, 0.27);
  body.add(pack, packPocket);

  // Neck & Head
  const neck = new THREE.Mesh(new THREE.CylinderGeometry(0.06, 0.065, 0.1, 10), skinMat);
  neck.position.y = 1.45;
  const head = new THREE.Mesh(new THREE.SphereGeometry(0.135, 16, 14), skinMat);
  head.position.y = 1.59;
  head.scale.set(0.95, 1.05, 0.98);
  head.castShadow = true;
  const hairCap = new THREE.Mesh(
    new THREE.SphereGeometry(0.142, 16, 12, 0, Math.PI * 2, 0, Math.PI * 0.62),
    hairMat
  );
  hairCap.position.set(0, 1.61, 0.015);
  hairCap.scale.set(0.97, 1.02, 1.02);
  body.add(neck, head, hairCap);

  // Articulated Left & Right Arms (pivoted at shoulders)
  function makeArm(xSign) {
    const pivot = new THREE.Group();
    pivot.position.set(xSign * 0.265, 1.35, 0);
    const upper = new THREE.Mesh(new THREE.CylinderGeometry(0.055, 0.048, 0.3, 10), jacketNavyMat);
    upper.position.y = -0.15;
    upper.castShadow = true;
    const cuff = new THREE.Mesh(new THREE.CylinderGeometry(0.049, 0.045, 0.24, 10), jacketWhiteMat);
    cuff.position.y = -0.39;
    cuff.castShadow = true;
    const hand = new THREE.Mesh(new THREE.SphereGeometry(0.045, 10, 8), skinMat);
    hand.position.y = -0.53;
    pivot.add(upper, cuff, hand);
    return pivot;
  }

  const leftArm = makeArm(-1);
  const rightArm = makeArm(1);
  body.add(leftArm, rightArm);

  // Articulated Left & Right Legs (pivoted at hips)
  function makeLeg(xSign) {
    const pivot = new THREE.Group();
    pivot.position.set(xSign * 0.11, 0.85, 0);
    const thigh = new THREE.Mesh(new THREE.CylinderGeometry(0.072, 0.058, 0.42, 10), pantsMat);
    thigh.position.y = -0.21;
    thigh.castShadow = true;
    const shin = new THREE.Mesh(new THREE.CylinderGeometry(0.056, 0.048, 0.38, 10), pantsMat);
    shin.position.y = -0.59;
    shin.castShadow = true;
    const shoe = new THREE.Mesh(new THREE.BoxGeometry(0.1, 0.09, 0.23), shoeMat);
    shoe.position.set(0, -0.8, -0.04);
    shoe.castShadow = true;
    pivot.add(thigh, shin, shoe);
    return pivot;
  }

  const leftLeg = makeLeg(-1);
  const rightLeg = makeLeg(1);
  body.add(leftLeg, rightLeg);

  scene.add(root);

  // Character physics & animation state
  const state = {
    pos: new THREE.Vector3(-190, 0, -2),
    facingYaw: -Math.PI / 2, // facing East (+X) along West Gate promenade
    velY: 0,
    isGrounded: true,
    walkPhase: 0,
  };

  function setPosition(x, z) {
    state.pos.x = Math.max(-255, Math.min(420, x));
    state.pos.z = Math.max(-200, Math.min(185, z));
    state.pos.y = getTerrainHeightAt(state.pos.x, state.pos.z);
    state.velY = 0;
    state.isGrounded = true;
    root.position.copy(state.pos);
  }

  function jump() {
    if (state.isGrounded) {
      state.velY = 6.2;
      state.isGrounded = false;
    }
  }

  function update(dt, moveX, moveZ, sprinting) {
    const moveMag = Math.hypot(moveX, moveZ);
    const speed = sprinting ? 17.5 : 8.5;

    if (moveMag > 0.001) {
      const nx = moveX / moveMag;
      const nz = moveZ / moveMag;
      const nextX = Math.max(-255, Math.min(420, state.pos.x + nx * speed * dt));
      const nextZ = Math.max(-200, Math.min(185, state.pos.z + nz * speed * dt));

      // Gentle lake water avoidance (keep character on banks/bridge/island rather than swimming)
      const dxLake = (nextX - 161) / 35;
      const dzLake = (nextZ + 6) / 33;
      const inLake = dxLake * dxLake + dzLake * dzLake < 0.85;
      const onIsland = Math.hypot(nextX - 158, nextZ + 25) < 8.5;
      if (!inLake || onIsland) {
        state.pos.x = nextX;
        state.pos.z = nextZ;
      }

      // Smoothly rotate character toward walking direction (model faces -Z locally)
      const targetYaw = Math.atan2(-nx, -nz);
      let diff = targetYaw - state.facingYaw;
      while (diff > Math.PI) diff -= Math.PI * 2;
      while (diff < -Math.PI) diff += Math.PI * 2;
      state.facingYaw += diff * Math.min(1, dt * 12);

      // Animate walk/run stride cycle
      state.walkPhase += dt * (sprinting ? 13.5 : 8.8);
      const swing = Math.sin(state.walkPhase) * (sprinting ? 0.85 : 0.58);
      leftLeg.rotation.x = swing;
      rightLeg.rotation.x = -swing;
      leftArm.rotation.x = -swing * 0.82;
      rightArm.rotation.x = swing * 0.82;
      body.position.y = Math.abs(Math.cos(state.walkPhase)) * (sprinting ? 0.09 : 0.05);
    } else {
      // Smoothly return limbs to idle posture
      const damp = Math.min(1, dt * 10);
      leftLeg.rotation.x *= 1 - damp;
      rightLeg.rotation.x *= 1 - damp;
      leftArm.rotation.x *= 1 - damp;
      rightArm.rotation.x *= 1 - damp;
      body.position.y *= 1 - damp;
    }

    // Vertical gravity & hill terrain height
    const groundY = getTerrainHeightAt(state.pos.x, state.pos.z);
    if (!state.isGrounded || state.pos.y > groundY + 0.01) {
      state.velY -= 18.0 * dt;
      state.pos.y += state.velY * dt;
      if (state.pos.y <= groundY) {
        state.pos.y = groundY;
        state.velY = 0;
        state.isGrounded = true;
      }
    } else {
      state.pos.y = groundY;
    }

    root.position.copy(state.pos);
    root.rotation.y = state.facingYaw;
    shadowDisc.position.y = groundY - state.pos.y + 0.04;
    shadowDisc.scale.setScalar(Math.max(0.45, 1 - (state.pos.y - groundY) * 0.25));
  }

  return {
    root,
    state,
    setPosition,
    jump,
    update,
  };
}
