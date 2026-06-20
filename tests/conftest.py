"""
pytest全局配置文件
定义fixtures（测试夹具），供所有测试用例共享使用
"""
import pytest
import subprocess
import time
import requests
import os
import sys

# 将被测应用目录加到Python路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'app'))

# 被测系统的基础URL
BASE_URL = 'http://127.0.0.1:5000'


@pytest.fixture(scope='session')
def base_url():
    """返回被测系统的基础URL"""
    return BASE_URL


@pytest.fixture(scope='session')
def app_server():
    """
    启动Flask测试服务器（整个测试会话只启动一次）
    测试结束后自动关闭
    """
    # 启动Flask应用
    app_path = os.path.join(os.path.dirname(__file__), '..', 'app', 'app.py')
    server = subprocess.Popen(
        [sys.executable, app_path],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        cwd=os.path.join(os.path.dirname(__file__), '..', 'app')
    )
    # 等待服务器启动
    time.sleep(3)

    # 确保服务器已启动
    for _ in range(10):
        try:
            requests.get(BASE_URL, timeout=2)
            break
        except requests.ConnectionError:
            time.sleep(1)

    yield server

    # 测试结束后关闭服务器
    server.terminate()
    server.wait()


@pytest.fixture
def api_session():
    """创建一个requests Session，用于API测试"""
    session = requests.Session()
    session.headers.update({'Content-Type': 'application/json'})
    return session


@pytest.fixture
def sample_appointment_data():
    """提供一份标准的挂号测试数据"""
    return {
        'patient_name': '测试患者',
        'patient_phone': '13900139000',
        'doctor_id': 1,
        'appointment_date': '2026-07-01'
    }
