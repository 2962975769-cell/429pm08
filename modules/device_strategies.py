from abc import ABC, abstractmethod
from datetime import datetime
from typing import Dict, List, Any, Optional
from config import Config


class DeviceOptimizationStrategy(ABC):
    """设备优化策略抽象基类
    
    定义设备优化策略的通用接口，使用策略模式封装不同设备类型的优化逻辑。
    """
    
    def __init__(self):
        """
        初始化策略
        """
        self.device_type = self._get_device_type()
        self.config = self._get_strategy_config()
    
    @abstractmethod
    def _get_device_type(self) -> str:
        """
        获取设备类型
        
        Returns:
            设备类型字符串
        """
        pass
    
    @abstractmethod
    def _get_strategy_config(self) -> Dict[str, Any]:
        """
        获取策略配置
        
        Returns:
            策略配置字典
        """
        pass
    
    @abstractmethod
    def generate_optimization(self, devices: List[Dict[str, Any]], 
                               context: Dict[str, Any] = None) -> List[Dict[str, Any]]:
        """
        生成优化建议
        
        Args:
            devices: 该类型的设备列表
            context: 上下文信息（如能耗占比、当前功率等）
            
        Returns:
            优化建议列表
        """
        pass
    
    @abstractmethod
    def generate_load_balance_optimization(self, devices: List[Dict[str, Any]],
                                            context: Dict[str, Any] = None) -> Optional[Dict[str, Any]]:
        """
        生成负载均衡优化建议
        
        Args:
            devices: 该类型的设备列表
            context: 上下文信息
            
        Returns:
            负载均衡优化建议（如果适用）
        """
        pass
    
    def get_device_name(self) -> str:
        """
        获取设备类型的中文名称
        
        Returns:
            中文名称
        """
        return Config.DeviceType.TYPE_NAMES.get(self.device_type, self.device_type)
    
    def get_device_icon(self) -> str:
        """
        获取设备类型的图标
        
        Returns:
            图标类名
        """
        return Config.DeviceType.TYPE_ICONS.get(self.device_type, 'bi bi-cpu')
    
    def _create_optimization_id(self, optimization_type: str) -> str:
        """
        生成优化建议ID
        
        Args:
            optimization_type: 优化类型
            
        Returns:
            唯一ID
        """
        timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
        return f"opt_{optimization_type}_{timestamp}"
    
    def _format_description(self, template: str, context: Dict[str, Any]) -> str:
        """
        格式化描述文本
        
        Args:
            template: 模板字符串
            context: 上下文变量
            
        Returns:
            格式化后的字符串
        """
        try:
            return template.format(**context)
        except (KeyError, IndexError):
            return template


