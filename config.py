import os
from datetime import timedelta

class Config:
    """系统配置类"""
    
    # 运行模式
    MODE = os.environ.get('ENERGY_MANAGER_MODE', 'development')
    DEBUG = MODE == 'development'
    
    # 服务器配置
    HOST = os.environ.get('HOST', '0.0.0.0')
    PORT = int(os.environ.get('PORT', 5000))
    
    # 数据采集配置
    DATA_COLLECTION_INTERVAL = int(os.environ.get('DATA_COLLECTION_INTERVAL', 60))  # 秒
    
    # 数据库配置
    DATABASE_TYPE = os.environ.get('DATABASE_TYPE', 'sqlite')  # sqlite, mysql, postgresql
    SQLITE_DATABASE_PATH = os.environ.get('SQLITE_DATABASE_PATH', 'data/energy.db')
    
    # MySQL配置（如果使用）
    MYSQL_HOST = os.environ.get('MYSQL_HOST', 'localhost')
    MYSQL_PORT = int(os.environ.get('MYSQL_PORT', 3306))
    MYSQL_USER = os.environ.get('MYSQL_USER', 'root')
    MYSQL_PASSWORD = os.environ.get('MYSQL_PASSWORD', '')
    MYSQL_DATABASE = os.environ.get('MYSQL_DATABASE', 'energy_manager')
    
    # 预测模型配置
    PROPHET_CONFIG = {
        'changepoint_prior_scale': 0.05,
        'seasonality_prior_scale': 10.0,
        'daily_seasonality': True,
        'weekly_seasonality': True,
        'yearly_seasonality': 'auto',
        'seasonality_mode': 'additive'
    }
    
    LSTM_CONFIG = {
        'sequence_length': 24,  # 使用过去24小时的数据
        'epochs': 50,
        'batch_size': 32,
        'units': 50,
        'dropout': 0.2,
        'validation_split': 0.2
    }
    
    # 阈值配置
    THRESHOLD_CONFIG = {
        'static_threshold': 1000,  # 静态阈值（单位根据实际能耗单位）
        'dynamic_threshold_percentile': 95,  # 动态阈值的百分位
        'lookback_hours': 24 * 7,  # 计算动态阈值的历史数据时长
        'alert_cooldown_minutes': 30,  # 报警冷却时间
        'critical_multiplier': 1.5  # 临界阈值倍数
    }
    
    # 节能策略配置
    STRATEGY_CONFIG = {
        'peak_hours': [(7, 9), (17, 21)],  # 高峰时段
        'off_peak_hours': [(22, 6)],  # 低谷时段
        'temperature_range': (20, 26),  # 推荐温度范围
        'reduction_percentages': {
            'low': 0.1,  # 轻度节能
            'medium': 0.2,  # 中度节能
            'high': 0.3  # 高度节能
        }
    }
    
    # 设备优化配置
    DEVICE_OPTIMIZATION_CONFIG = {
        'optimization_interval': 3600,  # 优化间隔（秒）
        'safety_margin': 0.1,  # 安全余量
        'max_reduction': 0.4,  # 最大削减比例
        'min_operation_time': 1800  # 设备最短运行时间（秒）
    }
    
    # 模拟设备配置
    SIMULATED_DEVICES = [
        {
            'id': 'hvac_001',
            'name': '中央空调系统',
            'type': 'hvac',
            'location': '办公楼A',
            'base_power': 500,
            'status': 'active'
        },
        {
            'id': 'lighting_001',
            'name': '办公区照明',
            'type': 'lighting',
            'location': '办公楼A-1层',
            'base_power': 150,
            'status': 'active'
        },
        {
            'id': 'server_001',
            'name': '数据中心服务器',
            'type': 'server',
            'location': '机房',
            'base_power': 800,
            'status': 'active'
        },
        {
            'id': 'pump_001',
            'name': '给排水泵',
            'type': 'pump',
            'location': '地下室',
            'base_power': 200,
            'status': 'active'
        },
        {
            'id': 'lighting_002',
            'name': '停车场照明',
            'type': 'lighting',
            'location': '地下停车场',
            'base_power': 100,
            'status': 'inactive'
        }
    ]
    
    # API配置
    API_VERSION = 'v1'
    API_PREFIX = f'/api/{API_VERSION}'
    
    # 日志配置
    LOG_LEVEL = os.environ.get('LOG_LEVEL', 'INFO')
    LOG_FORMAT = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    LOG_FILE = os.environ.get('LOG_FILE', 'logs/energy_manager.log')
    
    # 缓存配置
    CACHE_TYPE = os.environ.get('CACHE_TYPE', 'simple')
    CACHE_DEFAULT_TIMEOUT = 300
    
    # 安全配置
    SECRET_KEY = os.environ.get('SECRET_KEY', 'dev-secret-key-change-in-production')
    
    @staticmethod
    def init_app(app):
        """初始化Flask应用配置"""
        pass
