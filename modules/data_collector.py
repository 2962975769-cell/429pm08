import random
import math
from datetime import datetime
from typing import Dict, List, Any, Optional
from config import Config


class DataCollector:
    """能耗数据采集模块
    
    负责从设备采集能耗数据，支持真实设备和模拟数据两种模式。
    在开发环境下主要使用模拟数据。
    """
    
    def __init__(self, data_storage):
        """
        初始化数据采集器
        
        Args:
            data_storage: 数据存储实例，用于保存采集到的数据
        """
        self.data_storage = data_storage
        self.devices = Config.SIMULATED_DEVICES
        self._initialize_device_parameters()
    
    def _initialize_device_parameters(self):
        """初始化设备的模拟参数"""
        self.device_params = {}
        
        for device in self.devices:
            device_id = device['id']
            device_type = device['type']
            
            # 根据设备类型设置不同的模拟参数
            params = {
                'base_power': device['base_power'],
                'variance': self._get_device_variance(device_type),
                'daily_pattern': self._get_daily_pattern(device_type),
                'weekly_pattern': self._get_weekly_pattern(device_type),
                'seasonal_factor': self._get_seasonal_factor(),
                'efficiency': 0.9 + random.uniform(-0.05, 0.05),
                'current_load': random.uniform(0.3, 0.8)
            }
            
            self.device_params[device_id] = params
    
    def _get_device_variance(self, device_type: str) -> float:
        """获取不同设备类型的功率波动方差"""
        variances = {
            'hvac': 0.15,
            'lighting': 0.05,
            'server': 0.1,
            'pump': 0.08,
            'other': 0.1
        }
        return variances.get(device_type, 0.1)
    
    def _get_daily_pattern(self, device_type: str) -> Dict[int, float]:
        """获取设备的每日能耗模式（24小时）"""
        patterns = {
            'hvac': self._hvac_daily_pattern(),
            'lighting': self._lighting_daily_pattern(),
            'server': self._server_daily_pattern(),
            'pump': self._pump_daily_pattern(),
            'other': self._default_daily_pattern()
        }
        return patterns.get(device_type, self._default_daily_pattern())
    
    def _hvac_daily_pattern(self) -> Dict[int, float]:
        """中央空调的每日模式"""
        pattern = {}
        for hour in range(24):
            if 6 <= hour < 9:
                # 早晨升温/降温
                pattern[hour] = 0.8
            elif 9 <= hour < 18:
                # 工作时间，维持温度
                pattern[hour] = 1.0
            elif 18 <= hour < 22:
                # 傍晚，部分人员离开
                pattern[hour] = 0.7
            else:
                # 夜间，节能模式
                pattern[hour] = 0.3
        return pattern
    
    def _lighting_daily_pattern(self) -> Dict[int, float]:
        """照明的每日模式"""
        pattern = {}
        for hour in range(24):
            if 7 <= hour < 9:
                # 上班高峰
                pattern[hour] = 0.8
            elif 9 <= hour < 18:
                # 工作时间
                pattern[hour] = 1.0
            elif 18 <= hour < 20:
                # 加班时间
                pattern[hour] = 0.5
            else:
                # 夜间
                pattern[hour] = 0.1
        return pattern
    
    def _server_daily_pattern(self) -> Dict[int, float]:
        """服务器的每日模式"""
        pattern = {}
        for hour in range(24):
            if 0 <= hour < 6:
                # 凌晨，低负载
                pattern[hour] = 0.6
            elif 6 <= hour < 10:
                # 早晨，业务增长
                pattern[hour] = 0.85
            elif 10 <= hour < 16:
                # 白天高峰
                pattern[hour] = 1.0
            elif 16 <= hour < 20:
                # 傍晚，业务下降
                pattern[hour] = 0.9
            else:
                # 夜间，备份和维护
                pattern[hour] = 0.75
        return pattern
    
    def _pump_daily_pattern(self) -> Dict[int, float]:
        """水泵的每日模式"""
        pattern = {}
        for hour in range(24):
            if 6 <= hour < 8:
                # 早晨用水高峰
                pattern[hour] = 0.9
            elif 11 <= hour < 13:
                # 中午用水高峰
                pattern[hour] = 0.85
            elif 17 <= hour < 19:
                # 傍晚用水高峰
                pattern[hour] = 0.9
            else:
                # 其他时间
                pattern[hour] = 0.5
        return pattern
    
    def _default_daily_pattern(self) -> Dict[int, float]:
        """默认每日模式"""
        pattern = {}
        for hour in range(24):
            if 8 <= hour < 18:
                pattern[hour] = 1.0
            else:
                pattern[hour] = 0.5
        return pattern
    
    def _get_weekly_pattern(self, device_type: str) -> Dict[int, float]:
        """获取设备的每周能耗模式"""
        # 默认模式：工作日高，周末低
        pattern = {}
        for day in range(7):
            if day < 5:  # 工作日
                pattern[day] = 1.0
            else:  # 周末
                if device_type in ['server', 'pump']:
                    pattern[day] = 0.9  # 服务器和水泵周末也需要运行
                else:
                    pattern[day] = 0.6  # 其他设备周末节能
        return pattern
    
    def _get_seasonal_factor(self) -> float:
        """获取季节因子"""
        now = datetime.now()
        month = now.month
        
        # 简单的季节因子，基于北半球气候
        if 6 <= month <= 8:
            # 夏季，空调需求高
            return 1.2
        elif 12 <= month <= 2:
            # 冬季，供暖需求高
            return 1.1
        elif 3 <= month <= 5 or 9 <= month <= 11:
            # 春秋，能耗较低
            return 0.9
        else:
            return 1.0
    
    def _simulate_device_power(self, device_id: str, timestamp: datetime) -> Dict[str, Any]:
        """模拟设备的功率消耗"""
        params = self.device_params.get(device_id, {})
        if not params:
            return {}
        
        # 获取基础参数
        base_power = params['base_power']
        variance = params['variance']
        daily_pattern = params['daily_pattern']
        weekly_pattern = params['weekly_pattern']
        seasonal_factor = params['seasonal_factor']
        efficiency = params['efficiency']
        
        # 计算时间相关因子
        hour = timestamp.hour
        weekday = timestamp.weekday()
        
        daily_factor = daily_pattern.get(hour, 1.0)
        weekly_factor = weekly_pattern.get(weekday, 1.0)
        
        # 添加随机波动
        random_factor = 1.0 + random.uniform(-variance, variance)
        
        # 添加温度影响（模拟）
        temp_effect = self._simulate_temperature_effect(timestamp)
        
        # 计算最终功率
        actual_power = base_power * daily_factor * weekly_factor * seasonal_factor * random_factor * temp_effect
        actual_power = actual_power / efficiency  # 考虑设备效率
        
        # 确保功率为正
        actual_power = max(0, actual_power)
        
        # 检查设备状态
        device_info = next((d for d in self.devices if d['id'] == device_id), None)
        if device_info and device_info.get('status') == 'inactive':
            actual_power = 0
        
        return {
            'device_id': device_id,
            'timestamp': timestamp.isoformat(),
            'power': round(actual_power, 2),
            'base_power': base_power,
            'efficiency': efficiency,
            'daily_factor': daily_factor,
            'weekly_factor': weekly_factor,
            'seasonal_factor': seasonal_factor
        }
    
    def _simulate_temperature_effect(self, timestamp: datetime) -> float:
        """模拟温度对能耗的影响"""
        hour = timestamp.hour
        month = timestamp.month
        
        # 基础温度影响因子
        base_factor = 1.0
        
        # 夏季高温影响
        if 6 <= month <= 8:
            if 11 <= hour <= 15:  # 午后最热
                base_factor *= 1.3
            elif 7 <= hour < 11 or 15 < hour <= 19:
                base_factor *= 1.15
        
        # 冬季低温影响
        if 12 <= month <= 2:
            if 5 <= hour <= 8:  # 早晨最冷
                base_factor *= 1.25
            elif 17 <= hour <= 20:  # 傍晚降温
                base_factor *= 1.1
        
        return base_factor
    
    def collect_data(self) -> Dict[str, Any]:
        """
        采集所有设备的能耗数据
        
        Returns:
            包含所有设备能耗数据的字典
        """
        timestamp = datetime.now()
        all_device_data = []
        total_power = 0
        
        for device in self.devices:
            device_id = device['id']
            
            # 模拟设备数据
            device_data = self._simulate_device_power(device_id, timestamp)
            
            if device_data:
                all_device_data.append(device_data)
                total_power += device_data['power']
                
                # 保存到数据存储
                self.data_storage.save_energy_data(device_data)
        
        # 计算汇总数据
        summary = {
            'timestamp': timestamp.isoformat(),
            'total_power': round(total_power, 2),
            'device_count': len(all_device_data),
            'devices': all_device_data
        }
        
        # 保存汇总数据
        self.data_storage.save_summary_data(summary)
        
        return summary
    
    def collect_single_device(self, device_id: str) -> Optional[Dict[str, Any]]:
        """
        采集单个设备的能耗数据
        
        Args:
            device_id: 设备ID
            
        Returns:
            设备能耗数据，如果设备不存在则返回None
        """
        timestamp = datetime.now()
        
        # 检查设备是否存在
        device_info = next((d for d in self.devices if d['id'] == device_id), None)
        if not device_info:
            return None
        
        # 模拟设备数据
        device_data = self._simulate_device_power(device_id, timestamp)
        
        if device_data:
            # 保存到数据存储
            self.data_storage.save_energy_data(device_data)
        
        return device_data
    
    def get_devices(self) -> List[Dict[str, Any]]:
        """
        获取所有设备列表
        
        Returns:
            设备列表
        """
        return self.devices
    
    def update_device_status(self, device_id: str, status: str) -> bool:
        """
        更新设备状态
        
        Args:
            device_id: 设备ID
            status: 新状态（'active' 或 'inactive'）
            
        Returns:
            是否更新成功
        """
        for device in self.devices:
            if device['id'] == device_id:
                device['status'] = status
                return True
        return False
    
    def generate_historical_data(self, start_date: datetime, end_date: datetime, 
                                   interval_minutes: int = 15) -> List[Dict[str, Any]]:
        """
        生成历史数据（用于测试和模型训练）
        
        Args:
            start_date: 开始日期
            end_date: 结束日期
            interval_minutes: 数据间隔（分钟）
            
        Returns:
            历史数据列表
        """
        historical_data = []
        
        current_time = start_date
        while current_time <= end_date:
            # 采集当前时间点的数据
            timestamp = current_time
            total_power = 0
            
            for device in self.devices:
                device_id = device['id']
                device_data = self._simulate_device_power(device_id, timestamp)
                
                if device_data:
                    historical_data.append(device_data)
                    total_power += device_data['power']
            
            # 添加汇总数据
            summary = {
                'timestamp': timestamp.isoformat(),
                'total_power': round(total_power, 2),
                'device_count': len(self.devices),
                'is_summary': True
            }
            historical_data.append(summary)
            
            # 移动到下一个时间点
            current_time += timedelta(minutes=interval_minutes)
        
        return historical_data
