#!/bin/bash
# local_ci_mirror.sh —— **本地镜像 CI**：把 `.github/workflows/project-check.yml` 的命令在本机跑一遍
#
# ⚠⚠⚥⚠▣ **⚠ 为什么需要它**（⚠ **2026-11-08 实测**）：
#   ⚠ **CI 的绿 ≠ 本地 pytest 的绿**（⚠ **两个方向都会骗人**）：
#   ⚠ ① **本地绿、CI 红**：⚠ CI 里有 **9 个脚本步骤**（⚠ `plan_coverage_probe` 之类）
#      ⚠ **不在 `unittest discover` 里** ⇒ ⇒ **只跑 pytest 会漏掉它们**
#      （⚠ **实测：本地 pytest 4245 全绿 ＋ CI 红** ⇒ ⇒ **就是那条漏掉的脚本**）
#   ⚠ ② **CI 绿、本地红**：⚠ 有些探针在 CI 上**读不到本机配置** ⇒ ⇒ 报 `UNDECIDED` ⇒ 绿
#      （⚠ `model_gateway_probe` 就是这样 ⇒ ⚠ **CI 那一步的绿没有信息量**）
#
# ⚠⚠⚥ **⚠ 本脚本【不改任何东西】**：⚠ 只跑只读/离线体检 ⇒ ⇒ **不写仓库、不碰机器状态**
#
# 用法:
#   bash scripts/local_ci_mirror.sh            # 跑全部
#   bash scripts/local_ci_mirror.sh --tests    # 只跑测试面
#   bash scripts/local_ci_mirror.sh --scripts  # 只跑脚本面
set -u

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT" || exit 1

RUN_TESTS=1
RUN_SCRIPTS=1
case "${1:-}" in
  --tests)   RUN_SCRIPTS=0 ;;
  --scripts) RUN_TESTS=0 ;;
esac

pass=0
fail=0
known_divergence=0
failed_names=()

run_step() {
  # ⚠ $1 = 名字 · $2 = 命令
  local name="$1"; shift
  printf '\n=== %s ===\n' "$name"
  if "$@"; then
    printf '✅ %s\n' "$name"
    pass=$((pass + 1))
  else
    printf '❌ %s (rc=%s)\n' "$name" "$?"
    fail=$((fail + 1))
    failed_names+=("$name")
  fi
}

# ⚠⚠⚥ **⚠ 已知差异（⚠ 本机与 CI 不等价）**：⚠ 这一步在 CI 上恒绿（⚠ ubuntu 上没有本机
#   omlxc 配置 ⇒ 读不到 ⇒ 报 `UNDECIDED` ⇒ 不判红）⇒ ⇒ **它的绿没有信息量**
#   ⇒ ⇒ **本机跑它红了 ⇒ 大概率是【既有的真漂移】，不是刚改坏的** ⇒ ⇒ 单独报，不混进总数
run_known_divergence() {
  local name="$1"; shift
  printf '\n=== %s (已知本机/CI 差异) ===\n' "$name"
  if "$@"; then
    printf '✅ %s\n' "$name"
    pass=$((pass + 1))
  else
    printf '⚠️  %s 本机红 —— ⚠ CI 上这一步恒绿（读不到本机配置 ⇒ UNDECIDED）\n' "$name"
    printf '   ⇒ 若是【既有的真漂移】⇒ 修它；若是【本轮改坏的】⇒ 那是真问题\n'
    known_divergence=$((known_divergence + 1))
  fi
}

if [ "$RUN_TESTS" = 1 ]; then
  # ⚠ `-B` 必带（⚠ 不落字节码 ⇒ 与 CI 同口径）
  run_step "测试面: unittest discover" \
    python3 -B -m unittest discover -s tests -p "test_*.py"
fi

if [ "$RUN_SCRIPTS" = 1 ]; then
  run_step "脚本面: project_check" \
    python3 scripts/project_check.py
  run_step "脚本面: declaration_drift_sweep" \
    python3 scripts/declaration_drift_sweep.py --list
  run_known_divergence "脚本面: model_gateway_probe (⚠ 本机/CI 已知差异)" \
    python3 scripts/model_gateway_probe.py --mode offline --fail-on-config-drift
  run_step "脚本面: compute_capability_probe" \
    python3 scripts/compute_capability_probe.py --omostation-dir /nonexistent --local-ops-dir /nonexistent --omlxcd-config /nonexistent --fail-on-registry-drift
  run_step "脚本面: goal_vision_probe" \
    python3 scripts/goal_vision_probe.py --workspace /nonexistent --fail-on-vision-drift --fail-on-ledger-drift --fail-on-meter-drift --fail-on-claim-drift
  run_step "脚本面: plan_coverage_probe" \
    python3 scripts/plan_coverage_probe.py --fail-on-plan-drift
  run_step "脚本面: bot_dispatch_probe" \
    python3 scripts/bot_dispatch_probe.py --mode offline --fail-on-registry-drift
  run_step "脚本面: suite_denominator_audit" \
    python3 -B scripts/suite_denominator_audit.py
  run_step "脚本面: fleet_observe" \
    python3 scripts/fleet_observe.py
fi

printf '\n──────── 本地镜像 CI 汇总 ────────\n'
printf '通过 %s · 失败 %s · 已知本机/CI 差异 %s\n' "$pass" "$fail" "$known_divergence"
if [ "$fail" -gt 0 ]; then
  printf '失败项: %s\n' "${failed_names[*]}"
  exit 1
fi
printf '✅ 与 CI 同口径的面全绿\n'
exit 0
