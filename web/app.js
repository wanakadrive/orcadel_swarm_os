/* global Cesium */

// 1. Synchronous Local Cached Satellite Imagery (Zero getDerivedResource errors, Zero API keys)
const localTileProvider = new Cesium.UrlTemplateImageryProvider({
  url: '/api/tiles/{z}/{x}/{y}.jpg',
  maximumLevel: 18,
  minimumLevel: 0,
  credit: 'Esri World Imagery (Local Cache)',
});

const viewer = new Cesium.Viewer('cesiumContainer', {
  baseLayer: new Cesium.ImageryLayer(localTileProvider),
  baseLayerPicker: false,
  geocoder: false,
  homeButton: false,
  sceneModePicker: false,
  navigationHelpButton: false,
  animation: false,
  timeline: false,
  fullscreenButton: false,
  infoBox: false,
  selectionIndicator: false,
});

viewer.scene.globe.baseColor = Cesium.Color.fromCssColorString('#020617');
viewer.scene.backgroundColor = Cesium.Color.fromCssColorString('#020617');
viewer.scene.globe.enableLighting = false;
viewer.scene.globe.depthTestAgainstTerrain = false;

const CAMERA_VANTAGES = {
  global: {
    destination: Cesium.Cartesian3.fromDegrees(51.200, 22.800, 560000),
    orientation: {
      pitch: Cesium.Math.toRadians(-52),
      heading: Cesium.Math.toRadians(318),
      roll: 0.0,
    },
  },
  platoon: {
    destination: Cesium.Cartesian3.fromDegrees(55.080, 24.960, 4500),
    orientation: {
      pitch: Cesium.Math.toRadians(-28),
      heading: Cesium.Math.toRadians(42),
      roll: 0.0,
    },
  },
  port: {
    destination: Cesium.Cartesian3.fromDegrees(55.050, 24.995, 5000),
    orientation: {
      pitch: Cesium.Math.toRadians(-35),
      heading: Cesium.Math.toRadians(115),
      roll: 0.0,
    },
  },
  rail: {
    destination: Cesium.Cartesian3.fromDegrees(54.890, 24.780, 6000),
    orientation: {
      pitch: Cesium.Math.toRadians(-30),
      heading: Cesium.Math.toRadians(60),
      roll: 0.0,
    },
  },
  pihub: {
    destination: Cesium.Cartesian3.fromDegrees(51.565, 24.100, 18000),
    orientation: {
      pitch: Cesium.Math.toRadians(-40),
      heading: Cesium.Math.toRadians(315),
      roll: 0.0,
    },
  },
  dwc: {
    destination: Cesium.Cartesian3.fromDegrees(55.160, 24.890, 5500),
    orientation: {
      pitch: Cesium.Math.toRadians(-34),
      heading: Cesium.Math.toRadians(335),
      roll: 0.0,
    },
  },
};

viewer.camera.flyTo({
  destination: CAMERA_VANTAGES.global.destination,
  orientation: CAMERA_VANTAGES.global.orientation,
  duration: 2.2,
});

function flyCamera(viewKey) {
  const v = CAMERA_VANTAGES[viewKey];
  if (v) {
    viewer.camera.flyTo({
      destination: v.destination,
      orientation: v.orientation,
      duration: 1.6,
    });
    Object.keys(CAMERA_VANTAGES).forEach((k) => {
      const btn = document.getElementById(`btn-cam-${k}`);
      if (!btn) return;
      if (k === viewKey) {
        btn.classList.add('bg-cyan-500/20', 'text-cyan-300', 'border', 'border-cyan-500/40');
        btn.classList.remove('text-slate-300');
      } else {
        btn.classList.remove('bg-cyan-500/20', 'text-cyan-300', 'border', 'border-cyan-500/40');
        btn.classList.add('text-slate-300');
      }
    });
  }
}

// ---------------------------------------------------------------------------
// 3D ENTITY RENDER POOLS
// ---------------------------------------------------------------------------
const vehicleEntities = new Map();
const laserEntities = [];
const hazardEntities = new Map();
let networkInitialized = false;
let lastAlertId = 0;