class HvacOptimizationStrategy(DeviceOptimizationStrategy):
    """空调系统（HVAC）优化策略"""
    
    def _get_device_type(self) -> str:
        return Config.DeviceType.HVAC
    
    def _get_strategy_config(self) -> Dict[str, Any]:
        return {
            'expected_savings': Config.EXPECTED_SAVINGS['by_device_type'][Config.DeviceType.HVAC],
            'reduction_target': Config.REDUCTION_TARGETS['by_device_type'][Config.DeviceType.HVAC],
            'strategy_actions': Config.DEVICE_STRATEGY_ACTIONS.get(Config.DeviceType.HVAC, {})
        }
    
    def generate_optimization(self, devices: List[Dict[str, Any]], 
                               context: Dict[str, Any] = None) -> List[Dict[str, Any]]:
        """
        生成空调系统优化建议
        
        Args:
            devices: HVAC设备列表
            context: 上下文信息，包含 'percentage'（能耗占比）、'type_power'（总功率）
            
        Returns:
            优化建议列表
        """
        optimizations = []
        context = context or {}
        percentage = context.get('percentage', 0)
        type_power = context.get('type_power', 0)
        
        # 活跃设备
        active_devices = [d for d in devices if d.get('status') == Config.DeviceAction.STATE_ACTIVE]
        
        if not active_devices:
            return optimizations
        
        # 从配置获取策略动作
        strategy_config = self.config['strategy_actions'].get('temperature_adjust', {})
        title = strategy_config.get('title', '空调温度优化')
        description_template = strategy_config.get('description', '')
        actions = strategy_config.get('actions', [])
        
        # 格式化描述
        description = self._format_description(description_template, {'percentage': percentage})
        
        # 创建优化建议
        optimization = {
            'id': self._create_optimization_id('hvac'),
            'optimization_type': Config.OptimizationType.HVAC_TEMPERATURE_ADJUST,
            'priority': Config.Priority.HIGH,
            'title': title,
            'description': description,
            'expected_saving': self.config['expected_savings'].get('temperature_adjust', 15.0),
            'actions': actions.copy(),
            'parameters': {
                'device_type': self.device_type,
                'device_ids': [d['id'] for d in active_devices],
                'reduction_target': self.config['reduction_target'],
                'current_power': type_power,
                'active_count': len(active_devices)
            }
        }
        
        optimizations.append(optimization)
        return optimizations
    
    def generate_load_balance_optimization(self, devices: List[Dict[str, Any]],
                                            context: Dict[str, Any] = None) -> Optional[Dict[str, Any]]:
        """
        生成空调系统负载均衡优化建议
        
        Args:
            devices: HVAC设备列表
            context: 上下文信息
            
        Returns:
            负载均衡优化建议（如果设备数量>1）
        """
        context = context or {}
        active_devices = [d for d in devices if d.get('status') == Config.DeviceAction.STATE_ACTIVE]
        
        if len(active_devices) <= 1:
            return None
        
        # 从配置获取策略动作
        strategy_config = self.config['strategy_actions'].get('load_balance', {})
        title = strategy_config.get('title', '空调系统负载均衡')
        description_template = strategy_config.get('description', '')
        actions = strategy_config.get('actions', [])
        
        # 格式化描述
        description = self._format_description(description_template, {'count': len(active_devices)})
        
        return {
            'id': self._create_optimization_id('lb_hvac'),
            'optimization_type': Config.OptimizationType.LOAD_BALANCE,
            'priority': Config.Priority.LOW,
            'title': title,
            'description': description,
            'expected_saving': self.config['expected_savings'].get('load_balance', 5.0),
            'actions': actions.copy(),
            'parameters': {
                'device_type': self.device_type,
                'device_ids': [d['id'] for d in active_devices],
                'device_count': len(active_devices)
            }
        }


class LightingOptimizationStrategy(DeviceOptimizationStrategy):
    """照明系统优化策略"""
    
    def _get_device_type(self) -> str:
        return Config.DeviceType.LIGHTING
    
    def _get_strategy_config(self) -> Dict[str, Any]:
        return {
            'expected_savings': Config.EXPECTED_SAVINGS['by_device_type'][Config.DeviceType.LIGHTING],
            'reduction_target': Config.REDUCTION_TARGETS['by_device_type'][Config.DeviceType.LIGHTING],
            'strategy_actions': Config.DEVICE_STRATEGY_ACTIONS.get(Config.DeviceType.LIGHTING, {})
        }
    
    def generate_optimization(self, devices: List[Dict[str, Any]], 
                               context: Dict[str, Any] = None) -> List[Dict[str, Any]]:
        """
        生成照明系统优化建议
        
        Args:
            devices: 照明设备列表
            context: 上下文信息
            
        Returns:
            优化建议列表
        """
        optimizations = []
        context = context or {}
        percentage = context.get('percentage', 0)
        type_power = context.get('type_power', 0)
        
        active_devices = [d for d in devices if d.get('status') == Config.DeviceAction.STATE_ACTIVE]
        
        if not active_devices:
            return optimizations
        
        strategy_config = self.config['strategy_actions'].get('optimization', {})
        title = strategy_config.get('title', '照明系统优化')
        description_template = strategy_config.get('description', '')
        actions = strategy_config.get('actions', [])
        
        description = self._format_description(description_template, {'percentage': percentage})
        
        optimization = {
            'id': self._create_optimization_id('lighting'),
            'optimization_type': Config.OptimizationType.LIGHTING_OPTIMIZATION,
            'priority': Config.Priority.MEDIUM,
            'title': title,
            'description': description,
            'expected_saving': self.config['expected_savings'].get('optimization', 10.0),
            'actions': actions.copy(),
            'parameters': {
                'device_type': self.device_type,
                'device_ids': [d['id'] for d in active_devices],
                'reduction_target': self.config['reduction_target'],
                'current_power': type_power,
                'active_count': len(active_devices)
            }
        }
        
        optimizations.append(optimization)
        return optimizations
    
    def generate_load_balance_optimization(self, devices: List[Dict[str, Any]],
                                            context: Dict[str, Any] = None) -> Optional[Dict[str, Any]]:
        """
        照明系统通常不需要负载均衡优化
        
        Returns:
            None（照明系统不适用负载均衡）
        """
        return None


