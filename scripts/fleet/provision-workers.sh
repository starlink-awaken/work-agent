#!/usr/bin/env bash
# ==============================================================================
# LocalBrain - Worker Fleet Node Provisioning Script
# Target: bot-01, bot-02, bot-03, bot-04 (192.168.77.21 ~ .24)
# Track 2: Worker Fleet & Protocol Orchestrator (Agent Beta / Delivery Squad)
# ==============================================================================
set -euo pipefail

echo "=========================================================="
echo " [Fleet Provisioning] Configuring Worker Node: $(hostname) "
echo "=========================================================="

if [ "$(id -u)" -ne 0 ]; then
  echo "[ERROR] This script must be run as root!"
  exit 1
fi

# 1. Install Docker CE if missing
if ! command -v docker >/dev/null 2>&1; then
  echo "[INFO] Installing Docker CE and container dependencies..."
  apt-get update -qq
  apt-get install -y -qq ca-certificates curl gnupg lsb-release

  install -m 0755 -d /etc/apt/keyrings
  if [ ! -f /etc/apt/keyrings/docker.gpg ]; then
    curl -fsSL https://download.docker.com/linux/debian/gpg | gpg --dearmor -o /etc/apt/keyrings/docker.gpg
    chmod a+r /etc/apt/keyrings/docker.gpg
  fi

  echo \
    "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] https://download.docker.com/linux/debian \
    $(lsb_release -cs) stable" | tee /etc/apt/sources.list.d/docker.list > /dev/null

  apt-get update -qq
  apt-get install -y -qq docker-ce docker-ce-cli containerd.io docker-compose-plugin
  systemctl enable --now docker
  echo "[INFO] Docker installed and started."
fi

# 2. Install NFS Client and Mount Tier 0 NVMe Scratch Buffer
echo "[INFO] Setting up NFS Client and mounting Tier 0 buffer..."
apt-get install -y -qq nfs-common

SCRATCH_MOUNT="/mnt/scratch"
mkdir -p "${SCRATCH_MOUNT}"

UM870_NFS_EXPORT="192.168.77.10:/mnt/vm-fast/scratch"
FSTAB_LINE="${UM870_NFS_EXPORT} ${SCRATCH_MOUNT} nfs _netdev,soft,timeo=100,rsize=1048576,wsize=1048576 0 0"

if ! grep -qF "${SCRATCH_MOUNT}" /etc/fstab; then
  echo "[INFO] Adding NFS mount to /etc/fstab..."
  echo "${FSTAB_LINE}" >> /etc/fstab
fi

# Attempt mount (do not block if UM870 NFS is not yet ready)
mount "${SCRATCH_MOUNT}" || echo "[WARN] NFS mount failed or UM870 export not yet active. Skipping immediate mount."

# 3. Deploy lb-worker Daemon
echo "[INFO] Deploying lb-task/0.1 worker daemon to /opt/lb-worker..."

# 前置检查：部署物必须先从 MBP 仓库侧推送到节点（本脚本是节点侧 payload）
for f in /tmp/app.py /tmp/worker.service; do
  if [ ! -f "${f}" ]; then
    echo "[ERROR] Missing staged file ${f} — aborting before any partial deploy."
    echo "        在 MBP 仓库根先执行（以 bot-01 为例）："
    echo "          scp services/lb-worker/app.py         root@bot-01:/tmp/app.py"
    echo "          scp services/lb-worker/worker.service root@bot-01:/tmp/worker.service"
    exit 1
  fi
done

mkdir -p /opt/lb-worker

# The app.py will be placed in /opt/lb-worker/app.py
if [ -f "/tmp/app.py" ]; then
  cp "/tmp/app.py" /opt/lb-worker/app.py
  chmod +x /opt/lb-worker/app.py
fi

if [ -f "/tmp/worker.service" ]; then
  cp "/tmp/worker.service" /etc/systemd/system/worker.service
  systemctl daemon-reload
  systemctl enable --now worker.service
  echo "[INFO] lb-worker service enabled and started."
fi

# 4. Verify Local Health
sleep 2
if curl -s http://127.0.0.1:8080/health >/dev/null 2>&1; then
    echo "[SUCCESS] Worker API probe passed: http://127.0.0.1:8080/health"
    curl -s http://127.0.0.1:8080/health
    echo ""
    echo "=========================================================="
    echo " [SUCCESS] Fleet node $(hostname) provisioned successfully!"
    echo "=========================================================="
else
    echo "[ERROR] Worker daemon not responding on :8080 — provisioning INCOMPLETE."
    exit 1
fi
