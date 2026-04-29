import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
from config import Config

try:
    from prophet import Prophet
    PROPHET_AVAILABLE = True
except ImportError:
    PROPHET_AVAILABLE = False
    print("警告: Prophet库未安装，将使用简单的预测方法")


class ProphetPredictor:
    """Prophet时间序列预测模块
    
    使用Facebook Prophet进行能耗趋势预测，适合处理具有季节性和趋势的数据。
    """
    
    def __init__(self):
        """
        初始化Prophet预测器
        """
        self.config = Config.PROPHET_CONFIG
        self.model = None
        self.last_training_data = None
    
    def _prepare_data(self, historical_data: List[Dict[str, Any]]) -> pd.DataFrame:
        """
        准备Prophet所需的数据格式
        
        Args:
            historical_data: 历史能耗数据列表
            
        Returns:
            包含'ds'和'y'列的DataFrame
        """
        if not historical_data:
            raise ValueError("历史数据为空")
        
        # 转换为DataFrame
        df = pd.DataFrame(historical_data)
        
        # 确保包含必要的列
        if 'timestamp' not in df.columns or 'power' not in df.columns:
            # 尝试查找汇总数据
            if 'total_power' in df.columns:
                df = df[['timestamp', 'total_power']].copy()
                df.columns = ['ds', 'y']
            else:
                raise ValueError("数据格式不正确，需要包含'timestamp'和'power'或'total_power'列")
        else:
            # 按时间戳聚合（如果有多个设备的数据）
            df['timestamp'] = pd.to_datetime(df['timestamp'])
            
            # 按时间戳汇总能耗数据
            aggregated = df.groupby('timestamp')['power'].sum().reset_index()
            aggregated.columns = ['ds', 'y']
            df = aggregated
        
        # 转换时间戳格式
        df['ds'] = pd.to_datetime(df['ds'])
        
        # 按时间排序
        df = df.sort_values('ds').reset_index(drop=True)
        
        # 移除重复时间戳
        df = df.drop_duplicates(subset=['ds'], keep='last')
        
        return df
    
    def train(self, historical_data: List[Dict[str, Any]]):
        """
        训练Prophet模型
        
        Args:
            historical_data: 历史能耗数据列表
        """
        if not PROPHET_AVAILABLE:
            self.last_training_data = historical_data
            print("Prophet不可用，使用简单预测方法")
            return
        
        # 准备数据
        df = self._prepare_data(historical_data)
        
        # 保存训练数据用于简单预测
        self.last_training_data = df.copy()
        
        # 创建并配置Prophet模型
        self.model = Prophet(
            changepoint_prior_scale=self.config.get('changepoint_prior_scale', 0.05),
            seasonality_prior_scale=self.config.get('seasonality_prior_scale', 10.0),
            daily_seasonality=self.config.get('daily_seasonality', True),
            weekly_seasonality=self.config.get('weekly_seasonality', True),
            yearly_seasonality=self.config.get('yearly_seasonality', 'auto'),
            seasonality_mode=self.config.get('seasonality_mode', 'additive')
        )
        
        # 添加自定义季节性（如果需要）
        # 例如，可以添加节假日效应
        
        # 训练模型
        self.model.fit(df)
    
    def predict(self, historical_data: List[Dict[str, Any]], hours: int = 24) -> List[Dict[str, Any]]:
        """
        预测未来能耗
        
        Args:
            historical_data: 历史能耗数据列表
            hours: 预测未来多少小时
            
        Returns:
            预测结果列表
        """
        # 训练模型
        self.train(historical_data)
        
        if PROPHET_AVAILABLE and self.model is not None:
            return self._prophet_predict(hours)
        else:
            return self._simple_predict(hours)
    
    def _prophet_predict(self, hours: int) -> List[Dict[str, Any]]:
        """
        使用Prophet进行预测
        
        Args:
            hours: 预测未来多少小时
            
        Returns:
            预测结果列表
        """
        if self.model is None or self.last_training_data is None:
            raise ValueError("模型未训练")
        
        # 创建未来时间框架
        last_time = self.last_training_data['ds'].max()
        future_times = pd.date_range(
            start=last_time + timedelta(hours=1),
            periods=hours,
            freq='H'
        )
        
        future = pd.DataFrame({'ds': future_times})
        
        # 进行预测
        forecast = self.model.predict(future)
        
        # 转换预测结果
        predictions = []
        prediction_time = datetime.now().isoformat()
        
        for _, row in forecast.iterrows():
            prediction = {
                'timestamp': row['ds'].isoformat(),
                'predicted_value': round(float(row['yhat']), 2),
                'lower_bound': round(float(row['yhat_lower']), 2) if 'yhat_lower' in row else None,
                'upper_bound': round(float(row['yhat_upper']), 2) if 'yhat_upper' in row else None,
                'trend': round(float(row['trend']), 2) if 'trend' in row else None,
                'model_type': 'prophet',
                'prediction_time': prediction_time,
                'confidence': 0.95  # 默认置信度
            }
            predictions.append(prediction)
        
        return predictions
    
    def _simple_predict(self, hours: int) -> List[Dict[str, Any]]:
        """
        简单预测方法（当Prophet不可用时使用）
        
        使用历史数据的统计特征进行简单预测，包括：
        1. 趋势分析
        2. 每日季节性
        3. 每周季节性
        4. 随机波动
        
        Args:
            hours: 预测未来多少小时
            
        Returns:
            预测结果列表
        """
        if self.last_training_data is None:
            raise ValueError("没有训练数据")
        
        df = self.last_training_data
        
        # 计算基本统计量
        mean_value = df['y'].mean()
        std_value = df['y'].std()
        
        # 分析趋势
        if len(df) > 1:
            # 使用简单线性回归计算趋势
            x = np.arange(len(df))
            y = df['y'].values
            
            # 计算斜率
            if len(x) > 1:
                slope, intercept = np.polyfit(x, y, 1)
                trend_slope = slope
            else:
                trend_slope = 0
        else:
            trend_slope = 0
        
        # 分析每日季节性模式
        daily_pattern = self._extract_daily_pattern(df)
        
        # 分析每周季节性模式
        weekly_pattern = self._extract_weekly_pattern(df)
        
        # 生成预测
        predictions = []
        last_time = df['ds'].max()
        prediction_time = datetime.now().isoformat()
        
        for hour_offset in range(1, hours + 1):
            predict_time = last_time + timedelta(hours=hour_offset)
            
            # 基础预测值
            base_value = mean_value
            
            # 添加趋势
            trend_value = trend_slope * (len(df) + hour_offset)
            base_value += trend_value * 0.1  # 弱化趋势影响
            
            # 添加每日季节性
            hour = predict_time.hour
            daily_factor = daily_pattern.get(hour, 1.0)
            base_value *= daily_factor
            
            # 添加每周季节性
            weekday = predict_time.weekday()
            weekly_factor = weekly_pattern.get(weekday, 1.0)
            base_value *= weekly_factor
            
            # 添加随机波动
            random_noise = np.random.normal(0, std_value * 0.1)
            predicted_value = base_value + random_noise
            
            # 确保预测值为正
            predicted_value = max(0, predicted_value)
            
            # 计算置信区间
            lower_bound = predicted_value - std_value * 0.5
            upper_bound = predicted_value + std_value * 0.5
            
            prediction = {
                'timestamp': predict_time.isoformat(),
                'predicted_value': round(float(predicted_value), 2),
                'lower_bound': round(float(lower_bound), 2),
                'upper_bound': round(float(upper_bound), 2),
                'trend': round(float(trend_slope * hour_offset), 2),
                'model_type': 'simple',
                'prediction_time': prediction_time,
                'confidence': 0.8  # 简单预测的置信度较低
            }
            predictions.append(prediction)
        
        return predictions
    
    def _extract_daily_pattern(self, df: pd.DataFrame) -> Dict[int, float]:
        """
        从历史数据中提取每日能耗模式
        
        Args:
            df: 历史数据DataFrame
            
        Returns:
            每小时的因子字典
        """
        pattern = {}
        
        if len(df) < 24:
            # 数据不足，使用默认模式
            for hour in range(24):
                if 8 <= hour < 18:
                    pattern[hour] = 1.0
                else:
                    pattern[hour] = 0.7
            return pattern
        
        # 提取小时信息
        df_copy = df.copy()
        df_copy['hour'] = df_copy['ds'].dt.hour
        
        # 计算每小时的平均值与总平均值的比率
        hourly_means = df_copy.groupby('hour')['y'].mean()
        overall_mean = df_copy['y'].mean()
        
        if overall_mean > 0:
            for hour in range(24):
                if hour in hourly_means.index:
                    pattern[hour] = hourly_means[hour] / overall_mean
                else:
                    pattern[hour] = 1.0
        else:
            # 防止除以零
            for hour in range(24):
                pattern[hour] = 1.0
        
        return pattern
    
    def _extract_weekly_pattern(self, df: pd.DataFrame) -> Dict[int, float]:
        """
        从历史数据中提取每周能耗模式
        
        Args:
            df: 历史数据DataFrame
            
        Returns:
            每天的因子字典
        """
        pattern = {}
        
        if len(df) < 7 * 24:
            # 数据不足，使用默认模式
            for day in range(7):
                if day < 5:
                    pattern[day] = 1.0  # 工作日
                else:
                    pattern[day] = 0.8  # 周末
            return pattern
        
        # 提取星期几信息
        df_copy = df.copy()
        df_copy['weekday'] = df_copy['ds'].dt.weekday
        
        # 计算每天的平均值与总平均值的比率
        daily_means = df_copy.groupby('weekday')['y'].mean()
        overall_mean = df_copy['y'].mean()
        
        if overall_mean > 0:
            for day in range(7):
                if day in daily_means.index:
                    pattern[day] = daily_means[day] / overall_mean
                else:
                    pattern[day] = 1.0
        else:
            # 防止除以零
            for day in range(7):
                pattern[day] = 1.0
        
        return pattern
    
    def get_model_components(self, historical_data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        获取模型组件分析（趋势、季节性等）
        
        Args:
            historical_data: 历史数据
            
        Returns:
            模型组件分析结果
        """
        if not PROPHET_AVAILABLE or self.model is None:
            # 使用简单分析
            return self._simple_analysis(historical_data)
        
        # 准备数据
        df = self._prepare_data(historical_data)
        
        # 生成历史预测以获取组件
        future = self.model.make_future_dataframe(periods=0)
        forecast = self.model.predict(future)
        
        # 提取组件
        components = {
            'trend': {
                'values': forecast['trend'].tolist(),
                'timestamps': forecast['ds'].dt.strftime('%Y-%m-%d %H:%M:%S').tolist(),
                'slope': (forecast['trend'].iloc[-1] - forecast['trend'].iloc[0]) / len(forecast) if len(forecast) > 1 else 0
            },
            'daily_seasonality': {
                'values': forecast['daily'].tolist() if 'daily' in forecast.columns else [],
                'has_daily': 'daily' in forecast.columns
            },
            'weekly_seasonality': {
                'values': forecast['weekly'].tolist() if 'weekly' in forecast.columns else [],
                'has_weekly': 'weekly' in forecast.columns
            },
            'yearly_seasonality': {
                'values': forecast['yearly'].tolist() if 'yearly' in forecast.columns else [],
                'has_yearly': 'yearly' in forecast.columns
            },
            'model_type': 'prophet'
        }
        
        return components
    
    def _simple_analysis(self, historical_data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        简单的数据分析（当Prophet不可用时）
        
        Args:
            historical_data: 历史数据
            
        Returns:
            分析结果
        """
        if not historical_data:
            return {'error': '没有数据'}
        
        df = self._prepare_data(historical_data)
        
        # 计算基本统计
        mean_value = df['y'].mean()
        std_value = df['y'].std()
        min_value = df['y'].min()
        max_value = df['y'].max()
        
        # 计算趋势
        if len(df) > 1:
            x = np.arange(len(df))
            y = df['y'].values
            slope, intercept = np.polyfit(x, y, 1) if len(x) > 1 else (0, mean_value)
        else:
            slope = 0
            intercept = mean_value
        
        # 提取模式
        daily_pattern = self._extract_daily_pattern(df)
        weekly_pattern = self._extract_weekly_pattern(df)
        
        components = {
            'trend': {
                'slope': slope,
                'intercept': intercept,
                'direction': 'increasing' if slope > 0 else 'decreasing' if slope < 0 else 'stable'
            },
            'statistics': {
                'mean': round(mean_value, 2),
                'std': round(std_value, 2),
                'min': round(min_value, 2),
                'max': round(max_value, 2)
            },
            'daily_pattern': daily_pattern,
            'weekly_pattern': weekly_pattern,
            'model_type': 'simple'
        }
        
        return components
    
    def evaluate_model(self, historical_data: List[Dict[str, Any]], test_ratio: float = 0.2) -> Dict[str, float]:
        """
        评估模型预测性能
        
        Args:
            historical_data: 历史数据
            test_ratio: 测试数据比例
            
        Returns:
            评估指标（MAE, MAPE, RMSE）
        """
        if not historical_data or len(historical_data) < 10:
            return {'error': '数据不足，无法评估'}
        
        df = self._prepare_data(historical_data)
        
        # 分割训练和测试数据
        test_size = int(len(df) * test_ratio)
        if test_size < 1:
            test_size = 1
        
        train_df = df.iloc[:-test_size]
        test_df = df.iloc[-test_size:]
        
        # 转换为字典格式
        train_data = train_df.rename(columns={'ds': 'timestamp', 'y': 'power'}).to_dict('records')
        
        # 训练模型并预测
        self.train(train_data)
        
        # 预测测试时间段
        if PROPHET_AVAILABLE and self.model is not None:
            # 使用Prophet预测
            future = pd.DataFrame({'ds': test_df['ds']})
            forecast = self.model.predict(future)
            predictions = forecast['yhat'].values
        else:
            # 使用简单预测
            predictions = []
            last_train_time = train_df['ds'].max()
            
            for _, test_row in test_df.iterrows():
                test_time = test_row['ds']
                hour_offset = int((test_time - last_train_time).total_seconds() / 3600)
                
                if hour_offset > 0:
                    simple_preds = self._simple_predict(hour_offset)
                    if simple_preds:
                        predictions.append(simple_preds[-1]['predicted_value'])
                    else:
                        predictions.append(train_df['y'].mean())
                else:
                    predictions.append(train_df['y'].mean())
            
            predictions = np.array(predictions)
        
        # 实际值
        actuals = test_df['y'].values
        
        # 计算评估指标
        mae = np.mean(np.abs(predictions - actuals))
        
        # MAPE（避免除以零）
        mask = actuals != 0
        if np.any(mask):
            mape = np.mean(np.abs((actuals[mask] - predictions[mask]) / actuals[mask])) * 100
        else:
            mape = 0
        
        rmse = np.sqrt(np.mean((predictions - actuals) ** 2))
        
        return {
            'mae': round(mae, 2),
            'mape': round(mape, 2),
            'rmse': round(rmse, 2),
            'test_size': test_size,
            'train_size': len(train_df)
        }
