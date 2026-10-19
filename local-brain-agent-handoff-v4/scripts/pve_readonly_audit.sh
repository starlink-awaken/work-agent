#!/usr/bin/env bash
# PVE read-only inventory. Run only on an authorized PVE host as an allowed user.
set -u
section(){ printf '\n===== %s =====\n' "$1"; }
run(){ printf '$'; printf ' %q' "$@"; printf '\n'; "$@" || printf '[WARN] command failed: %s\n' "$1"; }
section 'date and host'; run date -Is; run hostname -f
section 'pve'; run pveversion
section 'existing workloads'; run qm list; run pct list
section 'storages'; run pvesm status
section 'block devices'; run lsblk -o NAME,SIZE,MODEL,FSTYPE,MOUNTPOINTS
section 'lvm'; run pvs; run vgs; run lvs -a -o vg_name,lv_name,lv_size,segtype,data_percent,metadata_percent
section 'mount verification'; run findmnt /mnt/pve/backup-staging
section 'storage config'; run cat /etc/pve/storage.cfg
section 'network'; run ip -br addr; run ip route
section 'wireless PCI device'; run lspci -nn -d 14c3:7902
printf '\n[NOTE] Read-only audit finished. Scrub any identifiers before sharing.\n'