function setupStaticNetwork(hubs, corridors) {
  if (networkInitialized) return;
  networkInitialized = true;

  hubs.forEach((h) => {
    const isDest = h.id === 'DEST_RIYADH';
    const isPort = h.id === 'PORT_JEBEL_ALI';
    const isPiHub = Boolean(h.can_recombine);

    viewer.entities.add({
      position: Cesium.Cartesian3.fromDegrees(h.lon, h.lat, (h.alt || 5) + 30),
      point: {
        pixelSize: isDest ? 14 : isPiHub ? 13 : isPort ? 12 : 8,
        color: Cesium.Color.fromCssColorString(h.color),
        outlineColor: isPiHub ? Cesium.Color.fromCssColorString('#a7f3d0') : Cesium.Color.WHITE,
        outlineWidth: isPiHub ? 3 : 2,
      },
      label: {
        text: isPiHub ? `◆ ${h.name} (DAC RECOMBINE/SPLIT)` : h.name,
        font: isDest || isPiHub ? 'bold 12px JetBrains Mono, monospace' : 'bold 10px JetBrains Mono, monospace',
        style: Cesium.LabelStyle.FILL_AND_OUTLINE,
        outlineWidth: 3,
        outlineColor: Cesium.Color.BLACK,
        verticalOrigin: Cesium.VerticalOrigin.BOTTOM,
        pixelOffset: new Cesium.Cartesian2(0, -14),
        fillColor: isDest || isPiHub ? Cesium.Color.fromCssColorString('#34d399') : Cesium.Color.WHITE,
        distanceDisplayCondition: new Cesium.DistanceDisplayCondition(0.0, 1400000.0),
      },
    });
  });

  corridors.forEach((c) => {
    const colorMap = {
      SEA: '#06b6d4',
      ROAD: '#3b82f6',
      RAIL: '#f59e0b',
      AIR: '#a855f7',
    };
    const cColor = colorMap[c.mode] || '#3b82f6';
    const isTransAir = c.from_hub.includes('DWC') && c.to_hub.includes('RIYADH');

    let positions;
    if (isTransAir) {
      const arcPts = [];
      const steps = 20;
      for (let i = 0; i <= steps; i++) {
        const t = i / steps;
        const lon = c.coords[0][0] + (c.coords[1][0] - c.coords[0][0]) * t;
        const lat = c.coords[0][1] + (c.coords[1][1] - c.coords[0][1]) * t;
        const alt = 300.0 + Math.sin(t * Math.PI) * 8200.0;
        arcPts.push(lon, lat, alt);
      }
      positions = Cesium.Cartesian3.fromDegreesArrayHeights(arcPts);
    } else {
      positions = Cesium.Cartesian3.fromDegreesArray([
        c.coords[0][0], c.coords[0][1],
        c.coords[1][0], c.coords[1][1],
      ]);
    }

    viewer.entities.add({
      polyline: {
        positions,
        width: isTransAir ? 3.5 : c.mode === 'SEA' ? 6 : c.mode === 'ROAD' ? 4 : 3,
        material: new Cesium.PolylineGlowMaterialProperty({
          glowPower: isTransAir ? 0.45 : 0.25,
          color: Cesium.Color.fromCssColorString(cColor).withAlpha(isTransAir ? 0.9 : 0.75),
        }),
      },
    });
  });
}

// ---------------------------------------------------------------------------
// 3D FLOATING REROUTE CALLOUTS (STAYS 5 SECONDS THEN DISAPPEARS)
// ---------------------------------------------------------------------------
function triggerFloatingRerouteBadge(lon, lat, title, reason, durationSeconds = 5) {
  const entityId = `reroute_${Date.now()}_${Math.random()}`;
  const pos = Cesium.Cartesian3.fromDegrees(lon, lat, 180);

  const badgeEntity = viewer.entities.add({
    id: entityId,
    position: pos,
    point: {
      pixelSize: 10,
      color: Cesium.Color.RED,
      outlineColor: Cesium.Color.WHITE,
      outlineWidth: 2,
    },
    label: {
      text: `⚠️ ${title}\n${reason}`,
      font: 'bold 12px JetBrains Mono, monospace',
      style: Cesium.LabelStyle.FILL_AND_OUTLINE,
      outlineWidth: 3,
      outlineColor: Cesium.Color.BLACK,
      fillColor: Cesium.Color.YELLOW,
      verticalOrigin: Cesium.VerticalOrigin.BOTTOM,
      pixelOffset: new Cesium.Cartesian2(0, -18),
      backgroundColor: Cesium.Color.fromCssColorString('rgba(15, 23, 42, 0.92)'),
      showBackground: true,
      backgroundPadding: new Cesium.Cartesian2(12, 7),
      distanceDisplayCondition: new Cesium.DistanceDisplayCondition(0, 1800000),
    },
  });

  setTimeout(() => {
    viewer.entities.remove(badgeEntity);
  }, durationSeconds * 1000);
}

