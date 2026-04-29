from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Tuple
import numpy as np
from config import Config
from .device_strategies import DeviceStrategyFactory


class EnergyStrategy:
    """节能策略推荐模块
    
    基于能耗数据和设备状态，智能生成节能策略建议，包括：
    1. 时间优化策略（高峰/低谷时段调整）
    2. 设备运行优化策略
    3. 温度设定优化策略
    4. 负载均衡策略
    5. 预测性节能策略
    
    使用配置常量替代硬编码值，提高系统的可配置性和可维护性。
    """
    
    def __init__(self):
        """
        初始化节能策略生成器
        """
        self.config = Config.STRATEGY_CONFIG
        self.peak_hours = self.config.get('peak_hours', [(7, 9), (17, 21)])
        self.off_peak_hours = self.config.get('off_peak_hours', [(22, 6)])
        self.temperature_range = self.config.get('temperature_range', (20, 26))
        self.reduction_percentages = self.config.get('reduction_percentages', {
            'low': 0.1,
            'medium': 0.2,
            'high': 0.3
        })
        
        # 策略历史记录
        self.strategy_history: List[Dict[str, Any]] = []
        
        # 策略工厂
        self.strategy_factory = DeviceStrategyFactory
    
    def generate_strategies(self, current_data: Dict[str, Any], 
                             historical_data: List[Dict[str, Any]] = None,
                             devices: List[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        """
        生成节能策略
        
        Args:
            current_data: 当前能耗数据
            historical_data: 历史能耗数据
            devices: 设备列表
            
        Returns:
            策略建议列表
        """
        strategies = []
        
        # 分析当前时间
        current_time = datetime.now()
        current_hour = current_time.hour
        current_weekday = current_time.weekday()
        
        # 1. 基于时间的策略
        time_strategies = self._generate_time_based_strategies(current_time, current_data)
        strategies.extend(time_strategies)
        
        # 2. 基于能耗水平的策略
        if current_data:
            energy_strategies = self._generate_energy_based_strategies(current_data, historical_data)
            strategies.extend(energy_strategies)
        
        # 3. 基于设备的策略
        if devices:
            device_strategies = self._generate_device_based_strategies(devices, current_data)
            strategies.extend(device_strategies)
        
        # 4. 基于历史数据的策略
        if historical_data:
            historical_strategies = self._generate_historical_based_strategies(historical_data, current_time)
            strategies.extend(historical_strategies)
        
        # 5. 预测性节能策略
        predictive_strategies = self._generate_predictive_strategies(current_data, historical_data)
        strategies.extend(predictive_strategies)
        
        # 排序策略（按优先级和预期节能量）
        strategies.sort(key=lambda x: (
            self._priority_to_number(x.get('priority', Config.Priority.MEDIUM)),
            -x.get('expected_saving', 0)
        ))
        
        # 记录策略历史
        for strategy in strategies:
            self._record_strategy(strategy)
        
        return strategies
    
    def _priority_to_number(self, priority: str) -> int:
        """
        将优先级字符串转换为数字用于排序（使用配置常量）
        
        Args:
            priority: 优先级字符串
            
        Returns:
            优先级数字（数字越小优先级越高）
        """
        return Config.Priority.PRIORITY_WEIGHT.get(priority, 1)
    
    def _generate_time_based_strategies(self, current_time: datetime, 
                                         current_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        生成基于时间的节能策略
        
        Args:
            current_time: 当前时间
            current_data: 当前能耗数据
            
        Returns:
            策略列表
        """
        strategies = []
        current_hour = current_time.hour
        current_weekday = current_time.weekday()
        
        # 检查是否在高峰时段
        is_peak = self._is_in_hours(current_hour, self.peak_hours)
        is_off_peak = self._is_in_hours(current_hour, self.off_peak_hours)
        
        # 是否是工作日
        is_weekday = current_weekday < 5
        
        # 1. 高峰时段策略
        if is_peak:
            # 从配置获取策略动作
            strategy_actions = Config.GENERAL_STRATEGY_ACTIONS.get('peak_hour_reduction', {})
            
            # 获取预期节能值
            expected_saving = (
                Config.EXPECTED_SAVINGS['time_optimization']['peak_hour_weekday'] 
                if is_weekday 
                else Config.EXPECTED_SAVINGS['time_optimization']['peak_hour_weekend']
            )
            
            priority = Config.Priority.HIGH if is_weekday else Config.Priority.MEDIUM
            
            strategy = {
                'strategy_type': Config.StrategyType.TIME_OPTIMIZATION,
                'priority': priority,
                'title': strategy_actions.get('title', '高峰时段节能建议'),
                'description': strategy_actions.get('description', '').format(hour=current_hour),
                'expected_saving': expected_saving,
                'actions': strategy_actions.get('actions', []),
                'parameters': {
                    'action': 'peak_hour_reduction',
                    'reduction_percentage': (
                        self.reduction_percentages[Config.Priority.HIGH] 
                        if is_weekday 
                        else self.reduction_percentages[Config.Priority.MEDIUM]
                    ),
                    'duration_hours': Config.TIME_RANGES['PEAK_REDUCTION_DURATION_HOURS']
                }
            }
            strategies.append(strategy)
        
        # 2. 低谷时段策略
        elif is_off_peak:
            strategy_actions = Config.GENERAL_STRATEGY_ACTIONS.get('off_peak_utilization', {})
            
            strategy = {
                'strategy_type': Config.StrategyType.TIME_OPTIMIZATION,
                'priority': Config.Priority.MEDIUM,
                'title': strategy_actions.get('title', '低谷时段优化建议'),
                'description': strategy_actions.get('description', ''),
                'expected_saving': Config.EXPECTED_SAVINGS['time_optimization']['off_peak'],
                'actions': strategy_actions.get('actions', []),
                'parameters': {
                    'action': 'off_peak_utilization',
                    'preferred_hours': self.off_peak_hours
                }
            }
            strategies.append(strategy)
        
        # 3. 周末节能策略
        if not is_weekday:
            strategy_actions = Config.GENERAL_STRATEGY_ACTIONS.get('weekend_mode', {})
            
            strategy = {
                'strategy_type': Config.StrategyType.TIME_OPTIMIZATION,
                'priority': Config.Priority.HIGH,
                'title': strategy_actions.get('title', '周末节能模式'),
                'description': strategy_actions.get('description', ''),
                'expected_saving': Config.EXPECTED_SAVINGS['time_optimization']['weekend_mode'],
                'actions': strategy_actions.get('actions', []),
                'parameters': {
                    'action': 'weekend_mode',
                    'reduction_percentage': self.reduction_percentages[Config.Priority.HIGH]
                }
            }
            strategies.append(strategy)
        
        # 4. 夜间节能策略
        night_start = Config.TIME_RANGES['NIGHT_START_HOUR']
        night_end = Config.TIME_RANGES['NIGHT_END_HOUR']
        
        if current_hour >= night_start or current_hour < night_end:
            strategy_actions = Config.GENERAL_STRATEGY_ACTIONS.get('nightly_check', {})
            
            strategy = {
                'strategy_type': Config.StrategyType.TIME_OPTIMIZATION,
                'priority': Config.Priority.MEDIUM,
                'title': strategy_actions.get('title', '夜间节能检查'),
                'description': strategy_actions.get('description', ''),
                'expected_saving': Config.EXPECTED_SAVINGS['time_optimization']['nightly_check'],
                'actions': strategy_actions.get('actions', []),
                'parameters': {
                    'action': 'nightly_check',
                    'recommended_shutdown': True
                }
            }
            strategies.append(strategy)
        
        return strategies
    
    def _generate_energy_based_strategies(self, current_data: Dict[str, Any],
                                            historical_data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        生成基于能耗水平的节能策略
        
        Args:
            current_data: 当前能耗数据
            historical_data: 历史能耗数据
            
        Returns:
            策略列表
        """
        strategies = []
        
        # 获取当前总能耗
        current_power = current_data.get('total_power', 0)
        
        # 分析历史数据
        min_data_for_strategy = Config.ENERGY_THRESHOLDS['MIN_HISTORICAL_DATA_FOR_STRATEGY']
        
        if historical_data and len(historical_data) > min_data_for_strategy:
            # 计算历史平均值
            historical_powers = [d.get('power', d.get('total_power', 0)) for d in historical_data]
            avg_power = np.mean(historical_powers)
            max_power = np.max(historical_powers)
            
            # 比较当前值与历史值
            ratio_to_avg = current_power / avg_power if avg_power > 0 else 1
            ratio_to_max = current_power / max_power if max_power > 0 else 1
            
            # 获取阈值配置
            ratio_to_avg_high = Config.ENERGY_THRESHOLDS['RATIO_TO_AVG_HIGH']
            ratio_to_max_warning = Config.ENERGY_THRESHOLDS['RATIO_TO_MAX_WARNING']
            
            # 高能耗策略
            if ratio_to_avg > ratio_to_avg_high:
                strategy_actions = Config.GENERAL_STRATEGY_ACTIONS.get('high_energy_warning', {})
                
                strategy = {
                    'strategy_type': Config.StrategyType.ENERGY_REDUCTION,
                    'priority': Config.Priority.HIGH,
                    'title': strategy_actions.get('title', '能耗偏高预警'),
                    'description': strategy_actions.get('description', '').format(
                        power=current_power, 
                        ratio=(ratio_to_avg - 1) * 100
                    ),
                    'expected_saving': Config.EXPECTED_SAVINGS['energy_reduction']['high_energy'],
                    'actions': strategy_actions.get('actions', []),
                    'parameters': {
                        'action': 'immediate_reduction',
                        'reduction_percentage': self.reduction_percentages[Config.Priority.HIGH],
                        'current_ratio': ratio_to_avg
                    }
                }
                strategies.append(strategy)
            
            # 接近峰值策略
            elif ratio_to_max > ratio_to_max_warning:
                strategy_actions = Config.GENERAL_STRATEGY_ACTIONS.get('peak_avoidance', {})
                
                strategy = {
                    'strategy_type': Config.StrategyType.ENERGY_REDUCTION,
                    'priority': Config.Priority.HIGH,
                    'title': strategy_actions.get('title', '接近历史峰值能耗'),
                    'description': strategy_actions.get('description', '').format(
                        ratio=ratio_to_max * 100
                    ),
                    'expected_saving': Config.EXPECTED_SAVINGS['energy_reduction']['peak_avoidance'],
                    'actions': strategy_actions.get('actions', []),
                    'parameters': {
                        'action': 'peak_avoidance',
                        'reduction_percentage': self.reduction_percentages[Config.Priority.MEDIUM]
                    }
                }
                strategies.append(strategy)
        
        return strategies
    
    def _generate_device_based_strategies(self, devices: List[Dict[str, Any]],
                                           current_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        生成基于设备的节能策略
        
        Args:
            devices: 设备列表
            current_data: 当前能耗数据
            
        Returns:
            策略列表
        """
        strategies = []
        
        # 按设备类型分组
        device_groups = {}
        for device in devices:
            device_type = device.get('type', Config.DeviceType.OTHER)
            if device_type not in device_groups:
                device_groups[device_type] = []
            device_groups[device_type].append(device)
        
        # 使用策略工厂生成各设备类型的策略
        for device_type, devices_in_group in device_groups.items():
            active_devices = [
                d for d in devices_in_group 
                if d.get('status') == Config.DeviceAction.STATE_ACTIVE
            ]
            
            if not active_devices:
                continue
            
            # 对于服务器类型，需要至少2台才能生成特定策略
            if device_type == Config.DeviceType.SERVER:
                if len(active_devices) <= 1:
                    continue
            
            # 获取策略实例
            strategy_instance = self.strategy_factory.get_strategy(device_type)
            device_name = strategy_instance.get_device_name()
            
            # 生成优化建议（复用策略逻辑）
            optimizations = strategy_instance.generate_optimization(active_devices, {'percentage': 0})
            
            for opt in optimizations:
                # 转换为策略格式
                strategy = {
                    'strategy_type': Config.StrategyType.DEVICE_OPTIMIZATION,
                    'priority': opt.get('priority', Config.Priority.MEDIUM),
                    'title': opt.get('title', f'{device_name}优化建议'),
                    'description': opt.get('description', f'当前有 {len(active_devices)} 套{device_name}运行，建议优化：'),
                    'expected_saving': opt.get('expected_saving', 10.0),
                    'actions': opt.get('actions', []),
                    'parameters': opt.get('parameters', {})
                }
                strategies.append(strategy)
        
        return strategies
    
    def _generate_historical_based_strategies(self, historical_data: List[Dict[str, Any]],
                                                current_time: datetime) -> List[Dict[str, Any]]:
        """
        生成基于历史数据的节能策略
        
        Args:
            historical_data: 历史能耗数据
            current_time: 当前时间
            
        Returns:
            策略列表
        """
        strategies = []
        
        # 获取最小数据量要求
        min_data_for_analysis = Config.ENERGY_THRESHOLDS['MIN_HISTORICAL_DATA_FOR_ANALYSIS']
        
        if len(historical_data) < min_data_for_analysis:
            return strategies
        
        # 分析每日模式
        try:
            import pandas as pd
            df = pd.DataFrame(historical_data)
            
            if 'timestamp' in df.columns and 'power' in df.columns:
                df['timestamp'] = pd.to_datetime(df['timestamp'])
                df['hour'] = df['timestamp'].dt.hour
                df['weekday'] = df['timestamp'].dt.weekday
                
                # 计算每小时的平均能耗
                hourly_stats = df.groupby('hour')['power'].agg(['mean', 'std'])
                
                # 找出异常高能耗的时段
                current_hour = current_time.hour
                hour_avg_ratio_threshold = Config.ENERGY_THRESHOLDS['HOUR_AVG_RATIO_THRESHOLD']
                
                if current_hour in hourly_stats.index:
                    current_mean = hourly_stats.loc[current_hour, 'mean']
                    overall_mean = df['power'].mean()
                    
                    if current_mean > overall_mean * hour_avg_ratio_threshold:
                        strategy_actions = Config.GENERAL_STRATEGY_ACTIONS.get('peak_prevention', {})
                        
                        strategy = {
                            'strategy_type': Config.StrategyType.HISTORICAL_OPTIMIZATION,
                            'priority': Config.Priority.MEDIUM,
                            'title': strategy_actions.get('title', '历史高能耗时段提醒'),
                            'description': strategy_actions.get('description', '').format(
                                hour=current_hour,
                                ratio=((current_mean / overall_mean) - 1) * 100
                            ),
                            'expected_saving': Config.EXPECTED_SAVINGS['historical_optimization']['peak_prevention'],
                            'actions': strategy_actions.get('actions', []),
                            'parameters': {
                                'action': 'peak_prevention',
                                'high_energy_hours': [current_hour]
                            }
                        }
                        strategies.append(strategy)
                
                # 分析周末 vs 工作日
                weekday_mean = df[df['weekday'] < 5]['power'].mean()
                weekend_mean = df[df['weekday'] >= 5]['power'].mean()
                weekend_ratio_threshold = Config.ENERGY_THRESHOLDS['WEEKEND_WEEKDAY_RATIO_THRESHOLD']
                
                if weekday_mean > 0 and (weekend_mean / weekday_mean) > weekend_ratio_threshold:
                    strategy_actions = Config.GENERAL_STRATEGY_ACTIONS.get('weekend_audit', {})
                    
                    strategy = {
                        'strategy_type': Config.StrategyType.HISTORICAL_OPTIMIZATION,
                        'priority': Config.Priority.MEDIUM,
                        'title': strategy_actions.get('title', '周末能耗偏高提醒'),
                        'description': strategy_actions.get('description', '').format(
                            ratio=(weekend_mean / weekday_mean) * 100
                        ),
                        'expected_saving': Config.EXPECTED_SAVINGS['historical_optimization']['weekend_audit'],
                        'actions': strategy_actions.get('actions', []),
                        'parameters': {
                            'action': 'weekend_audit',
                            'weekday_mean': weekday_mean,
                            'weekend_mean': weekend_mean
                        }
                    }
                    strategies.append(strategy)
        
        except ImportError:
            pass
        
        return strategies
    
    def _generate_predictive_strategies(self, current_data: Dict[str, Any],
                                          historical_data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        生成预测性节能策略
        
        Args:
            current_data: 当前能耗数据
            historical_data: 历史能耗数据
            
        Returns:
            策略列表
        """
        strategies = []
        
        # 简单的预测性策略（基于时间和历史趋势）
        current_time = datetime.now()
        current_hour = current_time.hour
        
        # 获取时间范围配置
        hours_to_peak_min = Config.TIME_RANGES['HOURS_TO_PEAK_MIN']
        hours_to_peak_max = Config.TIME_RANGES['HOURS_TO_PEAK_MAX']
        hours_to_off_peak_min = Config.TIME_RANGES['HOURS_TO_OFF_PEAK_MIN']
        hours_to_off_peak_max = Config.TIME_RANGES['HOURS_TO_OFF_PEAK_MAX']
        
        # 预测即将到来的高峰
        next_peak_hours = []
        for start, end in self.peak_hours:
            if current_hour < start:
                next_peak_hours.append((start, end))
        
        if next_peak_hours:
            next_start, next_end = next_peak_hours[0]
            hours_to_peak = next_start - current_hour
            
            if hours_to_peak_min < hours_to_peak <= hours_to_peak_max:
                strategy_actions = Config.GENERAL_STRATEGY_ACTIONS.get('pre_peak_preparation', {})
                
                strategy = {
                    'strategy_type': Config.StrategyType.PREDICTIVE_OPTIMIZATION,
                    'priority': Config.Priority.HIGH,
                    'title': strategy_actions.get('title', '即将进入高峰时段'),
                    'description': strategy_actions.get('description', '').format(
                        start=next_start,
                        end=next_end,
                        hours=hours_to_peak
                    ),
                    'expected_saving': Config.EXPECTED_SAVINGS['predictive_optimization']['pre_peak_preparation'],
                    'actions': strategy_actions.get('actions', []),
                    'parameters': {
                        'action': 'pre_peak_preparation',
                        'peak_start': next_start,
                        'hours_to_peak': hours_to_peak
                    }
                }
                strategies.append(strategy)
        
        # 预测即将到来的低谷
        next_off_peak_hours = []
        for start, end in self.off_peak_hours:
            if current_hour < start:
                next_off_peak_hours.append((start, end))
        
        if next_off_peak_hours:
            next_start, next_end = next_off_peak_hours[0]
            hours_to_off_peak = next_start - current_hour
            
            if hours_to_off_peak_min < hours_to_off_peak <= hours_to_off_peak_max:
                strategy_actions = Config.GENERAL_STRATEGY_ACTIONS.get('pre_off_peak_planning', {})
                
                strategy = {
                    'strategy_type': Config.StrategyType.PREDICTIVE_OPTIMIZATION,
                    'priority': Config.Priority.MEDIUM,
                    'title': strategy_actions.get('title', '即将进入低谷时段'),
                    'description': strategy_actions.get('description', '').format(
                        start=next_start,
                        end=next_end,
                        hours=hours_to_off_peak
                    ),
                    'expected_saving': Config.EXPECTED_SAVINGS['predictive_optimization']['pre_off_peak_planning'],
                    'actions': strategy_actions.get('actions', []),
                    'parameters': {
                        'action': 'pre_off_peak_planning',
                        'off_peak_start': next_start,
                        'hours_to_off_peak': hours_to_off_peak
                    }
                }
                strategies.append(strategy)
        
        return strategies
    
    def _is_in_hours(self, current_hour: int, hour_ranges: List[Tuple[int, int]]) -> bool:
        """
        检查当前小时是否在指定的时间范围内
        
        Args:
            current_hour: 当前小时
            hour_ranges: 时间范围列表（start, end），支持跨天（如22到6）
            
        Returns:
            是否在时间范围内
        """
        for start, end in hour_ranges:
            if start <= end:
                # 同一天
                if start <= current_hour < end:
                    return True
            else:
                # 跨天
                if current_hour >= start or current_hour < end:
                    return True
        return False
    
    def _record_strategy(self, strategy: Dict[str, Any]):
        """
        记录策略到历史
        
        Args:
            strategy: 策略对象
        """
        strategy_copy = strategy.copy()
        strategy_copy['generated_at'] = datetime.now().isoformat()
        
        self.strategy_history.append(strategy_copy)
        
        # 限制历史记录数量
        if len(self.strategy_history) > 1000:
            self.strategy_history = self.strategy_history[-500:]
    
    def get_strategy_history(self, limit: int = 100) -> List[Dict[str, Any]]:
        """
        获取策略历史记录
        
        Args:
            limit: 返回数量限制
            
        Returns:
            策略历史列表
        """
        return self.strategy_history[-limit:]
    
    def evaluate_strategy_impact(self, strategy: Dict[str, Any], 
                                  before_data: List[Dict[str, Any]],
                                  after_data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        评估策略实施效果
        
        Args:
            strategy: 策略对象
            before_data: 实施前数据
            after_data: 实施后数据
            
        Returns:
            效果评估结果
        """
        if not before_data or not after_data:
            return {'error': '数据不足'}
        
        # 计算实施前后的平均能耗
        before_powers = [d.get('power', d.get('total_power', 0)) for d in before_data]
        after_powers = [d.get('power', d.get('total_power', 0)) for d in after_data]
        
        before_mean = np.mean(before_powers)
        after_mean = np.mean(after_powers)
        
        # 计算节能效果
        if before_mean > 0:
            saving_percentage = ((before_mean - after_mean) / before_mean) * 100
            actual_saving = before_mean - after_mean
        else:
            saving_percentage = 0
            actual_saving = 0
        
        # 与预期比较
        expected_saving = strategy.get('expected_saving', 0)
        
        return {
            'strategy_id': strategy.get('id'),
            'strategy_title': strategy.get('title'),
            'before_mean': round(before_mean, 2),
            'after_mean': round(after_mean, 2),
            'actual_saving': round(actual_saving, 2),
            'saving_percentage': round(saving_percentage, 2),
            'expected_saving_percentage': expected_saving,
            'meets_expectation': saving_percentage >= expected_saving * 0.8,
            'data_points_before': len(before_data),
            'data_points_after': len(after_data)
        }
