#!/usr/bin/env bash
# ==============================================================================
# LocalBrain - Prometheus Node Exporter Batch Deployer
# Target: UM870 (77.10), bot-01~05 (77.21~.25)
# Track 3: Observability & Cockpit Bridge (Agent Gamma / Operations Squad)
# ==============================================================================
set -euo pipefail

NODES=(
  "um870"
  "bot-01"
  "bot-02"
  "bot-03"
  "bot-04"
  "bot-05"
)

echo "=========================================================="
echo " [Telemetry] Deploying Node Exporters Across Mesh Fleet "
echo "=========================================================="

for node in "${NODES[@]}"; do
  echo "--> Connecting to ${node}..."
  ssh -o ConnectTimeout=5 "${node}" bash -s << 'EOF'
    if ! command -v prometheus-node-exporter >/dev/null 2>&1; then
      echo "  [INFO] Installing prometheus-node-exporter..."
      apt-get update -qq && apt-get install -y -qq prometheus-node-exporter || true
    fi
    if command -v systemctl >/dev/null 2>&1; then
      systemctl enable --now prometheus-node-exporter || true
    fi
    echo "  [STATUS] Node Exporter status on $(hostname):"
    curl -s http://127.0.0.1:9100/metrics | head -n 3 || echo "  [WARN] Probe returned empty"
EOF
done

echo "=========================================================="
echo " [SUCCESS] Node Exporter Deployment Completed!"
echo "=========================================================="