// ---------------------------------------------------------------------------
// 3D HOLOGRAPHIC HAZARD BARRIERS
// ---------------------------------------------------------------------------
function updateHazardBarriers(blockedEdges) {
  blockedEdges.forEach((edgeKey) => {
    if (!hazardEntities.has(edgeKey)) {
      let hLon = 55.045;
      let hLat = 24.935;
      let labelText = '⚠️ E11 SHEIKH ZAYED RD INCIDENT // REROUTE VIA E611';

      if (edgeKey === 'PORT') {
        hLon = 54.720;
        hLat = 24.840;
        labelText = '⚠️ KHALIFA CHANNEL LOCKOUT // REROUTE TO ETIHAD RAIL';
      } else if (edgeKey === 'RAIL') {
        hLon = 49.060;
        hLat = 24.140;
        labelText = '⚠️ HARADH RAIL DISRUPTION // PI-HUB SPLIT TO ROAD';
      }

      const barrier = viewer.entities.add({
        position: Cesium.Cartesian3.fromDegrees(hLon, hLat, 120),
        cylinder: {
          length: 240.0,
          topRadius: 280.0,
          bottomRadius: 280.0,
          material: Cesium.Color.RED.withAlpha(0.35),
          outline: true,
          outlineColor: Cesium.Color.RED,
        },
        label: {
          text: labelText,
          font: 'bold 12px JetBrains Mono, monospace',
          fillColor: Cesium.Color.RED,
          outlineWidth: 2,
          pixelOffset: new Cesium.Cartesian2(0, -110),
          distanceDisplayCondition: new Cesium.DistanceDisplayCondition(0.0, 900000.0),
        },
      });
      hazardEntities.set(edgeKey, barrier);
    }
  });

  for (const [key, ent] of hazardEntities.entries()) {
    if (!blockedEdges.includes(key)) {
      viewer.entities.remove(ent);
      hazardEntities.delete(key);
    }
  }
}

function updateManifestButtons(activeKey) {
  ['MIXED', 'URGENT', 'STEEL'].forEach((k) => {
    const btn = document.getElementById(`btn-manifest-${k}`);
    if (!btn) return;
    if (k === activeKey) {
      btn.classList.add('bg-slate-800', 'ring-1', 'ring-cyan-400/60', 'text-white');
    } else {
      btn.classList.remove('bg-slate-800', 'ring-1', 'ring-cyan-400/60', 'text-white');
    }
  });
}

function formatVehicleLabel(v) {
  if (v.assembled) {
    return `✅ DELIVERED: #${v.id} (${v.weight_tons}t)`;
  }
  if (v.is_queued) {
    return `⚠️ QUEUED (${v.mode}): #${v.id} (SHOCKWAVE)`;
  }
  if (v.is_staging) {
    return `◆ PI-HUB STAGING: #${v.id} (${v.weight_tons}t)`;
  }
  if (v.is_transcontinental) {
    return `AIR FREIGHTER: #${v.id} (${v.speed_kmh} km/h • 8,500m)`;
  }
  const tag = v.merged_from && v.merged_from.length ? ` [MERGED ${v.weight_tons}t]` : v.split_from ? ` [SPLIT ${v.weight_tons}t]` : '';
  return `${v.mode}: #${v.id}${tag} (${v.speed_kmh} km/h)`;
}

