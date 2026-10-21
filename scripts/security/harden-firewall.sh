#!/usr/bin/env bash
# ==============================================================================
# LocalBrain - UFW Firewall Hardening Baseline
# Target: UM870 (77.10) & bot-01~05 (77.21~.25)
# Track 4: Security & Review Guardian (Agent Delta / Architecture Review Squad)
# ==============================================================================
set -euo pipefail

echo "=========================================================="
echo " [Firewall Baseline] Hardening UFW Rules on $(hostname) "
echo "=========================================================="

if [ "$(id -u)" -ne 0 ]; then
  echo "[ERROR] This script must be run as root!"
  exit 1
fi

# 1. Install UFW if missing
if ! command -v ufw >/dev/null 2>&1; then
  echo "[INFO] Installing ufw..."
  apt-get update -qq && apt-get install -y -qq ufw
fi

# 2. Reset and set defaults
echo "[INFO] Setting default policies (Deny Incoming / Allow Outgoing)..."
ufw --force reset
ufw default deny incoming
ufw default allow outgoing
# 关键：UM870 上 vmbr0 桥接的 VM 流量走宿主 FORWARD 链，
# 默认 deny routed 会直接切断所有 VM 网络，必须放行
ufw default allow routed

# 3. Allow Unit LAN Subnet (192.168.77.0/24)
echo "[INFO] Authorizing local experimental subnet (192.168.77.0/24)..."
ufw allow from 192.168.77.0/24 to any port 22 proto tcp comment 'SSH Admin'
ufw allow from 192.168.77.0/24 to any port 8006 proto tcp comment 'Proxmox Web UI'
ufw allow from 192.168.77.0/24 to any port 8080 proto tcp comment 'lb-task Worker API'
ufw allow from 192.168.77.0/24 to any port 8007 proto tcp comment 'Proxmox Backup Server'
ufw allow from 192.168.77.0/24 to any port 9100 proto tcp comment 'Node Exporter'
ufw allow from 192.168.77.0/24 to any port 2049 comment 'NFS Storage'

# 4. Enable UFW
echo "[INFO] Activating firewall..."
ufw --force enable
ufw status verbose

echo "=========================================================="
echo " [SUCCESS] Firewall hardened successfully on $(hostname)!"
echo "=========================================================="