class ServerOptimizationStrategy(DeviceOptimizationStrategy):
    """服务器优化策略"""
    
    def _get_device_type(self) -> str:
        return Config.DeviceType.SERVER
    
    def _get_strategy_config(self) -> Dict[str, Any]:
        return {
            'expected_savings': Config.EXPECTED_SAVINGS['by_device_type'][Config.DeviceType.SERVER],
            'reduction_target': Config.REDUCTION_TARGETS['by_device_type'][Config.DeviceType.SERVER],
            'strategy_actions': Config.DEVICE_STRATEGY_ACTIONS.get(Config.DeviceType.SERVER, {})
        }
    
    def generate_optimization(self, devices: List[Dict[str, Any]], 
                               context: Dict[str, Any] = None) -> List[Dict[str, Any]]:
        """
        生成服务器优化建议
        
        Args:
            devices: 服务器设备列表
            context: 上下文信息
            
        Returns:
            优化建议列表
        """
        optimizations = []
        context = context or {}
        percentage = context.get('percentage', 0)
        type_power = context.get('type_power', 0)
        
        active_devices = [d for d in devices if d.get('status') == Config.DeviceAction.STATE_ACTIVE]
        
        if not active_devices:
            return optimizations
        
        strategy_config = self.config['strategy_actions'].get('load_optimization', {})
        title = strategy_config.get('title', '服务器负载优化')
        description_template = strategy_config.get('description', '')
        actions = strategy_config.get('actions', [])
        
        description = self._format_description(description_template, {'percentage': percentage})
        
        optimization = {
            'id': self._create_optimization_id('server'),
            'optimization_type': Config.OptimizationType.SERVER_LOAD_OPTIMIZATION,
            'priority': Config.Priority.MEDIUM,
            'title': title,
            'description': description,
            'expected_saving': self.config['expected_savings'].get('load_optimization', 8.0),
            'actions': actions.copy(),
            'parameters': {
                'device_type': self.device_type,
                'device_ids': [d['id'] for d in active_devices],
                'reduction_target': self.config['reduction_target'],
                'current_power': type_power,
                'active_count': len(active_devices)
            }
        }
        
        optimizations.append(optimization)
        return optimizations
    
    def generate_load_balance_optimization(self, devices: List[Dict[str, Any]],
                                            context: Dict[str, Any] = None) -> Optional[Dict[str, Any]]:
        """
        生成服务器负载均衡优化建议
        
        Args:
            devices: 服务器设备列表
            context: 上下文信息
            
        Returns:
            负载均衡优化建议（如果设备数量>1）
        """
        context = context or {}
        active_devices = [d for d in devices if d.get('status') == Config.DeviceAction.STATE_ACTIVE]
        
        if len(active_devices) <= 1:
            return None
        
        strategy_config = self.config['strategy_actions'].get('load_balance', {})
        title = strategy_config.get('title', '服务器负载均衡优化')
        description_template = strategy_config.get('description', '')
        actions = strategy_config.get('actions', [])
        
        description = self._format_description(description_template, {'count': len(active_devices)})
        
        return {
            'id': self._create_optimization_id('lb_server'),
            'optimization_type': Config.OptimizationType.LOAD_BALANCE,
            'priority': Config.Priority.MEDIUM,
            'title': title,
            'description': description,
            'expected_saving': self.config['expected_savings'].get('load_balance', 10.0),
            'actions': actions.copy(),
            'parameters': {
                'device_type': self.device_type,
                'device_ids': [d['id'] for d in active_devices],
                'device_count': len(active_devices)
            }
        }