// ---------------------------------------------------------------------------
// WEBSOCKET REAL-TIME SYNCHRONIZATION
// ---------------------------------------------------------------------------
let ws;
function connectWebSocket() {
  const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
  ws = new WebSocket(`${protocol}//${window.location.host}/ws/cesium`);

  ws.onmessage = (event) => {
    try {
      const data = JSON.parse(event.data);

      if (data.hubs && data.corridors) {
        setupStaticNetwork(data.hubs, data.corridors);
      }

      updateHazardBarriers(data.blocked_edges || []);
      if (data.active_manifest) {
        updateManifestButtons(data.active_manifest);
      }

      if (data.alert_event && data.alert_event.id && data.alert_event.id !== lastAlertId) {
        lastAlertId = data.alert_event.id;
        triggerFloatingRerouteBadge(
          data.alert_event.lon,
          data.alert_event.lat,
          data.alert_event.title,
          data.alert_event.reason,
          5
        );
      }

      const e11Btn = document.getElementById('btn-block-e11');
      const portBtn = document.getElementById('btn-block-port');
      const railBtn = document.getElementById('btn-block-rail');
      if (data.blocked_edges.includes('E11')) {
        e11Btn.classList.add('border-red-500', 'bg-red-500/30', 'text-red-300', 'animate-pulse');
      } else {
        e11Btn.classList.remove('border-red-500', 'bg-red-500/30', 'text-red-300', 'animate-pulse');
      }
      if (data.blocked_edges.includes('PORT')) {
        portBtn.classList.add('border-red-500', 'bg-red-500/30', 'text-red-300', 'animate-pulse');
      } else {
        portBtn.classList.remove('border-red-500', 'bg-red-500/30', 'text-red-300', 'animate-pulse');
      }
      if (railBtn) {
        if (data.blocked_edges.includes('RAIL')) {
          railBtn.classList.add('border-red-500', 'bg-red-500/30', 'text-red-300', 'animate-pulse');
        } else {
          railBtn.classList.remove('border-red-500', 'bg-red-500/30', 'text-red-300', 'animate-pulse');
        }
      }

      // 1. Remove vehicles that are no longer active
      const activeIds = new Set(data.vehicles.map((v) => v.id));
      for (const [vid, ent] of vehicleEntities.entries()) {
        if (!activeIds.has(vid)) {
          viewer.entities.remove(ent);
          vehicleEntities.delete(vid);
        }
      }

      // 2. Add or update active vehicles
      data.vehicles.forEach((v) => {
        const pos = Cesium.Cartesian3.fromDegrees(v.lon, v.lat, v.alt);
        const isTransAir = v.is_transcontinental;
        const pointColor = v.assembled
          ? Cesium.Color.fromCssColorString('#34d399').withAlpha(0.7)
          : Cesium.Color.fromCssColorString(v.color);
        const labelColor = v.is_queued
          ? Cesium.Color.RED
          : v.assembled
            ? Cesium.Color.fromCssColorString('#34d399')
            : isTransAir
              ? Cesium.Color.fromCssColorString('#a855f7')
              : Cesium.Color.WHITE;

        if (!vehicleEntities.has(v.id)) {
          const ent = viewer.entities.add({
            id: `veh_${v.id}`,
            position: pos,
            point: {
              pixelSize: isTransAir ? 12 : v.assembled ? 6 : 8,
              color: pointColor,
              outlineColor: Cesium.Color.WHITE,
              outlineWidth: isTransAir ? 2.5 : 1.5,
            },
            label: {
              text: formatVehicleLabel(v),
              font: 'bold 9px JetBrains Mono, monospace',
              style: Cesium.LabelStyle.FILL_AND_OUTLINE,
              outlineWidth: 2,
              pixelOffset: new Cesium.Cartesian2(0, -14),
              fillColor: labelColor,
              distanceDisplayCondition: new Cesium.DistanceDisplayCondition(0.0, isTransAir ? 1400000.0 : 450000.0),
            },
          });
          vehicleEntities.set(v.id, ent);
        } else {
          const ent = vehicleEntities.get(v.id);
          ent.position = pos;
          ent.point.color = pointColor;
          ent.point.pixelSize = isTransAir ? 12 : v.assembled ? 6 : 8;
          ent.point.outlineWidth = isTransAir ? 2.5 : 1.5;
          ent.label.text = formatVehicleLabel(v);
          ent.label.fillColor = labelColor;
        }
      });

      laserEntities.forEach((l) => viewer.entities.remove(l));
      laserEntities.length = 0;

      if (data.platoon_lasers) {
        data.platoon_lasers.forEach((laser) => {
          const lEnt = viewer.entities.add({
            polyline: {
              positions: Cesium.Cartesian3.fromDegreesArrayHeights([
                laser[0], laser[1], 10.0,
                laser[2], laser[3], 10.0,
              ]),
              width: 3.5,
              material: new Cesium.PolylineGlowMaterialProperty({
                glowPower: 0.4,
                color: Cesium.Color.fromCssColorString('#10b981'),
              }),
            },
          });
          laserEntities.push(lEnt);
        });
      }

      // 3. Dynamic HUD telemetry updates
      document.getElementById('ui-assembled').innerText = `${data.assembled_count} / ${data.total_packets} UNITS`;
      if (data.fill_rate_pct !== undefined) {
        document.getElementById('ui-fill-rate').innerText = `${data.fill_rate_pct}%`;
      }
      if (data.router_cpu_ms !== undefined) {
        document.getElementById('ui-cpu-ms').innerText = `${data.router_cpu_ms} ms (ZERO GPU)`;
      }
      if (data.decision_reason) {
        document.getElementById('ui-decision-reason').innerText = data.decision_reason;
      }

      if (data.edge_physics) {
        const ep = data.edge_physics;
        document.getElementById('ui-tau-eff').innerText = `${ep.effective_tau_sec.toFixed(3)}s`;
        const hSign = ep.cbf_barrier_h >= 0 ? '+' : '';
        document.getElementById('ui-cbf-gap').innerText = `${hSign}${ep.cbf_barrier_h.toFixed(2)}m / ${ep.current_gap_m.toFixed(2)}m`;
        document.getElementById('ui-drag-cut').innerText = `-${ep.drag_reduction_pct.toFixed(1)}%`;
        document.getElementById('ui-ekf-latch').innerText = `${ep.docking_distance_m.toFixed(2)}m (${ep.latch_verified ? 'LATCHED' : 'TRACKING'})`;

        const cbfBadge = document.getElementById('ui-cbf-badge');
        if (ep.cbf_is_safe) {
          cbfBadge.innerText = 'CBF SAFE';
          cbfBadge.className = 'px-1.5 py-0.5 rounded bg-emerald-500/20 text-emerald-300 font-bold';
        } else {
          cbfBadge.innerText = 'CBF BRAKE';
          cbfBadge.className = 'px-1.5 py-0.5 rounded bg-red-500/20 text-red-300 font-bold';
        }
      }

      if (data.manifest_metrics && data.manifest_metrics.total_cost_usd !== undefined) {
        const mm = data.manifest_metrics;
        document.getElementById('ui-manifest-cost').innerText = `$${mm.total_cost_usd.toLocaleString()} • ${mm.total_co2_kg.toLocaleString()} kg CO₂`;
      }
      const piOpsEl = document.getElementById('ui-pihub-ops');
      if (piOpsEl && data.recombined_count !== undefined) {
        piOpsEl.innerText = `${data.recombined_count} merged • ${data.split_count || 0} split`;
      }
    } catch (e) {
      console.error(e);
    }
  };

  ws.onclose = () => setTimeout(connectWebSocket, 2000);
}
connectWebSocket();

function toggleBlock(edgeKey) {
  const isBlocked = hazardEntities.has(edgeKey);
  fetch('/api/sim/block_edge', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ edge_key: edgeKey, active: !isBlocked }),
  });
}

function clearBlocks() {
  fetch('/api/sim/clear_blocks', { method: 'POST' });
}

function resetSimulation() {
  fetch('/api/sim/reset', { method: 'POST' });
}

function setManifest(manifestKey) {
  fetch('/api/sim/manifest', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ manifest: manifestKey }),
  });
}
