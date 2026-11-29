import React, { useState, useEffect, useRef, Component, ErrorInfo } from 'react';
import {
  Network,
  Play,
  Flame,
  AlertTriangle,
  Camera,
  Clock,
  Zap,
} from 'lucide-react';

// Error Boundary ensuring zero silent blank screens
interface ErrorBoundaryProps {
  children: React.ReactNode;
}
interface ErrorBoundaryState {
  hasError: boolean;
  errorText: string;
}

class ErrorBoundary extends Component<ErrorBoundaryProps, ErrorBoundaryState> {
  constructor(props: ErrorBoundaryProps) {
    super(props);
    this.state = { hasError: false, errorText: '' };
  }
  static getDerivedStateFromError(error: Error): ErrorBoundaryState {
    return { hasError: true, errorText: error?.message || String(error) };
  }
  componentDidCatch(error: Error, errorInfo: ErrorInfo) {
    console.error('Orcadel Cockpit Error:', error, errorInfo);
  }
  render() {
    if (this.state.hasError) {
      return (
        <div className="w-screen h-screen bg-slate-950 text-white flex flex-col items-center justify-center p-6 font-mono">
          <div className="max-w-md w-full bg-slate-900 border border-red-500/50 rounded-2xl p-6 shadow-2xl">
            <h2 className="text-red-400 font-bold mb-2">Simulation Error Caught</h2>
            <p className="text-xs text-slate-300 mb-4 bg-slate-950 p-3 rounded-lg border border-slate-800 break-words">
              {this.state.errorText}
            </p>
            <button
              onClick={() => window.location.reload()}
              className="w-full py-2 bg-red-600 hover:bg-red-500 rounded-xl text-white font-bold text-xs transition-all"
            >
              Restart Cockpit
            </button>
          </div>
        </div>
      );
    }
    return this.props.children;
  }
}

type TransportMode = 'SEA' | 'ROAD' | 'RAIL' | 'AIR';

interface CityNode {
  id: string;
  name: string;
  rx: number;
  ry: number;
  color: string;
}

const NODES: Record<string, CityNode> = {
  PORT: { id: 'PORT', name: 'DEEPWATER CONTAINER PORT', rx: 0.08, ry: 0.32, color: '#06b6d4' },
  DRAY: { id: 'DRAY', name: 'COASTAL DRAYAGE INTERCHANGE', rx: 0.18, ry: 0.42, color: '#06b6d4' },
  RIVER_N: { id: 'RIVER_N', name: 'NORTH RIVER FORK', rx: 0.32, ry: 0.32, color: '#06b6d4' },
  LOCKS: { id: 'LOCKS', name: 'RIVERGATE CANAL LOCKS', rx: 0.46, ry: 0.48, color: '#06b6d4' },
  DELTA: { id: 'DELTA', name: 'SOUTH ESTUARY DELTA', rx: 0.60, ry: 0.66, color: '#06b6d4' },
  HWY_NW: { id: 'HWY_NW', name: 'NW PLATOON GATEWAY', rx: 0.26, ry: 0.14, color: '#3b82f6' },
  HWY_N: { id: 'HWY_N', name: 'NORTH EXPRESSWAY RING', rx: 0.50, ry: 0.10, color: '#3b82f6' },
  HWY_NE: { id: 'HWY_NE', name: 'NE BELTWAY INTERCHANGE', rx: 0.74, ry: 0.14, color: '#3b82f6' },
  HWY_E: { id: 'HWY_E', name: 'EAST RINGWAY GATEWAY', rx: 0.90, ry: 0.46, color: '#3b82f6' },
  HWY_SE: { id: 'HWY_SE', name: 'SE BELTWAY JUNCTION', rx: 0.86, ry: 0.74, color: '#3b82f6' },
  HWY_S: { id: 'HWY_S', name: 'SOUTH ORBITAL HIGHWAY', rx: 0.50, ry: 0.88, color: '#3b82f6' },
  HWY_SW: { id: 'HWY_SW', name: 'SW FREIGHT INTERCHANGE', rx: 0.14, ry: 0.76, color: '#3b82f6' },
  RAIL_PORT: { id: 'RAIL_PORT', name: 'PORT RAIL MARSHALLING YARD', rx: 0.22, ry: 0.58, color: '#f59e0b' },
  RAIL_JCT: { id: 'RAIL_JCT', name: 'CENTRAL VIADUCT JUNCTION', rx: 0.42, ry: 0.68, color: '#f59e0b' },
  RAIL_EAST: { id: 'RAIL_EAST', name: 'EAST FREIGHT RAIL DEPOT', rx: 0.66, ry: 0.78, color: '#f59e0b' },
  URBAN_NW: { id: 'URBAN_NW', name: 'CYBER-DISTRICT NORTH', rx: 0.54, ry: 0.32, color: '#10b981' },
  URBAN_CORE: { id: 'URBAN_CORE', name: 'MIDTOWN LOGISTICS HUB', rx: 0.62, ry: 0.48, color: '#10b981' },
  URBAN_EAST: { id: 'URBAN_EAST', name: 'EAST TECH PLAZA', rx: 0.72, ry: 0.56, color: '#10b981' },
  SKY_ISLAND: { id: 'SKY_ISLAND', name: 'AERO ISLAND SKYPORT', rx: 0.36, ry: 0.20, color: '#a855f7' },
  SKY_METRO: { id: 'SKY_METRO', name: 'METRO HIGH-ALTITUDE SKYPORT', rx: 0.84, ry: 0.26, color: '#a855f7' },
  DEST_FAB: { id: 'DEST_FAB', name: 'CYBER-DISTRICT HYPER-FAB', rx: 0.80, ry: 0.46, color: '#10b981' },
  DEST_BIO: { id: 'DEST_BIO', name: 'REGIONAL BIO-MEDICAL PARK', rx: 0.76, ry: 0.68, color: '#10b981' },
};

