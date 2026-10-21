#!/usr/bin/env bash
# ==============================================================================
# LocalBrain - Tiered Storage Setup Script (UM870 Host)
# Track 1: Storage & Disaster Recovery Sentinel (Agent Alpha / Operations Squad)
# Target: UM870 (192.168.77.10)
# ==============================================================================
set -euo pipefail

echo "=========================================================="
echo " [Tiered Storage Setup] Initializing UM870 Storage Layers "
echo "=========================================================="

# 1. Verify running on UM870
HOSTNAME=$(hostname)
echo "[INFO] Running on host: ${HOSTNAME}"

# 2. Check 2TB Lexar NVMe (vm-fast thinpool)
echo "[INFO] Inspecting NVMe Storage Pools..."
lvs vm-fast || {
  echo "[ERROR] LVM volume group 'vm-fast' not found!"
  exit 1
}

# 3. Create Tier 0 Scratch & Hot Cache Directories on NVMe
# We create an ext4/xfs storage volume or local directory on vm-fast for scratch
SCRATCH_DIR="/mnt/vm-fast/scratch"
HOT_MODELS_DIR="/mnt/vm-fast/hot-models"

echo "[INFO] Creating Tier 0 High-IOPS scratch directory: ${SCRATCH_DIR}..."
mkdir -p "${SCRATCH_DIR}"
mkdir -p "${HOT_MODELS_DIR}"
# worker 经 NFS 以 root 写入（no_root_squash），755 已够；777 会放大误写面
chmod 755 "${SCRATCH_DIR}"
chmod 755 "${HOT_MODELS_DIR}"

# 4. Install & Configure NFS Server for Local LAN (192.168.77.0/24)
echo "[INFO] Ensuring NFS Kernel Server is installed..."
if ! command -v exportfs >/dev/null 2>&1; then
  apt-get update -qq
  apt-get install -y -qq nfs-kernel-server
fi

EXPORTS_FILE="/etc/exports"
NFS_LINE_SCRATCH="${SCRATCH_DIR} 192.168.77.0/24(rw,sync,no_subtree_check,no_root_squash)"

if ! grep -qF "${SCRATCH_DIR}" "${EXPORTS_FILE}" 2>/dev/null; then
  echo "[INFO] Adding ${SCRATCH_DIR} to ${EXPORTS_FILE}..."
  echo "${NFS_LINE_SCRATCH}" >> "${EXPORTS_FILE}"
else
  echo "[INFO] ${SCRATCH_DIR} already present in ${EXPORTS_FILE}."
fi

echo "[INFO] Reloading NFS export table..."
exportfs -ra
systemctl restart nfs-kernel-server
exportfs -v

# 5. Generate Standalone 2x14TB ZFS Mirror Bootstrap Script
ZFS_BOOTSTRAP_SCRIPT="/root/setup-zfs-mirror-pool.sh"
echo "[INFO] Generating automated ZFS Mirror bootstrap script at ${ZFS_BOOTSTRAP_SCRIPT}..."

cat << 'EOF' > "${ZFS_BOOTSTRAP_SCRIPT}"
#!/usr/bin/env bash
# ==============================================================================
# LocalBrain - Automated 2x14TB ZFS Mirror Pool Creation
# Run this script immediately after plugging in the 2x 14TB external drives.
# ==============================================================================
set -euo pipefail

POOL_NAME="tank-mirror"
echo "[ZFS] Scanning for 2x 14TB (approx 12-14 TiB) disks..."
lsblk -o NAME,SIZE,TYPE,MODEL,SERIAL

echo ""
echo "Please provide the two disk identifiers (e.g., /dev/sdb and /dev/sdc, or disk-by-id):"
read -rp "Enter Disk 1: " DISK1
read -rp "Enter Disk 2: " DISK2

if [ ! -b "${DISK1}" ] || [ ! -b "${DISK2}" ]; then
  echo "[ERROR] Invalid block device path!"
  exit 1
fi

echo "[ZFS] Creating ZFS Mirror pool '${POOL_NAME}' with ${DISK1} and ${DISK2}..."
zpool create -f -o ashift=12 \
  -O compression=lz4 \
  -O atime=off \
  -O xattr=sa \
  -O acltype=posixacl \
  "${POOL_NAME}" mirror "${DISK1}" "${DISK2}"

echo "[ZFS] Creating Sub-datasets with tuned recordsize..."
# 注意：models 5T + lake 8T = 13T，已超过 2x14TB 镜像池实际可用（约 12.7TiB）。
# quota 总和超过池容量时 lake 的配额形同虚设（archive 未限量会先挤占）。
# 插盘后先看 zpool list 的 FREE，再按实际容量调整下面两个 quota。
# models: 1M recordsize for large sequential reads (GGUF / Safetensors)
zfs create -o recordsize=1M -o quota=5T "${POOL_NAME}/models"
# lake: 128k recordsize with lz4 for raw web corpus
zfs create -o recordsize=128k -o quota=8T "${POOL_NAME}/lake"
# archive: 128k recordsize with zstd for cold backup
zfs create -o recordsize=128k -o compression=zstd "${POOL_NAME}/archive"

# Set permissions（远端 root 经 NFS 直写，755 足够；777 徒增误写面）
chmod 755 "/${POOL_NAME}/lake"
chmod 755 "/${POOL_NAME}/models"

# Configure NFS exports for 2x14TB ZFS Datasets
cat << EXPORTS >> /etc/exports
/${POOL_NAME}/lake 192.168.77.0/24(rw,sync,no_subtree_check,no_root_squash)
/${POOL_NAME}/models 192.168.77.0/24(ro,sync,no_subtree_check,no_root_squash)
EXPORTS

exportfs -ra
echo "[ZFS] Setup complete! Current pool status:"
zpool status "${POOL_NAME}"
zfs list -r "${POOL_NAME}"
EOF

chmod +x "${ZFS_BOOTSTRAP_SCRIPT}"

echo "=========================================================="
echo " [SUCCESS] Tiered Storage Initialized on UM870!"
echo "   - Tier 0 Buffer: ${SCRATCH_DIR} (Exported via NFS)"
echo "   - 2x14TB Script: ${ZFS_BOOTSTRAP_SCRIPT} (Ready for plugin)"
echo "=========================================================="
