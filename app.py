from flask import Flask, render_template, jsonify, request
from flask_cors import CORS
import json
import os
from datetime import datetime, timedelta
from threading import Thread
import time

# 导入自定义模块
from modules.data_collector import DataCollector
from modules.data_storage import DataStorage
from modules.prophet_predictor import ProphetPredictor
from modules.lstm_predictor import LSTMPredictor
from modules.threshold_alert import ThresholdAlert
from modules.energy_strategy import EnergyStrategy
from modules.device_optimizer import DeviceOptimizer
from config import Config

app = Flask(__name__)
CORS(app)

# 初始化系统组件
data_storage = DataStorage()
data_collector = DataCollector(data_storage)
prophet_predictor = ProphetPredictor()
lstm_predictor = LSTMPredictor()
threshold_alert = ThresholdAlert()
energy_strategy = EnergyStrategy()
device_optimizer = DeviceOptimizer()

# 背景数据采集线程
def data_collection_thread():
    while True:
        try:
            data_collector.collect_data()
            time.sleep(Config.DATA_COLLECTION_INTERVAL)
        except Exception as e:
            print(f"数据采集错误: {e}")
            time.sleep(60)

# 启动背景线程
if not os.environ.get('WERKZEUG_RUN_MAIN'):
    # 只在主进程中启动，避免Flask调试模式的双进程问题
    collector_thread = Thread(target=data_collection_thread, daemon=True)
    collector_thread.start()

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/devices')
def get_devices():
    devices = data_storage.get_all_devices()
    return jsonify({'devices': devices, 'status': 'success'})

@app.route('/api/device/<device_id>')
def get_device(device_id):
    device = data_storage.get_device(device_id)
    if device:
        return jsonify({'device': device, 'status': 'success'})
    return jsonify({'status': 'error', 'message': '设备未找到'}), 404

@app.route('/api/energy/current')
def get_current_energy():
    current_data = data_storage.get_latest_energy_data()
    return jsonify({'data': current_data, 'status': 'success'})

@app.route('/api/energy/history')
def get_energy_history():
    hours = request.args.get('hours', default=24, type=int)
    end_time = datetime.now()
    start_time = end_time - timedelta(hours=hours)
    
    history_data = data_storage.get_energy_data_by_time(start_time, end_time)
    return jsonify({'data': history_data, 'status': 'success'})

@app.route('/api/prediction/prophet')
def prophet_prediction():
    hours = request.args.get('hours', default=24, type=int)
    try:
        # 获取历史数据用于训练
        history_data = data_storage.get_energy_data_by_time(
            datetime.now() - timedelta(days=7),
            datetime.now()
        )
        
        if len(history_data) < 10:
            return jsonify({
                'status': 'error',
                'message': '历史数据不足，无法进行预测'
            }), 400
        
        # 进行预测
        predictions = prophet_predictor.predict(history_data, hours)
        
        return jsonify({
            'predictions': predictions,
            'status': 'success',
            'model': 'prophet'
        })
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500

@app.route('/api/prediction/lstm')
def lstm_prediction():
    hours = request.args.get('hours', default=24, type=int)
    try:
        # 获取历史数据用于训练
        history_data = data_storage.get_energy_data_by_time(
            datetime.now() - timedelta(days=30),
            datetime.now()
        )
        
        if len(history_data) < 100:
            return jsonify({
                'status': 'error',
                'message': '历史数据不足，无法进行LSTM预测（至少需要100条数据）'
            }), 400
        
        # 进行预测
        predictions = lstm_predictor.predict(history_data, hours)
        
        return jsonify({
            'predictions': predictions,
            'status': 'success',
            'model': 'lstm'
        })
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500

@app.route('/api/alerts')
def get_alerts():
    active = request.args.get('active', default='true', type=str).lower() == 'true'
    alerts = threshold_alert.get_alerts(active)
    return jsonify({'alerts': alerts, 'status': 'success'})

@app.route('/api/alerts/check')
def check_alerts():
    try:
        # 获取当前能耗数据
        current_data = data_storage.get_latest_energy_data()
        if not current_data:
            return jsonify({'status': 'error', 'message': '无可用数据'}), 400
        
        # 检查是否超过动态阈值
        alerts = threshold_alert.check_thresholds(current_data)
        
        return jsonify({
            'alerts': alerts,
            'status': 'success'
        })
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500

@app.route('/api/strategies')
def get_strategies():
    try:
        # 获取当前能耗状态
        current_data = data_storage.get_latest_energy_data()
        history_data = data_storage.get_energy_data_by_time(
            datetime.now() - timedelta(days=7),
            datetime.now()
        )
        
        # 生成节能策略
        strategies = energy_strategy.generate_strategies(current_data, history_data)
        
        return jsonify({
            'strategies': strategies,
            'status': 'success'
        })
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500

@app.route('/api/optimization/run')
def run_optimization():
    try:
        # 获取设备状态
        devices = data_storage.get_all_devices()
        current_data = data_storage.get_latest_energy_data()
        
        # 执行设备优化
        optimizations = device_optimizer.optimize_devices(devices, current_data)
        
        return jsonify({
            'optimizations': optimizations,
            'status': 'success'
        })
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500

@app.route('/api/device/<device_id>/control', methods=['POST'])
def control_device(device_id):
    try:
        data = request.json
        action = data.get('action')
        parameters = data.get('parameters', {})
        
        if not action:
            return jsonify({
                'status': 'error',
                'message': '缺少action参数'
            }), 400
        
        # 执行设备控制
        result = device_optimizer.control_device(device_id, action, parameters)
        
        if result['success']:
            return jsonify({
                'result': result,
                'status': 'success'
            })
        else:
            return jsonify({
                'status': 'error',
                'message': result['message']
            }), 400
            
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500

@app.route('/api/system/status')
def system_status():
    try:
        # 获取系统状态信息
        devices = data_storage.get_all_devices()
        current_data = data_storage.get_latest_energy_data()
        alerts = threshold_alert.get_alerts(active=True)
        
        status = {
            'total_devices': len(devices),
            'active_devices': len([d for d in devices if d.get('status') == 'active']),
            'current_energy': current_data.get('total_power', 0) if current_data else 0,
            'active_alerts': len(alerts),
            'last_update': current_data.get('timestamp', '') if current_data else '',
            'uptime': 'System running'
        }
        
        return jsonify({
            'status': 'success',
            'system_status': status
        })
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500

# 错误处理
@app.errorhandler(404)
def page_not_found(e):
    return jsonify({'status': 'error', 'message': '页面未找到'}), 404

@app.errorhandler(500)
def internal_server_error(e):
    return jsonify({'status': 'error', 'message': '服务器内部错误'}), 500

if __name__ == '__main__':
    # 确保目录存在
    os.makedirs('data', exist_ok=True)
    os.makedirs('static', exist_ok=True)
    os.makedirs('templates', exist_ok=True)
    os.makedirs('modules', exist_ok=True)
    
    print("智能能耗管理系统启动中...")
    print(f"数据采集间隔: {Config.DATA_COLLECTION_INTERVAL}秒")
    print(f"运行模式: {Config.MODE}")
    print(f"服务地址: http://{Config.HOST}:{Config.PORT}")
    
    app.run(host=Config.HOST, port=Config.PORT, debug=Config.DEBUG)
