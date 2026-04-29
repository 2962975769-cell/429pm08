from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Tuple
import numpy as np
from config import Config


class EnergyStrategy:
    """节能策略推荐模块
    
    基于能耗数据和设备状态，智能生成节能策略建议，包括：
    1. 时间优化策略（高峰/低谷时段调整）
    2. 设备运行优化策略
    3. 温度设定优化策略
    4. 负载均衡策略
    5. 预测性节能策略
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
            self._priority_to_number(x.get('priority', 'medium')),
            -x.get('expected_saving', 0)
        ))
        
        # 记录策略历史
        for strategy in strategies:
            self._record_strategy(strategy)
        
        return strategies
    
    def _priority_to_number(self, priority: str) -> int:
        """将优先级字符串转换为数字用于排序"""
        priority_map = {'high': 0, 'medium': 1, 'low': 2}
        return priority_map.get(priority, 1)
    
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
            strategy = {
                'strategy_type': 'time_optimization',
                'priority': 'high' if is_weekday else 'medium',
                'title': '高峰时段节能建议',
                'description': f'当前处于用电高峰时段（{current_hour}:00），建议采取以下节能措施：',
                'expected_saving': 15.0 if is_weekday else 10.0,
                'actions': [
                    '适当提高空调设定温度（夏季+1-2°C，冬季-1-2°C）',
                    '关闭非必要区域的照明',
                    '暂停非紧急设备运行',
                    '优化通风系统运行'
                ],
                'parameters': {
                    'action': 'peak_hour_reduction',
                    'reduction_percentage': self.reduction_percentages['high'] if is_weekday else self.reduction_percentages['medium'],
                    'duration_hours': 2
                }
            }
            strategies.append(strategy)
        
        # 2. 低谷时段策略
        elif is_off_peak:
            strategy = {
                'strategy_type': 'time_optimization',
                'priority': 'medium',
                'title': '低谷时段优化建议',
                'description': '当前处于用电低谷时段，可以利用低电价进行储能或延迟任务：',
                'expected_saving': 8.0,
                'actions': [
                    '将高能耗任务转移到此时段执行',
                    '利用冰蓄冷/储热系统进行能量存储',
                    '进行设备维护和测试'
                ],
                'parameters': {
                    'action': 'off_peak_utilization',
                    'preferred_hours': self.off_peak_hours
                }
            }
            strategies.append(strategy)
        
        # 3. 周末节能策略
        if not is_weekday:
            strategy = {
                'strategy_type': 'time_optimization',
                'priority': 'high',
                'title': '周末节能模式',
                'description': '今天是周末，建议启用周末节能模式：',
                'expected_saving': 25.0,
                'actions': [
                    '将空调设置为节能模式或关闭',
                    '只保留必要区域的照明',
                    '关闭非必要服务器和设备',
                    '启用定时开关'
                ],
                'parameters': {
                    'action': 'weekend_mode',
                    'reduction_percentage': self.reduction_percentages['high']
                }
            }
            strategies.append(strategy)
        
        # 4. 夜间节能策略
        if 22 <= current_hour or current_hour < 6:
            strategy = {
                'strategy_type': 'time_optimization',
                'priority': 'medium',
                'title': '夜间节能检查',
                'description': '当前是夜间时段，请检查：',
                'expected_saving': 12.0,
                'actions': [
                    '确认所有非必要设备已关闭',
                    '检查空调是否已调整到夜间模式',
                    '确认照明系统已按计划关闭',
                    '检查是否有设备异常运行'
                ],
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
        if historical_data and len(historical_data) > 10:
            # 计算历史平均值
            historical_powers = [d.get('power', d.get('total_power', 0)) for d in historical_data]
            avg_power = np.mean(historical_powers)
            max_power = np.max(historical_powers)
            
            # 比较当前值与历史值
            ratio_to_avg = current_power / avg_power if avg_power > 0 else 1
            ratio_to_max = current_power / max_power if max_power > 0 else 1
            
            # 高能耗策略
            if ratio_to_avg > 1.3:
                strategy = {
                    'strategy_type': 'energy_reduction',
                    'priority': 'high',
                    'title': '能耗偏高预警',
                    'description': f'当前能耗（{current_power:.1f}）比历史平均值高出 {(ratio_to_avg-1)*100:.1f}%，建议立即采取节能措施：',
                    'expected_saving': 20.0,
                    'actions': [
                        '立即排查是否有设备异常运行',
                        '检查是否有未关闭的设备',
                        '临时降低空调负载',
                        '关闭非必要照明'
                    ],
                    'parameters': {
                        'action': 'immediate_reduction',
                        'reduction_percentage': self.reduction_percentages['high'],
                        'current_ratio': ratio_to_avg
                    }
                }
                strategies.append(strategy)
            
            # 接近峰值策略
            elif ratio_to_max > 0.9:
                strategy = {
                    'strategy_type': 'energy_reduction',
                    'priority': 'high',
                    'title': '接近历史峰值能耗',
                    'description': f'当前能耗已接近历史峰值（{ratio_to_max*100:.1f}%），建议采取限载措施：',
                    'expected_saving': 15.0,
                    'actions': [
                        '启动负载均衡策略',
                        '延迟非紧急任务',
                        '启用备用电源或储能系统',
                        '考虑需求响应'
                    ],
                    'parameters': {
                        'action': 'peak_avoidance',
                        'reduction_percentage': self.reduction_percentages['medium']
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
            device_type = device.get('type', 'other')
            if device_type not in device_groups:
                device_groups[device_type] = []
            device_groups[device_type].append(device)
        
        # 1. HVAC设备策略
        if 'hvac' in device_groups:
            hvac_devices = device_groups['hvac']
            active_hvac = [d for d in hvac_devices if d.get('status') == 'active']
            
            if active_hvac:
                strategy = {
                    'strategy_type': 'device_optimization',
                    'priority': 'medium',
                    'title': '空调系统优化建议',
                    'description': f'当前有 {len(active_hvac)} 套空调系统运行，建议优化：',
                    'expected_saving': 12.0,
                    'actions': [
                        f'夏季建议将温度设定在 {self.temperature_range[1]}°C 以上',
                        f'冬季建议将温度设定在 {self.temperature_range[0]}°C 以下',
                        '定期检查空调滤网清洁情况',
                        '考虑分区控制，只在有人区域运行',
                        '利用自然通风减少空调使用'
                    ],
                    'parameters': {
                        'action': 'hvac_optimization',
                        'device_ids': [d['id'] for d in active_hvac],
                        'recommended_temp_range': self.temperature_range
                    }
                }
                strategies.append(strategy)
        
        # 2. 照明设备策略
        if 'lighting' in device_groups:
            lighting_devices = device_groups['lighting']
            active_lighting = [d for d in lighting_devices if d.get('status') == 'active']
            
            if active_lighting:
                strategy = {
                    'strategy_type': 'device_optimization',
                    'priority': 'low',
                    'title': '照明系统优化建议',
                    'description': f'当前有 {len(active_lighting)} 套照明系统运行，建议优化：',
                    'expected_saving': 8.0,
                    'actions': [
                        '充分利用自然光，关闭不必要的照明',
                        '将照明调整到合适亮度（避免过亮）',
                        '启用人体感应和定时开关',
                        '使用LED等高效照明设备',
                        '分区控制照明系统'
                    ],
                    'parameters': {
                        'action': 'lighting_optimization',
                        'device_ids': [d['id'] for d in active_lighting]
                    }
                }
                strategies.append(strategy)
        
        # 3. 服务器设备策略
        if 'server' in device_groups:
            server_devices = device_groups['server']
            active_servers = [d for d in server_devices if d.get('status') == 'active']
            
            if len(active_servers) > 1:
                strategy = {
                    'strategy_type': 'device_optimization',
                    'priority': 'medium',
                    'title': '服务器资源优化建议',
                    'description': f'当前有 {len(active_servers)} 台服务器运行，建议优化：',
                    'expected_saving': 10.0,
                    'actions': [
                        '实施虚拟化和容器化，提高资源利用率',
                        '启用服务器休眠和动态电源管理',
                        '优化负载均衡，避免资源浪费',
                        '定期清理不必要的服务和进程',
                        '考虑服务器整合'
                    ],
                    'parameters': {
                        'action': 'server_optimization',
                        'device_ids': [d['id'] for d in active_servers]
                    }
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
        
        if len(historical_data) < 50:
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
                
                if current_hour in hourly_stats.index:
                    current_mean = hourly_stats.loc[current_hour, 'mean']
                    overall_mean = df['power'].mean()
                    
                    if current_mean > overall_mean * 1.2:
                        strategy = {
                            'strategy_type': 'historical_optimization',
                            'priority': 'medium',
                            'title': '历史高能耗时段提醒',
                            'description': f'根据历史数据，{current_hour}:00 时段通常能耗较高（比平均值高 {((current_mean/overall_mean)-1)*100:.1f}%），建议提前采取预防措施：',
                            'expected_saving': 10.0,
                            'actions': [
                                '提前降低其他设备负载',
                                '做好储能准备',
                                '考虑预冷/预热策略',
                                '优化生产计划避开高峰'
                            ],
                            'parameters': {
                                'action': 'peak_prevention',
                                'high_energy_hours': [current_hour]
                            }
                        }
                        strategies.append(strategy)
                
                # 分析周末 vs 工作日
                weekday_mean = df[df['weekday'] < 5]['power'].mean()
                weekend_mean = df[df['weekday'] >= 5]['power'].mean()
                
                if weekday_mean > 0 and (weekend_mean / weekday_mean) > 0.7:
                    strategy = {
                        'strategy_type': 'historical_optimization',
                        'priority': 'medium',
                        'title': '周末能耗偏高提醒',
                        'description': f'历史数据显示周末能耗为工作日的 {(weekend_mean/weekday_mean)*100:.1f}%，建议检查周末节能策略执行情况：',
                        'expected_saving': 15.0,
                        'actions': [
                            '确认周末是否有不必要的设备运行',
                            '检查定时开关是否正常工作',
                            '优化周末值班人员安排',
                            '考虑远程监控和控制'
                        ],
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
        
        # 预测即将到来的高峰
        next_peak_hours = []
        for start, end in self.peak_hours:
            if current_hour < start:
                next_peak_hours.append((start, end))
        
        if next_peak_hours:
            next_start, next_end = next_peak_hours[0]
            hours_to_peak = next_start - current_hour
            
            if 0 < hours_to_peak <= 2:
                strategy = {
                    'strategy_type': 'predictive_optimization',
                    'priority': 'high',
                    'title': '即将进入高峰时段',
                    'description': f'距离下一个用电高峰（{next_start}:00 - {next_end}:00）还有 {hours_to_peak} 小时，建议提前准备：',
                    'expected_saving': 18.0,
                    'actions': [
                        '提前完成高能耗任务',
                        '利用储能系统储备能量',
                        '将空调温度调整到舒适范围的边界',
                        '通知各部门做好节能准备'
                    ],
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
            
            if 0 < hours_to_off_peak <= 3:
                strategy = {
                    'strategy_type': 'predictive_optimization',
                    'priority': 'medium',
                    'title': '即将进入低谷时段',
                    'description': f'距离下一个用电低谷（{next_start}:00 - {next_end}:00）还有 {hours_to_off_peak} 小时，可以规划：',
                    'expected_saving': 10.0,
                    'actions': [
                        '延迟非紧急高能耗任务到低谷时段',
                        '准备利用低谷电价进行储能',
                        '安排设备维护任务'
                    ],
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
