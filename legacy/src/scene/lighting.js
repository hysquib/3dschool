import * as THREE from 'three';

export const TIME_PRESETS = {
  morning: {
    label: '清晨',
    sunPos: [260, 120, 160],
    sunColor: '#ffe0b5',
    sunIntensity: 1.85,
    hemiSky: '#c7dff7',
    hemiGround: '#7a7562',
    hemiIntensity: 0.82,
    skyTop: '#487ec2',
    skyHorizon: '#f2caa8',
    skyBottom: '#8f937a',
    fogColor: '#e5d3c5',
    fogDensity: 0.00055,
    cloudOpacity: 0.8,
    starOpacity: 0,
    windowGlow: 0.22,
    lampGlow: 0.35,
    floodlightGlow: 0.15,
    accentLightIntensity: 0.2,
    exposure: 1.05,
  },
  noon: {
    label: '正午',
    sunPos: [195, 295, 175],
    sunColor: '#fff8ea',
    sunIntensity: 2.35,
    hemiSky: '#cfe9ff',
    hemiGround: '#6c775c',
    hemiIntensity: 0.96,
    skyTop: '#2c6eb8',
    skyHorizon: '#c2dff4',
    skyBottom: '#8d9b83',
    fogColor: '#c3def2',
    fogDensity: 0.00044,
    cloudOpacity: 0.88,
    starOpacity: 0,
    windowGlow: 0.0,
    lampGlow: 0.05,
    floodlightGlow: 0.05,
    accentLightIntensity: 0.0,
    exposure: 1.06,
  },
  sunset: {
    label: '黄昏',
    sunPos: [-310, 72, 130],
    sunColor: '#ff9654',
    sunIntensity: 1.85,
    hemiSky: '#8c94c9',
    hemiGround: '#5d4741',
    hemiIntensity: 0.72,
    skyTop: '#2d3f70',
    skyHorizon: '#f08b5c',
    skyBottom: '#6a5b58',
    fogColor: '#d99374',
    fogDensity: 0.00058,
    cloudOpacity: 0.65,
    starOpacity: 0.15,
    windowGlow: 0.62,
    lampGlow: 0.75,
    floodlightGlow: 0.45,
    accentLightIntensity: 1.8,
    exposure: 1.04,
  },
  night: {
    label: '夜景',
    sunPos: [-160, 220, -140],
    sunColor: '#7b9ce0',
    sunIntensity: 0.56,
    hemiSky: '#293e66',
    hemiGround: '#131a24',
    hemiIntensity: 0.52,
    skyTop: '#081021',
    skyHorizon: '#1c2f4f',
    skyBottom: '#101720',
    fogColor: '#132036',
    fogDensity: 0.00062,
    cloudOpacity: 0.15,
    starOpacity: 0.94,
    windowGlow: 1.15,
    lampGlow: 1.35,
    floodlightGlow: 1.4,
    accentLightIntensity: 4.5,
    exposure: 1.14,
  },
};

