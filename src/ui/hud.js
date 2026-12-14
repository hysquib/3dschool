import * as THREE from 'three';
import { BUILDINGS, CAMERA_PRESETS } from '../data/campusData.js';

// Primary landmark IDs shown as floating 3D pins so the view stays clean & uncluttered
const PRIMARY_PIN_IDS = new Set([
  'clock_tower',
  'west_gate',
  'glass_corridor',
  'south_gate',
  'observatory_lab',
  'teaching_sw',
  'north_complex',
  'dorm_nw2',
  'ne_canteen',
  'ne_gym',
  'siyuan_lake',
  'siyuan_hill',
  'stadium',
  'ne_basketball',
]);

export function createHud({
  onPresetSelect,
  onTimeSelect,
  onModeChange,
  onBuildingSelect,
  onFocusBuilding,
}) {
  const presetDock = document.getElementById('preset-dock');
  const labelsLayer = document.getElementById('labels-layer');
  const detailCard = document.getElementById('detail-card');
  const detailZone = document.getElementById('detail-zone');
  const detailName = document.getElementById('detail-name');
  const detailFloors = document.getElementById('detail-floors');
  const detailSpecs = document.getElementById('detail-specs');
  const detailDesc = document.getElementById('detail-desc');
  const detailClose = document.getElementById('detail-close');
  const detailFocus = document.getElementById('detail-focus');
  const btnOrbit = document.getElementById('btn-mode-orbit');
  const btnWalk = document.getElementById('btn-mode-walk');
  const btnToggleLabels = document.getElementById('btn-toggle-labels');
  const walkHint = document.getElementById('walk-hint');
  const btnZen = document.getElementById('btn-zen');
  const btnZenRestore = document.getElementById('btn-zen-restore');
  const topLeft = document.getElementById('top-bar-left');
  const topRight = document.getElementById('top-bar-right');
  const minimapWrap = document.getElementById('minimap-wrap');
  const minimapToggle = document.getElementById('minimap-toggle');
  const helpModal = document.getElementById('help-modal');
  const btnHelp = document.getElementById('btn-help');
  const helpClose = document.getElementById('help-close');

  let labelsEnabled = window.innerWidth > 680;
  let zenMode = false;
  let selectedBuilding = null;

  if (!labelsEnabled) {
    btnToggleLabels.classList.remove('active');
    minimapWrap.classList.add('collapsed');
    minimapToggle.textContent = '展开';
  }

  // 1. Build Camera Presets Dock
  const presetButtons = new Map();
  CAMERA_PRESETS.forEach((p, idx) => {
    const btn = document.createElement('button');
    btn.type = 'button';
    btn.className = `preset-btn${idx === 0 ? ' active' : ''}`;
    btn.textContent = p.label;
    btn.dataset.preset = p.id;
    btn.addEventListener('click', () => {
      setActivePreset(p.id);
      onPresetSelect(p);
    });
    presetDock.appendChild(btn);
    presetButtons.set(p.id, btn);
  });

  function setActivePreset(id) {
    presetButtons.forEach((b, k) => b.classList.toggle('active', k === id));
  }

  // 2. Time-of-Day Buttons
  const timeButtons = document.querySelectorAll('[data-time]');
  timeButtons.forEach((btn) => {
    btn.addEventListener('click', () => {
      const key = btn.dataset.time;
      timeButtons.forEach((b) => b.classList.toggle('active', b === btn));
      onTimeSelect(key);
    });
  });

  // 3. Orbit vs Ground Walk Mode
  function setNavMode(mode) {
    btnOrbit.classList.toggle('active', mode === 'orbit');
    btnWalk.classList.toggle('active', mode === 'walk');
    walkHint.classList.toggle('hidden', mode !== 'walk' || zenMode);
    onModeChange(mode);
  }
  btnOrbit.addEventListener('click', () => setNavMode('orbit'));
  btnWalk.addEventListener('click', () => setNavMode('walk'));

  // 4. Floating 3D Labels
  btnToggleLabels.addEventListener('click', () => {
    labelsEnabled = !labelsEnabled;
    btnToggleLabels.classList.toggle('active', labelsEnabled);
    labelsLayer.classList.toggle('hidden', !labelsEnabled || zenMode);
  });

  const pinEntries = BUILDINGS.filter((b) => PRIMARY_PIN_IDS.has(b.id)).map((b) => {
    const el = document.createElement('button');
    el.type = 'button';
    el.className = 'map-pin';
    el.textContent = b.name.split('（')[0];
    el.addEventListener('click', (e) => {
      e.stopPropagation();
      onBuildingSelect(b.id, true);
    });
    labelsLayer.appendChild(el);
    return {
      info: b,
      el,
      worldVec: new THREE.Vector3(b.labelAnchor.x, b.labelAnchor.y, b.labelAnchor.z),
    };
  });

  const projVec = new THREE.Vector3();
  function updateLabels(camera, width, height) {
    if (!labelsEnabled || zenMode) {
      labelsLayer.classList.add('hidden');
      return;
    }
    labelsLayer.classList.remove('hidden');

    const placed = [];
    const lowAlt = camera.position.y < 32;
    pinEntries.forEach((entry) => {
      const camDist = camera.position.distanceTo(entry.worldVec);
      const isSel = selectedBuilding?.id === entry.info.id;
      if (lowAlt && !isSel && camDist > 265) {
        entry.el.style.display = 'none';
        return;
      }

      projVec.copy(entry.worldVec).project(camera);
      if (projVec.z > 1 || projVec.z < -1) {
        entry.el.style.display = 'none';
        return;
      }
      const sx = (projVec.x * 0.5 + 0.5) * width;
      const sy = (-projVec.y * 0.5 + 0.5) * height;
      if (sx < 60 || sx > width - 60 || sy < 72 || sy > height - 76) {
        entry.el.style.display = 'none';
        return;
      }

      // Skip pins overlapping closely in screen space unless selected
      let overlaps = false;
      if (!isSel) {
        for (let i = 0; i < placed.length; i++) {
          if (Math.abs(placed[i][0] - sx) < 156 && Math.abs(placed[i][1] - sy) < 34) {
            overlaps = true;
            break;
          }
        }
      }
      if (overlaps) {
        entry.el.style.display = 'none';
        return;
      }

      placed.push([sx, sy]);
      entry.el.style.display = 'block';
      entry.el.style.left = `${sx.toFixed(1)}px`;
      entry.el.style.top = `${sy.toFixed(1)}px`;
      entry.el.classList.toggle('selected', isSel);
    });
  }

  // 5. Building Detail Card
  function showBuildingDetail(building) {
    selectedBuilding = building;
    if (!building) {
      detailCard.classList.add('hidden');
      return;
    }
    detailZone.textContent = building.zone;
    detailName.textContent = building.name;
    detailFloors.textContent = building.floors;
    detailSpecs.textContent = building.specs;
    detailDesc.textContent = building.description;
    if (!zenMode) detailCard.classList.remove('hidden');
  }

  detailClose.addEventListener('click', () => {
    selectedBuilding = null;
    detailCard.classList.add('hidden');
  });
  detailFocus.addEventListener('click', () => {
    if (selectedBuilding) onFocusBuilding(selectedBuilding);
  });

  // 6. Minimap Collapse Toggle
  minimapToggle.addEventListener('click', () => {
    const collapsed = minimapWrap.classList.toggle('collapsed');
    minimapToggle.textContent = collapsed ? '展开' : '收起';
  });

  // 7. Zen Mode (H) & Help Modal (?)
  function toggleZen(force) {
    zenMode = typeof force === 'boolean' ? force : !zenMode;
    [topLeft, topRight, presetDock, minimapWrap].forEach((el) =>
      el.classList.toggle('hidden', zenMode)
    );
    if (zenMode) {
      detailCard.classList.add('hidden');
      walkHint.classList.add('hidden');
      labelsLayer.classList.add('hidden');
      btnZenRestore.classList.remove('hidden');
    } else {
      btnZenRestore.classList.add('hidden');
      if (selectedBuilding) detailCard.classList.remove('hidden');
      if (btnWalk.classList.contains('active')) walkHint.classList.remove('hidden');
    }
  }
  btnZen.addEventListener('click', () => toggleZen(true));
  btnZenRestore.addEventListener('click', () => toggleZen(false));

  btnHelp.addEventListener('click', () => helpModal.classList.remove('hidden'));
  helpClose.addEventListener('click', () => helpModal.classList.add('hidden'));
  helpModal.addEventListener('click', (e) => {
    if (e.target === helpModal) helpModal.classList.add('hidden');
  });

  window.addEventListener('keydown', (e) => {
    if (e.key === 'h' || e.key === 'H') toggleZen();
    if (e.key === '?' || (e.key === '/' && e.shiftKey)) helpModal.classList.toggle('hidden');
    if (e.key === 'Escape') {
      helpModal.classList.add('hidden');
      if (selectedBuilding) {
        selectedBuilding = null;
        detailCard.classList.add('hidden');
      }
    }
  });

  return {
    setActivePreset,
    setNavMode,
    showBuildingDetail,
    updateLabels,
    getSelectedId: () => selectedBuilding?.id ?? null,
  };
}
