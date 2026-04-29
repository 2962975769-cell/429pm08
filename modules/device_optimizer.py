from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Tuple
import numpy as np
from config import Config
from .device_strategies import DeviceStrategyFactory, DeviceOptimizationStrategy


class DeviceOptimizer:
    """设备优化控制模块
    
    负责根据能耗状态和策略建议，智能优化设备运行模式：
    1. 负载均衡优化
    2. 设备调度优化
    3. 设备状态控制
    4. 优化效果跟踪
    
    使用策略模式封装不同设备类型的优化逻辑。
    """
    
    def __init__(self):
        """
        初始化设备优化器
        """
        self.config = Config.DEVICE_OPTIMIZATION_CONFIG
        self.optimization_interval = self.config.get('optimization_interval', 3600)
        self.safety_margin = self.config.get('safety_margin', 0.1)
        self.max_reduction = self.config.get('max_reduction', 0.4)
        self.min_operation_time = self.config.get('min_operation_time', 1800)
        
        # 设备状态跟踪
        self.device_states: Dict[str, Dict[str, Any]] = {}
        
        # 优化历史记录
        self.optimization_history: List[Dict[str, Any]] = []
        
        # 最后优化时间
        self.last_optimization_time: Optional[datetime] = None
        
        # 策略工厂
        self.strategy_factory = DeviceStrategyFactory
    
    def optimize_devices(self, devices: List[Dict[str, Any]], 
                          current_data: Dict[str, Any],
                          strategies: List[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        """
        执行设备优化
        
        Args:
            devices: 设备列表
            current_data: 当前能耗数据
            strategies: 策略建议列表（可选）
            
        Returns:
            优化建议列表
        """
        optimizations = []
        
        # 检查是否需要优化
        if not self._should_optimize():
            return optimizations
        
        # 获取当前能耗
        current_power = current_data.get('total_power', 0)
        
        # 按类型分组设备
        device_groups = self._group_devices_by_type(devices)
        
        # 1. 基于当前能耗水平的优化
        if current_power > 0:
            energy_optimizations = self._optimize_by_energy_level(
                device_groups, current_power, current_data
            )
            optimizations.extend(energy_optimizations)
        
        # 2. 基于策略的优化
        if strategies:
            strategy_optimizations = self._optimize_by_strategies(
                device_groups, strategies
            )
            optimizations.extend(strategy_optimizations)
        
        # 3. 负载均衡优化
        load_balance_optimizations = self._optimize_load_balance(device_groups, current_power)
        optimizations.extend(load_balance_optimizations)
        
        # 4. 设备调度优化
        schedule_optimizations = self._optimize_schedule(device_groups)
        optimizations.extend(schedule_optimizations)
        
        # 记录优化历史
        if optimizations:
            self._record_optimization(optimizations, current_power)
        
        # 更新最后优化时间
        self.last_optimization_time = datetime.now()
        
        return optimizations
    
    def _should_optimize(self) -> bool:
        """
        检查是否应该执行优化
        
        Returns:
            是否应该优化
        """
        if self.last_optimization_time is None:
            return True
        
        time_since_last = (datetime.now() - self.last_optimization_time).total_seconds()
        return time_since_last >= self.optimization_interval
    
    def _group_devices_by_type(self, devices: List[Dict[str, Any]]) -> Dict[str, List[Dict[str, Any]]]:
        """
        按类型分组设备
        
        Args:
            devices: 设备列表
            
        Returns:
            按类型分组的设备字典
        """
        groups = {}
        for device in devices:
            device_type = device.get('type', Config.DeviceType.OTHER)
            if device_type not in groups:
                groups[device_type] = []
            groups[device_type].append(device)
        return groups
    
    def _optimize_by_energy_level(self, device_groups: Dict[str, List[Dict[str, Any]]],
                                    current_power: float, current_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        基于当前能耗水平进行优化
        
        Args:
            device_groups: 设备分组
            current_power: 当前总功率
            current_data: 当前数据
            
        Returns:
            优化建议列表
        """
        optimizations = []
        
        # 分析设备能耗分布
        device_powers = {}
        if 'devices' in current_data:
            for device_data in current_data['devices']:
                device_id = device_data.get('device_id')
                power = device_data.get('power', 0)
                device_powers[device_id] = power
        
        # 计算各类型设备的总能耗
        type_powers = {}
        for device_type, devices in device_groups.items():
            type_power = 0
            for device in devices:
                device_id = device.get('id')
                if device_id in device_powers:
                    type_power += device_powers[device_id]
                else:
                    # 使用基础功率估算
                    type_power += device.get('base_power', 0)
            type_powers[device_type] = type_power
        
        # 找出高能耗设备类型
        total_type_power = sum(type_powers.values())
        if total_type_power > 0:
            # 获取能耗占比阈值
            percentage_threshold = Config.ENERGY_THRESHOLDS['DEVICE_TYPE_PERCENTAGE_THRESHOLD']
            
            for device_type, type_power in type_powers.items():
                percentage = (type_power / total_type_power) * 100
                
                # 如果某类型设备占比超过阈值，考虑优化
                if percentage > percentage_threshold:
                    # 使用策略模式生成优化建议
                    strategy = self.strategy_factory.get_strategy(device_type)
                    context = {
                        'percentage': percentage,
                        'type_power': type_power
                    }
                    device_optimizations = strategy.generate_optimization(
                        device_groups.get(device_type, []), context
                    )
                    optimizations.extend(device_optimizations)
        
        return optimizations
    
    def _optimize_by_strategies(self, device_groups: Dict[str, List[Dict[str, Any]]],
                                  strategies: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        基于策略建议进行优化
        
        Args:
            device_groups: 设备分组
            strategies: 策略列表
            
        Returns:
            优化建议列表
        """
        optimizations = []
        
        for strategy in strategies:
            strategy_type = strategy.get('strategy_type')
            parameters = strategy.get('parameters', {})
            
            if strategy_type == Config.StrategyType.TIME_OPTIMIZATION:
                action = parameters.get('action')
                
                if action == 'peak_hour_reduction':
                    # 高峰时段削减
                    # 获取高峰时段削减目标设备类型（从配置）
                    target_types = Config.PEAK_HOUR_REDUCTION_DEVICE_TYPES
                    
                    for device_type in target_types:
                        if device_type in device_groups:
                            devices = device_groups[device_type]
                            strategy_instance = self.strategy_factory.get_strategy(device_type)
                            device_name = strategy_instance.get_device_name()
                            
                            # 获取削减目标百分比
                            reduction_percentage = parameters.get(
                                'reduction_percentage',
                                Config.REDUCTION_TARGETS['by_strategy']['peak_hour_reduction']
                            )
                            
                            optimizations.append({
                                'id': f"opt_peak_{device_type}_{datetime.now().strftime('%Y%m%d%H%M%S')}",
                                'optimization_type': Config.OptimizationType.PEAK_HOUR_REDUCTION,
                                'priority': strategy.get('priority', Config.Priority.HIGH),
                                'title': f'{device_name}高峰时段削减',
                                'description': f'高峰时段建议降低{device_name}负载：',
                                'expected_saving': strategy.get('expected_saving', 10.0),
                                'actions': strategy.get('actions', []),
                                'parameters': {
                                    'device_type': device_type,
                                    'device_ids': [d['id'] for d in devices],
                                    'reduction_percentage': reduction_percentage,
                                    'duration_hours': parameters.get('duration_hours', Config.TIME_RANGES['PEAK_REDUCTION_DURATION_HOURS'])
                                }
                            })
                
                elif action == 'weekend_mode':
                    # 周末模式
                    for device_type, devices in device_groups.items():
                        strategy_instance = self.strategy_factory.get_strategy(device_type)
                        device_name = strategy_instance.get_device_name()
                        
                        reduction_percentage = parameters.get(
                            'reduction_percentage',
                            Config.REDUCTION_TARGETS['by_strategy']['weekend_mode']
                        )
                        
                        optimizations.append({
                            'id': f"opt_weekend_{device_type}_{datetime.now().strftime('%Y%m%d%H%M%S')}",
                            'optimization_type': Config.OptimizationType.WEEKEND_MODE,
                            'priority': Config.Priority.HIGH,
                            'title': f'{device_name}周末节能模式',
                            'description': f'周末建议启用{device_name}节能模式：',
                            'expected_saving': strategy.get('expected_saving', 25.0),
                            'actions': strategy.get('actions', []),
                            'parameters': {
                                'device_type': device_type,
                                'device_ids': [d['id'] for d in devices],
                                'reduction_percentage': reduction_percentage
                            }
                        })
            
            elif strategy_type == Config.StrategyType.ENERGY_REDUCTION:
                # 能耗削减策略
                action = parameters.get('action')
                
                if action == 'immediate_reduction':
                    reduction_percentage = parameters.get(
                        'reduction_percentage',
                        Config.REDUCTION_TARGETS['by_strategy']['immediate_reduction']
                    )
                    
                    optimizations.append({
                        'id': f"opt_immediate_{datetime.now().strftime('%Y%m%d%H%M%S')}",
                        'optimization_type': Config.OptimizationType.IMMEDIATE_REDUCTION,
                        'priority': Config.Priority.HIGH,
                        'title': '紧急能耗削减',
                        'description': strategy.get('description', '需要立即采取节能措施'),
                        'expected_saving': strategy.get('expected_saving', 20.0),
                        'actions': strategy.get('actions', []),
                        'parameters': {
                            'reduction_percentage': reduction_percentage,
                            'current_ratio': parameters.get('current_ratio', 1.0)
                        }
                    })
        
        return optimizations
    
    def _optimize_load_balance(self, device_groups: Dict[str, List[Dict[str, Any]]],
                                 current_power: float) -> List[Dict[str, Any]]:
        """
        优化负载均衡
        
        Args:
            device_groups: 设备分组
            current_power: 当前功率
            
        Returns:
            优化建议列表
        """
        optimizations = []
        
        # 遍历所有设备类型，使用策略生成负载均衡建议
        for device_type, devices in device_groups.items():
            strategy = self.strategy_factory.get_strategy(device_type)
            load_balance_opt = strategy.generate_load_balance_optimization(devices)
            
            if load_balance_opt:
                optimizations.append(load_balance_opt)
        
        return optimizations
    
    def _optimize_schedule(self, device_groups: Dict[str, List[Dict[str, Any]]]) -> List[Dict[str, Any]]:
        """
        优化设备调度
        
        Args:
            device_groups: 设备分组
            
        Returns:
            优化建议列表
        """
        optimizations = []
        current_time = datetime.now()
        current_hour = current_time.hour
        current_weekday = current_time.weekday()
        
        # 工作日下班时间优化
        end_day_start = Config.TIME_RANGES['END_OF_DAY_START_HOUR']
        end_day_end = Config.TIME_RANGES['END_OF_DAY_END_HOUR']
        
        if current_weekday < 5 and end_day_start <= current_hour < end_day_end:
            # 临近下班时间
            strategy_actions = Config.GENERAL_STRATEGY_ACTIONS.get('end_of_day_preparation', {})
            
            optimizations.append({
                'id': f"opt_schedule_endofday_{datetime.now().strftime('%Y%m%d%H%M%S')}",
                'optimization_type': Config.OptimizationType.SCHEDULE_OPTIMIZATION,
                'priority': Config.Priority.MEDIUM,
                'title': strategy_actions.get('title', '下班前节能准备'),
                'description': strategy_actions.get('description', '临近下班时间，建议提前准备节能：'),
                'expected_saving': Config.EXPECTED_SAVINGS['schedule_optimization']['end_of_day_preparation'],
                'actions': strategy_actions.get('actions', []),
                'parameters': {
                    'action': 'end_of_day_preparation',
                    'time_to_end': end_day_end - current_hour
                }
            })
        
        # 早晨开机优化
        morning_start = Config.TIME_RANGES['MORNING_STARTUP_START_HOUR']
        morning_end = Config.TIME_RANGES['MORNING_STARTUP_END_HOUR']
        
        if current_weekday < 5 and morning_start <= current_hour < morning_end:
            strategy_actions = Config.GENERAL_STRATEGY_ACTIONS.get('staged_startup', {})
            
            optimizations.append({
                'id': f"opt_schedule_start_{datetime.now().strftime('%Y%m%d%H%M%S')}",
                'optimization_type': Config.OptimizationType.SCHEDULE_OPTIMIZATION,
                'priority': Config.Priority.MEDIUM,
                'title': strategy_actions.get('title', '早晨开机优化'),
                'description': strategy_actions.get('description', '上班前时段，建议分阶段启动设备：'),
                'expected_saving': Config.EXPECTED_SAVINGS['schedule_optimization']['staged_startup'],
                'actions': strategy_actions.get('actions', []),
                'parameters': {
                    'action': 'staged_startup',
                    'start_hour': current_hour
                }
            })
        
        return optimizations
    
    def _get_device_type_name(self, device_type: str) -> str:
        """
        获取设备类型的中文名称（使用配置常量）
        
        Args:
            device_type: 设备类型代码
            
        Returns:
            中文名称
        """
        return Config.DeviceType.TYPE_NAMES.get(device_type, device_type)
    
    def _record_optimization(self, optimizations: List[Dict[str, Any]], 
                               current_power: float):
        """
        记录优化历史
        
        Args:
            optimizations: 优化建议列表
            current_power: 当前功率
        """
        record = {
            'timestamp': datetime.now().isoformat(),
            'current_power': current_power,
            'optimization_count': len(optimizations),
            'optimizations': optimizations.copy()
        }
        
        self.optimization_history.append(record)
        
        # 限制历史记录数量
        if len(self.optimization_history) > 1000:
            self.optimization_history = self.optimization_history[-500:]
    
    def control_device(self, device_id: str, action: str, 
                        parameters: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        控制设备
        
        Args:
            device_id: 设备ID
            action: 控制动作（使用配置常量）
            parameters: 控制参数
            
        Returns:
            控制结果
        """
        parameters = parameters or {}
        
        # 记录设备状态变更
        if device_id not in self.device_states:
            self.device_states[device_id] = {
                'state': Config.DeviceAction.STATE_UNKNOWN,
                'last_change': None,
                'control_history': []
            }
        
        result = {
            'success': False,
            'message': '',
            'device_id': device_id,
            'action': action,
            'timestamp': datetime.now().isoformat()
        }
        
        # 模拟设备控制
        if action == Config.DeviceAction.TURN_ON:
            self.device_states[device_id]['state'] = Config.DeviceAction.STATE_ACTIVE
            self.device_states[device_id]['last_change'] = datetime.now()
            self.device_states[device_id]['control_history'].append({
                'action': Config.DeviceAction.TURN_ON,
                'timestamp': datetime.now().isoformat()
            })
            result['success'] = True
            result['message'] = f'设备 {device_id} 已开启'
        
        elif action == Config.DeviceAction.TURN_OFF:
            self.device_states[device_id]['state'] = Config.DeviceAction.STATE_INACTIVE
            self.device_states[device_id]['last_change'] = datetime.now()
            self.device_states[device_id]['control_history'].append({
                'action': Config.DeviceAction.TURN_OFF,
                'timestamp': datetime.now().isoformat()
            })
            result['success'] = True
            result['message'] = f'设备 {device_id} 已关闭'
        
        elif action == Config.DeviceAction.SET_TEMPERATURE:
            temperature = parameters.get('temperature')
            if temperature:
                self.device_states[device_id]['target_temperature'] = temperature
                self.device_states[device_id]['control_history'].append({
                    'action': Config.DeviceAction.SET_TEMPERATURE,
                    'temperature': temperature,
                    'timestamp': datetime.now().isoformat()
                })
                result['success'] = True
                result['message'] = f'设备 {device_id} 温度已设定为 {temperature}°C'
            else:
                result['message'] = '缺少温度参数'
        
        elif action == Config.DeviceAction.SET_BRIGHTNESS:
            brightness = parameters.get('brightness')
            if brightness is not None:
                self.device_states[device_id]['brightness'] = brightness
                self.device_states[device_id]['control_history'].append({
                    'action': Config.DeviceAction.SET_BRIGHTNESS,
                    'brightness': brightness,
                    'timestamp': datetime.now().isoformat()
                })
                result['success'] = True
                result['message'] = f'设备 {device_id} 亮度已调整为 {brightness}%'
            else:
                result['message'] = '缺少亮度参数'
        
        elif action == Config.DeviceAction.ENABLE_ECO_MODE:
            self.device_states[device_id]['eco_mode'] = True
            self.device_states[device_id]['control_history'].append({
                'action': Config.DeviceAction.ENABLE_ECO_MODE,
                'timestamp': datetime.now().isoformat()
            })
            result['success'] = True
            result['message'] = f'设备 {device_id} 已启用节能模式'
        
        elif action == Config.DeviceAction.DISABLE_ECO_MODE:
            self.device_states[device_id]['eco_mode'] = False
            self.device_states[device_id]['control_history'].append({
                'action': Config.DeviceAction.DISABLE_ECO_MODE,
                'timestamp': datetime.now().isoformat()
            })
            result['success'] = True
            result['message'] = f'设备 {device_id} 已关闭节能模式'
        
        else:
            result['message'] = f'未知的控制动作: {action}'
        
        return result
    
    def get_device_state(self, device_id: str) -> Optional[Dict[str, Any]]:
        """
        获取设备状态
        
        Args:
            device_id: 设备ID
            
        Returns:
            设备状态
        """
        return self.device_states.get(device_id)
    
    def get_optimization_history(self, limit: int = 100) -> List[Dict[str, Any]]:
        """
        获取优化历史
        
        Args:
            limit: 返回数量限制
            
        Returns:
            优化历史列表
        """
        return self.optimization_history[-limit:]
    
    def get_optimization_statistics(self) -> Dict[str, Any]:
        """
        获取优化统计信息
        
        Returns:
            统计信息
        """
        if not self.optimization_history:
            return {'error': '没有优化历史'}
        
        total_optimizations = len(self.optimization_history)
        
        # 计算预期总节能量
        total_expected_saving = 0
        optimization_types = {}
        
        for record in self.optimization_history:
            for opt in record.get('optimizations', []):
                total_expected_saving += opt.get('expected_saving', 0)
                
                opt_type = opt.get('optimization_type', 'unknown')
                if opt_type not in optimization_types:
                    optimization_types[opt_type] = 0
                optimization_types[opt_type] += 1
        
        return {
            'total_optimizations': total_optimizations,
            'total_expected_saving': round(total_expected_saving, 2),
            'last_optimization': self.last_optimization_time.isoformat() if self.last_optimization_time else None,
            'optimization_types': optimization_types,
            'optimization_interval': self.optimization_interval
        }
