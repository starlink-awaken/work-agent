-- LocalBrain Ops Engine - Temperature Monitoring Schema
-- 新增硬件温度监控相关表结构

-- 节点温度历史表 (Node Thermal History)
CREATE TABLE IF NOT EXISTS thermal_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    node_ip TEXT REFERENCES nodes(ip),
    sensor_name TEXT NOT NULL,       -- e.g., "cpu_core_0", "gpu_temp", "ambient_air"
    temperature_c REAL NOT NULL,     -- 摄氏度
    threshold_warning REAL,          -- 警告阈值
    threshold_critical REAL,         -- 危急阈值
    status TEXT CHECK(status IN ('normal', 'warning', 'critical')),
    raw_data TEXT                   -- 原始采集数据快照
);
-- SQLite 不支持在 CREATE TABLE 内声明 INDEX，必须单独建
CREATE INDEX IF NOT EXISTS idx_thermal_timestamp ON thermal_history (timestamp);
CREATE INDEX IF NOT EXISTS idx_thermal_node_sensor ON thermal_history (node_ip, sensor_name);

-- 热力学告警日志表 (Thermal Alert Log)
CREATE TABLE IF NOT EXISTS thermal_alert_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    node_ip TEXT REFERENCES nodes(ip),
    severity TEXT CHECK(severity IN ('info', 'warning', 'critical')),
    alert_type TEXT DEFAULT 'thermal_high_temp',
    sensor_name TEXT,
    temperature_c REAL,
    message TEXT NOT NULL,
    acknowledged BOOLEAN DEFAULT 0,
    FOREIGN KEY (node_ip) REFERENCES nodes(ip)
);

-- 设备散热策略配置表 (Cooling Strategy Config)
CREATE TABLE IF NOT EXISTS cooling_config (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    node_ip TEXT UNIQUE REFERENCES nodes(ip),
    warning_temp REAL NOT NULL DEFAULT 80.0,  -- 默认警告阈值 °C
    critical_temp REAL NOT NULL DEFAULT 90.0,  -- 默认危急阈值 °C
    fan_speed_pct REAL,                      -- 风扇转速百分比 (可选)
    throttle_enabled BOOLEAN DEFAULT 1,      -- 是否启用降频保护
    last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    notes TEXT
);

-- 初始化示例: 为不同节点类型设置合理的散热阈值
INSERT OR IGNORE INTO cooling_config (node_ip, warning_temp, critical_temp, notes) VALUES
('192.168.77.10', 85.0, 95.0, 'PVE Host Server'),
('192.168.77.11', 80.0, 90.0, 'VM Code Sandbox'),
('192.168.77.12', 80.0, 90.0, 'VM Browser Automation'),
('192.168.77.21', 75.0, 85.0, 'Bot-01 Mini Cluster'),
('192.168.77.22', 75.0, 85.0, 'Bot-02 Mini Cluster'),
('192.168.77.23', 75.0, 85.0, 'Bot-03 Mini Cluster'),
('192.168.77.24', 75.0, 85.0, 'Bot-04 Mini Cluster'),
('192.168.77.25', 75.0, 85.0, 'Bot-05 Mini Cluster');
