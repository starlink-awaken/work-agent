-- LocalBrain Ops Engine v0.1 Schema
-- 用于持久化监控数据、资产信息和历史趋势

-- 节点档案表 (Nodes Registry)
CREATE TABLE IF NOT EXISTS nodes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ip TEXT UNIQUE NOT NULL,
    hostname TEXT,
    type TEXT CHECK(type IN ('host', 'vm', 'bot', 'infra')),
    name TEXT,
    role TEXT DEFAULT 'idle', -- idle/pending/task_assigned
    os_version TEXT,
    kernel TEXT,
    cpu_cores INTEGER,
    memory_gb REAL,
    disk_total_gb REAL,
    machine_id TEXT,
    first_seen TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_heartbeat TIMESTAMP,
    is_active BOOLEAN DEFAULT 1,   -- 是否纳管（静态档案）
    is_online BOOLEAN DEFAULT 0    -- 最近一次健康检查的在线结果（动态状态）
);

-- 指标历史表 (Metrics History)
-- 存储时间序列数据，用于 SwiftBar 绘制折线图
CREATE TABLE IF NOT EXISTS metrics_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    node_ip TEXT REFERENCES nodes(ip),
    metric_name TEXT NOT NULL,
    value REAL NOT NULL,
    raw_json TEXT -- 原始采集数据快照
);

-- 索引优化 (显式创建以兼容 SQLite)
CREATE INDEX IF NOT EXISTS idx_metrics_timestamp ON metrics_history(timestamp);
CREATE INDEX IF NOT EXISTS idx_metrics_node_metric ON metrics_history(node_ip, metric_name);

-- 告警日志表 (Alerts Log)
CREATE TABLE IF NOT EXISTS alerts_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    node_ip TEXT REFERENCES nodes(ip),
    severity TEXT CHECK(severity IN ('info', 'warning', 'critical')),
    alert_type TEXT, -- network_loss, disk_high, service_down, backup_stale
    message TEXT NOT NULL,
    is_acknowledged BOOLEAN DEFAULT 0,
    ack_by TEXT,
    FOREIGN KEY (node_ip) REFERENCES nodes(ip)
);

-- 任务分发记录表 (Jobs Dispatched)
CREATE TABLE IF NOT EXISTS job_dispatches (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    job_source TEXT, -- daily_jobs/shell/remote
    target_node_ip TEXT,
    cmd_executed TEXT,
    status TEXT CHECK(status IN ('queued', 'running', 'success', 'failed', 'timeout')),
    output_snippet TEXT,
    duration_sec INTEGER
);

-- 权限映射表 (IAM Lite)
CREATE TABLE IF NOT EXISTS access_mappings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    node_ip TEXT UNIQUE REFERENCES nodes(ip),
    ssh_user TEXT DEFAULT 'root',
    key_path TEXT,
    role TEXT,
    notes TEXT
);

-- 初始化数据插入示例
INSERT OR IGNORE INTO nodes (ip, hostname, type, name, role, os_version, kernel, cpu_cores, memory_gb) VALUES
('192.168.77.10', 'exec-host-01', 'host', 'UM870-PVE', 'pending', 'Debian/Linux', '7.0.2-6-pve', 4, 32),
('192.168.77.11', 'vm-code-01', 'vm', 'vm-code-01', 'pending', 'Debian 13', '6.12.111+deb13-amd64', 6, 12),
('192.168.77.12', 'vm-browser-01', 'vm', 'vm-browser-01', 'pending', 'Debian 13', '6.12.111+deb13-amd64', 4, 8);
