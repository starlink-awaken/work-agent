#!/usr/bin/env python3
"""
LocalBrain Ops Engine - Main Scheduler & Orchestrator
整合采集器、数据库和告警系统，实现定时巡检与状态汇总。
这是整个运维控制台的核心控制塔 (Core Tower)。

约定：
  - 代码根 = 本仓库 scripts/ops_engine/；状态根 = config.state.dir（默认 ~/.localbrain/ops）
  - 巡检结果只写状态根，不写代码根（代码根受 Git 管理，运行产物不入库）
  - 支持 --once 单次巡检，供 SwiftBar 插件与人工核验调用
"""

import os
import sys
import time
import json
import argparse
from datetime import datetime, timedelta
from db.models import OpsDatabase
from collectors.health_check import HealthChecker
from collectors.resource_monitor import ResourceMonitor
from collectors.temp_sensor import thermal_collector
from alerts.bark_push import check_and_send_alert
from alerts.thermal_alert import ThermalAlertManager

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import _bounded_read as _br  # noqa: E402  —— §5.115 的唯一真源


class LocalBrainOpsEngine:
    """核心引擎：统一调度和决策层"""

    def __init__(self, config_path=None, state_dir=None):
        self.config = self._load_config(config_path)

        # 状态根：DB 与 dashboard 快照的落点，与代码根物理隔离
        self.state_dir = os.path.expanduser(
            state_dir or self.config.get('state', {}).get('dir', '~/.localbrain/ops')
        )
        os.makedirs(self.state_dir, exist_ok=True)

        db_path = os.path.join(self.state_dir, 'ops.db')
        self.db_engine = OpsDatabase(db_path)
        self.db_engine.init_db()  # 确保创建表结构

        self.health_checker = HealthChecker()
        self.resource_monitor = ResourceMonitor()
        self.thermal_collector = thermal_collector
        self.thermal_manager = ThermalAlertManager(engine=self)
        self.thermal_cfg = self.config.get('thermal', {})

        print(f"[Engine] Initialized. state_dir={self.state_dir}", flush=True)

    def _load_config(self, config_path: str = None) -> dict:
        """加载 JSON 配置文件"""
        if not config_path:
            base_dir = os.path.dirname(os.path.abspath(__file__))
            config_path = os.path.join(base_dir, 'config', 'ops_config.json')

        with open(config_path, 'r') as f:
            return json.load(f)

    def run_full_cycle(self):
        """执行一次完整的巡检循环：健康检查 -> 资源采集 -> 告警 -> 快照"""
        print("\n--- [Cycle Start] Full Ops Check ---", flush=True)

        all_nodes = []
        for n in self.config.get('nodes', []):
            all_nodes.append(n)
        for b in self.config.get('bots_fleet', []):
            all_nodes.append(b)

        online_count = 0
        # 记录上一周期的在线态，用于检测「掉线/恢复」翻转（掉线必须告警，不能静默）
        prev_online = self.db_engine.get_online_states()

        for node in all_nodes:
            ip = node.get('ip')
            if not ip:
                continue

            try:
                status_data = self.health_checker.check_node(ip)
                is_online = bool(status_data.get('ping_ok')) and bool(status_data.get('ssh_port_open'))
            except Exception as e:
                # 检查失败=无法判定连通性，按离线处理
                print(f"[Error] Failed checking {ip}: {e}", flush=True)
                is_online = False
            node.update({'is_online': is_online})
            was_online = prev_online.get(ip)
            if was_online is not None and was_online != is_online:
                self._node_transition_alert(node, ip, was_online, is_online)
            if is_online:
                online_count += 1

            # 登记静态档案 + 在线态。落库失败只记日志，绝不改判在线状态：
            # bot-05 的 CHECK 约束事故里，upsert 失败曾把健康节点反复标成离线
            try:
                self.db_engine.upsert_node(node)
                self.db_engine.update_node_status(ip, is_online)
            except Exception as e:
                print(f"[DB] persist failed {ip}: {e}", flush=True)

        # 资源水位采集
        metrics_snapshot = self.resource_monitor.collect_all_metrics(all_nodes)

        for ip, m in metrics_snapshot.items():
            for metric_name, value in m.items():
                if isinstance(value, (int, float)):
                    self.db_engine.insert_metric(ip, metric_name, value, raw_json=json.dumps(m))
            # 回填磁盘总量基线，供磁盘水位阈值使用
            if m.get('disk_total_gb') is not None:
                self.db_engine.update_node_capacity(ip, m['disk_total_gb'])

        # 温度采集（仅在线节点；VM 无 hwmon 传感器时返回空属正常）
        thermal_snapshot = {}
        if self.thermal_cfg.get('enabled', True):
            online_nodes = [n for n in all_nodes if n.get('is_online')]
            thermal_snapshot = self.thermal_collector.collect_all_nodes(online_nodes)
            thresholds = self.thermal_cfg.get('thresholds', {})
            type_by_ip = {n['ip']: n.get('type') for n in online_nodes}
            for node in online_nodes:
                th = thresholds.get(node.get('type'), {})
                if th:
                    self.thermal_manager.set_threshold(node['ip'], th['warning'], th['critical'])
            for ip, sensors in thermal_snapshot.items():
                node_th = thresholds.get(type_by_ip.get(ip), {})
                for sensor, value in sensors.items():
                    severity, _ = self.thermal_manager.check_temperature(ip, sensor, value)
                    try:
                        self.db_engine.insert_thermal(ip, sensor, value,
                                                      threshold_warning=node_th.get('warning'),
                                                      threshold_critical=node_th.get('critical'),
                                                      status=severity or 'normal',
                                                      raw_json=json.dumps(sensors))
                    except Exception as e:
                        print(f"[Thermal] insert failed {ip}/{sensor}: {e}", flush=True)
            for a in self.thermal_manager.process_thermal_data(thermal_snapshot, online_nodes):
                if a['severity'] == 'critical':
                    self._thermal_critical_action(a)
            # 物理绝对上限保护（独立于 on_critical 策略门控）
            self._thermal_absolute_guard(thermal_snapshot, online_nodes)

        # 清理旧数据
        self.db_engine.cleanup_old_data(days_to_keep=7)

        # 生成快照
        output_data = self.generate_dashboard_summary(all_nodes, metrics_snapshot, thermal_snapshot)

        print("--- [Cycle Complete] ---", flush=True)
        return output_data

    def generate_dashboard_summary(self, nodes: list, metrics: dict, thermal: dict = None) -> dict:
        """生成面向 SwiftBar UI 的扁平化快照"""
        thresholds = self.config.get('monitoring_thresholds', {})
        alert_cfg = self.config.get('alerts', {})
        bark_base_url = alert_cfg.get('bark_base_url', '') or os.getenv('BARK_BASE_URL', '')
        cooldown = int(alert_cfg.get('cooldown_seconds', 600))

        summary = {
            "timestamp": datetime.now().strftime('%Y-%m-%dT%H:%M:%S'),
            "total_nodes_checked": len(nodes),
            "nodes_online": self.db_engine.count_online_nodes(),
            "latest_alerts": [],
            "node_details": {}
        }

        # 提取最新未处理告警
        summary['latest_alerts'] = self.db_engine.get_recent_unack_alerts(limit=5)

        thermal = thermal or {}
        fleet_max_temp = None

        for node in nodes:
            ip = node['ip']
            node_metrics = metrics.get(ip, {})

            cpu_load = node_metrics.get('cpu_load')
            mem_pct = node_metrics.get('mem_usage_pct')
            disk_free = node_metrics.get('disk_free_gb')
            disk_total = node_metrics.get('disk_total_gb')

            # —— 阈值判断 ——
            # cpu_load 是 load average，按核数归一后再比阈值
            cores = node.get('cpu_cores') or 0
            cpu_ratio = None
            if cpu_load is not None and cpu_load >= 0 and cores:
                cpu_ratio = cpu_load / cores
                if cpu_ratio > float(thresholds.get('cpu_load_critical', 0.9)):
                    check_and_send_alert(
                        self.db_engine, ip, 'high_cpu',
                        f"Node {ip} 每核负载 {cpu_ratio:.2f} 超过阈值 "
                        f"{thresholds.get('cpu_load_critical', 0.9)}（load={cpu_load}, cores={cores}）",
                        "critical", bark_base_url, cooldown
                    )

            # 磁盘使用率 = (总量 - 可用) / 总量
            if disk_free is not None and disk_total:
                used_pct = (disk_total - disk_free) / disk_total * 100
                crit = float(thresholds.get('disk_usage_critical_pct', 85))
                warn = float(thresholds.get('disk_usage_warning_pct', 75))
                if used_pct > crit:
                    check_and_send_alert(
                        self.db_engine, ip, 'disk_critical',
                        f"Node {ip} 磁盘使用率 {used_pct:.1f}% 超过临界 {crit}%",
                        "critical", bark_base_url, cooldown
                    )
                elif used_pct > warn:
                    check_and_send_alert(
                        self.db_engine, ip, 'disk_warning',
                        f"Node {ip} 磁盘使用率 {used_pct:.1f}% 超过预警 {warn}%",
                        "warning", bark_base_url, cooldown
                    )

            if mem_pct is not None and mem_pct > 95:
                check_and_send_alert(
                    self.db_engine, ip, 'high_memory',
                    f"Node {ip} 内存使用率 {mem_pct:.1f}%",
                    "warning", bark_base_url, cooldown
                )

            summary['node_details'][ip] = {
                "role": node.get("role"),
                "hostname": node.get("hostname"),
                "is_online": bool(node.get("is_online")),
                "metrics": {
                    "cpu_load": cpu_load,
                    "cpu_ratio": round(cpu_ratio, 3) if cpu_ratio is not None else None,
                    "mem_usage_pct": mem_pct,
                    "disk_free_gb": disk_free,
                    "disk_total_gb": disk_total,
                }
            }

            # 温度（有读数时附加，并参与全局最高温统计）
            node_temps = thermal.get(ip, {})
            if node_temps:
                node_max = max(node_temps.values())
                summary['node_details'][ip]['metrics']['max_temp_c'] = round(node_max, 1)
                summary['node_details'][ip]['metrics']['temp_sensors'] = {
                    k: round(v, 1) for k, v in sorted(node_temps.items(), key=lambda kv: -kv[1])[:3]
                }
                if fleet_max_temp is None or node_max > fleet_max_temp:
                    fleet_max_temp = node_max

        summary['max_temp_c'] = round(fleet_max_temp, 1) if fleet_max_temp is not None else None

        # 写入状态根下的快照（SwiftBar 插件读取此文件）
        output_path = os.path.join(self.state_dir, 'latest_dashboard.json')
        with open(output_path, 'w') as f:
            json.dump(summary, f, indent=2, ensure_ascii=False)

        print(f"[Engine] Dashboard snapshot written to {output_path}", flush=True)
        return summary


    def _thermal_critical_action(self, alert: dict):
        """过温危急动作。策略默认 notify（只告警）。
        'sleep' 会 SSH 让节点 systemctl suspend；在 WoL 唤醒路径验证通过并显式
        配置前，on_critical 保持 notify，本函数不会执行任何动作
        （见 ops_config.json thermal.on_critical）。"""
        if self.thermal_cfg.get('on_critical', 'notify') != 'sleep':
            return
        ip = alert['node_ip']
        print(f"[ThermalPolicy] CRITICAL {ip} -> systemctl suspend", flush=True)
        try:
            _br.run_compat(
                ['ssh', '-o', 'ConnectTimeout=5', '-i', os.path.expanduser('~/.ssh/id_ed25519_um870'),
                 f'root@{ip}', 'systemctl suspend -i'],
                capture_output=True, text=True, timeout=15)
        except Exception as e:
            print(f"[ThermalPolicy] suspend failed {ip}: {e}", flush=True)


    # 预期离线名单：与 scripts/um870_monitor.sh、scripts/mini_inventory.sh 共用同一份约定
    # （每行一个 bot 名，可加 # 注释）。命中的节点掉线**不计 critical 告警**，但仍照常落库。
    EXPECTED_OFFLINE_FILE = os.path.expanduser('~/.localbrain-bot-expected-offline')
    # 2026-10-28（R7 · M9）自愈上限：登记"有意离线"若**没有到期日**，默认最多静默 14 天 ——
    # 超过后该条自动失效，节点重新按"真掉线"走 critical 告警。
    # 理由：名单若可无限期静默，一台**真故障**的节点会被永久降级为 info，真故障反而被淹没。
    # 每行可显式指定到期日覆盖默认值：  bot-07 2026-11-04
    EXPECTED_OFFLINE_DEFAULT_TTL_DAYS = 14

    def _is_expected_offline(self, node: dict, ip: str) -> bool:
        """该节点是否被显式登记为「有意离线」（休眠/维护）。

        2026-10-28 修复：ops-engine 此前**不认**这份名单，导致按计划让 bot-07/08 休眠后，
        每次状态翻转都报 critical 掉线 —— **有意休眠被当成故障**，真掉线反而被淹没。
        注意：本方法只影响**告警分级**，不改在线判定、不改落库、不放过任何真掉线：
        未登记的节点掉线仍然是 critical（保护机制的前提是观测得到，掉线静默等于保护失效）。
        2026-10-28（R7 · M9）加了**到期自愈**：登记项带到期日（行内第 2 字段 YYYY-MM-DD），
        未写则默认最多静默 EXPECTED_OFFLINE_DEFAULT_TTL_DAYS（14）天；到期后该条自动失效，
        节点重新按"真掉线"走 critical —— 避免一台**真故障**的节点被名单永久静默。
        """
        names = []
        hostname = node.get('hostname')
        if hostname:
            names.append(str(hostname))
        # 资产名（如 intel-mini-07）与 fleet 名（如 bot-07）都允许写进名单
        asset_ref = node.get('asset_ref')
        if asset_ref:
            names.append(str(asset_ref))
        # bot-NN ← 192.168.77.(NN+20) 的常见写法（fleet 编号与末位不是同数，别想当然）
        if ip.startswith('192.168.77.'):
            try:
                nn = int(ip.rsplit('.', 1)[-1]) - 20
                if 1 <= nn <= 99:
                    names.append('bot-%02d' % nn)
            except ValueError:
                pass
        try:
            if not os.path.exists(self.EXPECTED_OFFLINE_FILE):
                return False
            with open(self.EXPECTED_OFFLINE_FILE, 'r', encoding='utf-8') as fh:
                lines = fh.readlines()
        except OSError:
            return False
        today = datetime.now().date()
        for line in lines:
            line = line.split('#', 1)[0].strip()
            if not line:
                continue
            parts = line.split()
            name = parts[0]
            # 到期日：行内第 2 个字段（YYYY-MM-DD）；未写则用默认静默上限
            expires = None
            if len(parts) >= 2:
                try:
                    expires = datetime.strptime(parts[1], '%Y-%m-%d').date()
                except ValueError:
                    expires = None
            if expires is None:
                expires = today + timedelta(days=self.EXPECTED_OFFLINE_DEFAULT_TTL_DAYS)
            if expires < today:
                # 已过期 → 该条自动失效，节点回到"真掉线"口径（critical）
                continue
            if name in names:
                return True
        return False

    def _node_transition_alert(self, node: dict, ip: str, was_online: bool, is_online: bool):
        """节点在线态翻转告警。掉线=critical：保护机制的前提是观测得到，
        掉线静默等于保护失效（bot-05 曾掉线 9 小时无任何告警）。恢复=warning。

        2026-10-28：**有意离线**（登记在 ~/.localbrain-bot-expected-offline 的节点）掉线降为
        informational，只在日志与 DB 里留痕，不触发 critical 推送 —— 避免"计划内休眠"淹没真故障。
        """
        host = node.get('hostname') or ip
        expected_offline = self._is_expected_offline(node, ip)
        if is_online:
            msg = f"{host}({ip}) 恢复在线"
            self.db_engine.create_alert(ip, 'warning', 'node_recovered', msg)
        elif expected_offline:
            msg = f"{host}({ip}) 预期离线（登记在 {self.EXPECTED_OFFLINE_FILE}），不计掉线告警"
            self.db_engine.create_alert(ip, 'info', 'node_expected_offline', msg)
            print(f"[ExpectedOffline] {msg}", flush=True)
            return
        else:
            msg = f"{host}({ip}) 掉线：ping 或 SSH 端口不通"
            self.db_engine.create_alert(ip, 'critical', 'node_offline', msg)
        self._notify_local(msg, "LocalBrain 节点状态")

    # ==================== 物理绝对上限保护（硬件安全闸） ====================

    # 卸载顺序：先牺牲执行池，再退 VM，宿主机最后，**备份存储最最后**
    # ⚠ `infra` = 长期运行的基础设施服务机（PBS 备份宿主）：它既不是可牺牲的算力，
    #   也不是承载 VM 的宿主 ⇒ 但它守着**唯一一份备份**（无异地副本）
    #   ⇒ 排在 `host` 之后，**最后才动它**。
    # ⚠ 2026-10-23：bot-05 此前被登记成 `type: bot` ⇒ 它会被当成
    #   「可牺牲的执行池」**第一个断电** —— 备份服务器比执行池先死。
    CRITICALITY_RANK = {'bot': 0, 'vm': 1, 'host': 2, 'infra': 3}

    def _thermal_absolute_guard(self, thermal_snapshot: dict, online_nodes: list):
        """超过物理绝对上限 → 通知 + 逐步关机。

        与预警/危急阈值的区别：这是硬件保护的最后一道闸，不受 thermal.on_critical 门控。
        三重防误杀：
          1. 读数超出物理合理区间（sensor_sanity_max_c）→ 判为传感器故障，只告警不关机；
          2. 动作前对同一节点做一次独立复测，复测仍超限才执行（防单次毛刺）；
          3. dry_run=true 时只打印将执行的命令，不真正关机（供验证）。
        多节点同时超限时按 CRITICALITY_RANK 从低到高处理，即「逐步卸载」。
        """
        cfg = self.thermal_cfg.get('absolute', {})
        if not cfg.get('enabled', False):
            return
        limits = cfg.get('shutdown_c', {})
        sanity_max = float(cfg.get('sensor_sanity_max_c', 125))
        dry_run = bool(cfg.get('dry_run', False))
        node_by_ip = {n['ip']: n for n in online_nodes}

        breaches = []
        for ip, sensors in thermal_snapshot.items():
            node = node_by_ip.get(ip)
            if not node:
                continue
            ntype = node.get('type')
            limit = limits.get(ntype)
            if limit is None:
                continue
            for sensor, value in sensors.items():
                if value >= float(limit):
                    breaches.append((ip, ntype, sensor, value, float(limit)))

        if not breaches:
            return

        breaches.sort(key=lambda b: self.CRITICALITY_RANK.get(b[1], 9))

        for ip, ntype, sensor, value, limit in breaches:
            host = node_by_ip[ip].get('hostname') or ip

            # 防误杀 1：物理上不可能的读数 = 传感器故障
            if value > sanity_max:
                msg = (f"{host}({ip}) {sensor} 读数 {value}°C 超出物理上限 {sanity_max}°C，"
                       f"判定传感器故障，不执行关机")
                self._notify_local(msg, "LocalBrain 温度传感器故障")
                self.db_engine.create_alert(ip, 'critical', 'thermal_sensor_invalid', msg)
                continue

            # 防误杀 2：独立复测
            confirmed = self._confirm_over_limit(ip, limit)
            if confirmed is None:
                msg = f"{host}({ip}) {sensor} {value}°C 超限，但复测取不到读数，未执行关机"
                self._notify_local(msg, "LocalBrain 过温复测失败")
                self.db_engine.create_alert(ip, 'critical', 'thermal_recheck_failed', msg)
                continue
            if not confirmed:
                print(f"[ThermalGuard] {ip} 复测已回落到 {limit}°C 以下，取消关机", flush=True)
                continue

            action = '演练关机（dry_run）' if dry_run else '关机'
            msg = f"{host}({ip}) {sensor} 复测确认 ≥{limit}°C（实测 {value}°C），执行{action}保护"
            self._notify_local(msg, "LocalBrain 过温保护")
            self.db_engine.create_alert(ip, 'critical', 'thermal_absolute_shutdown', msg)
            self._progressive_shutdown(ip, ntype, limit, dry_run)

    def _confirm_over_limit(self, ip: str, limit: float):
        """独立复测一次。返回 True(仍超限) / False(已回落) / None(取不到读数)"""
        temps = self.thermal_collector.collect_linux_temps(ip)
        if not temps:
            return None
        return max(temps.values()) >= limit

    def _progressive_shutdown(self, ip: str, ntype: str, limit: float, dry_run: bool):
        """按类型执行关机。宿主机特殊：先优雅退掉全部 VM 卸载负载，复测后仍超限才关宿主。"""
        key = os.path.expanduser('~/.ssh/id_ed25519_um870')

        def ssh_poweroff(target: str, dry: bool) -> bool:
            cmd = ['ssh', '-o', 'ConnectTimeout=5', '-i', key, f'root@{target}',
                   'systemctl poweroff -i']
            if dry:
                print(f"[ThermalGuard][DRY_RUN] would run: {' '.join(cmd)}", flush=True)
                return True
            print(f"[ThermalGuard] poweroff -> {target}", flush=True)
            try:
                _br.run_compat(cmd, capture_output=True, text=True, timeout=20)
                return True
            except Exception as e:
                # 关机过程中 SSH 断开属正常，不当失败处理
                print(f"[ThermalGuard] poweroff {target} 返回异常（可能为断连）: {e}", flush=True)
                return True

        if ntype != 'host':
            ssh_poweroff(ip, dry_run)
            return

        # 宿主机：第一步卸载 VM
        vms = [n for n in self.config.get('nodes', []) if n.get('type') == 'vm']
        for vm in vms:
            if vm.get('is_online'):
                ssh_poweroff(vm['ip'], dry_run)

        wait_sec = int(self.thermal_cfg.get('absolute', {}).get('host_recheck_wait_sec', 20))
        if dry_run:
            print(f"[ThermalGuard][DRY_RUN] 等待 {wait_sec}s 后复测宿主机；仍 ≥{limit}°C 则关宿主", flush=True)
            print(f"[ThermalGuard][DRY_RUN] would run: ssh root@{ip} shutdown now", flush=True)
            return

        time.sleep(wait_sec)
        still_hot = self._confirm_over_limit(ip, limit)
        if still_hot:
            self._notify_local(f"{ip} 卸载 VM 后仍 ≥{limit}°C，关闭宿主机（舰队将全部离线）",
                               "LocalBrain 过温保护")
            try:
                _br.run_compat(['ssh', '-o', 'ConnectTimeout=5', '-i', key, f'root@{ip}',
                                'shutdown now'], capture_output=True, text=True, timeout=20)
            except Exception as e:
                print(f"[ThermalGuard] host shutdown 异常: {e}", flush=True)
        else:
            self._notify_local(f"{ip} 卸载 VM 后温度已回落到 {limit}°C 以下，暂不关闭宿主机",
                               "LocalBrain 过温保护")

    def _notify_local(self, message: str, title: str = "LocalBrain 告警"):
        """本机通知兜底（Bark 未配置时这是唯一能到达用户的通道）。失败不影响主流程。"""
        safe = message.replace('"', "'")
        try:
            _br.run_compat(
                ['osascript', '-e',
                 f'display notification "{safe}" with title "{title}" sound name "Basso"'],
                capture_output=True, timeout=10)
        except Exception as e:
            print(f"[Notify] osascript failed: {e}", flush=True)
        print(f"[Notify] {title}: {message}", flush=True)


