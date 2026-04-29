import sqlite3
import json
import os
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
from contextlib import contextmanager
from config import Config


class DataStorage:
    """能耗数据存储模块
    
    使用SQLite数据库存储能耗数据，支持数据的保存、查询和管理。
    """
    
    def __init__(self, db_path: str = None):
        """
        初始化数据存储
        
        Args:
            db_path: 数据库文件路径，默认为配置文件中的路径
        """
        self.db_path = db_path or Config.SQLITE_DATABASE_PATH
        self._ensure_database_directory()
        self._initialize_database()
    
    def _ensure_database_directory(self):
        """确保数据库目录存在"""
        db_dir = os.path.dirname(self.db_path)
        if db_dir and not os.path.exists(db_dir):
            os.makedirs(db_dir, exist_ok=True)
    
    @contextmanager
    def _get_connection(self):
        """获取数据库连接的上下文管理器"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
        finally:
            conn.close()
    
    def _initialize_database(self):
        """初始化数据库表"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            # 设备信息表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS devices (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    type TEXT NOT NULL,
                    location TEXT,
                    base_power REAL,
                    status TEXT DEFAULT 'active',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # 能耗数据表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS energy_data (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    device_id TEXT NOT NULL,
                    timestamp TIMESTAMP NOT NULL,
                    power REAL NOT NULL,
                    base_power REAL,
                    efficiency REAL,
                    daily_factor REAL,
                    weekly_factor REAL,
                    seasonal_factor REAL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (device_id) REFERENCES devices (id)
                )
            ''')
            
            # 汇总数据表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS summary_data (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TIMESTAMP NOT NULL,
                    total_power REAL NOT NULL,
                    device_count INTEGER,
                    devices_data TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # 预测结果表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS predictions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    model_type TEXT NOT NULL,
                    prediction_time TIMESTAMP NOT NULL,
                    predicted_timestamp TIMESTAMP NOT NULL,
                    predicted_value REAL NOT NULL,
                    lower_bound REAL,
                    upper_bound REAL,
                    confidence REAL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # 报警记录表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS alerts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    alert_type TEXT NOT NULL,
                    severity TEXT NOT NULL,
                    message TEXT NOT NULL,
                    device_id TEXT,
                    threshold_value REAL,
                    actual_value REAL,
                    timestamp TIMESTAMP NOT NULL,
                    is_active INTEGER DEFAULT 1,
                    acknowledged_at TIMESTAMP,
                    acknowledged_by TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # 策略建议表
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS strategies (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    strategy_type TEXT NOT NULL,
                    priority TEXT NOT NULL,
                    title TEXT NOT NULL,
                    description TEXT,
                    expected_saving REAL,
                    device_ids TEXT,
                    parameters TEXT,
                    is_implemented INTEGER DEFAULT 0,
                    implemented_at TIMESTAMP,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # 创建索引以提高查询性能
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_energy_data_timestamp ON energy_data(timestamp)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_energy_data_device_id ON energy_data(device_id)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_summary_data_timestamp ON summary_data(timestamp)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_alerts_timestamp ON alerts(timestamp)')
            cursor.execute('CREATE INDEX IF NOT EXISTS idx_predictions_timestamp ON predictions(predicted_timestamp)')
            
            conn.commit()
            
            # 初始化设备数据
            self._initialize_devices()
    
    def _initialize_devices(self):
        """初始化模拟设备数据"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            # 检查是否已有设备数据
            cursor.execute('SELECT COUNT(*) FROM devices')
            count = cursor.fetchone()[0]
            
            if count == 0:
                # 插入模拟设备数据
                for device in Config.SIMULATED_DEVICES:
                    cursor.execute('''
                        INSERT OR IGNORE INTO devices (id, name, type, location, base_power, status)
                        VALUES (?, ?, ?, ?, ?, ?)
                    ''', (
                        device['id'],
                        device['name'],
                        device['type'],
                        device['location'],
                        device['base_power'],
                        device.get('status', 'active')
                    ))
                
                conn.commit()
    
    def save_energy_data(self, data: Dict[str, Any]) -> bool:
        """
        保存能耗数据
        
        Args:
            data: 能耗数据字典
            
        Returns:
            是否保存成功
        """
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                
                cursor.execute('''
                    INSERT INTO energy_data 
                    (device_id, timestamp, power, base_power, efficiency, 
                     daily_factor, weekly_factor, seasonal_factor)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    data['device_id'],
                    data['timestamp'],
                    data['power'],
                    data.get('base_power'),
                    data.get('efficiency'),
                    data.get('daily_factor'),
                    data.get('weekly_factor'),
                    data.get('seasonal_factor')
                ))
                
                conn.commit()
                return True
        except Exception as e:
            print(f"保存能耗数据错误: {e}")
            return False
    
    def save_summary_data(self, summary: Dict[str, Any]) -> bool:
        """
        保存汇总数据
        
        Args:
            summary: 汇总数据字典
            
        Returns:
            是否保存成功
        """
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                
                # 将设备数据转换为JSON存储
                devices_json = json.dumps(summary.get('devices', []), ensure_ascii=False)
                
                cursor.execute('''
                    INSERT INTO summary_data (timestamp, total_power, device_count, devices_data)
                    VALUES (?, ?, ?, ?)
                ''', (
                    summary['timestamp'],
                    summary['total_power'],
                    summary['device_count'],
                    devices_json
                ))
                
                conn.commit()
                return True
        except Exception as e:
            print(f"保存汇总数据错误: {e}")
            return False
    
    def save_prediction(self, prediction: Dict[str, Any]) -> bool:
        """
        保存预测结果
        
        Args:
            prediction: 预测结果字典
            
        Returns:
            是否保存成功
        """
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                
                cursor.execute('''
                    INSERT INTO predictions 
                    (model_type, prediction_time, predicted_timestamp, predicted_value, 
                     lower_bound, upper_bound, confidence)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                ''', (
                    prediction.get('model_type'),
                    prediction.get('prediction_time'),
                    prediction.get('predicted_timestamp'),
                    prediction.get('predicted_value'),
                    prediction.get('lower_bound'),
                    prediction.get('upper_bound'),
                    prediction.get('confidence')
                ))
                
                conn.commit()
                return True
        except Exception as e:
            print(f"保存预测结果错误: {e}")
            return False
    
    def save_alert(self, alert: Dict[str, Any]) -> bool:
        """
        保存报警记录
        
        Args:
            alert: 报警记录字典
            
        Returns:
            是否保存成功
        """
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                
                cursor.execute('''
                    INSERT INTO alerts 
                    (alert_type, severity, message, device_id, threshold_value, 
                     actual_value, timestamp, is_active)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    alert.get('alert_type', 'threshold'),
                    alert.get('severity', 'warning'),
                    alert.get('message'),
                    alert.get('device_id'),
                    alert.get('threshold_value'),
                    alert.get('actual_value'),
                    alert.get('timestamp'),
                    alert.get('is_active', 1)
                ))
                
                conn.commit()
                return True
        except Exception as e:
            print(f"保存报警记录错误: {e}")
            return False
    
    def save_strategy(self, strategy: Dict[str, Any]) -> bool:
        """
        保存策略建议
        
        Args:
            strategy: 策略建议字典
            
        Returns:
            是否保存成功
        """
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                
                # 将设备ID列表和参数转换为JSON
                device_ids_json = json.dumps(strategy.get('device_ids', []), ensure_ascii=False)
                parameters_json = json.dumps(strategy.get('parameters', {}), ensure_ascii=False)
                
                cursor.execute('''
                    INSERT INTO strategies 
                    (strategy_type, priority, title, description, expected_saving, 
                     device_ids, parameters)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                ''', (
                    strategy.get('strategy_type'),
                    strategy.get('priority'),
                    strategy.get('title'),
                    strategy.get('description'),
                    strategy.get('expected_saving'),
                    device_ids_json,
                    parameters_json
                ))
                
                conn.commit()
                return True
        except Exception as e:
            print(f"保存策略建议错误: {e}")
            return False
    
    def get_device(self, device_id: str) -> Optional[Dict[str, Any]]:
        """
        获取单个设备信息
        
        Args:
            device_id: 设备ID
            
        Returns:
            设备信息字典，如果不存在则返回None
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT id, name, type, location, base_power, status, created_at, updated_at
                FROM devices WHERE id = ?
            ''', (device_id,))
            
            row = cursor.fetchone()
            if row:
                return dict(row)
            return None
    
    def get_all_devices(self) -> List[Dict[str, Any]]:
        """
        获取所有设备信息
        
        Returns:
            设备信息列表
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT id, name, type, location, base_power, status, created_at, updated_at
                FROM devices ORDER BY type, name
            ''')
            
            rows = cursor.fetchall()
            return [dict(row) for row in rows]
    
    def get_latest_energy_data(self) -> Optional[Dict[str, Any]]:
        """
        获取最新的能耗汇总数据
        
        Returns:
            最新的能耗数据字典
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT timestamp, total_power, device_count, devices_data
                FROM summary_data
                ORDER BY timestamp DESC
                LIMIT 1
            ''')
            
            row = cursor.fetchone()
            if row:
                result = dict(row)
                # 解析设备数据JSON
                if result.get('devices_data'):
                    result['devices'] = json.loads(result['devices_data'])
                del result['devices_data']
                return result
            return None
    
    def get_energy_data_by_time(self, start_time: datetime, end_time: datetime, 
                                  device_id: str = None) -> List[Dict[str, Any]]:
        """
        根据时间范围获取能耗数据
        
        Args:
            start_time: 开始时间
            end_time: 结束时间
            device_id: 设备ID，可选，如果提供则只返回该设备的数据
            
        Returns:
            能耗数据列表
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            if device_id:
                cursor.execute('''
                    SELECT ed.id, ed.device_id, ed.timestamp, ed.power, 
                           ed.base_power, ed.efficiency, d.name as device_name
                    FROM energy_data ed
                    LEFT JOIN devices d ON ed.device_id = d.id
                    WHERE ed.timestamp >= ? AND ed.timestamp <= ? AND ed.device_id = ?
                    ORDER BY ed.timestamp
                ''', (start_time.isoformat(), end_time.isoformat(), device_id))
            else:
                cursor.execute('''
                    SELECT ed.id, ed.device_id, ed.timestamp, ed.power, 
                           ed.base_power, ed.efficiency, d.name as device_name
                    FROM energy_data ed
                    LEFT JOIN devices d ON ed.device_id = d.id
                    WHERE ed.timestamp >= ? AND ed.timestamp <= ?
                    ORDER BY ed.timestamp
                ''', (start_time.isoformat(), end_time.isoformat()))
            
            rows = cursor.fetchall()
            return [dict(row) for row in rows]
    
    def get_energy_statistics(self, start_time: datetime, end_time: datetime) -> Dict[str, Any]:
        """
        获取指定时间范围内的能耗统计信息
        
        Args:
            start_time: 开始时间
            end_time: 结束时间
            
        Returns:
            统计信息字典
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT 
                    COUNT(*) as data_points,
                    AVG(power) as avg_power,
                    MIN(power) as min_power,
                    MAX(power) as max_power,
                    SUM(power) as total_power
                FROM energy_data
                WHERE timestamp >= ? AND timestamp <= ?
            ''', (start_time.isoformat(), end_time.isoformat()))
            
            row = cursor.fetchone()
            if row:
                return dict(row)
            return {}
    
    def get_alerts(self, active: bool = None, limit: int = 100) -> List[Dict[str, Any]]:
        """
        获取报警记录
        
        Args:
            active: 是否只获取活跃报警，None表示获取所有
            limit: 返回数量限制
            
        Returns:
            报警记录列表
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            if active is not None:
                cursor.execute('''
                    SELECT * FROM alerts
                    WHERE is_active = ?
                    ORDER BY timestamp DESC
                    LIMIT ?
                ''', (1 if active else 0, limit))
            else:
                cursor.execute('''
                    SELECT * FROM alerts
                    ORDER BY timestamp DESC
                    LIMIT ?
                ''', (limit,))
            
            rows = cursor.fetchall()
            return [dict(row) for row in rows]
    
    def acknowledge_alert(self, alert_id: int, acknowledged_by: str = None) -> bool:
        """
        确认报警
        
        Args:
            alert_id: 报警ID
            acknowledged_by: 确认人
            
        Returns:
            是否确认成功
        """
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                
                cursor.execute('''
                    UPDATE alerts
                    SET is_active = 0,
                        acknowledged_at = ?,
                        acknowledged_by = ?
                    WHERE id = ?
                ''', (datetime.now().isoformat(), acknowledged_by, alert_id))
                
                conn.commit()
                return cursor.rowcount > 0
        except Exception as e:
            print(f"确认报警错误: {e}")
            return False
    
    def update_device(self, device_id: str, updates: Dict[str, Any]) -> bool:
        """
        更新设备信息
        
        Args:
            device_id: 设备ID
            updates: 要更新的字段字典
            
        Returns:
            是否更新成功
        """
        try:
            if not updates:
                return False
            
            # 构建更新语句
            set_clauses = []
            values = []
            
            for key, value in updates.items():
                if key in ['name', 'type', 'location', 'base_power', 'status']:
                    set_clauses.append(f"{key} = ?")
                    values.append(value)
            
            if not set_clauses:
                return False
            
            # 添加更新时间
            set_clauses.append("updated_at = ?")
            values.append(datetime.now().isoformat())
            values.append(device_id)
            
            with self._get_connection() as conn:
                cursor = conn.cursor()
                
                cursor.execute(f'''
                    UPDATE devices
                    SET {', '.join(set_clauses)}
                    WHERE id = ?
                ''', values)
                
                conn.commit()
                return cursor.rowcount > 0
        except Exception as e:
            print(f"更新设备错误: {e}")
            return False
    
    def get_predictions(self, model_type: str = None, limit: int = 100) -> List[Dict[str, Any]]:
        """
        获取预测记录
        
        Args:
            model_type: 模型类型（prophet或lstm），可选
            limit: 返回数量限制
            
        Returns:
            预测记录列表
        """
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            if model_type:
                cursor.execute('''
                    SELECT * FROM predictions
                    WHERE model_type = ?
                    ORDER BY predicted_timestamp DESC
                    LIMIT ?
                ''', (model_type, limit))
            else:
                cursor.execute('''
                    SELECT * FROM predictions
                    ORDER BY predicted_timestamp DESC
                    LIMIT ?
                ''', (limit,))
            
            rows = cursor.fetchall()
            return [dict(row) for row in rows]
    
    def clear_old_data(self, days: int = 30) -> int:
        """
        清理旧数据
        
        Args:
            days: 保留多少天的数据
            
        Returns:
            清理的数据条数
        """
        try:
            cutoff_time = datetime.now() - timedelta(days=days)
            
            with self._get_connection() as conn:
                cursor = conn.cursor()
                
                # 清理旧的能耗数据
                cursor.execute('''
                    DELETE FROM energy_data
                    WHERE timestamp < ?
                ''', (cutoff_time.isoformat(),))
                energy_count = cursor.rowcount
                
                # 清理旧的汇总数据
                cursor.execute('''
                    DELETE FROM summary_data
                    WHERE timestamp < ?
                ''', (cutoff_time.isoformat(),))
                summary_count = cursor.rowcount
                
                # 清理已确认的旧报警
                cursor.execute('''
                    DELETE FROM alerts
                    WHERE is_active = 0 AND timestamp < ?
                ''', (cutoff_time.isoformat(),))
                alert_count = cursor.rowcount
                
                conn.commit()
                
                return energy_count + summary_count + alert_count
        except Exception as e:
            print(f"清理旧数据错误: {e}")
            return 0
