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
    
    # ============================================
    # 设备类型常量定义
    # ============================================
    class DeviceType:
        """设备类型常量"""
        HVAC = 'hvac'
        LIGHTING = 'lighting'
        SERVER = 'server'
        PUMP = 'pump'
        OTHER = 'other'
        
        # 所有有效设备类型
        ALL_TYPES = [HVAC, LIGHTING, SERVER, PUMP, OTHER]
        
        # 设备类型中文名称映射
        TYPE_NAMES = {
            HVAC: '空调系统',
            LIGHTING: '照明系统',
            SERVER: '服务器',
            PUMP: '水泵系统',
            OTHER: '其他设备'
        }
        
        # 设备类型图标
        TYPE_ICONS = {
            HVAC: 'bi bi-snow',
            LIGHTING: 'bi bi-lightbulb',
            SERVER: 'bi bi-server',
            PUMP: 'bi bi-moisture',
            OTHER: 'bi bi-cpu'
        }
    
    # ============================================
    # 优先级常量定义
    # ============================================
    class Priority:
        """优先级常量"""
        HIGH = 'high'
        MEDIUM = 'medium'
        LOW = 'low'
        
        # 优先级排序权重（数字越小优先级越高）
        PRIORITY_WEIGHT = {
            HIGH: 0,
            MEDIUM: 1,
            LOW: 2
        }
        
        # 优先级中文名称
        PRIORITY_NAMES = {
            HIGH: '高优先级',
            MEDIUM: '中优先级',
            LOW: '低优先级'
        }
    
    # ============================================
    # 能耗分析阈值配置
    # ============================================
    ENERGY_THRESHOLDS = {
        # 设备类型能耗占比阈值（百分比）- 超过此值触发优化
        'DEVICE_TYPE_PERCENTAGE_THRESHOLD': 30.0,
        
        # 当前能耗与历史平均值比例阈值
        'RATIO_TO_AVG_HIGH': 1.3,      # 高能耗阈值（超过平均值的1.3倍）
        'RATIO_TO_AVG_MEDIUM': 1.15,   # 中能耗阈值
        'RATIO_TO_MAX_WARNING': 0.9,    # 接近峰值阈值（达到峰值的90%）
        
        # 历史数据最小量要求
        'MIN_HISTORICAL_DATA_FOR_ANALYSIS': 50,
        'MIN_HISTORICAL_DATA_FOR_STRATEGY': 10,
        
        # 周末与工作日能耗比例阈值（超过此值触发检查）
        'WEEKEND_WEEKDAY_RATIO_THRESHOLD': 0.7,
        
        # 当前时段与平均值比例阈值（历史高能耗时段检查）
        'HOUR_AVG_RATIO_THRESHOLD': 1.2,
    }
    
    # ============================================
    # 时间范围配置
    # ============================================
    TIME_RANGES = {
        # 工作日下班前优化时段
        'END_OF_DAY_START_HOUR': 17,
        'END_OF_DAY_END_HOUR': 19,
        
        # 工作日早晨开机优化时段
        'MORNING_STARTUP_START_HOUR': 6,
        'MORNING_STARTUP_END_HOUR': 8,
        
        # 夜间时段
        'NIGHT_START_HOUR': 22,
        'NIGHT_END_HOUR': 6,
        
        # 高峰前预警小时数范围
        'HOURS_TO_PEAK_MIN': 0,
        'HOURS_TO_PEAK_MAX': 2,
        
        # 低谷前预警小时数范围
        'HOURS_TO_OFF_PEAK_MIN': 0,
        'HOURS_TO_OFF_PEAK_MAX': 3,
        
        # 高峰时段削减持续时间（小时）
        'PEAK_REDUCTION_DURATION_HOURS': 2,
    }
    
    # ============================================
    # 预期节能百分比配置（按策略类型和设备类型）
    # ============================================
    EXPECTED_SAVINGS = {
        # 时间优化策略
        'time_optimization': {
            'peak_hour_weekday': 15.0,
            'peak_hour_weekend': 10.0,
            'off_peak': 8.0,
            'weekend_mode': 25.0,
            'nightly_check': 12.0,
        },
        
        # 能耗削减策略
        'energy_reduction': {
            'high_energy': 20.0,
            'peak_avoidance': 15.0,
        },
        
        # 历史分析策略
        'historical_optimization': {
            'peak_prevention': 10.0,
            'weekend_audit': 15.0,
        },
        
        # 预测性优化策略
        'predictive_optimization': {
            'pre_peak_preparation': 18.0,
            'pre_off_peak_planning': 10.0,
        },
        
        # 调度优化策略
        'schedule_optimization': {
            'end_of_day_preparation': 8.0,
            'staged_startup': 5.0,
        },
        
        # 按设备类型的优化预期节能
        'by_device_type': {
            DeviceType.HVAC: {
                'temperature_adjust': 15.0,
                'load_balance': 5.0,
            },
            DeviceType.LIGHTING: {
                'optimization': 10.0,
            },
            DeviceType.SERVER: {
                'load_optimization': 8.0,
                'load_balance': 10.0,
            },
            DeviceType.PUMP: {
                'optimization': 8.0,
            },
            DeviceType.OTHER: {
                'optimization': 5.0,
            },
        }
    }
    
    # ============================================
    # 削减目标百分比配置
    # ============================================
    REDUCTION_TARGETS = {
        # 按设备类型
        'by_device_type': {
            DeviceType.HVAC: 0.15,
            DeviceType.LIGHTING: 0.10,
            DeviceType.SERVER: 0.08,
            DeviceType.PUMP: 0.08,
            DeviceType.OTHER: 0.05,
        },
        
        # 按策略类型
        'by_strategy': {
            'peak_hour_reduction': 0.2,
            'weekend_mode': 0.3,
            'immediate_reduction': 0.3,
            'peak_avoidance': 0.2,
        }
    }
    
    # ============================================
    # 高峰时段削减目标设备类型
    # ============================================
    PEAK_HOUR_REDUCTION_DEVICE_TYPES = [DeviceType.HVAC, DeviceType.LIGHTING]
    
    # ============================================
    # 设备控制动作常量
    # ============================================
    class DeviceAction:
        """设备控制动作常量"""
        TURN_ON = 'turn_on'
        TURN_OFF = 'turn_off'
        SET_TEMPERATURE = 'set_temperature'
        SET_BRIGHTNESS = 'set_brightness'
        ENABLE_ECO_MODE = 'enable_eco_mode'
        DISABLE_ECO_MODE = 'disable_eco_mode'
        
        # 设备状态
        STATE_ACTIVE = 'active'
        STATE_INACTIVE = 'inactive'
        STATE_UNKNOWN = 'unknown'
    
    # ============================================
    # 报警严重程度常量
    # ============================================
    class AlertSeverity:
        """报警严重程度常量"""
        CRITICAL = 'critical'
        WARNING = 'warning'
        INFO = 'info'
        
        # 严重程度中文名称
        SEVERITY_NAMES = {
            CRITICAL: '严重',
            WARNING: '警告',
            INFO: '信息'
        }
    
    # ============================================
    # 策略类型常量
    # ============================================
    class StrategyType:
        """策略类型常量"""
        TIME_OPTIMIZATION = 'time_optimization'
        ENERGY_REDUCTION = 'energy_reduction'
        DEVICE_OPTIMIZATION = 'device_optimization'
        HISTORICAL_OPTIMIZATION = 'historical_optimization'
        PREDICTIVE_OPTIMIZATION = 'predictive_optimization'
    
    # ============================================
    # 优化类型常量
    # ============================================
    class OptimizationType:
        """优化类型常量"""
        HVAC_TEMPERATURE_ADJUST = 'hvac_temperature_adjust'
        LIGHTING_OPTIMIZATION = 'lighting_optimization'
        SERVER_LOAD_OPTIMIZATION = 'server_load_optimization'
        PUMP_OPTIMIZATION = 'pump_optimization'
        OTHER_OPTIMIZATION = 'other_optimization'
        PEAK_HOUR_REDUCTION = 'peak_hour_reduction'
        WEEKEND_MODE = 'weekend_mode'
        IMMEDIATE_REDUCTION = 'immediate_reduction'
        LOAD_BALANCE = 'load_balance'
        SCHEDULE_OPTIMIZATION = 'schedule_optimization'
    
    # ============================================
    # 各设备类型的优化策略动作配置
    # ============================================
    DEVICE_STRATEGY_ACTIONS = {
        DeviceType.HVAC: {
            'temperature_adjust': {
                'title': '空调温度优化',
                'description': '空调系统能耗占总能耗的 {percentage:.1f}%，建议调整温度设定：',
                'actions': [
                    '夏季将设定温度提高1-2°C',
                    '冬季将设定温度降低1-2°C',
                    '启用经济运行模式',
                    '检查滤网清洁情况'
                ]
            },
            'load_balance': {
                'title': '空调系统负载均衡',
                'description': '当前有 {count} 套空调系统运行，建议优化：',
                'actions': [
                    '统一调度各区域空调',
                    '根据人员密度调整',
                    '避免重复制冷/制热',
                    '利用新风系统'
                ]
            }
        },
        DeviceType.LIGHTING: {
            'optimization': {
                'title': '照明系统优化',
                'description': '照明系统能耗占总能耗的 {percentage:.1f}%，建议优化：',
                'actions': [
                    '充分利用自然光',
                    '降低非必要区域亮度',
                    '关闭无人区域照明',
                    '启用人体感应'
                ]
            }
        },
        DeviceType.SERVER: {
            'load_optimization': {
                'title': '服务器负载优化',
                'description': '服务器能耗占总能耗的 {percentage:.1f}%，建议优化：',
                'actions': [
                    '优化虚拟机资源分配',
                    '启用动态电源管理',
                    '整合低负载服务器',
                    '清理不必要的服务'
                ]
            },
            'load_balance': {
                'title': '服务器负载均衡优化',
                'description': '当前有 {count} 台服务器运行，建议优化负载分配：',
                'actions': [
                    '启用动态负载均衡',
                    '将负载分散到多台服务器',
                    '考虑整合低负载服务器',
                    '启用服务器休眠策略'
                ]
            }
        },
        DeviceType.PUMP: {
            'optimization': {
                'title': '水泵系统优化建议',
                'description': '水泵系统能耗占总能耗的 {percentage:.1f}%，建议优化：',
                'actions': [
                    '检查水泵运行效率',
                    '考虑使用变频调速',
                    '优化运行时间表',
                    '定期维护保养'
                ]
            }
        },
        DeviceType.OTHER: {
            'optimization': {
                'title': '其他设备优化建议',
                'description': '其他设备能耗占总能耗的 {percentage:.1f}%，建议优化：',
                'actions': [
                    '检查设备运行状态',
                    '优化设备使用时间',
                    '考虑替换老旧设备',
                    '定期维护保养'
                ]
            }
        }
    }
    
    # ============================================
    # 通用策略动作配置
    # ============================================
    GENERAL_STRATEGY_ACTIONS = {
        'peak_hour_reduction': {
            'title': '高峰时段节能建议',
            'description': '当前处于用电高峰时段（{hour}:00），建议采取以下节能措施：',
            'actions': [
                '适当提高空调设定温度（夏季+1-2°C，冬季-1-2°C）',
                '关闭非必要区域的照明',
                '暂停非紧急设备运行',
                '优化通风系统运行'
            ]
        },
        'off_peak_utilization': {
            'title': '低谷时段优化建议',
            'description': '当前处于用电低谷时段，可以利用低电价进行储能或延迟任务：',
            'actions': [
                '将高能耗任务转移到此时段执行',
                '利用冰蓄冷/储热系统进行能量存储',
                '进行设备维护和测试'
            ]
        },
        'weekend_mode': {
            'title': '周末节能模式',
            'description': '今天是周末，建议启用周末节能模式：',
            'actions': [
                '将空调设置为节能模式或关闭',
                '只保留必要区域的照明',
                '关闭非必要服务器和设备',
                '启用定时开关'
            ]
        },
        'nightly_check': {
            'title': '夜间节能检查',
            'description': '当前是夜间时段，请检查：',
            'actions': [
                '确认所有非必要设备已关闭',
                '检查空调是否已调整到夜间模式',
                '确认照明系统已按计划关闭',
                '检查是否有设备异常运行'
            ]
        },
        'high_energy_warning': {
            'title': '能耗偏高预警',
            'description': '当前能耗（{power:.1f}）比历史平均值高出 {ratio:.1f}%，建议立即采取节能措施：',
            'actions': [
                '立即排查是否有设备异常运行',
                '检查是否有未关闭的设备',
                '临时降低空调负载',
                '关闭非必要照明'
            ]
        },
        'peak_avoidance': {
            'title': '接近历史峰值能耗',
            'description': '当前能耗已接近历史峰值（{ratio:.1f}%），建议采取限载措施：',
            'actions': [
                '启动负载均衡策略',
                '延迟非紧急任务',
                '启用备用电源或储能系统',
                '考虑需求响应'
            ]
        },
        'end_of_day_preparation': {
            'title': '下班前节能准备',
            'description': '临近下班时间，建议提前准备节能：',
            'actions': [
                '提前关闭部分空调',
                '逐步降低照明亮度',
                '提醒员工关闭个人设备',
                '准备启用夜间模式'
            ]
        },
        'staged_startup': {
            'title': '早晨开机优化',
            'description': '上班前时段，建议分阶段启动设备：',
            'actions': [
                '分阶段启动空调系统',
                '根据人员到岗情况开启照明',
                '提前预冷/预热主要区域',
                '避免所有设备同时启动'
            ]
        },
        'pre_peak_preparation': {
            'title': '即将进入高峰时段',
            'description': '距离下一个用电高峰（{start}:00 - {end}:00）还有 {hours} 小时，建议提前准备：',
            'actions': [
                '提前完成高能耗任务',
                '利用储能系统储备能量',
                '将空调温度调整到舒适范围的边界',
                '通知各部门做好节能准备'
            ]
        },
        'pre_off_peak_planning': {
            'title': '即将进入低谷时段',
            'description': '距离下一个用电低谷（{start}:00 - {end}:00）还有 {hours} 小时，可以规划：',
            'actions': [
                '延迟非紧急高能耗任务到低谷时段',
                '准备利用低谷电价进行储能',
                '安排设备维护任务'
            ]
        }
    }
    
    @staticmethod
    def init_app(app):
        """初始化Flask应用配置"""
        pass
