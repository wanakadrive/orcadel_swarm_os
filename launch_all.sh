#!/usr/bin/env bash
# ==============================================================================
# ORCADEL: AUTONOMOUS PHYSICAL INTERNET // CESIUM & SUMO LAUNCHER
# ==============================================================================

set -e

ORCADEL_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ORCADEL_ROOT"

echo "======================================================================"
echo "    ORCADEL AUTONOMOUS LOGISTICS ORCHESTRATION NETWORK                "
echo "    3D Geospatial Engine (CesiumJS) & Local Offline Satellite Cache   "
echo "======================================================================"

if [ -d "venv" ]; then
    source venv/bin/activate
elif [ -d "$HOME/Projects/rovect_swarm_os/venv" ]; then
    source "$HOME/Projects/rovect_swarm_os/venv/bin/activate"
fi

export PYTHONPATH="$ORCADEL_ROOT:${PYTHONPATH:-}"

cleanup() {
    echo ""
    echo "[LAUNCHER] Shutting down Orcadel Engine..."
    kill $(jobs -p) 2>/dev/null || true
    exit 0
}
trap cleanup EXIT INT TERM

# 1. Pre-download local satellite map tiles if not already cached
if [ ! -f "$ORCADEL_ROOT/web/tiles/0/0/0.jpg" ]; then
    echo "[LAUNCHER] Pre-downloading local satellite tiles for guaranteed offline rendering..."
    python3 "$ORCADEL_ROOT/download_tiles.py"
else
    echo "[LAUNCHER] Local satellite map cache verified."
fi

# 2. Generate SUMO Network Geometry
echo "[LAUNCHER] Compiling multi-modal network geometry (Jebel Ali -> Riyadh)..."
python3 -c "from orcadel_sumo.network import build_sumo_network_files; build_sumo_network_files('orcadel_sumo')"

# 3. Start Unified Server
echo "[LAUNCHER] Starting Orcadel Engine on http://localhost:8000..."
python3 -m uvicorn server:app --host 0.0.0.0 --port 8000 &
SERVER_PID=$!

for i in {1..20}; do
    if python3 -c "import socket; s=socket.socket(); s.settimeout(0.2); s.connect(('127.0.0.1', 8000)); s.close()" 2>/dev/null; then
        echo "[LAUNCHER] Server active on port 8000!"
        break
    fi
    sleep 0.5
done

# 4. Open Browser
if which xdg-open > /dev/null; then
    xdg-open "http://localhost:8000" &
elif which open > /dev/null; then
    open "http://localhost:8000" &
fi

echo "======================================================================"
echo "    ORCADEL 3D DIGITAL TWIN ACTIVE: http://localhost:8000             "
echo "    Press [Ctrl+C] to stop simulation.                                "
echo "======================================================================"

wait $SERVER_PID