export function setupLighting(scene, renderer, { sky, nightMaterials, lampHeadMat, floodlightMeshes, shadowSize = 1536 }) {
  const fog = new THREE.FogExp2(TIME_PRESETS.noon.fogColor, TIME_PRESETS.noon.fogDensity);
  scene.fog = fog;

  const hemiLight = new THREE.HemisphereLight(
    TIME_PRESETS.noon.hemiSky,
    TIME_PRESETS.noon.hemiGround,
    TIME_PRESETS.noon.hemiIntensity
  );
  scene.add(hemiLight);

  const sunLight = new THREE.DirectionalLight(TIME_PRESETS.noon.sunColor, TIME_PRESETS.noon.sunIntensity);
  sunLight.position.set(...TIME_PRESETS.noon.sunPos);
  sunLight.castShadow = true;
  sunLight.shadow.mapSize.set(shadowSize, shadowSize);
  sunLight.shadow.camera.near = 20;
  sunLight.shadow.camera.far = 920;
  sunLight.shadow.camera.left = -380;
  sunLight.shadow.camera.right = 440;
  sunLight.shadow.camera.top = 260;
  sunLight.shadow.camera.bottom = -260;
  sunLight.shadow.bias = -0.0005;
  sunLight.target.position.set(60, 0, -25);
  scene.add(sunLight, sunLight.target);

  // Subtle fill bounce light from opposite sky hemisphere (no shadows)
  const fillLight = new THREE.DirectionalLight(0xaac8f0, 0.35);
  fillLight.position.set(-180, 140, -190);
  scene.add(fillLight);

  // 5 Key PointLights for Night atmosphere (budget kept <= 6 for smooth WebGL performance)
  const accentLights = [
    new THREE.PointLight(0xffcb78, 0, 110, 1.5), // Clock Tower
    new THREE.PointLight(0xffcb78, 0, 95, 1.5),  // West Gate Monument
    new THREE.PointLight(0xffc970, 0, 95, 1.5),  // Siyuan Pavilion
    new THREE.PointLight(0xeef4ff, 0, 190, 1.3), // Stadium Floodlight wash
    new THREE.PointLight(0xffcf78, 0, 95, 1.5),  // Observatory plaza
  ];
  accentLights[0].position.set(0, 26, 0);
  accentLights[1].position.set(-206, 12, -2);
  accentLights[2].position.set(158, 10, -25);
  accentLights[3].position.set(334, 34, -40);
  accentLights[4].position.set(-148, 22, 18);
  accentLights.forEach((l) => scene.add(l));

  // PMREM generator for realistic sky reflections on glass windows, glass corridor, dome, and lake
  const pmrem = new THREE.PMREMGenerator(renderer);
  const envScene = new THREE.Scene();
  const envGeo = new THREE.SphereGeometry(50, 24, 16);
  const envUniforms = {
    uTop: { value: new THREE.Color('#2c6eb8') },
    uHor: { value: new THREE.Color('#c2dff4') },
    uBot: { value: new THREE.Color('#6b775b') },
  };
  const envMat = new THREE.ShaderMaterial({
    uniforms: envUniforms,
    side: THREE.BackSide,
    vertexShader: `varying vec3 vPos; void main() { vPos = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`,
    fragmentShader: `
      uniform vec3 uTop; uniform vec3 uHor; uniform vec3 uBot;
      varying vec3 vPos;
      void main() {
        float h = normalize(vPos).y;
        vec3 c = h >= 0.0 ? mix(uHor, uTop, pow(clamp(h, 0.0, 1.0), 0.55)) : mix(uHor, uBot, clamp(-h * 2.5, 0.0, 1.0));
        gl_FragColor = vec4(c, 1.0);
      }
    `,
  });
  envScene.add(new THREE.Mesh(envGeo, envMat));
  let envRT = null;

  let currentKey = 'noon';

  function applyPreset(key) {
    const p = TIME_PRESETS[key] || TIME_PRESETS.noon;
    currentKey = key;

    sunLight.position.set(...p.sunPos);
    sunLight.color.set(p.sunColor);
    sunLight.intensity = p.sunIntensity;

    hemiLight.color.set(p.hemiSky);
    hemiLight.groundColor.set(p.hemiGround);
    hemiLight.intensity = p.hemiIntensity;

    fillLight.intensity = key === 'night' ? 0.14 : 0.35;

    sky.skyUniforms.uTopColor.value.set(p.skyTop);
    sky.skyUniforms.uHorizonColor.value.set(p.skyHorizon);
    sky.skyUniforms.uBottomColor.value.set(p.skyBottom);
    sky.skyUniforms.uSunDir.value.set(...p.sunPos).normalize();
    sky.skyUniforms.uSunColor.value.set(p.sunColor);
    sky.skyUniforms.uSunGlow.value = key === 'night' ? 0.18 : key === 'sunset' ? 1.1 : 0.85;
    sky.cloudMat.opacity = p.cloudOpacity;
    sky.cloudMat.color.set(key === 'sunset' ? '#ffd2b3' : key === 'morning' ? '#fff0de' : '#ffffff');
    sky.starMat.opacity = p.starOpacity;

    // Update PBR sky reflection cubemap
    envUniforms.uTop.value.set(p.skyTop);
    envUniforms.uHor.value.set(p.skyHorizon);
    envUniforms.uBot.value.set(p.skyBottom);
    if (envRT) envRT.dispose();
    envRT = pmrem.fromScene(envScene, 0.04);
    scene.environment = envRT.texture;
    scene.environmentIntensity = key === 'night' ? 0.35 : 0.72;

    fog.color.set(p.fogColor);
    fog.density = p.fogDensity;

    renderer.toneMappingExposure = p.exposure;

    renderer.shadowMap.autoUpdate = false;
    renderer.shadowMap.needsUpdate = true;

    nightMaterials.forEach((m) => {
      m.emissiveIntensity = p.windowGlow;
    });
    if (lampHeadMat) {
      lampHeadMat.emissiveIntensity = p.lampGlow;
    }
    if (floodlightMeshes) {
      floodlightMeshes.forEach((m) => {
        m.emissiveIntensity = p.floodlightGlow;
      });
    }
    accentLights.forEach((l, idx) => {
      l.intensity = idx === 0 || idx === 3 ? p.accentLightIntensity * 1.65 : p.accentLightIntensity;
    });
  }

  applyPreset('noon');

  return {
    applyPreset,
    getPreset: () => currentKey,
  };
}
