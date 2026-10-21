#!/usr/bin/env bash
# ==============================================================================
# LocalBrain - PBS (Proxmox Backup Server) Deployment Script
# Target: bot-05 (192.168.77.25)
# Track 1: Storage & Disaster Recovery Sentinel (Agent Alpha / Operations Squad)
# ==============================================================================
set -euo pipefail

echo "=========================================================="
echo " [PBS Deployment] Setting up Proxmox Backup Server on bot-05 "
echo "=========================================================="

# 1. Check root
if [ "$(id -u)" -ne 0 ]; then
  echo "[ERROR] This script must be run as root!"
  exit 1
fi

# 2. Install Docker CE if missing
if ! command -v docker >/dev/null 2>&1; then
  echo "[INFO] Installing Docker CE dependencies on Debian 13..."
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
  apt-get install -y -qq docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
  systemctl enable --now docker
  echo "[INFO] Docker installed successfully."
fi

# 3. Create persistent PBS directories on /dev/sda2
PBS_DATA_DIR="/var/lib/proxmox-backup"
PBS_BACKUP_STORE="/var/lib/proxmox-backup/datastore1"
mkdir -p "${PBS_DATA_DIR}"
mkdir -p "${PBS_BACKUP_STORE}"

# 4. Pull and Start PBS Docker Container
CONTAINER_NAME="proxmox-backup-server"
echo "[INFO] Starting Proxmox Backup Server container..."

if docker ps -a --format '{{.Names}}' | grep -q "^${CONTAINER_NAME}$"; then
  echo "[INFO] Stopping and removing existing PBS container..."
  docker stop "${CONTAINER_NAME}" || true
  docker rm "${CONTAINER_NAME}" || true
fi

docker run -d \
  --name "${CONTAINER_NAME}" \
  --restart always \
  --net host \
  -v "${PBS_DATA_DIR}/etc:/etc/proxmox-backup" \
  -v "${PBS_DATA_DIR}/logs:/var/log/proxmox-backup" \
  -v "${PBS_BACKUP_STORE}:/backups" \
  ayufan/proxmox-backup-server:latest

echo "[INFO] Waiting 5 seconds for PBS to initialize..."
sleep 5

# 5. Extract TLS Fingerprint
echo "[INFO] Fetching PBS TLS certificate fingerprint..."
FINGERPRINT=$(openssl s_client -connect 127.0.0.1:8007 </dev/null 2>/dev/null | openssl x509 -fingerprint -sha256 -noout 2>/dev/null | cut -d '=' -f 2 || echo "PENDING_FIRST_BOOT")

echo "=========================================================="
echo " [SUCCESS] Proxmox Backup Server is running on bot-05!"
echo "   - Web UI: https://192.168.77.25:8007"
echo "   - Datastore Path: ${PBS_BACKUP_STORE}"
echo "   - SHA256 Fingerprint: ${FINGERPRINT}"
echo ""
echo " To attach to UM870 (PVE), run on UM870:"
echo "   pvesm add pbs bot-05-pbs \\"
echo "     --server 192.168.77.25 \\"
echo "     --datastore datastore1 \\"
echo "     --username root@pam \\"
echo "     --fingerprint \"${FINGERPRINT}\""
echo "=========================================================="
