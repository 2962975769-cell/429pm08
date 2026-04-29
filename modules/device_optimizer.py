from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Tuple
import numpy as np
from config import Config


class DeviceOptimizer:
    """设备优化控制模块
    
    负责根据能耗状态和策略建议，智能优化设备运行模式：
    1. 负载均衡优化
    2. 设备调度优化
    3. 设备状态控制
    4. 优化效果跟踪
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
            device_type = device.get('type', 'other')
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
            for device_type, type_power in type_powers.items():
                percentage = (type_power / total_type_power) * 100
                
                # 如果某类型设备占比超过30%，考虑优化
                if percentage > 30:
                    optimizations.extend(self._optimize_device_type(
                        device_type, device_groups.get(device_type, []), 
                        percentage, type_power
                    ))
        
        return optimizations
    
    def _optimize_device_type(self, device_type: str, devices: List[Dict[str, Any]],
                               percentage: float, type_power: float) -> List[Dict[str, Any]]:
        """
        优化特定类型的设备
        
        Args:
            device_type: 设备类型
            devices: 该类型的设备列表
            percentage: 能耗占比
            type_power: 该类型总功率
            
        Returns:
            优化建议列表
        """
        optimizations = []
        
        if device_type == 'hvac':
            optimizations.append({
                'id': f"opt_hvac_{datetime.now().strftime('%Y%m%d%H%M%S')}",
                'optimization_type': 'hvac_temperature_adjust',
                'priority': 'high',
                'title': '空调温度优化',
                'description': f'空调系统能耗占总能耗的 {percentage:.1f}%，建议调整温度设定：',
                'expected_saving': 15.0,
                'actions': [
                    '夏季将设定温度提高1-2°C',
                    '冬季将设定温度降低1-2°C',
                    '启用经济运行模式',
                    '检查滤网清洁情况'
                ],
                'parameters': {
                    'device_type': 'hvac',
                    'device_ids': [d['id'] for d in devices],
                    'reduction_target': 0.15,
                    'current_power': type_power
                }
            })
        
        elif device_type == 'lighting':
            optimizations.append({
                'id': f"opt_lighting_{datetime.now().strftime('%Y%m%d%H%M%S')}",
                'optimization_type': 'lighting_optimization',
                'priority': 'medium',
                'title': '照明系统优化',
                'description': f'照明系统能耗占总能耗的 {percentage:.1f}%，建议优化：',
                'expected_saving': 10.0,
                'actions': [
                    '充分利用自然光',
                    '降低非必要区域亮度',
                    '关闭无人区域照明',
                    '启用人体感应'
                ],
                'parameters': {
                    'device_type': 'lighting',
                    'device_ids': [d['id'] for d in devices],
                    'reduction_target': 0.10,
                    'current_power': type_power
                }
            })
        
        elif device_type == 'server':
            optimizations.append({
                'id': f"opt_server_{datetime.now().strftime('%Y%m%d%H%M%S')}",
                'optimization_type': 'server_load_optimization',
                'priority': 'medium',
                'title': '服务器负载优化',
                'description': f'服务器能耗占总能耗的 {percentage:.1f}%，建议优化：',
                'expected_saving': 8.0,
                'actions': [
                    '优化虚拟机资源分配',
                    '启用动态电源管理',
                    '整合低负载服务器',
                    '清理不必要的服务'
                ],
                'parameters': {
                    'device_type': 'server',
                    'device_ids': [d['id'] for d in devices],
                    'reduction_target': 0.08,
                    'current_power': type_power
                }
            })
        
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
            
            if strategy_type == 'time_optimization':
                action = parameters.get('action')
                
                if action == 'peak_hour_reduction':
                    # 高峰时段削减
                    for device_type, devices in device_groups.items():
                        if device_type in ['hvac', 'lighting']:
                            optimizations.append({
                                'id': f"opt_peak_{device_type}_{datetime.now().strftime('%Y%m%d%H%M%S')}",
                                'optimization_type': 'peak_hour_reduction',
                                'priority': strategy.get('priority', 'high'),
                                'title': f'{self._get_device_type_name(device_type)}高峰时段削减',
                                'description': f'高峰时段建议降低{self._get_device_type_name(device_type)}负载：',
                                'expected_saving': strategy.get('expected_saving', 10.0),
                                'actions': strategy.get('actions', []),
                                'parameters': {
                                    'device_type': device_type,
                                    'device_ids': [d['id'] for d in devices],
                                    'reduction_percentage': parameters.get('reduction_percentage', 0.2),
                                    'duration_hours': parameters.get('duration_hours', 2)
                                }
                            })
                
                elif action == 'weekend_mode':
                    # 周末模式
                    for device_type, devices in device_groups.items():
                        optimizations.append({
                            'id': f"opt_weekend_{device_type}_{datetime.now().strftime('%Y%m%d%H%M%S')}",
                            'optimization_type': 'weekend_mode',
                            'priority': 'high',
                            'title': f'{self._get_device_type_name(device_type)}周末节能模式',
                            'description': f'周末建议启用{self._get_device_type_name(device_type)}节能模式：',
                            'expected_saving': strategy.get('expected_saving', 25.0),
                            'actions': strategy.get('actions', []),
                            'parameters': {
                                'device_type': device_type,
                                'device_ids': [d['id'] for d in devices],
                                'reduction_percentage': parameters.get('reduction_percentage', 0.3)
                            }
                        })
            
            elif strategy_type == 'energy_reduction':
                # 能耗削减策略
                action = parameters.get('action')
                
                if action == 'immediate_reduction':
                    optimizations.append({
                        'id': f"opt_immediate_{datetime.now().strftime('%Y%m%d%H%M%S')}",
                        'optimization_type': 'immediate_reduction',
                        'priority': 'high',
                        'title': '紧急能耗削减',
                        'description': strategy.get('description', '需要立即采取节能措施'),
                        'expected_saving': strategy.get('expected_saving', 20.0),
                        'actions': strategy.get('actions', []),
                        'parameters': {
                            'reduction_percentage': parameters.get('reduction_percentage', 0.3),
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
        
        # 服务器负载均衡
        if 'server' in device_groups:
            servers = device_groups['server']
            if len(servers) > 1:
                # 多服务器场景，建议负载均衡
                optimizations.append({
                    'id': f"opt_lb_server_{datetime.now().strftime('%Y%m%d%H%M%S')}",
                    'optimization_type': 'load_balance',
                    'priority': 'medium',
                    'title': '服务器负载均衡优化',
                    'description': f'当前有 {len(servers)} 台服务器运行，建议优化负载分配：',
                    'expected_saving': 10.0,
                    'actions': [
                        '启用动态负载均衡',
                        '将负载分散到多台服务器',
                        '考虑整合低负载服务器',
                        '启用服务器休眠策略'
                    ],
                    'parameters': {
                        'device_type': 'server',
                        'device_ids': [d['id'] for d in servers],
                        'server_count': len(servers)
                    }
                })
        
        # 空调负载均衡
        if 'hvac' in device_groups:
            hvacs = device_groups['hvac']
            if len(hvacs) > 1:
                optimizations.append({
                    'id': f"opt_lb_hvac_{datetime.now().strftime('%Y%m%d%H%M%S')}",
                    'optimization_type': 'load_balance',
                    'priority': 'low',
                    'title': '空调系统负载均衡',
                    'description': f'当前有 {len(hvacs)} 套空调系统运行，建议优化：',
                    'expected_saving': 5.0,
                    'actions': [
                        '统一调度各区域空调',
                        '根据人员密度调整',
                        '避免重复制冷/制热',
                        '利用新风系统'
                    ],
                    'parameters': {
                        'device_type': 'hvac',
                        'device_ids': [d['id'] for d in hvacs]
                    }
                })
        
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
        if current_weekday < 5 and 17 <= current_hour < 19:
            # 临近下班时间
            optimizations.append({
                'id': f"opt_schedule_endofday_{datetime.now().strftime('%Y%m%d%H%M%S')}",
                'optimization_type': 'schedule_optimization',
                'priority': 'medium',
                'title': '下班前节能准备',
                'description': '临近下班时间，建议提前准备节能：',
                'expected_saving': 8.0,
                'actions': [
                    '提前关闭部分空调',
                    '逐步降低照明亮度',
                    '提醒员工关闭个人设备',
                    '准备启用夜间模式'
                ],
                'parameters': {
                    'action': 'end_of_day_preparation',
                    'time_to_end': 19 - current_hour
                }
            })
        
        # 早晨开机优化
        if current_weekday < 5 and 6 <= current_hour < 8:
            optimizations.append({
                'id': f"opt_schedule_start_{datetime.now().strftime('%Y%m%d%H%M%S')}",
                'optimization_type': 'schedule_optimization',
                'priority': 'medium',
                'title': '早晨开机优化',
                'description': '上班前时段，建议分阶段启动设备：',
                'expected_saving': 5.0,
                'actions': [
                    '分阶段启动空调系统',
                    '根据人员到岗情况开启照明',
                    '提前预冷/预热主要区域',
                    '避免所有设备同时启动'
                ],
                'parameters': {
                    'action': 'staged_startup',
                    'start_hour': current_hour
                }
            })
        
        return optimizations
    
    def _get_device_type_name(self, device_type: str) -> str:
        """
        获取设备类型的中文名称
        
        Args:
            device_type: 设备类型代码
            
        Returns:
            中文名称
        """
        type_names = {
            'hvac': '空调系统',
            'lighting': '照明系统',
            'server': '服务器',
            'pump': '水泵系统',
            'other': '其他设备'
        }
        return type_names.get(device_type, device_type)
    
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
            action: 控制动作
            parameters: 控制参数
            
        Returns:
            控制结果
        """
        parameters = parameters or {}
        
        # 记录设备状态变更
        if device_id not in self.device_states:
            self.device_states[device_id] = {
                'state': 'unknown',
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
        if action == 'turn_on':
            self.device_states[device_id]['state'] = 'active'
            self.device_states[device_id]['last_change'] = datetime.now()
            self.device_states[device_id]['control_history'].append({
                'action': 'turn_on',
                'timestamp': datetime.now().isoformat()
            })
            result['success'] = True
            result['message'] = f'设备 {device_id} 已开启'
        
        elif action == 'turn_off':
            self.device_states[device_id]['state'] = 'inactive'
            self.device_states[device_id]['last_change'] = datetime.now()
            self.device_states[device_id]['control_history'].append({
                'action': 'turn_off',
                'timestamp': datetime.now().isoformat()
            })
            result['success'] = True
            result['message'] = f'设备 {device_id} 已关闭'
        
        elif action == 'set_temperature':
            temperature = parameters.get('temperature')
            if temperature:
                self.device_states[device_id]['target_temperature'] = temperature
                self.device_states[device_id]['control_history'].append({
                    'action': 'set_temperature',
                    'temperature': temperature,
                    'timestamp': datetime.now().isoformat()
                })
                result['success'] = True
                result['message'] = f'设备 {device_id} 温度已设定为 {temperature}°C'
            else:
                result['message'] = '缺少温度参数'
        
        elif action == 'set_brightness':
            brightness = parameters.get('brightness')
            if brightness is not None:
                self.device_states[device_id]['brightness'] = brightness
                self.device_states[device_id]['control_history'].append({
                    'action': 'set_brightness',
                    'brightness': brightness,
                    'timestamp': datetime.now().isoformat()
                })
                result['success'] = True
                result['message'] = f'设备 {device_id} 亮度已调整为 {brightness}%'
            else:
                result['message'] = '缺少亮度参数'
        
        elif action == 'enable_eco_mode':
            self.device_states[device_id]['eco_mode'] = True
            self.device_states[device_id]['control_history'].append({
                'action': 'enable_eco_mode',
                'timestamp': datetime.now().isoformat()
            })
            result['success'] = True
            result['message'] = f'设备 {device_id} 已启用节能模式'
        
        elif action == 'disable_eco_mode':
            self.device_states[device_id]['eco_mode'] = False
            self.device_states[device_id]['control_history'].append({
                'action': 'disable_eco_mode',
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
