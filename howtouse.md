# How to Run Orcadel Physical Internet Engine

## Option 1: Single-Command Launcher (Recommended)
```bash
cd ~/Projects/rovect_swarm_os
./launch_all.sh
```
Then open `http://localhost:8000` in your browser.

## Option 2: Manual Launch
```bash
cd ~/Projects/rovect_swarm_os
source venv/bin/activate
python3 -c "from orcadel_sumo.network import build_sumo_network_files; build_sumo_network_files('orcadel_sumo')"
python3 -m uvicorn server:app --host 0.0.0.0 --port 8000 --reload
```
Then open `http://localhost:8000` in your browser.