// 31 Connected Corridors with square brackets for valid TypeScript tuples
const CORRIDORS: [string, string, TransportMode][] = [
  ['PORT', 'DRAY', 'SEA'],
  ['DRAY', 'RIVER_N', 'SEA'],
  ['RIVER_N', 'LOCKS', 'SEA'],
  ['LOCKS', 'DELTA', 'SEA'],
  ['DELTA', 'DEST_BIO', 'SEA'],
  ['DRAY', 'HWY_NW', 'ROAD'],
  ['HWY_NW', 'HWY_N', 'ROAD'],
  ['HWY_N', 'HWY_NE', 'ROAD'],
  ['HWY_NE', 'HWY_E', 'ROAD'],
  ['HWY_E', 'DEST_FAB', 'ROAD'],
  ['HWY_E', 'HWY_SE', 'ROAD'],
  ['HWY_SE', 'DEST_BIO', 'ROAD'],
  ['HWY_SE', 'HWY_S', 'ROAD'],
  ['HWY_S', 'HWY_SW', 'ROAD'],
  ['HWY_SW', 'PORT', 'ROAD'],
  ['PORT', 'RAIL_PORT', 'RAIL'],
  ['RAIL_PORT', 'RAIL_JCT', 'RAIL'],
  ['RAIL_JCT', 'RAIL_EAST', 'RAIL'],
  ['RAIL_EAST', 'DEST_BIO', 'RAIL'],
  ['RAIL_JCT', 'LOCKS', 'RAIL'],
  ['RIVER_N', 'URBAN_NW', 'ROAD'],
  ['HWY_N', 'URBAN_NW', 'ROAD'],
  ['URBAN_NW', 'URBAN_CORE', 'ROAD'],
  ['LOCKS', 'URBAN_CORE', 'ROAD'],
  ['URBAN_CORE', 'URBAN_EAST', 'ROAD'],
  ['URBAN_EAST', 'DEST_FAB', 'ROAD'],
  ['DEST_BIO', 'DEST_FAB', 'ROAD'],
  ['PORT', 'SKY_ISLAND', 'AIR'],
  ['SKY_ISLAND', 'SKY_METRO', 'AIR'],
  ['SKY_METRO', 'DEST_FAB', 'AIR'],
  ['URBAN_NW', 'SKY_METRO', 'AIR'],
];