class PumpOptimizationStrategy(DeviceOptimizationStrategy):
    """水泵系统优化策略"""
    
    def _get_device_type(self) -> str:
        return Config.DeviceType.PUMP
    
    def _get_strategy_config(self) -> Dict[str, Any]:
        device_type = self._get_device_type()
        return {
            'expected_savings': Config.EXPECTED_SAVINGS['by_device_type'].get(device_type, {}),
            'reduction_target': Config.REDUCTION_TARGETS['by_device_type'].get(device_type, 0.05),
            'strategy_actions': Config.DEVICE_STRATEGY_ACTIONS.get(device_type, {})
        }
    
    def generate_optimization(self, devices: List[Dict[str, Any]], 
                               context: Dict[str, Any] = None) -> List[Dict[str, Any]]:
        """
        生成水泵系统优化建议
        
        Args:
            devices: 水泵设备列表
            context: 上下文信息
            
        Returns:
            优化建议列表
        """
        optimizations = []
        context = context or {}
        percentage = context.get('percentage', 0)
        
        active_devices = [d for d in devices if d.get('status') == Config.DeviceAction.STATE_ACTIVE]
        
        if not active_devices:
            return optimizations
        
        strategy_actions = self.config.get('strategy_actions', {}).get('optimization', {})
        
        optimization = {
            'id': self._create_optimization_id(Config.DeviceType.PUMP),
            'optimization_type': Config.OptimizationType.PUMP_OPTIMIZATION,
            'priority': Config.Priority.LOW,
            'title': strategy_actions.get('title', '水泵系统优化建议'),
            'description': strategy_actions.get('description', '水泵系统能耗占总能耗的 {percentage:.1f}%，建议优化：').format(
                percentage=percentage
            ),
            'expected_saving': self.config['expected_savings'].get('optimization', 8.0),
            'actions': strategy_actions.get('actions', [
                '检查水泵运行效率',
                '考虑使用变频调速',
                '优化运行时间表',
                '定期维护保养'
            ]),
            'parameters': {
                'device_type': self.device_type,
                'device_ids': [d['id'] for d in active_devices],
                'reduction_target': self.config['reduction_target']
            }
        }
        
        optimizations.append(optimization)
        return optimizations
    
    def generate_load_balance_optimization(self, devices: List[Dict[str, Any]],
                                            context: Dict[str, Any] = None) -> Optional[Dict[str, Any]]:
        """
        水泵系统负载均衡优化
        
        Returns:
            None（水泵系统通常有固定运行模式）
        """
        return None


