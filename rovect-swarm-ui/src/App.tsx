import React, { useState, useEffect, useRef, Component, ErrorInfo } from 'react';
import {
  Network,
  Play,
  Flame,
  RefreshCw,
  AlertTriangle,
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
            <div className="flex items-center space-x-3 text-red-400 mb-3">
              <AlertTriangle className="w-6 h-6 animate-pulse" />
              <h2 className="text-base font-bold uppercase tracking-wider">Cockpit Error Caught</h2>
            </div>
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

// -----------------------------------------------------------------------------
// 24-HUB, 48-CORRIDOR PLANETARY CONURBATION GRAPH
// -----------------------------------------------------------------------------
type TransportMode = 'RIVER' | 'HIGHWAY' | 'RAIL' | 'URBAN' | 'DRONE';

interface CityNode {
  id: string;
  name: string;
  type: 'PORT' | 'WATER' | 'ROAD' | 'RAIL' | 'URBAN' | 'AIR' | 'DESTINATION';
  rx: number;
  ry: number;
  color: string;
}

interface CorridorDef {
  id: number;
  u: string;
  v: string;
  mode: TransportMode;
  baseCost: number;
  capacity: number;
}

const CITY_NODES: Record<string, CityNode> = {
  N01_PORT: { id: 'N01_PORT', name: 'DEEPWATER BERTH 4', type: 'PORT', rx: 0.07, ry: 0.32, color: '#06b6d4' },
  N02_NORTH_PIER: { id: 'N02_NORTH_PIER', name: 'NORTH PIER', type: 'PORT', rx: 0.12, ry: 0.17, color: '#06b6d4' },
  N03_DRAY: { id: 'N03_DRAY', name: 'COASTAL DRAYAGE', type: 'PORT', rx: 0.18, ry: 0.42, color: '#06b6d4' },
  N04_RIVER_N: { id: 'N04_RIVER_N', name: 'NORTH RIVER FORK', type: 'WATER', rx: 0.31, ry: 0.35, color: '#06b6d4' },
  N05_LOCKS: { id: 'N05_LOCKS', name: 'RIVERGATE LOCKS', type: 'WATER', rx: 0.45, ry: 0.48, color: '#06b6d4' },
  N06_DELTA: { id: 'N06_DELTA', name: 'ESTUARY DELTA', type: 'WATER', rx: 0.58, ry: 0.66, color: '#06b6d4' },
  N07_HWY_NW: { id: 'N07_HWY_NW', name: 'NW PLATOON GATE', type: 'ROAD', rx: 0.26, ry: 0.12, color: '#3b82f6' },
  N08_HWY_N: { id: 'N08_HWY_N', name: 'NORTH EXPRESSWAY', type: 'ROAD', rx: 0.49, ry: 0.09, color: '#3b82f6' },
  N09_HWY_NE: { id: 'N09_HWY_NE', name: 'NE BELTWAY', type: 'ROAD', rx: 0.72, ry: 0.13, color: '#3b82f6' },
  N10_HWY_E: { id: 'N10_HWY_E', name: 'EAST RING JCT', type: 'ROAD', rx: 0.92, ry: 0.46, color: '#3b82f6' },
  N11_HWY_SE: { id: 'N11_HWY_SE', name: 'SE INTERCHANGE', type: 'ROAD', rx: 0.87, ry: 0.76, color: '#3b82f6' },
  N12_HWY_S: { id: 'N12_HWY_S', name: 'SOUTH ORBITAL', type: 'ROAD', rx: 0.48, ry: 0.89, color: '#3b82f6' },
  N13_HWY_SW: { id: 'N13_HWY_SW', name: 'SW FREIGHT GATE', type: 'ROAD', rx: 0.14, ry: 0.78, color: '#3b82f6' },
  N14_RAIL_PORT: { id: 'N14_RAIL_PORT', name: 'MARSHALLING YARD', type: 'RAIL', rx: 0.21, ry: 0.59, color: '#f59e0b' },
  N15_RAIL_CENTRAL: { id: 'N15_RAIL_CENTRAL', name: 'VIADUCT HUB', type: 'RAIL', rx: 0.40, ry: 0.69, color: '#f59e0b' },
  N16_RAIL_EAST: { id: 'N16_RAIL_EAST', name: 'EAST RAIL DEPOT', type: 'RAIL', rx: 0.64, ry: 0.80, color: '#f59e0b' },
  N17_URBAN_NW: { id: 'N17_URBAN_NW', name: 'MIDTOWN NORTH', type: 'URBAN', rx: 0.54, ry: 0.32, color: '#10b981' },
  N18_URBAN_CORE: { id: 'N18_URBAN_CORE', name: 'CYBER-CORE HUB', type: 'URBAN', rx: 0.61, ry: 0.48, color: '#10b981' },
  N19_URBAN_EAST: { id: 'N19_URBAN_EAST', name: 'TECH GRID PLAZA', type: 'URBAN', rx: 0.72, ry: 0.57, color: '#10b981' },
  N20_SKY_WEST: { id: 'N20_SKY_WEST', name: 'ISLAND SKYPORT', type: 'AIR', rx: 0.37, ry: 0.21, color: '#a855f7' },
  N21_SKY_METRO: { id: 'N21_SKY_METRO', name: 'METRO SKYPAD', type: 'AIR', rx: 0.85, ry: 0.27, color: '#a855f7' },
  N22_URBAN_SOUTH: { id: 'N22_URBAN_SOUTH', name: 'SOUTH GRID DOCK', type: 'URBAN', rx: 0.53, ry: 0.60, color: '#10b981' },
  DEST_FAB: { id: 'DEST_FAB', name: 'HYPER-FAB', type: 'DESTINATION', rx: 0.82, ry: 0.46, color: '#10b981' },
  DEST_BIO: { id: 'DEST_BIO', name: 'BIO-PARK', type: 'DESTINATION', rx: 0.76, ry: 0.70, color: '#10b981' },
};

const RAW_CORRIDORS: [string, string, TransportMode, number, number][] = [
  ['N01_PORT', 'N02_NORTH_PIER', 'RIVER', 9, 45],
  ['N01_PORT', 'N03_DRAY', 'RIVER', 8, 60],
  ['N01_PORT', 'N14_RAIL_PORT', 'RAIL', 10, 55],
  ['N01_PORT', 'N13_HWY_SW', 'HIGHWAY', 13, 50],
  ['N01_PORT', 'N20_SKY_WEST', 'DRONE', 16, 30],
  ['N02_NORTH_PIER', 'N07_HWY_NW', 'HIGHWAY', 9, 50],
  ['N02_NORTH_PIER', 'N04_RIVER_N', 'RIVER', 12, 45],
  ['N03_DRAY', 'N04_RIVER_N', 'RIVER', 10, 55],
  ['N03_DRAY', 'N07_HWY_NW', 'HIGHWAY', 12, 45],
  ['N03_DRAY', 'N14_RAIL_PORT', 'RAIL', 9, 50],
  ['N04_RIVER_N', 'N05_LOCKS', 'RIVER', 11, 50],
  ['N04_RIVER_N', 'N17_URBAN_NW', 'URBAN', 12, 40],
  ['N05_LOCKS', 'N06_DELTA', 'RIVER', 12, 45],
  ['N05_LOCKS', 'N18_URBAN_CORE', 'URBAN', 10, 45],
  ['N05_LOCKS', 'N15_RAIL_CENTRAL', 'RAIL', 11, 45],
  ['N05_LOCKS', 'N22_URBAN_SOUTH', 'URBAN', 10, 40],
  ['N06_DELTA', 'DEST_BIO', 'RIVER', 11, 50],
  ['N06_DELTA', 'N16_RAIL_EAST', 'RAIL', 9, 45],
  ['N07_HWY_NW', 'N08_HWY_N', 'HIGHWAY', 12, 55],
  ['N07_HWY_NW', 'N20_SKY_WEST', 'DRONE', 9, 30],
  ['N08_HWY_N', 'N09_HWY_NE', 'HIGHWAY', 12, 55],
  ['N08_HWY_N', 'N17_URBAN_NW', 'HIGHWAY', 11, 40],
  ['N09_HWY_NE', 'N21_SKY_METRO', 'HIGHWAY', 9, 50],
  ['N09_HWY_NE', 'N10_HWY_E', 'HIGHWAY', 14, 50],
  ['N09_HWY_NE', 'N17_URBAN_NW', 'URBAN', 13, 35],
  ['N10_HWY_E', 'DEST_FAB', 'HIGHWAY', 8, 60],
  ['N10_HWY_E', 'N11_HWY_SE', 'HIGHWAY', 13, 45],
  ['N11_HWY_SE', 'DEST_BIO', 'HIGHWAY', 9, 55],
  ['N11_HWY_SE', 'N12_HWY_S', 'HIGHWAY', 15, 50],
  ['N12_HWY_S', 'N13_HWY_SW', 'HIGHWAY', 15, 50],
  ['N12_HWY_S', 'N15_RAIL_CENTRAL', 'HIGHWAY', 11, 45],
  ['N12_HWY_S', 'N16_RAIL_EAST', 'HIGHWAY', 11, 45],
  ['N13_HWY_SW', 'N14_RAIL_PORT', 'HIGHWAY', 9, 45],
  ['N14_RAIL_PORT', 'N15_RAIL_CENTRAL', 'RAIL', 11, 60],
  ['N15_RAIL_CENTRAL', 'N16_RAIL_EAST', 'RAIL', 12, 60],
  ['N15_RAIL_CENTRAL', 'N22_URBAN_SOUTH', 'RAIL', 9, 45],
  ['N16_RAIL_EAST', 'DEST_BIO', 'RAIL', 9, 60],
  ['N17_URBAN_NW', 'N18_URBAN_CORE', 'URBAN', 9, 45],
  ['N17_URBAN_NW', 'N21_SKY_METRO', 'DRONE', 13, 35],
  ['N18_URBAN_CORE', 'N19_URBAN_EAST', 'URBAN', 8, 50],
  ['N18_URBAN_CORE', 'DEST_FAB', 'URBAN', 10, 50],
  ['N19_URBAN_EAST', 'DEST_FAB', 'URBAN', 7, 60],
  ['N19_URBAN_EAST', 'DEST_BIO', 'URBAN', 8, 55],
  ['N22_URBAN_SOUTH', 'N19_URBAN_EAST', 'URBAN', 9, 45],
  ['N22_URBAN_SOUTH', 'DEST_BIO', 'URBAN', 10, 45],
  ['N20_SKY_WEST', 'N21_SKY_METRO', 'DRONE', 17, 35],
  ['N21_SKY_METRO', 'DEST_FAB', 'DRONE', 8, 50],
  ['DEST_BIO', 'DEST_FAB', 'URBAN', 9, 55],
];

const CORRIDORS: CorridorDef[] = RAW_CORRIDORS.map(([u, v, mode, baseCost, capacity], id) => ({
  id,
  u,
  v,
  mode,
  baseCost,
  capacity,
}));

const MODE_COLORS: Record<TransportMode, string> = {
  RIVER: '#06b6d4',
  HIGHWAY: '#3b82f6',
  RAIL: '#f59e0b',
  URBAN: '#10b981',
  DRONE: '#a855f7',
};

interface Obstacle {
  id: string;
  name: string;
  rx: number;
  ry: number;
  radius: number;
  active: boolean;
  corridorIds: number[];
}

const INITIAL_OBSTACLES: Obstacle[] = [
  {
    id: 'OBS_HWY_N',
    name: 'NORTH RING CRASH',
    rx: 0.49,
    ry: 0.09,
    radius: 36,
    active: false,
    corridorIds: [18, 20, 21],
  },
  {
    id: 'OBS_LOCKS',
    name: 'RIVERGATE LOCKOUT',
    rx: 0.45,
    ry: 0.48,
    radius: 34,
    active: false,
    corridorIds: [10, 12, 13, 14, 15],
  },
  {
    id: 'OBS_SQUALL',
    name: 'SKYWAY SQUALL',
    rx: 0.62,
    ry: 0.22,
    radius: 38,
    active: false,
    corridorIds: [38, 45],
  },
];

interface SwarmPacket {
  id: number;
  fromNode: string;
  toNode: string;
  corridorId: number;
  mode: TransportMode;
  progress: number;
  releaseDelay: number;
  assembled: boolean;
  speedJitter: number;
}

interface TransshipmentPulse {
  x: number;
  y: number;
  radius: number;
  alpha: number;
  color: string;
}

function FullscreenSwarmCockpit() {
  const [swarmSize, setSwarmSize] = useState<number>(1000);
  const [continuousFlow, setContinuousFlow] = useState<boolean>(true);
  const [activeFilter, setActiveFilter] = useState<string>('ALL');
  const [targetDestination, setTargetDestination] = useState<string>('DEST_FAB');
  const [obstacles, setObstacles] = useState<Obstacle[]>(INITIAL_OBSTACLES);
  const [assembledCount, setAssembledCount] = useState<number>(0);

  const [liveSimStats, setLiveSimStats] = useState({
    lyapunovV: 12.4,
    lyapunovDot: -0.35,
    tripped: false,
    entropy: 1.54,
    maxCorridorLoad: 28,
    localRevenueAdd: 0,
    localSettledAdd: 0,
  });

  const [telemetry, setTelemetry] = useState<any>({
    clearinghouse: {
      total_revenue_usd: 548910.85,
      settled_count: 52140,
    },
  });

  const [liveLog, setLiveLog] = useState<string>('ORCADEL: 1,000 Physical Packets Streaming via Elastic H-MFlow PDE.');

  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const packetsRef = useRef<SwarmPacket[]>([]);
  const pulsesRef = useRef<TransshipmentPulse[]>([]);
  const obstaclesRef = useRef<Obstacle[]>(INITIAL_OBSTACLES);
  const continuousRef = useRef<boolean>(true);
  const targetDestRef = useRef<string>('DEST_FAB');
  const localRevRef = useRef<number>(0);
  const localSettleRef = useRef<number>(0);

  useEffect(() => {
    obstaclesRef.current = obstacles;
  }, [obstacles]);

  useEffect(() => {
    continuousRef.current = continuousFlow;
  }, [continuousFlow]);

  useEffect(() => {
    targetDestRef.current = targetDestination;
  }, [targetDestination]);

  // Solve Eikonal Potentials Phi(u) with Elastic BPR Congestion Backpressure
  const solvePotentials = (corridorLoads: number[], destId: string): Record<string, number> => {
    const blockedSet = new Set<number>();
    obstaclesRef.current.forEach((o) => {
      if (o.active) o.corridorIds.forEach((cid) => blockedSet.add(cid));
    });

    const adj: Record<string, { to: string; cost: number }[]> = {};
    Object.keys(CITY_NODES).forEach((k) => {
      adj[k] = [];
    });

    CORRIDORS.forEach((c) => {
      const load = corridorLoads[c.id] || 0;
      const congestionMultiplier = 1.0 + 0.45 * Math.pow(load / c.capacity, 1.6);
      const obstaclePenalty = blockedSet.has(c.id) ? 9000.0 : 0.0;
      const effCost = c.baseCost * congestionMultiplier + obstaclePenalty;

      adj[c.u].push({ to: c.v, cost: effCost });
      adj[c.v].push({ to: c.u, cost: effCost });
    });

    const phi: Record<string, number> = {};
    Object.keys(CITY_NODES).forEach((k) => {
      phi[k] = Infinity;
    });
    phi[destId] = 0;

    const visited = new Set<string>();
    const nodeKeys = Object.keys(CITY_NODES);

    for (let step = 0; step < nodeKeys.length; step++) {
      let bestNode: string | null = null;
      let bestDist = Infinity;
      for (let i = 0; i < nodeKeys.length; i++) {
        const k = nodeKeys[i];
        if (!visited.has(k) && phi[k] < bestDist) {
          bestDist = phi[k];
          bestNode = k;
        }
      }
      if (!bestNode) break;
      visited.add(bestNode);

      const neighbors = adj[bestNode];
      for (let i = 0; i < neighbors.length; i++) {
        const nb = neighbors[i];
        if (bestDist + nb.cost < phi[nb.to]) {
          phi[nb.to] = bestDist + nb.cost;
        }
      }
    }

    return phi;
  };

  // Sample Next Hop via GFlowNet Boltzmann Forward Policy along -grad(Phi)
  const sampleNextCorridor = (
    currentNode: string,
    phi: Record<string, number>,
    corridorLoads: number[]
  ): { nextNode: string; corridorId: number; mode: TransportMode } | null => {
    if (currentNode === targetDestRef.current) return null;

    const blockedSet = new Set<number>();
    obstaclesRef.current.forEach((o) => {
      if (o.active) o.corridorIds.forEach((cid) => blockedSet.add(cid));
    });

    const candidates: { nextNode: string; corridorId: number; mode: TransportMode; advantage: number }[] = [];
    const currentPhi = phi[currentNode] ?? Infinity;

    for (let i = 0; i < CORRIDORS.length; i++) {
      const c = CORRIDORS[i];
      let neighbor: string | null = null;
      if (c.u === currentNode) neighbor = c.v;
      else if (c.v === currentNode) neighbor = c.u;
      if (!neighbor) continue;

      const nextPhi = phi[neighbor] ?? Infinity;
      if (nextPhi < currentPhi - 0.01) {
        const load = corridorLoads[c.id] || 0;
        const effCost =
          c.baseCost * (1.0 + 0.45 * Math.pow(load / c.capacity, 1.6)) + (blockedSet.has(c.id) ? 9000.0 : 0.0);
        const slack = Math.max(0, effCost + nextPhi - currentPhi);
        candidates.push({
          nextNode: neighbor,
          corridorId: c.id,
          mode: c.mode,
          advantage: slack,
        });
      }
    }

    if (candidates.length === 0) return null;

    const beta = 0.22;
    let weightSum = 0;
    const weights = candidates.map((cand) => {
      const w = Math.exp(-beta * Math.min(80, cand.advantage));
      weightSum += w;
      return w;
    });

    let r = Math.random() * weightSum;
    for (let i = 0; i < candidates.length; i++) {
      r -= weights[i];
      if (r <= 0) {
        return {
          nextNode: candidates[i].nextNode,
          corridorId: candidates[i].corridorId,
          mode: candidates[i].mode,
        };
      }
    }
    const last = candidates[candidates.length - 1];
    return { nextNode: last.nextNode, corridorId: last.corridorId, mode: last.mode };
  };

  const dispatchSwarm = (countOverride?: number) => {
    const N = countOverride ?? swarmSize;
    const emptyLoads = new Array(CORRIDORS.length).fill(0);
    const initialPhi = solvePotentials(emptyLoads, targetDestRef.current);

    const fresh: SwarmPacket[] = [];
    const origins = ['N01_PORT', 'N02_NORTH_PIER', 'N03_DRAY'];

    for (let i = 1; i <= N; i++) {
      const startHub = origins[i % origins.length];
      const firstHop = sampleNextCorridor(startHub, initialPhi, emptyLoads) || {
        nextNode: 'N04_RIVER_N',
        corridorId: 7,
        mode: 'RIVER' as TransportMode,
      };
      emptyLoads[firstHop.corridorId] += 0.35;

      fresh.push({
        id: i,
        fromNode: startHub,
        toNode: firstHop.nextNode,
        corridorId: firstHop.corridorId,
        mode: firstHop.mode,
        progress: 0.0,
        releaseDelay: Math.floor((i / N) * 220),
        assembled: false,
        speedJitter: 0.85 + (i % 7) * 0.05,
      });
    }

    packetsRef.current = fresh;
    setAssembledCount(0);
    setLiveLog(
      `[DISPATCH] ${N.toLocaleString()} Physical Packets streaming across 24 Hubs -> ${
        CITY_NODES[targetDestRef.current]?.name
      }.`
    );
  };

  useEffect(() => {
    dispatchSwarm(swarmSize);
  }, [swarmSize, targetDestination]);

  useEffect(() => {
    let ws: WebSocket;
    const connect = () => {
      ws = new WebSocket('ws://localhost:8000/ws/telemetry');
      ws.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data);
          setTelemetry((prev: any) => ({
            ...prev,
            ...data,
            clearinghouse: { ...prev.clearinghouse, ...(data?.clearinghouse || {}) },
          }));
        } catch {
          // ignore
        }
      };
      ws.onclose = () => {
        setTimeout(connect, 3000);
      };
    };
    connect();
    return () => {
      if (ws) ws.close();
    };
  }, []);

  const toggleObstacle = (obsId: string) => {
    setObstacles((prev) =>
      prev.map((obs) => {
        if (obs.id === obsId) {
          const nextActive = !obs.active;
          setLiveLog(
            nextActive
              ? `[LYAPUNOV TRIPWIRE] ${obs.name} Active -> Potential Phi Recomputed, Packets Diverting!`
              : `[CORRIDOR RESTORED] ${obs.name} Cleared -> Elastic H-MFlow Re-equilibrating.`
          );
          return { ...obs, active: nextActive };
        }
        return obs;
      })
    );
  };

  // ---------------------------------------------------------------------------
  // FULLSCREEN 60 FPS BATCHED CANVAS RENDER LOOP
  // ---------------------------------------------------------------------------
  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    let frameTick = 0;
    let prevLyapunovV = 10.0;
    const origins = ['N01_PORT', 'N02_NORTH_PIER', 'N03_DRAY'];

    const render = () => {
      frameTick++;
      const w = window.innerWidth;
      const h = window.innerHeight;

      if (canvas.width !== w || canvas.height !== h) {
        canvas.width = w;
        canvas.height = h;
      }

      // Background Canvas
      ctx.fillStyle = '#020617';
      ctx.fillRect(0, 0, w, h);

      // Subtle Geographic Coordinate Mesh
      ctx.strokeStyle = 'rgba(30, 41, 59, 0.28)';
      ctx.lineWidth = 1;
      ctx.beginPath();
      for (let x = 0; x < w; x += 40) {
        ctx.moveTo(x, 0);
        ctx.lineTo(x, h);
      }
      for (let y = 0; y < h; y += 40) {
        ctx.moveTo(0, y);
        ctx.lineTo(w, y);
      }
      ctx.stroke();

      // Precompute 24 Hub Pixel Coordinates
      const nodePx: Record<string, { x: number; y: number; node: CityNode }> = {};
      const nodeKeys = Object.keys(CITY_NODES);
      for (let i = 0; i < nodeKeys.length; i++) {
        const k = nodeKeys[i];
        const n = CITY_NODES[k];
        nodePx[k] = { x: w * n.rx, y: h * n.ry, node: n };
      }

      // Count live density rho_e across corridors
      const packets = packetsRef.current;
      const corridorLoads = new Array(CORRIDORS.length).fill(0);

      for (let i = 0; i < packets.length; i++) {
        const p = packets[i];
        if (!p.assembled && p.releaseDelay <= 0) {
          corridorLoads[p.corridorId]++;
        }
      }

      // Solve Eikonal Potentials
      const phi = solvePotentials(corridorLoads, targetDestRef.current);

      const blockedSet = new Set<number>();
      obstaclesRef.current.forEach((o) => {
        if (o.active) o.corridorIds.forEach((cid) => blockedSet.add(cid));
      });

      // 1. Render 48 Multi-Modal Corridors with Density Heat Glow
      for (let i = 0; i < CORRIDORS.length; i++) {
        const c = CORRIDORS[i];
        const pU = nodePx[c.u];
        const pV = nodePx[c.v];
        if (!pU || !pV) continue;

        const isBlocked = blockedSet.has(c.id);
        const load = corridorLoads[c.id];
        const loadRatio = Math.min(1.5, load / c.capacity);

        ctx.beginPath();
        ctx.moveTo(pU.x, pU.y);
        ctx.lineTo(pV.x, pV.y);

        if (isBlocked) {
          ctx.strokeStyle = 'rgba(239, 68, 68, 0.85)';
          ctx.lineWidth = 3.5;
          ctx.setLineDash([6, 6]);
        } else {
          const baseColor = MODE_COLORS[c.mode];
          const baseWidth = c.mode === 'RIVER' ? 10 : c.mode === 'HIGHWAY' ? 5 : c.mode === 'RAIL' ? 3.5 : 2.5;
          ctx.lineWidth = baseWidth + loadRatio * 5.0;
          ctx.strokeStyle = loadRatio > 0.85 ? 'rgba(251, 191, 36, 0.65)' : `${baseColor}44`;
          if (c.mode === 'RAIL') ctx.setLineDash([7, 6]);
          else if (c.mode === 'DRONE') ctx.setLineDash([4, 7]);
          else ctx.setLineDash([]);
        }
        ctx.stroke();
        ctx.setLineDash([]);
      }

      // 2. Render Active Shockwave Obstacles
      const pulseScale = 1 + 0.08 * Math.sin(frameTick * 0.12);
      obstaclesRef.current.forEach((obs) => {
        if (!obs.active) return;
        const ox = w * obs.rx;
        const oy = h * obs.ry;
        const r = obs.radius * pulseScale;

        ctx.fillStyle = 'rgba(239, 68, 68, 0.20)';
        ctx.beginPath();
        ctx.arc(ox, oy, r, 0, Math.PI * 2);
        ctx.fill();

        ctx.strokeStyle = '#ef4444';
        ctx.lineWidth = 2;
        ctx.beginPath();
        ctx.arc(ox, oy, r, 0, Math.PI * 2);
        ctx.stroke();

        ctx.fillStyle = '#fca5a5';
        ctx.font = 'bold 9px JetBrains Mono, monospace';
        ctx.fillText('SHOCKWAVE // REROUTE ACTIVE', ox - 62, oy - r - 6);
      });

      // 3. Step & Batch-Render All Packets
      const buckets: Record<TransportMode, { x: number; y: number }[]> = {
        RIVER: [],
        HIGHWAY: [],
        RAIL: [],
        URBAN: [],
        DRONE: [],
      };

      let currentAssembled = 0;

      for (let i = 0; i < packets.length; i++) {
        const pkt = packets[i];

        if (pkt.assembled) {
          if (continuousRef.current) {
            const startHub = origins[pkt.id % origins.length];
            const hop = sampleNextCorridor(startHub, phi, corridorLoads);
            if (hop) {
              pkt.fromNode = startHub;
              pkt.toNode = hop.nextNode;
              pkt.corridorId = hop.corridorId;
              pkt.mode = hop.mode;
              pkt.progress = 0;
              pkt.assembled = false;
            }
          } else {
            currentAssembled++;
            continue;
          }
        }

        if (pkt.releaseDelay > 0) {
          pkt.releaseDelay--;
          continue;
        }

        const pFrom = nodePx[pkt.fromNode];
        const pTo = nodePx[pkt.toNode];
        if (!pFrom || !pTo) continue;

        if (blockedSet.has(pkt.corridorId) && pkt.progress < 0.5) {
          const hopBack = sampleNextCorridor(pkt.fromNode, phi, corridorLoads);
          if (hopBack) {
            pkt.toNode = hopBack.nextNode;
            pkt.corridorId = hopBack.corridorId;
            pkt.mode = hopBack.mode;
            pkt.progress = 0.0;
          }
        }

        const load = corridorLoads[pkt.corridorId] || 0;
        const cap = CORRIDORS[pkt.corridorId]?.capacity || 50;
        const speedDamp = Math.max(0.45, 1.0 - 0.25 * (load / cap));
        const baseStep =
          pkt.mode === 'DRONE'
            ? 0.016
            : pkt.mode === 'HIGHWAY'
            ? 0.012
            : pkt.mode === 'RAIL'
            ? 0.010
            : pkt.mode === 'URBAN'
            ? 0.009
            : 0.007;

        pkt.progress += baseStep * pkt.speedJitter * speedDamp;

        if (pkt.progress >= 1.0) {
          localRevRef.current += 0.42;
          localSettleRef.current += 1;

          if (pkt.toNode === targetDestRef.current) {
            pkt.assembled = true;
            currentAssembled++;
            continue;
          }

          const prevMode = pkt.mode;
          const nextHop = sampleNextCorridor(pkt.toNode, phi, corridorLoads);

          if (!nextHop) {
            pkt.assembled = true;
            currentAssembled++;
            continue;
          }

          if (nextHop.mode !== prevMode && pulsesRef.current.length < 35 && i % 4 === 0) {
            pulsesRef.current.push({
              x: pTo.x,
              y: pTo.y,
              radius: 4,
              alpha: 0.9,
              color: MODE_COLORS[nextHop.mode],
            });
          }

          pkt.fromNode = pkt.toNode;
          pkt.toNode = nextHop.nextNode;
          pkt.corridorId = nextHop.corridorId;
          pkt.mode = nextHop.mode;
          pkt.progress = 0.0;
        }

        const dx = pTo.x - pFrom.x;
        const dy = pTo.y - pFrom.y;
        const len = Math.hypot(dx, dy) || 1;
        const nx = -dy / len;
        const ny = dx / len;
        const laneOffset = ((pkt.id % 5) - 2) * 1.8;

        const curX = pFrom.x + dx * pkt.progress + nx * laneOffset;
        const curY = pFrom.y + dy * pkt.progress + ny * laneOffset;

        if (activeFilter === 'ALL' || pkt.mode === activeFilter) {
          buckets[pkt.mode].push({ x: curX, y: curY });
        }
      }

      // Batch Draw Packets
      const modes: TransportMode[] = ['RIVER', 'RAIL', 'URBAN', 'HIGHWAY', 'DRONE'];
      const ptRadius = packets.length > 1200 ? 2.2 : 2.8;

      for (let m = 0; m < modes.length; m++) {
        const mode = modes[m];
        const pts = buckets[mode];
        if (pts.length === 0) continue;

        ctx.fillStyle = MODE_COLORS[mode];
        ctx.beginPath();
        for (let j = 0; j < pts.length; j++) {
          const p = pts[j];
          ctx.moveTo(p.x + ptRadius, p.y);
          ctx.arc(p.x, p.y, ptRadius, 0, Math.PI * 2);
        }
        ctx.fill();
      }

      // 4. Render Transshipment Pulse Rings
      const nextPulses: TransshipmentPulse[] = [];
      for (let i = 0; i < pulsesRef.current.length; i++) {
        const pl = pulsesRef.current[i];
        pl.radius += 0.8;
        pl.alpha -= 0.04;
        if (pl.alpha > 0.02) {
          ctx.strokeStyle = pl.color;
          ctx.globalAlpha = pl.alpha;
          ctx.lineWidth = 1.5;
          ctx.beginPath();
          ctx.arc(pl.x, pl.y, pl.radius, 0, Math.PI * 2);
          ctx.stroke();
          ctx.globalAlpha = 1.0;
          nextPulses.push(pl);
        }
      }
      pulsesRef.current = nextPulses;

      // 5. Render 24 Hub Nodes & Potential Badges
      for (let i = 0; i < nodeKeys.length; i++) {
        const key = nodeKeys[i];
        const np = nodePx[key];
        const isDest = key === targetDestRef.current;
        const isOrigin = key === 'N01_PORT' || key === 'N02_NORTH_PIER' || key === 'N03_DRAY';

        ctx.fillStyle = `${np.node.color}25`;
        ctx.beginPath();
        ctx.arc(np.x, np.y, isDest ? 22 : isOrigin ? 14 : 9, 0, Math.PI * 2);
        ctx.fill();

        ctx.strokeStyle = isDest ? '#10b981' : np.node.color;
        ctx.lineWidth = isDest ? 2.5 : 1.5;
        ctx.beginPath();
        ctx.arc(np.x, np.y, isDest ? 11 : isOrigin ? 7 : 4.5, 0, Math.PI * 2);
        ctx.stroke();

        ctx.fillStyle = isDest ? '#34d399' : '#cbd5e1';
        ctx.font = isDest ? 'bold 11px JetBrains Mono, monospace' : '9px JetBrains Mono, monospace';
        const phiVal = Number.isFinite(phi[key]) ? Math.round(phi[key]) : 999;
        const label = isDest ? `${np.node.name} [DESTINATION]` : `${np.node.name} [Φ=${phiVal}]`;
        ctx.fillText(label, np.x - 26, np.y - (isDest ? 15 : 10));
      }

      // 6. Periodic State Sync (every 12 frames)
      if (frameTick % 12 === 0) {
        let lyapunovSum = 0;
        let maxLoad = 0;
        for (let i = 0; i < CORRIDORS.length; i++) {
          const overload = Math.max(0, corridorLoads[i] - CORRIDORS[i].capacity * 0.7);
          lyapunovSum += 0.5 * overload * overload;
          if (corridorLoads[i] > maxLoad) maxLoad = corridorLoads[i];
        }

        const vDot = (lyapunovSum - prevLyapunovV) / 0.2;
        prevLyapunovV = lyapunovSum;
        const anyObs = obstaclesRef.current.some((o) => o.active);

        setAssembledCount(currentAssembled);
        setLiveSimStats({
          lyapunovV: Number(lyapunovSum.toFixed(1)),
          lyapunovDot: Number(vDot.toFixed(2)),
          tripped: anyObs || vDot > 25,
          entropy: 1.54,
          maxCorridorLoad: maxLoad,
          localRevenueAdd: Number(localRevRef.current.toFixed(2)),
          localSettledAdd: localSettleRef.current,
        });
      }

      requestAnimationFrame(render);
    };

    const animId = requestAnimationFrame(render);
    return () => cancelAnimationFrame(animId);
  }, [activeFilter]);

  const displayedRevenue = (telemetry.clearinghouse?.total_revenue_usd || 548910.85) + liveSimStats.localRevenueAdd;

  return (
    <div className="relative w-screen h-screen overflow-hidden bg-slate-950 font-sans text-slate-100">
      {/* 100% FULLSCREEN CANVAS (ZERO SIDE PANELS) */}
      <canvas ref={canvasRef} className="absolute inset-0 w-full h-full block" />

      {/* MINIMAL FLOATING TOP COCKPIT CONTROLS */}
      <header className="absolute top-4 left-4 right-4 h-14 glass-panel rounded-2xl px-5 flex items-center justify-between border border-slate-700/60 z-30 shadow-2xl">
        <div className="flex items-center space-x-3">
          <div className="flex items-center justify-center w-9 h-9 rounded-xl bg-cyan-500/10 border border-cyan-400/30 text-cyan-400">
            <Network className="w-5 h-5 animate-pulse" />
          </div>
          <div>
            <div className="flex items-center space-x-2">
              <span className="text-sm font-extrabold tracking-tight text-white">ORCADEL SWARM OS</span>
              <span className="px-2 py-0.5 text-[10px] font-bold rounded bg-cyan-500/20 text-cyan-300 border border-cyan-500/40 font-mono">
                {swarmSize.toLocaleString()} PACKETS • 24 HUBS
              </span>
            </div>
          </div>
        </div>

        {/* Dynamic Shockwave Triggers */}
        <div className="flex items-center space-x-2 font-mono text-xs">
          <span className="text-slate-400 text-[10px] uppercase font-bold">SHOCKWAVES:</span>
          {obstacles.map((obs) => (
            <button
              key={obs.id}
              onClick={() => toggleObstacle(obs.id)}
              className={`px-3 py-1.5 rounded-xl border text-[11px] font-bold flex items-center space-x-1.5 transition-all shadow-lg ${
                obs.active
                  ? 'bg-red-500/30 border-red-500 text-red-300 animate-pulse'
                  : 'bg-slate-900/80 border-slate-700 text-slate-300 hover:text-white hover:border-slate-500'
              }`}
            >
              <Flame className="w-3 h-3" />
              <span>{obs.name}</span>
            </button>
          ))}
        </div>

        {/* Swarm Controls & Mode Filters */}
        <div className="flex items-center space-x-2 font-mono text-xs">
          {/* Destination Switcher */}
          <div className="flex items-center bg-slate-900/90 p-1 rounded-xl border border-slate-800">
            <span className="text-slate-400 px-2 text-[10px] font-bold">DEST:</span>
            <button
              onClick={() => setTargetDestination('DEST_FAB')}
              className={`px-2.5 py-1 rounded-lg text-[10px] font-bold transition-all ${
                targetDestination === 'DEST_FAB' ? 'bg-emerald-500 text-slate-950' : 'text-slate-400 hover:text-white'
              }`}
            >
              HYPER-FAB
            </button>
            <button
              onClick={() => setTargetDestination('DEST_BIO')}
              className={`px-2.5 py-1 rounded-lg text-[10px] font-bold transition-all ${
                targetDestination === 'DEST_BIO' ? 'bg-emerald-500 text-slate-950' : 'text-slate-400 hover:text-white'
              }`}
            >
              BIO-PARK
            </button>
          </div>

          {/* Scale Buttons */}
          <div className="flex items-center bg-slate-900/90 p-1 rounded-xl border border-slate-800">
            {[500, 1000, 2500].map((sz) => (
              <button
                key={sz}
                onClick={() => setSwarmSize(sz)}
                className={`px-2 py-1 rounded-lg text-[10px] font-bold transition-all ${
                  swarmSize === sz ? 'bg-cyan-500 text-slate-950 font-black' : 'text-slate-400 hover:text-white'
                }`}
              >
                {sz}
              </button>
            ))}
          </div>

          {/* Surge Button */}
          <button
            onClick={() => dispatchSwarm()}
            className="flex items-center space-x-1.5 px-3.5 py-1.5 rounded-xl bg-gradient-to-r from-emerald-500 to-cyan-500 text-slate-950 font-black text-xs hover:brightness-110 shadow-lg shadow-emerald-500/20 active:scale-95 transition-all"
          >
            <Play className="w-3.5 h-3.5 fill-current" />
            <span>SURGE</span>
          </button>
        </div>
      </header>

      {/* MINIMAL FLOATING BOTTOM STATUS HUD */}
      <footer className="absolute bottom-4 left-4 right-4 h-12 glass-panel rounded-2xl px-5 flex items-center justify-between font-mono text-xs z-30 border border-slate-700/60 shadow-2xl">
        <div className="flex items-center space-x-3 overflow-hidden">
          <div className="w-2 h-2 rounded-full bg-emerald-400 animate-ping" />
          <span className="text-slate-400 font-bold whitespace-nowrap text-[11px]">KERNEL:</span>
          <span className="text-cyan-300 truncate text-[11px]">{liveLog}</span>
        </div>

        <div className="flex items-center space-x-5 text-slate-400 text-[11px] whitespace-nowrap">
          <span>
            REVENUE (1.5% TOLL):{' '}
            <b className="text-emerald-400">
              ${displayedRevenue.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}
            </b>
          </span>
          <span>
            PEAK LOAD: <b className="text-amber-400">{liveSimStats.maxCorridorLoad} pkts/edge</b>
          </span>
          <span>
            DWELL: <b className="text-cyan-400">0.0 MIN</b>
          </span>
          <span>
            LYAPUNOV:{' '}
            <b className={liveSimStats.tripped ? 'text-red-400 font-black animate-pulse' : 'text-emerald-400 font-bold'}>
              {liveSimStats.tripped ? 'SHOCKWAVE REROUTE' : 'STABLE EQUILIBRIUM'}
            </b>
          </span>
        </div>
      </footer>
    </div>
  );
}

export default function App() {
  return (
    <ErrorBoundary>
      <FullscreenSwarmCockpit />
    </ErrorBoundary>
  );
}