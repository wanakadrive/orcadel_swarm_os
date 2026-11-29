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
  }
}

// ---------------------------------------------------------------------------
// 3D ENTITY RENDER POOLS
// ---------------------------------------------------------------------------
const vehicleEntities = new Map();
const laserEntities = [];
let networkInitialized = false;

function setupStaticNetwork(hubs, corridors) {
  if (networkInitialized) return;
  networkInitialized = true;

  hubs.forEach((h) => {
    const isDest = h.id === 'DEST_RIYADH';
    const isPort = h.id === 'PORT_JEBEL_ALI';

    viewer.entities.add({
      position: Cesium.Cartesian3.fromDegrees(h.lon, h.lat, (h.alt || 5) + 30),
      point: {
        pixelSize: isDest ? 14 : isPort ? 12 : 8,
        color: Cesium.Color.fromCssColorString(h.color),
        outlineColor: Cesium.Color.WHITE,
        outlineWidth: 2,
      },
      label: {
        text: h.name,
        font: isDest ? 'bold 12px JetBrains Mono, monospace' : 'bold 10px JetBrains Mono, monospace',
        style: Cesium.LabelStyle.FILL_AND_OUTLINE,
        outlineWidth: 3,
        outlineColor: Cesium.Color.BLACK,
        verticalOrigin: Cesium.VerticalOrigin.BOTTOM,
        pixelOffset: new Cesium.Cartesian2(0, -14),
        fillColor: isDest ? Cesium.Color.fromCssColorString('#34d399') : Cesium.Color.WHITE,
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

    viewer.entities.add({
      polyline: {
        positions: Cesium.Cartesian3.fromDegreesArray([
          c.coords[0][0], c.coords[0][1],
          c.coords[1][0], c.coords[1][1],
        ]),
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
const hazardEntities = new Map();

function updateHazardBarriers(blockedEdges) {
  blockedEdges.forEach((edgeKey) => {
    if (!hazardEntities.has(edgeKey)) {
      let hLon = 55.045;
      let hLat = 24.935;
      let labelText = '⚠️ E11 SHEIKH ZAYED RD CRASH // REROUTE VIA E611';

      if (edgeKey === 'PORT') {
        hLon = 54.720;
        hLat = 24.840;
        labelText = '⚠️ KHALIFA CHANNEL LOCKOUT // REROUTE TO ETIHAD RAIL';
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

      updateHazardBarriers(data.blocked_edges);

      const e11Btn = document.getElementById('btn-block-e11');
      const portBtn = document.getElementById('btn-block-port');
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

      data.vehicles.forEach((v) => {
        const pos = Cesium.Cartesian3.fromDegrees(v.lon, v.lat, v.alt);

        if (!vehicleEntities.has(v.id)) {
          const isTransAir = v.is_transcontinental;
          const ent = viewer.entities.add({
            id: `veh_${v.id}`,
            position: pos,
            point: {
              pixelSize: isTransAir ? 12 : 8,
              color: Cesium.Color.fromCssColorString(v.color),
              outlineColor: Cesium.Color.WHITE,
              outlineWidth: isTransAir ? 2.5 : 1.5,
            },
            label: {
              text: isTransAir ? `AIR FREIGHTER: #${v.id} (${v.speed_kmh} km/h • 8,500m)` : `${v.mode}: #${v.id} (${v.speed_kmh} km/h)`,
              font: 'bold 9px JetBrains Mono, monospace',
              style: Cesium.LabelStyle.FILL_AND_OUTLINE,
              outlineWidth: 2,
              pixelOffset: new Cesium.Cartesian2(0, -14),
              fillColor: isTransAir ? Cesium.Color.fromCssColorString('#a855f7') : Cesium.Color.WHITE,
              distanceDisplayCondition: new Cesium.DistanceDisplayCondition(0.0, isTransAir ? 1400000.0 : 450000.0),
            },
          });
          vehicleEntities.set(v.id, ent);
        } else {
          const ent = vehicleEntities.get(v.id);
          ent.position = pos;
          if (v.is_queued) {
            ent.label.text = `⚠️ QUEUED ON ROAD: #${v.id} (CONGESTION SHOCKWAVE)`;
            ent.label.fillColor = Cesium.Color.RED;
          } else {
            ent.label.text = v.is_transcontinental ? `AIR FREIGHTER: #${v.id} (${v.speed_kmh} km/h • 8,500m)` : `${v.mode}: #${v.id} (${v.speed_kmh} km/h)`;
            ent.label.fillColor = v.is_transcontinental ? Cesium.Color.fromCssColorString('#a855f7') : Cesium.Color.WHITE;
          }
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

      document.getElementById('ui-assembled').innerText = `${data.assembled_count} / 20 PACKETS`;
      if (data.router_cpu_ms !== undefined) {
        document.getElementById('ui-cpu-ms').innerText = `${data.router_cpu_ms} ms (ZERO GPU)`;
      }
      if (data.decision_reason) {
        document.getElementById('ui-decision-reason').innerText = data.decision_reason;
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

  if (!isBlocked) {
    if (edgeKey === 'E11') {
      triggerFloatingRerouteBadge(
        55.045,
        24.935,
        'STRAY COMMUTER TRAFFIC DETECTED ON E11',
        'DIR Router diverting Platoons to E611 Bypass (+45m saved)'
      );
    } else if (edgeKey === 'PORT') {
      triggerFloatingRerouteBadge(
        54.720,
        24.840,
        'MARITIME BERTH CONGESTION AT KHALIFA PORT',
        'DIR Router shifting Bulk Cargo to Etihad Rail Depot'
      );
    }
  }
}

function clearBlocks() {
  fetch('/api/sim/clear_blocks', { method: 'POST' });
}

function resetSimulation() {
  fetch('/api/sim/reset', { method: 'POST' });
}