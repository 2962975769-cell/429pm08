import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Tuple
from collections import deque
from config import Config


class ThresholdAlert:
    """动态阈值报警模块
    
    支持静态阈值和动态阈值两种报警模式：
    - 静态阈值：基于固定的阈值进行报警
    - 动态阈值：基于历史数据的统计分析，自适应调整阈值
    
    同时支持多级报警严重程度和报警冷却机制。
    """
    
    def __init__(self):
        """
        初始化阈值报警器
        """
        self.config = Config.THRESHOLD_CONFIG
        self.static_threshold = self.config.get('static_threshold', 1000)
        self.dynamic_percentile = self.config.get('dynamic_threshold_percentile', 95)
        self.lookback_hours = self.config.get('lookback_hours', 24 * 7)
        self.alert_cooldown_minutes = self.config.get('alert_cooldown_minutes', 30)
        self.critical_multiplier = self.config.get('critical_multiplier', 1.5)
        
        # 报警历史记录
        self.alert_history: Dict[str, datetime] = {}  # 设备ID -> 最后报警时间
        
        # 活跃报警列表
        self.active_alerts: List[Dict[str, Any]] = []
        
        # 历史数据缓存（用于动态阈值计算）
        self.data_cache: Dict[str, deque] = {}  # 设备ID -> 数据队列
    
    def calculate_dynamic_threshold(self, historical_data: List[float], 
                                     percentile: int = None) -> Dict[str, float]:
        """
        计算动态阈值
        
        Args:
            historical_data: 历史数据列表
            percentile: 百分位数，默认使用配置中的值
            
        Returns:
            包含阈值信息的字典
        """
        if not historical_data or len(historical_data) < 10:
            # 数据不足，使用静态阈值
            return {
                'threshold': self.static_threshold,
                'lower_bound': self.static_threshold * 0.5,
                'upper_bound': self.static_threshold,
                'critical_threshold': self.static_threshold * self.critical_multiplier,
                'method': 'static',
                'data_points': 0
            }
        
        if percentile is None:
            percentile = self.dynamic_percentile
        
        # 转换为numpy数组
        data = np.array(historical_data)
        
        # 移除异常值（使用IQR方法）
        q1 = np.percentile(data, 25)
        q3 = np.percentile(data, 75)
        iqr = q3 - q1
        
        # 过滤异常值
        lower_bound = q1 - 1.5 * iqr
        upper_bound = q3 + 1.5 * iqr
        filtered_data = data[(data >= lower_bound) & (data <= upper_bound)]
        
        if len(filtered_data) < 5:
            filtered_data = data
        
        # 计算统计量
        mean_value = np.mean(filtered_data)
        std_value = np.std(filtered_data)
        median_value = np.median(filtered_data)
        
        # 计算百分位阈值
        percentile_threshold = np.percentile(filtered_data, percentile)
        
        # 计算动态阈值（基于均值和标准差）
        dynamic_threshold = mean_value + 2 * std_value
        
        # 综合考虑百分位和均值标准差方法
        final_threshold = max(percentile_threshold, dynamic_threshold)
        
        # 确保阈值不低于合理值
        final_threshold = max(final_threshold, mean_value * 1.1)
        
        # 计算临界阈值
        critical_threshold = final_threshold * self.critical_multiplier
        
        return {
            'threshold': round(final_threshold, 2),
            'lower_bound': round(mean_value - std_value, 2),
            'upper_bound': round(mean_value + std_value, 2),
            'critical_threshold': round(critical_threshold, 2),
            'mean': round(mean_value, 2),
            'median': round(median_value, 2),
            'std': round(std_value, 2),
            'percentile': percentile,
            'percentile_value': round(percentile_threshold, 2),
            'method': 'dynamic',
            'data_points': len(filtered_data)
        }
    
    def check_thresholds(self, current_data: Dict[str, Any], 
                         historical_data: List[float] = None) -> List[Dict[str, Any]]:
        """
        检查当前数据是否超过阈值
        
        Args:
            current_data: 当前能耗数据
            historical_data: 历史数据（用于计算动态阈值）
            
        Returns:
            报警列表
        """
        alerts = []
        current_time = datetime.now()
        
        # 提取当前能耗值
        if 'total_power' in current_data:
            total_power = current_data['total_power']
            device_id = 'system_total'
            device_name = '系统总能耗'
        elif 'power' in current_data:
            total_power = current_data['power']
            device_id = current_data.get('device_id', 'unknown')
            device_name = current_data.get('device_name', '未知设备')
        else:
            return alerts
        
        # 计算阈值
        if historical_data:
            threshold_info = self.calculate_dynamic_threshold(historical_data)
        else:
            # 如果没有历史数据，检查缓存
            cached_data = self._get_cached_data(device_id)
            if cached_data:
                threshold_info = self.calculate_dynamic_threshold(list(cached_data))
            else:
                threshold_info = self.calculate_dynamic_threshold([])
        
        # 更新数据缓存
        self._update_cache(device_id, total_power)
        
        # 检查是否在冷却期
        if self._is_in_cooldown(device_id, current_time):
            return alerts
        
        # 检查是否超过阈值
        threshold = threshold_info['threshold']
        critical_threshold = threshold_info['critical_threshold']
        
        alert = None
        
        # 检查临界阈值
        if total_power > critical_threshold:
            alert = self._create_alert(
                device_id=device_id,
                device_name=device_name,
                current_value=total_power,
                threshold_value=critical_threshold,
                severity='critical',
                threshold_info=threshold_info,
                timestamp=current_time
            )
            alerts.append(alert)
            
            # 更新报警历史
            self._update_alert_history(device_id, current_time)
            
        # 检查普通阈值
        elif total_power > threshold:
            alert = self._create_alert(
                device_id=device_id,
                device_name=device_name,
                current_value=total_power,
                threshold_value=threshold,
                severity='warning',
                threshold_info=threshold_info,
                timestamp=current_time
            )
            alerts.append(alert)
            
            # 更新报警历史
            self._update_alert_history(device_id, current_time)
        
        # 检查是否低于正常范围（可能的异常情况）
        elif total_power < threshold_info.get('lower_bound', threshold * 0.5):
            # 只有在明显低于正常范围时才报警
            if total_power < threshold_info.get('lower_bound', threshold * 0.3):
                alert = self._create_alert(
                    device_id=device_id,
                    device_name=device_name,
                    current_value=total_power,
                    threshold_value=threshold_info.get('lower_bound', threshold * 0.3),
                    severity='info',
                    threshold_info=threshold_info,
                    timestamp=current_time,
                    alert_type='low_energy'
                )
                alerts.append(alert)
        
        # 添加到活跃报警列表
        if alert:
            self._add_active_alert(alert)
        
        return alerts
    
    def check_multiple_devices(self, devices_data: List[Dict[str, Any]], 
                                historical_data_map: Dict[str, List[float]] = None) -> List[Dict[str, Any]]:
        """
        检查多个设备的阈值
        
        Args:
            devices_data: 多个设备的当前数据列表
            historical_data_map: 设备ID到历史数据的映射
            
        Returns:
            所有报警列表
        """
        all_alerts = []
        
        for device_data in devices_data:
            device_id = device_data.get('device_id')
            
            # 获取该设备的历史数据
            historical_data = None
            if historical_data_map and device_id in historical_data_map:
                historical_data = historical_data_map[device_id]
            
            # 检查阈值
            alerts = self.check_thresholds(device_data, historical_data)
            all_alerts.extend(alerts)
        
        return all_alerts
    
    def _create_alert(self, device_id: str, device_name: str, current_value: float,
                      threshold_value: float, severity: str, threshold_info: Dict[str, Any],
                      timestamp: datetime, alert_type: str = 'threshold') -> Dict[str, Any]:
        """
        创建报警对象
        
        Args:
            device_id: 设备ID
            device_name: 设备名称
            current_value: 当前值
            threshold_value: 阈值
            severity: 严重程度（critical, warning, info）
            threshold_info: 阈值信息
            timestamp: 时间戳
            alert_type: 报警类型
            
        Returns:
            报警对象
        """
        # 生成报警消息
        if alert_type == 'low_energy':
            message = f"设备 {device_name} 能耗异常偏低，当前值: {current_value:.2f}，正常范围下限: {threshold_value:.2f}"
        else:
            if severity == 'critical':
                message = f"设备 {device_name} 能耗严重超标！当前值: {current_value:.2f}，临界阈值: {threshold_value:.2f}，超出 {(current_value/threshold_value-1)*100:.1f}%"
            else:
                message = f"设备 {device_name} 能耗超过预警阈值，当前值: {current_value:.2f}，预警阈值: {threshold_value:.2f}，超出 {(current_value/threshold_value-1)*100:.1f}%"
        
        alert = {
            'id': f"alert_{timestamp.strftime('%Y%m%d%H%M%S')}_{device_id}",
            'device_id': device_id,
            'device_name': device_name,
            'alert_type': alert_type,
            'severity': severity,
            'message': message,
            'actual_value': round(current_value, 2),
            'threshold_value': round(threshold_value, 2),
            'threshold_info': threshold_info,
            'timestamp': timestamp.isoformat(),
            'is_active': True,
            'created_at': timestamp.isoformat()
        }
        
        return alert
    
    def _is_in_cooldown(self, device_id: str, current_time: datetime) -> bool:
        """
        检查设备是否在报警冷却期内
        
        Args:
            device_id: 设备ID
            current_time: 当前时间
            
        Returns:
            是否在冷却期
        """
        if device_id not in self.alert_history:
            return False
        
        last_alert_time = self.alert_history[device_id]
        cooldown_period = timedelta(minutes=self.alert_cooldown_minutes)
        
        return current_time - last_alert_time < cooldown_period
    
    def _update_alert_history(self, device_id: str, alert_time: datetime):
        """
        更新设备的报警历史
        
        Args:
            device_id: 设备ID
            alert_time: 报警时间
        """
        self.alert_history[device_id] = alert_time
    
    def _get_cached_data(self, device_id: str) -> Optional[List[float]]:
        """
        获取缓存的历史数据
        
        Args:
            device_id: 设备ID
            
        Returns:
            缓存的数据列表
        """
        if device_id in self.data_cache:
            return list(self.data_cache[device_id])
        return None
    
    def _update_cache(self, device_id: str, value: float):
        """
        更新数据缓存
        
        Args:
            device_id: 设备ID
            value: 新数据值
        """
        # 计算缓存大小（基于lookback小时，假设每小时60个数据点）
        max_cache_size = self.lookback_hours * 60
        
        if device_id not in self.data_cache:
            self.data_cache[device_id] = deque(maxlen=max_cache_size)
        
        self.data_cache[device_id].append(value)
    
    def _add_active_alert(self, alert: Dict[str, Any]):
        """
        添加活跃报警
        
        Args:
            alert: 报警对象
        """
        # 检查是否已存在相同类型的活跃报警
        for existing_alert in self.active_alerts:
            if (existing_alert['device_id'] == alert['device_id'] and 
                existing_alert['severity'] == alert['severity'] and
                existing_alert['is_active']):
                # 更新现有报警
                existing_alert.update(alert)
                return
        
        # 添加新报警
        self.active_alerts.append(alert)
        
        # 限制活跃报警数量
        if len(self.active_alerts) > 100:
            # 按时间排序，保留最新的
            self.active_alerts.sort(key=lambda x: x['timestamp'], reverse=True)
            self.active_alerts = self.active_alerts[:100]
    
    def get_alerts(self, active: bool = None, severity: str = None, 
                   limit: int = 100) -> List[Dict[str, Any]]:
        """
        获取报警列表
        
        Args:
            active: 是否只获取活跃报警
            severity: 按严重程度过滤
            limit: 返回数量限制
            
        Returns:
            报警列表
        """
        filtered_alerts = self.active_alerts.copy()
        
        # 过滤活跃状态
        if active is not None:
            filtered_alerts = [a for a in filtered_alerts if a.get('is_active', False) == active]
        
        # 过滤严重程度
        if severity:
            filtered_alerts = [a for a in filtered_alerts if a.get('severity') == severity]
        
        # 按时间排序（最新的在前）
        filtered_alerts.sort(key=lambda x: x['timestamp'], reverse=True)
        
        # 限制数量
        return filtered_alerts[:limit]
    
    def acknowledge_alert(self, alert_id: str, acknowledged_by: str = None) -> bool:
        """
        确认报警
        
        Args:
            alert_id: 报警ID
            acknowledged_by: 确认人
            
        Returns:
            是否确认成功
        """
        for alert in self.active_alerts:
            if alert.get('id') == alert_id:
                alert['is_active'] = False
                alert['acknowledged_at'] = datetime.now().isoformat()
                alert['acknowledged_by'] = acknowledged_by
                return True
        
        return False
    
    def get_threshold_statistics(self, device_id: str = None) -> Dict[str, Any]:
        """
        获取阈值统计信息
        
        Args:
            device_id: 设备ID（可选），如果不提供则返回所有设备的统计
            
        Returns:
            阈值统计信息
        """
        stats = {
            'static_threshold': self.static_threshold,
            'dynamic_percentile': self.dynamic_percentile,
            'lookback_hours': self.lookback_hours,
            'alert_cooldown_minutes': self.alert_cooldown_minutes,
            'critical_multiplier': self.critical_multiplier,
            'devices': {}
        }
        
        if device_id:
            devices_to_check = [device_id]
        else:
            devices_to_check = list(self.data_cache.keys())
        
        for dev_id in devices_to_check:
            cached_data = self._get_cached_data(dev_id)
            if cached_data:
                threshold_info = self.calculate_dynamic_threshold(cached_data)
                stats['devices'][dev_id] = threshold_info
        
        # 活跃报警统计
        active_alerts = self.get_alerts(active=True)
        stats['active_alerts'] = {
            'total': len(active_alerts),
            'critical': len([a for a in active_alerts if a.get('severity') == 'critical']),
            'warning': len([a for a in active_alerts if a.get('severity') == 'warning']),
            'info': len([a for a in active_alerts if a.get('severity') == 'info'])
        }
        
        return stats
    
    def clear_old_alerts(self, hours: int = 24):
        """
        清理旧的非活跃报警
        
        Args:
            hours: 保留多少小时内的报警
        """
        cutoff_time = datetime.now() - timedelta(hours=hours)
        cutoff_str = cutoff_time.isoformat()
        
        # 过滤保留的报警
        self.active_alerts = [
            alert for alert in self.active_alerts
            if alert.get('is_active', False) or alert.get('timestamp', '') > cutoff_str
        ]
