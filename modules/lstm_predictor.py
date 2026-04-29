import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Tuple
from config import Config

try:
    from sklearn.preprocessing import MinMaxScaler
    from sklearn.model_selection import train_test_split
    SKLEARN_AVAILABLE = True
except ImportError:
    SKLEARN_AVAILABLE = False
    print("警告: scikit-learn库未安装")

try:
    import tensorflow as tf
    from tensorflow.keras.models import Sequential, load_model
    from tensorflow.keras.layers import LSTM, Dense, Dropout
    from tensorflow.keras.callbacks import EarlyStopping
    TENSORFLOW_AVAILABLE = True
except ImportError:
    TENSORFLOW_AVAILABLE = False
    print("警告: TensorFlow库未安装，将使用简化的预测方法")


class LSTMPredictor:
    """LSTM机器学习预测模块
    
    使用长短期记忆网络（LSTM）进行能耗预测，适合捕捉复杂的时间序列模式。
    """
    
    def __init__(self):
        """
        初始化LSTM预测器
        """
        self.config = Config.LSTM_CONFIG
        self.model = None
        self.scaler = None
        self.last_training_data = None
        self.sequence_length = self.config.get('sequence_length', 24)
        self.is_trained = False
    
    def _prepare_data(self, historical_data: List[Dict[str, Any]]) -> pd.DataFrame:
        """
        准备LSTM所需的数据格式
        
        Args:
            historical_data: 历史能耗数据列表
            
        Returns:
            处理后的DataFrame
        """
        if not historical_data:
            raise ValueError("历史数据为空")
        
        # 转换为DataFrame
        df = pd.DataFrame(historical_data)
        
        # 确保包含必要的列
        if 'timestamp' not in df.columns:
            raise ValueError("数据格式不正确，需要包含'timestamp'列")
        
        # 确定目标列
        if 'power' in df.columns:
            # 按时间戳聚合（如果有多个设备的数据）
            df['timestamp'] = pd.to_datetime(df['timestamp'])
            aggregated = df.groupby('timestamp')['power'].sum().reset_index()
            aggregated.columns = ['timestamp', 'value']
            df = aggregated
        elif 'total_power' in df.columns:
            df = df[['timestamp', 'total_power']].copy()
            df.columns = ['timestamp', 'value']
        else:
            raise ValueError("数据格式不正确，需要包含'power'或'total_power'列")
        
        # 转换时间戳格式
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        
        # 按时间排序
        df = df.sort_values('timestamp').reset_index(drop=True)
        
        # 移除重复时间戳
        df = df.drop_duplicates(subset=['timestamp'], keep='last')
        
        return df
    
    def _create_sequences(self, data: np.ndarray, sequence_length: int) -> Tuple[np.ndarray, np.ndarray]:
        """
        创建用于LSTM训练的序列数据
        
        Args:
            data: 标准化后的数据
            sequence_length: 序列长度
        
        Returns:
            (X, y) 训练数据和标签
        """
        X, y = [], []
        
        for i in range(sequence_length, len(data)):
            X.append(data[i-sequence_length:i, 0])
            y.append(data[i, 0])
        
        return np.array(X), np.array(y)
    
    def _build_model(self, input_shape: Tuple[int, int]) -> Any:
        """
        构建LSTM模型
        
        Args:
            input_shape: 输入形状 (sequence_length, features)
            
        Returns:
            Keras模型
        """
        units = self.config.get('units', 50)
        dropout = self.config.get('dropout', 0.2)
        
        model = Sequential([
            # 第一层LSTM
            LSTM(units=units, return_sequences=True, input_shape=input_shape),
            Dropout(dropout),
            
            # 第二层LSTM
            LSTM(units=units, return_sequences=False),
            Dropout(dropout),
            
            # 全连接层
            Dense(units=units // 2, activation='relu'),
            Dropout(dropout),
            
            # 输出层
            Dense(units=1)
        ])
        
        # 编译模型
        model.compile(
            optimizer='adam',
            loss='mean_squared_error',
            metrics=['mae', 'mape']
        )
        
        return model
    
    def train(self, historical_data: List[Dict[str, Any]]):
        """
        训练LSTM模型
        
        Args:
            historical_data: 历史能耗数据列表
        """
        if not TENSORFLOW_AVAILABLE or not SKLEARN_AVAILABLE:
            self.last_training_data = historical_data
            print("TensorFlow或scikit-learn不可用，使用简化预测方法")
            return
        
        # 准备数据
        df = self._prepare_data(historical_data)
        
        # 保存原始数据用于简单预测
        self.last_training_data = df.copy()
        
        # 提取数值数据
        values = df['value'].values.reshape(-1, 1)
        
        # 数据标准化
        self.scaler = MinMaxScaler(feature_range=(0, 1))
        scaled_data = self.scaler.fit_transform(values)
        
        # 创建序列
        X, y = self._create_sequences(scaled_data, self.sequence_length)
        
        if len(X) == 0:
            raise ValueError(f"数据量不足，需要至少 {self.sequence_length + 1} 个数据点")
        
        # 重塑为LSTM输入格式 [samples, time steps, features]
        X = np.reshape(X, (X.shape[0], X.shape[1], 1))
        
        # 分割训练和验证数据
        validation_split = self.config.get('validation_split', 0.2)
        X_train, X_val, y_train, y_val = train_test_split(
            X, y, test_size=validation_split, shuffle=False
        )
        
        # 构建模型
        self.model = self._build_model((X.shape[1], 1))
        
        # 早停回调
        early_stopping = EarlyStopping(
            monitor='val_loss',
            patience=10,
            restore_best_weights=True,
            verbose=1
        )
        
        # 训练模型
        epochs = self.config.get('epochs', 50)
        batch_size = self.config.get('batch_size', 32)
        
        history = self.model.fit(
            X_train, y_train,
            epochs=epochs,
            batch_size=batch_size,
            validation_data=(X_val, y_val),
            callbacks=[early_stopping],
            verbose=1
        )
        
        self.is_trained = True
        self.training_history = history.history
    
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
        
        if TENSORFLOW_AVAILABLE and SKLEARN_AVAILABLE and self.model is not None and self.is_trained:
            return self._lstm_predict(hours)
        else:
            return self._simple_predict(hours)
    
    def _lstm_predict(self, hours: int) -> List[Dict[str, Any]]:
        """
        使用LSTM进行预测
        
        Args:
            hours: 预测未来多少小时
            
        Returns:
            预测结果列表
        """
        if self.model is None or self.scaler is None or self.last_training_data is None:
            raise ValueError("模型未训练")
        
        df = self.last_training_data
        
        # 获取最后sequence_length个数据点
        last_values = df['value'].values[-self.sequence_length:].reshape(-1, 1)
        
        # 标准化
        scaled_last = self.scaler.transform(last_values)
        
        predictions = []
        last_sequence = scaled_last.flatten().tolist()
        last_time = df['timestamp'].iloc[-1]
        prediction_time = datetime.now().isoformat()
        
        # 计算训练数据的统计量用于置信区间
        train_values = df['value'].values
        std_value = np.std(train_values)
        
        for hour_offset in range(1, hours + 1):
            # 准备输入序列
            input_sequence = np.array(last_sequence[-self.sequence_length:])
            input_sequence = np.reshape(input_sequence, (1, self.sequence_length, 1))
            
            # 预测
            scaled_prediction = self.model.predict(input_sequence, verbose=0)
            prediction = self.scaler.inverse_transform(scaled_prediction)[0][0]
            
            # 确保预测值为正
            prediction = max(0, prediction)
            
            # 计算置信区间
            lower_bound = prediction - std_value * 0.3
            upper_bound = prediction + std_value * 0.3
            lower_bound = max(0, lower_bound)
            
            predict_time = last_time + timedelta(hours=hour_offset)
            
            prediction_dict = {
                'timestamp': predict_time.isoformat(),
                'predicted_value': round(float(prediction), 2),
                'lower_bound': round(float(lower_bound), 2),
                'upper_bound': round(float(upper_bound), 2),
                'model_type': 'lstm',
                'prediction_time': prediction_time,
                'confidence': 0.9
            }
            predictions.append(prediction_dict)
            
            # 将预测值添加到序列中，用于下一步预测
            last_sequence.append(scaled_prediction[0][0])
        
        return predictions
    
    def _simple_predict(self, hours: int) -> List[Dict[str, Any]]:
        """
        简化预测方法（当TensorFlow不可用时使用）
        
        使用ARIMA风格的简化版本，结合趋势和季节性
        
        Args:
            hours: 预测未来多少小时
            
        Returns:
            预测结果列表
        """
        if self.last_training_data is None:
            raise ValueError("没有训练数据")
        
        df = self.last_training_data
        
        # 计算基本统计量
        values = df['value'].values
        mean_value = np.mean(values)
        std_value = np.std(values)
        
        # 分析趋势（使用移动平均）
        if len(values) > 10:
            # 计算简单移动平均趋势
            window = min(24, len(values) // 2)
            ma = np.convolve(values, np.ones(window)/window, mode='same')
            trend_slope = (ma[-1] - ma[0]) / len(ma) if len(ma) > 1 else 0
        else:
            trend_slope = 0
        
        # 提取每日和每周模式
        daily_pattern = self._extract_daily_pattern(df)
        weekly_pattern = self._extract_weekly_pattern(df)
        
        # 生成预测
        predictions = []
        last_time = df['timestamp'].iloc[-1]
        prediction_time = datetime.now().isoformat()
        
        for hour_offset in range(1, hours + 1):
            predict_time = last_time + timedelta(hours=hour_offset)
            
            # 基础预测值
            base_value = mean_value
            
            # 添加趋势
            base_value += trend_slope * hour_offset * 0.05
            
            # 添加每日季节性
            hour = predict_time.hour
            daily_factor = daily_pattern.get(hour, 1.0)
            base_value *= daily_factor
            
            # 添加每周季节性
            weekday = predict_time.weekday()
            weekly_factor = weekly_pattern.get(weekday, 1.0)
            base_value *= weekly_factor
            
            # 添加自回归组件（基于最近值）
            if len(values) > 0:
                # 简单的自回归：使用最近几个值的加权平均
                recent_weight = 0.3
                recent_value = values[-1] * recent_weight + mean_value * (1 - recent_weight)
                base_value = base_value * 0.7 + recent_value * 0.3
            
            # 添加随机噪声
            random_noise = np.random.normal(0, std_value * 0.05)
            predicted_value = base_value + random_noise
            
            # 确保预测值为正
            predicted_value = max(0, predicted_value)
            
            # 计算置信区间
            lower_bound = predicted_value - std_value * 0.4
            upper_bound = predicted_value + std_value * 0.4
            lower_bound = max(0, lower_bound)
            
            prediction = {
                'timestamp': predict_time.isoformat(),
                'predicted_value': round(float(predicted_value), 2),
                'lower_bound': round(float(lower_bound), 2),
                'upper_bound': round(float(upper_bound), 2),
                'trend': round(float(trend_slope * hour_offset), 2),
                'model_type': 'simple_arima',
                'prediction_time': prediction_time,
                'confidence': 0.85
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
        df_copy['hour'] = df_copy['timestamp'].dt.hour
        
        # 计算每小时的平均值与总平均值的比率
        hourly_means = df_copy.groupby('hour')['value'].mean()
        overall_mean = df_copy['value'].mean()
        
        if overall_mean > 0:
            for hour in range(24):
                if hour in hourly_means.index:
                    pattern[hour] = hourly_means[hour] / overall_mean
                else:
                    pattern[hour] = 1.0
        else:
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
                    pattern[day] = 1.0
                else:
                    pattern[day] = 0.8
            return pattern
        
        # 提取星期几信息
        df_copy = df.copy()
        df_copy['weekday'] = df_copy['timestamp'].dt.weekday
        
        # 计算每天的平均值与总平均值的比率
        daily_means = df_copy.groupby('weekday')['value'].mean()
        overall_mean = df_copy['value'].mean()
        
        if overall_mean > 0:
            for day in range(7):
                if day in daily_means.index:
                    pattern[day] = daily_means[day] / overall_mean
                else:
                    pattern[day] = 1.0
        else:
            for day in range(7):
                pattern[day] = 1.0
        
        return pattern
    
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
        train_data = train_df.rename(columns={'timestamp': 'timestamp', 'value': 'power'}).to_dict('records')
        
        # 训练模型
        self.train(train_data)
        
        # 预测测试时间段
        if TENSORFLOW_AVAILABLE and SKLEARN_AVAILABLE and self.model is not None and self.is_trained:
            # 使用LSTM预测
            predictions = self._lstm_predict(test_size)
        else:
            # 使用简单预测
            predictions = self._simple_predict(test_size)
        
        # 提取预测值
        predicted_values = np.array([p['predicted_value'] for p in predictions])
        
        # 实际值
        actuals = test_df['value'].values[:len(predicted_values)]
        
        # 计算评估指标
        mae = np.mean(np.abs(predicted_values - actuals))
        
        # MAPE（避免除以零）
        mask = actuals != 0
        if np.any(mask):
            mape = np.mean(np.abs((actuals[mask] - predicted_values[mask]) / actuals[mask])) * 100
        else:
            mape = 0
        
        rmse = np.sqrt(np.mean((predicted_values - actuals) ** 2))
        
        return {
            'mae': round(mae, 2),
            'mape': round(mape, 2),
            'rmse': round(rmse, 2),
            'test_size': len(actuals),
            'train_size': len(train_df)
        }
    
    def get_model_info(self) -> Dict[str, Any]:
        """
        获取模型信息
        
        Returns:
            模型信息字典
        """
        info = {
            'model_type': 'LSTM',
            'sequence_length': self.sequence_length,
            'is_trained': self.is_trained,
            'tensorflow_available': TENSORFLOW_AVAILABLE,
            'sklearn_available': SKLEARN_AVAILABLE,
            'config': self.config
        }
        
        if self.is_trained and hasattr(self, 'training_history'):
            info['training_history'] = {
                'loss': self.training_history.get('loss', []),
                'val_loss': self.training_history.get('val_loss', [])
            }
        
        return info