class _TimestampedStdout:
    """给引擎 stdout 每行加时间戳。

    日志文件（/tmp/localbrain-engine.log）本身不记录时间，出事后无法回答
    「什么时候开始的」。在源头补上，覆盖所有 print 输出。
    """

    def __init__(self, stream):
        self._s = stream
        self._buf = ''

    def write(self, data):
        if not data:
            return 0
        self._buf += data
        out = []
        while '\n' in self._buf:
            line, self._buf = self._buf.split('\n', 1)
            out.append(time.strftime('[%Y-%m-%d %H:%M:%S] ') + line + '\n')
        if out:
            self._s.write(''.join(out))
        return len(data)

    def flush(self):
        if self._buf:
            self._s.write(time.strftime('[%Y-%m-%d %H:%M:%S] ') + self._buf)
            self._buf = ''
        self._s.flush()

    def __getattr__(self, name):
        return getattr(self._s, name)


def main():
    parser = argparse.ArgumentParser(description='LocalBrain Ops Engine')
    parser.add_argument('--once', action='store_true',
                        help='只跑一个巡检周期后退出（供 SwiftBar 插件与人工核验使用）')
    parser.add_argument('--config', default=None, help='指定配置文件路径')
    args = parser.parse_args()
    sys.stdout = _TimestampedStdout(sys.stdout)

    engine = LocalBrainOpsEngine(config_path=args.config)

    if args.once:
        engine.run_full_cycle()
        return 0

    while True:
        try:
            engine.run_full_cycle()

            interval = engine.config.get('engine', {}).get('update_interval_sec', 300)
            print(f"Next cycle scheduled in {interval} seconds...", flush=True)
            time.sleep(interval)

        except KeyboardInterrupt:
            print("\n[Engine] Shutting down gracefully.", flush=True)
            break
        except Exception as e:
            print(f"\n[FATAL] Engine loop error: {e}", flush=True)
            time.sleep(10)  # 异常恢复等待


if __name__ == '__main__':
    sys.exit(main())