class DefaultOptimizationStrategy(DeviceOptimizationStrategy):
    """默认优化策略（用于未知设备类型）"""
    
    def _get_device_type(self) -> str:
        return Config.DeviceType.OTHER
    
    def _get_strategy_config(self) -> Dict[str, Any]:
        device_type = self._get_device_type()
        return {
            'expected_savings': Config.EXPECTED_SAVINGS['by_device_type'].get(device_type, {}),
            'reduction_target': Config.REDUCTION_TARGETS['by_device_type'].get(device_type, 0.05),
            'strategy_actions': Config.DEVICE_STRATEGY_ACTIONS.get(device_type, {})
        }
    
    def generate_optimization(self, devices: List[Dict[str, Any]], 
                               context: Dict[str, Any] = None) -> List[Dict[str, Any]]:
        """
        生成默认优化建议
        
        Args:
            devices: 设备列表
            context: 上下文信息
            
        Returns:
            优化建议列表
        """
        optimizations = []
        context = context or {}
        percentage = context.get('percentage', 0)
        
        active_devices = [d for d in devices if d.get('status') == Config.DeviceAction.STATE_ACTIVE]
        
        if not active_devices:
            return optimizations
        
        strategy_actions = self.config.get('strategy_actions', {}).get('optimization', {})
        
        optimization = {
            'id': self._create_optimization_id(Config.DeviceType.OTHER),
            'optimization_type': Config.OptimizationType.OTHER_OPTIMIZATION,
            'priority': Config.Priority.LOW,
            'title': strategy_actions.get('title', f'{self.get_device_name()}优化建议'),
            'description': strategy_actions.get('description', '{name}能耗占总能耗的 {percentage:.1f}%，建议检查：').format(
                name=self.get_device_name(),
                percentage=percentage
            ),
            'expected_saving': self.config['expected_savings'].get('optimization', 5.0),
            'actions': strategy_actions.get('actions', [
                '检查设备运行状态',
                '确认是否有异常能耗',
                '考虑优化运行时间',
                '定期维护保养'
            ]),
            'parameters': {
                'device_type': self.device_type,
                'device_ids': [d['id'] for d in active_devices],
                'reduction_target': self.config['reduction_target']
            }
        }
        
        optimizations.append(optimization)
        return optimizations
    
    def generate_load_balance_optimization(self, devices: List[Dict[str, Any]],
                                            context: Dict[str, Any] = None) -> Optional[Dict[str, Any]]:
        """
        默认负载均衡优化
        
        Returns:
            None
        """
        return None


class DeviceStrategyFactory:
    """设备优化策略工厂类
    
    使用工厂模式根据设备类型创建对应的优化策略实例。
    """
    
    _strategies: Dict[str, DeviceOptimizationStrategy] = {}
    
    @classmethod
    def _init_strategies(cls):
        """
        初始化策略映射
        """
        if not cls._strategies:
            cls._strategies = {
                Config.DeviceType.HVAC: HvacOptimizationStrategy(),
                Config.DeviceType.LIGHTING: LightingOptimizationStrategy(),
                Config.DeviceType.SERVER: ServerOptimizationStrategy(),
                Config.DeviceType.PUMP: PumpOptimizationStrategy(),
                Config.DeviceType.OTHER: DefaultOptimizationStrategy()
            }
    
    @classmethod
    def get_strategy(cls, device_type: str) -> DeviceOptimizationStrategy:
        """
        根据设备类型获取优化策略
        
        Args:
            device_type: 设备类型
            
        Returns:
            对应的优化策略实例
        """
        cls._init_strategies()
        
        # 返回对应策略，未知类型返回默认策略
        return cls._strategies.get(device_type, cls._strategies[Config.DeviceType.OTHER])
    
    @classmethod
    def get_all_strategies(cls) -> Dict[str, DeviceOptimizationStrategy]:
        """
        获取所有策略
        
        Returns:
            所有策略的字典
        """
        cls._init_strategies()
        return cls._strategies.copy()
    
    @classmethod
    def register_strategy(cls, device_type: str, strategy: DeviceOptimizationStrategy):
        """
        注册新的设备类型策略
        
        Args:
            device_type: 设备类型
            strategy: 策略实例
            
        用于扩展系统，支持新的设备类型
        """
        cls._init_strategies()
        cls._strategies[device_type] = strategy