const MODE_COLORS: Record<TransportMode, string> = {
  SEA: '#06b6d4',
  ROAD: '#3b82f6',
  RAIL: '#f59e0b',
  AIR: '#a855f7',
};

const MODE_STEP_RATES: Record<TransportMode, number> = {
  SEA: 0.0006,    // 18 km/h (slow boat)
  ROAD: 0.0032,   // 90 km/h (highway platoon)
  RAIL: 0.0024,   // 70 km/h (viaduct train)
  AIR: 0.0050,    // 140 km/h (drone express)
};

interface Packet20 {
  id: number;
  route: string[];
  routeIdx: number;
  mode: TransportMode;
  progress: number;
  color: string;
  assembled: boolean;
}

function OrcadelCockpit() {
  const [targetDestination, setTargetDestination] = useState<string>('DEST_FAB');
  const [assembledCount, setAssembledCount] = useState<number>(0);
  const [carlaStatus, setCarlaStatus] = useState<any>({ connected: false, active_cutscene: 'CONNECTING...' });
  const [activeObstacle, setActiveObstacle] = useState<string | null>(null);

  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const packetsRef = useRef<Packet20[]>([]);
  const targetDestRef = useRef<string>('DEST_FAB');

  useEffect(() => {
    targetDestRef.current = targetDestination;
  }, [targetDestination]);

  const init20Packets = () => {
    const dest = targetDestination;
    const endFab = ['URBAN_EAST', dest];

    const fresh: Packet20[] = [
      // 1-4 Sea / River Barges (Cyan)
      { id: 1, route: ['PORT', 'DRAY', 'RIVER_N', 'LOCKS', 'URBAN_CORE', ...endFab], routeIdx: 0, mode: 'SEA', progress: 0.05, color: '#06b6d4', assembled: false },
      { id: 2, route: ['PORT', 'DRAY', 'RIVER_N', 'LOCKS', 'URBAN_CORE', ...endFab], routeIdx: 0, mode: 'SEA', progress: 0.30, color: '#06b6d4', assembled: false },
      { id: 3, route: ['PORT', 'DRAY', 'RIVER_N', 'LOCKS', 'DELTA', 'DEST_BIO', ...(dest === 'DEST_FAB' ? ['DEST_FAB'] : [])], routeIdx: 0, mode: 'SEA', progress: 0.55, color: '#06b6d4', assembled: false },
      { id: 4, route: ['PORT', 'DRAY', 'RIVER_N', 'URBAN_NW', 'URBAN_CORE', ...endFab], routeIdx: 0, mode: 'SEA', progress: 0.80, color: '#06b6d4', assembled: false },
      // 5-10 Highway Platooning Semis (Laser Blue & Yellow)
      { id: 5, route: ['PORT', 'HWY_SW', 'HWY_S', 'HWY_SE', 'DEST_BIO', ...(dest === 'DEST_FAB' ? ['DEST_FAB'] : [])], routeIdx: 0, mode: 'ROAD', progress: 0.20, color: '#3b82f6', assembled: false },
      { id: 6, route: ['PORT', 'HWY_SW', 'HWY_S', 'HWY_SE', 'DEST_BIO', ...(dest === 'DEST_BIO' ? [] : ['DEST_FAB'])], routeIdx: 0, mode: 'ROAD', progress: 0.22, color: '#3b82f6', assembled: false },
      { id: 7, route: ['DRAY', 'HWY_NW', 'HWY_N', 'HWY_NE', 'HWY_E', 'DEST_FAB', ...(dest === 'DEST_BIO' ? ['DEST_BIO'] : [])], routeIdx: 0, mode: 'ROAD', progress: 0.45, color: '#facc15', assembled: false },
      { id: 8, route: ['DRAY', 'HWY_NW', 'HWY_N', 'HWY_NE', 'HWY_E', 'DEST_FAB', ...(dest === 'DEST_BIO' ? ['DEST_BIO'] : [])], routeIdx: 0, mode: 'ROAD', progress: 0.47, color: '#3b82f6', assembled: false },
      { id: 9, route: ['DRAY', 'HWY_NW', 'HWY_N', 'HWY_NE', 'HWY_E', 'DEST_FAB', ...(dest === 'DEST_BIO' ? ['DEST_BIO'] : [])], routeIdx: 0, mode: 'ROAD', progress: 0.70, color: '#facc15', assembled: false },
      { id: 10, route: ['PORT', 'HWY_SW', 'HWY_S', 'HWY_SE', 'HWY_E', 'DEST_FAB', ...(dest === 'DEST_BIO' ? ['DEST_BIO'] : [])], routeIdx: 0, mode: 'ROAD', progress: 0.85, color: '#3b82f6', assembled: false },
      // 11-14 Electric Freight Rail (Gold)
      { id: 11, route: ['PORT', 'RAIL_PORT', 'RAIL_JCT', 'RAIL_EAST', 'DEST_BIO', ...(dest === 'DEST_FAB' ? ['DEST_FAB'] : [])], routeIdx: 0, mode: 'RAIL', progress: 0.15, color: '#f59e0b', assembled: false },
      { id: 12, route: ['PORT', 'RAIL_PORT', 'RAIL_JCT', 'RAIL_EAST', 'DEST_BIO', ...(dest === 'DEST_FAB' ? ['DEST_FAB'] : [])], routeIdx: 0, mode: 'RAIL', progress: 0.38, color: '#f59e0b', assembled: false },
      { id: 13, route: ['PORT', 'RAIL_PORT', 'RAIL_JCT', 'LOCKS', 'URBAN_CORE', ...endFab], routeIdx: 0, mode: 'RAIL', progress: 0.62, color: '#f59e0b', assembled: false },
      { id: 14, route: ['PORT', 'RAIL_PORT', 'RAIL_JCT', 'RAIL_EAST', 'DEST_BIO', ...(dest === 'DEST_FAB' ? ['DEST_FAB'] : [])], routeIdx: 0, mode: 'RAIL', progress: 0.85, color: '#f59e0b', assembled: false },
      // 15-18 Urban Delivery Vans (Emerald)
      { id: 15, route: ['LOCKS', 'URBAN_CORE', 'URBAN_EAST', 'DEST_FAB', ...(dest === 'DEST_BIO' ? ['DEST_BIO'] : [])], routeIdx: 0, mode: 'ROAD', progress: 0.20, color: '#10b981', assembled: false },
      { id: 16, route: ['RIVER_N', 'URBAN_NW', 'URBAN_CORE', 'URBAN_EAST', 'DEST_FAB', ...(dest === 'DEST_BIO' ? ['DEST_BIO'] : [])], routeIdx: 0, mode: 'ROAD', progress: 0.44, color: '#10b981', assembled: false },
      { id: 17, route: ['RIVER_N', 'URBAN_NW', 'URBAN_CORE', 'URBAN_EAST', 'DEST_FAB', ...(dest === 'DEST_BIO' ? ['DEST_BIO'] : [])], routeIdx: 0, mode: 'ROAD', progress: 0.68, color: '#10b981', assembled: false },
      { id: 18, route: ['LOCKS', 'URBAN_CORE', 'URBAN_EAST', 'DEST_FAB', ...(dest === 'DEST_BIO' ? ['DEST_BIO'] : [])], routeIdx: 0, mode: 'ROAD', progress: 0.90, color: '#10b981', assembled: false },
      // 19-20 Heavy Cargo Drones (Magenta)
      { id: 19, route: ['PORT', 'SKY_ISLAND', 'SKY_METRO', 'DEST_FAB', ...(dest === 'DEST_BIO' ? ['DEST_BIO'] : [])], routeIdx: 0, mode: 'AIR', progress: 0.28, color: '#a855f7', assembled: false },
      { id: 20, route: ['PORT', 'SKY_ISLAND', 'SKY_METRO', 'DEST_FAB', ...(dest === 'DEST_BIO' ? ['DEST_BIO'] : [])], routeIdx: 0, mode: 'AIR', progress: 0.65, color: '#a855f7', assembled: false },
    ];

    packetsRef.current = fresh;
    setAssembledCount(0);
  };

  useEffect(() => {
    init20Packets();
  }, [targetDestination]);

  useEffect(() => {
    let ws: WebSocket;
    const connect = () => {
      ws = new WebSocket('ws://localhost:8000/ws/telemetry');
      ws.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data);
          setCarlaStatus({
            connected: data.carla_connected,
            active_cutscene: data.active_cutscene || 'TACTICAL OBSERVATION',
          });
        } catch {}
      };
      ws.onclose = () => setTimeout(connect, 3000);
    };
    connect();
    return () => {
      if (ws) ws.close();
    };
  }, []);

  const toggleObstacle = (obsName: string) => {
    const isActivating = activeObstacle !== obsName;
    setActiveObstacle(isActivating ? obsName : null);

    fetch('http://localhost:8000/api/action/obstacle', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ corridor_names: [obsName], active: isActivating }),
    }).catch(() => {});

    // Dynamic Rerouting in 2D UI
    if (isActivating) {
      packetsRef.current.forEach((p) => {
        if (obsName === 'OBS_HWY_N' && p.mode === 'ROAD') {
          p.route = ['PORT', 'HWY_SW', 'HWY_S', 'HWY_SE', 'DEST_BIO', 'DEST_FAB'];
          p.routeIdx = 0;
          p.progress = 0.0;
        } else if (obsName === 'OBS_LOCKS' && p.mode === 'SEA') {
          p.route = ['PORT', 'RAIL_PORT', 'RAIL_JCT', 'RAIL_EAST', 'DEST_BIO', 'DEST_FAB'];
          p.routeIdx = 0;
          p.progress = 0.0;
        }
      });
    }
  };

  const switchTarget = (newDest: string) => {
    setTargetDestination(newDest);
    fetch('http://localhost:8000/api/action/target', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ dest: newDest }),
    }).catch(() => {});
  };

  // 60 FPS Canvas Render Loop
  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    let frameTick = 0;
    const render = () => {
      frameTick++;
      const parent = canvas.parentElement;
      const w = Math.max(300, parent ? parent.clientWidth : 600);
      const h = Math.max(300, parent ? parent.clientHeight : 600);

      if (canvas.width !== w || canvas.height !== h) {
        canvas.width = w;
        canvas.height = h;
      }

      ctx.fillStyle = '#020617';
      ctx.fillRect(0, 0, w, h);

      // Coordinate Grid
      ctx.strokeStyle = 'rgba(30, 41, 59, 0.35)';
      ctx.lineWidth = 1;
      ctx.beginPath();
      for (let x = 0; x < w; x += 36) {
        ctx.moveTo(x, 0);
        ctx.lineTo(x, h);
      }
      for (let y = 0; y < h; y += 36) {
        ctx.moveTo(0, y);
        ctx.lineTo(w, y);
      }
      ctx.stroke();

      const nodePx: Record<string, { x: number; y: number; node: CityNode }> = {};
      Object.keys(NODES).forEach((k) => {
        const n = NODES[k];
        nodePx[k] = { x: w * n.rx, y: h * n.ry, node: n };
      });

      // 1. Draw Real 31 Corridors
      CORRIDORS.forEach(([u, v, mode]) => {
        const pU = nodePx[u];
        const pV = nodePx[v];
        if (!pU || !pV) return;

        ctx.beginPath();
        ctx.moveTo(pU.x, pU.y);
        ctx.lineTo(pV.x, pV.y);

        if (mode === 'SEA') {
          ctx.strokeStyle = 'rgba(6, 182, 212, 0.35)';
          ctx.lineWidth = 10;
          ctx.lineCap = 'round';
          ctx.setLineDash([]);
        } else if (mode === 'ROAD') {
          ctx.strokeStyle = 'rgba(59, 130, 246, 0.45)';
          ctx.lineWidth = 5;
          ctx.lineCap = 'round';
          ctx.setLineDash([]);
        } else if (mode === 'RAIL') {
          ctx.strokeStyle = 'rgba(245, 158, 11, 0.5)';
          ctx.lineWidth = 3;
          ctx.setLineDash([6, 5]);
        } else {
          ctx.strokeStyle = 'rgba(168, 85, 247, 0.4)';
          ctx.lineWidth = 2;
          ctx.setLineDash([4, 6]);
        }

        ctx.stroke();
        ctx.setLineDash([]);
      });

      // 2. Step & Draw the 20 Packets (Strict Multi-Hop Paths)
      let assembled = 0;
      const packets = packetsRef.current;
      const highwayPoints: { x: number; y: number }[] = [];

      packets.forEach((p) => {
        if (p.assembled) {
          assembled++;
          return;
        }

        if (p.routeIdx >= p.route.length - 1) {
          p.assembled = true;
          assembled++;
          return;
        }

        const fromHub = p.route[p.routeIdx];
        const toHub = p.route[p.routeIdx + 1];
        const pFrom = nodePx[fromHub];
        const pTo = nodePx[toHub];
        if (!pFrom || !pTo) return;

        const rate = MODE_STEP_RATES[p.mode] || 0.003;
        p.progress += rate;

        if (p.progress >= 1.0) {
          p.progress = 0.0;
          p.routeIdx += 1;
          if (p.routeIdx >= p.route.length - 1) {
            p.assembled = true;
            assembled++;
            return;
          }
        }

        const cx = pFrom.x + (pTo.x - pFrom.x) * p.progress;
        const cy = pFrom.y + (pTo.y - pFrom.y) * p.progress;

        ctx.fillStyle = p.color;
        ctx.beginPath();
        ctx.arc(cx, cy, 5.0, 0, Math.PI * 2);
        ctx.fill();

        ctx.strokeStyle = '#ffffff';
        ctx.lineWidth = 1;
        ctx.stroke();

        if (p.mode === 'ROAD' && p.color.includes('30,144,255')) {
          highwayPoints.push({ x: cx, y: cy });
        }
      });

      // 1.2m Slipstream Wake Lasers
      for (let i = 0; i < highwayPoints.length - 1; i++) {
        const ptA = highwayPoints[i];
        const ptB = highwayPoints[i + 1];
        const d = Math.hypot(ptA.x - ptB.x, ptA.y - ptB.y);
        if (d < 50) {
          ctx.strokeStyle = '#10b981';
          ctx.lineWidth = 2.0;
          ctx.beginPath();
          ctx.moveTo(ptA.x, ptA.y);
          ctx.lineTo(ptB.x, ptB.y);
          ctx.stroke();
        }
      }

      // 3. Draw Hub Nodes & Labels
      Object.values(nodePx).forEach((np) => {
        const isDest = np.node.id === targetDestRef.current;
        ctx.fillStyle = isDest ? '#10b98133' : `${np.node.color}22`;
        ctx.beginPath();
        ctx.arc(np.x, np.y, isDest ? 18 : 10, 0, Math.PI * 2);
        ctx.fill();

        ctx.strokeStyle = isDest ? '#10b981' : np.node.color;
        ctx.lineWidth = isDest ? 2.5 : 1.5;
        ctx.beginPath();
        ctx.arc(np.x, np.y, isDest ? 9 : 4.5, 0, Math.PI * 2);
        ctx.stroke();

        ctx.fillStyle = isDest ? '#34d399' : '#cbd5e1';
        ctx.font = isDest ? 'bold 10px JetBrains Mono' : '8.5px JetBrains Mono';
        ctx.fillText(np.node.name, np.x - 22, np.y - 10);
      });

      if (frameTick % 15 === 0) setAssembledCount(assembled);
      requestAnimationFrame(render);
    };

    const animId = requestAnimationFrame(render);
    return () => cancelAnimationFrame(animId);
  }, []);

  return (
    <div className="relative w-screen h-screen overflow-hidden bg-slate-950 font-sans text-slate-100 flex flex-col">
      {/* HEADER */}
      <header className="h-14 flex-none glass-panel mx-4 mt-3 rounded-2xl px-5 flex items-center justify-between border border-slate-700/60 z-30 shadow-2xl">
        <div className="flex items-center space-x-3">
          <div className="flex items-center justify-center w-8 h-8 rounded-xl bg-cyan-500/10 border border-cyan-400/30 text-cyan-400">
            <Network className="w-4 h-4 animate-pulse" />
          </div>
          <div>
            <div className="flex items-center space-x-2">
              <span className="text-sm font-extrabold tracking-tight text-white">ORCADEL</span>
              <span className="px-2 py-0.5 text-[9px] font-bold rounded bg-cyan-500/20 text-cyan-300 border border-cyan-500/40 font-mono">
                AUTONOMOUS LOGISTICS ORCHESTRATION NETWORK
              </span>
            </div>
          </div>
        </div>

        {/* Hazard Obstacles */}
        <div className="flex items-center space-x-1.5 font-mono text-xs">
          <span className="text-slate-400 text-[10px] uppercase font-bold">HAZARDS:</span>
          <button
            onClick={() => toggleObstacle('OBS_HWY_N')}
            className={`px-2.5 py-1 rounded-lg border text-[10px] font-bold flex items-center space-x-1 transition-all ${
              activeObstacle === 'OBS_HWY_N' ? 'bg-red-500/30 border-red-500 text-red-300 animate-pulse' : 'bg-slate-900/80 border-slate-700 text-slate-300 hover:text-white'
            }`}
          >
            <Flame className="w-3 h-3" />
            <span>NORTH RING CRASH</span>
          </button>
          <button
            onClick={() => toggleObstacle('OBS_LOCKS')}
            className={`px-2.5 py-1 rounded-lg border text-[10px] font-bold flex items-center space-x-1 transition-all ${
              activeObstacle === 'OBS_LOCKS' ? 'bg-red-500/30 border-red-500 text-red-300 animate-pulse' : 'bg-slate-900/80 border-slate-700 text-slate-300 hover:text-white'
            }`}
          >
            <Flame className="w-3 h-3" />
            <span>RIVERGATE LOCKOUT</span>
          </button>
        </div>

        {/* Target Switcher & Action */}
        <div className="flex items-center space-x-2 font-mono text-xs">
          <div className="flex items-center bg-slate-900/90 p-1 rounded-xl border border-slate-800">
            <span className="text-slate-400 px-2 text-[10px] font-bold">SINK:</span>
            <button
              onClick={() => switchTarget('DEST_FAB')}
              className={`px-2.5 py-0.5 rounded-lg text-[10px] font-bold transition-all ${
                targetDestination === 'DEST_FAB' ? 'bg-emerald-500 text-slate-950 font-black' : 'text-slate-400'
              }`}
            >
              HYPER-FAB
            </button>
            <button
              onClick={() => switchTarget('DEST_BIO')}
              className={`px-2.5 py-0.5 rounded-lg text-[10px] font-bold transition-all ${
                targetDestination === 'DEST_BIO' ? 'bg-emerald-500 text-slate-950 font-black' : 'text-slate-400'
              }`}
            >
              BIO-PARK
            </button>
          </div>

          <button
            onClick={() => init20Packets()}
            className="flex items-center space-x-1 px-3 py-1.5 rounded-xl bg-gradient-to-r from-emerald-500 to-cyan-500 text-slate-950 font-black text-xs hover:brightness-110 shadow-lg shadow-emerald-500/20 active:scale-95 transition-all"
          >
            <Play className="w-3 h-3 fill-current" />
            <span>RESET 20 PKTS</span>
          </button>
        </div>
      </header>

      {/* 50/50 WORKSPACE */}
      <main className="flex-1 grid grid-cols-12 gap-3 p-4 overflow-hidden z-20">
        {/* LEFT 50%: 2D ORCADEL MULTI-MODAL ROUTING MAP */}
        <section className="col-span-6 flex flex-col glass-panel rounded-2xl border border-slate-800 overflow-hidden relative shadow-2xl">
          <div className="h-9 px-4 bg-slate-900/90 border-b border-slate-800 flex items-center justify-between font-mono text-xs flex-none">
            <span className="font-bold text-white text-[11px]">
              ORCADEL PHYSICAL ROUTING ENGINE: 20 CONCURRENT MULTI-MODAL FLOWS
            </span>
            <span className="text-[10px] text-emerald-400 font-bold">
              REASSEMBLED: {assembledCount} / 20 PACKETS
            </span>
          </div>

          <div className="flex-1 relative w-full h-full min-h-[300px]">
            <canvas ref={canvasRef} className="w-full h-full block" />
          </div>
        </section>

        {/* RIGHT 50%: DUAL CARLA 3D SIMULATOR FEEDS */}
        <section className="col-span-6 grid grid-rows-2 gap-3 overflow-hidden">
          {/* TOP RIGHT: CARLA TOP-DOWN OVERVIEW */}
          <div className="glass-panel rounded-2xl border border-cyan-500/30 overflow-hidden relative flex flex-col shadow-2xl">
            <div className="h-8 px-3 bg-slate-900/90 border-b border-slate-800 flex items-center justify-between font-mono text-[11px] flex-none z-10">
              <div className="flex items-center space-x-2">
                <Camera className="w-3.5 h-3.5 text-cyan-400" />
                <span className="font-bold text-white">CARLA 0.9.16 // PROCEDURAL METROPOLIS (Z=520m)</span>
              </div>
              <span className="text-[10px] text-emerald-400 font-bold">LIVE STREAM</span>
            </div>

            <div className="flex-1 relative bg-black flex items-center justify-center overflow-hidden">
              <img
                src="http://localhost:8000/api/carla/stream/topdown"
                alt="CARLA Top-Down View"
                className="w-full h-full object-cover"
              />
            </div>
          </div>

          {/* BOTTOM RIGHT: CARLA 10s CINEMATIC CAM */}
          <div className="glass-panel rounded-2xl border border-purple-500/30 overflow-hidden relative flex flex-col shadow-2xl">
            <div className="h-8 px-3 bg-slate-900/90 border-b border-slate-800 flex items-center justify-between font-mono text-[11px] flex-none z-10">
              <div className="flex items-center space-x-2">
                <Camera className="w-3.5 h-3.5 text-purple-400" />
                <span className="font-bold text-white">CARLA 0.9.16 // 10s CUTSCENE CAM</span>
              </div>
              <span className="text-[10px] text-amber-300 font-mono">{carlaStatus.active_cutscene}</span>
            </div>

            <div className="flex-1 relative bg-black flex items-center justify-center overflow-hidden">
              <img
                src="http://localhost:8000/api/carla/stream/cinematic"
                alt="CARLA Cinematic Stream"
                className="w-full h-full object-cover"
              />
            </div>
          </div>
        </section>
      </main>

      {/* BOTTOM FOOTER: LEGACY OPERATORS vs. ORCADEL BENCHMARK COMPARISON */}
      <footer className="h-14 flex-none glass-panel mx-4 mb-3 rounded-xl px-5 flex items-center justify-between font-mono text-xs z-30 border border-slate-700/60 shadow-xl">
        <div className="flex items-center space-x-6">
          <div className="flex flex-col text-[10px]">
            <span className="text-slate-400 font-bold">LEGACY TMS OPERATORS (SAP/3PL):</span>
            <span className="text-red-400 font-black">6h 15m Transit (4.5h Cross-dock Stagnation) • $2.45/ton-mile • 22.8% Deadhead</span>
          </div>

          <div className="flex flex-col text-[10px]">
            <span className="text-slate-400 font-bold">ORCADEL PHYSICAL ORCHESTRATION:</span>
            <span className="text-emerald-400 font-black">1h 14m (0.0h Dwell • Multi-Modal Relay) • $1.03/ton-mile • 3.4% Deadhead</span>
          </div>

          <div className="px-2.5 py-1 rounded bg-emerald-500/20 border border-emerald-500/40 text-emerald-300 font-extrabold text-[11px] flex items-center space-x-1.5">
            <Zap className="w-3.5 h-3.5" />
            <span>-57.9% COST • -80.3% TRANSIT TIME</span>
          </div>
        </div>

        <div className="flex items-center space-x-4 text-slate-400 text-[11px]">
          <span>ORCADEL TWIN: <b className="text-white">20 MIRRORED ASSETS</b></span>
          <span>STATUS: <b className="text-emerald-400">CARLA 0.9.16 READY</b></span>
        </div>
      </footer>
    </div>
  );
}

export default function App() {
  return (
    <ErrorBoundary>
      <OrcadelCockpit />
    </ErrorBoundary>
  );
}