"""
API接口自动化测试
使用 pytest + requests 测试医疗预约系统的所有API接口

运行方式:
    启动Flask应用后: pytest test_api.py -v
    或者让conftest自动启动: pytest test_api.py -v --no-header
"""
import pytest
import requests
from conftest import BASE_URL


# ============================================================
# 医生接口测试
# ============================================================
class TestDoctorAPI:
    """测试医生相关接口"""

    def test_get_all_doctors(self, api_session):
        """TC-016: 获取所有医生列表 - 应返回5位医生"""
        response = api_session.get(f'{BASE_URL}/api/doctors')
        assert response.status_code == 200, f'期望200，实际{response.status_code}'
        data = response.json()
        assert isinstance(data, list), '返回值应为数组'
        assert len(data) == 5, f'期望5位医生，实际{len(data)}位'
        # 验证数据结构
        first_doctor = data[0]
        required_fields = ['id', 'name', 'department', 'title', 'fee']
        for field in required_fields:
            assert field in first_doctor, f'返回数据缺少字段: {field}'

    def test_get_doctor_by_id(self, api_session):
        """TC-017: 获取单个医生 - 应返回正确医生信息"""
        response = api_session.get(f'{BASE_URL}/api/doctors/1')
        assert response.status_code == 200
        doctor = response.json()
        assert doctor['name'] == '张伟'
        assert doctor['department'] == '心内科'
        assert doctor['title'] == '主任医师'
        assert doctor['fee'] == 50.0

    def test_get_doctor_not_found(self, api_session):
        """TC-018: 查询不存在的医生 - 应返回404"""
        response = api_session.get(f'{BASE_URL}/api/doctors/999')
        assert response.status_code == 404
        assert 'error' in response.json()


# ============================================================
# 预约接口测试
# ============================================================
class TestAppointmentAPI:
    """测试预约相关接口"""

    def test_create_appointment_success(self, api_session, sample_appointment_data):
        """TC-019: 正常创建预约 - 应返回201"""
        response = api_session.post(
            f'{BASE_URL}/api/appointments',
            json=sample_appointment_data
        )
        assert response.status_code == 201, f'期望201，实际{response.status_code}: {response.text}'
        data = response.json()
        assert data['message'] == '预约成功'
        assert 'appointment_id' in data
        assert data['patient_name'] == '测试患者'
        assert data['doctor_name'] == '张伟'

    @pytest.mark.parametrize('field,invalid_value,expected_error', [
        ('patient_name', '', '患者姓名不能为空'),
        ('patient_name', '这是一个超过二十个字符的超长姓名测试数据噢', '姓名长度不能超过20个字符'),
        ('patient_phone', '', '手机号不能为空'),
        ('patient_phone', '12345', '请输入正确的11位手机号'),
        ('patient_phone', '1380013800a', '请输入正确的11位手机号'),
        ('patient_phone', '1380013800', '请输入正确的11位手机号'),  # 10位
        ('appointment_date', '', '预约日期不能为空'),
    ])
    def test_create_appointment_validation(self, api_session, sample_appointment_data,
                                           field, invalid_value, expected_error):
        """TC-020: 输入验证 - 各种无效输入应返回400"""
        data = sample_appointment_data.copy()
        data[field] = invalid_value
        response = api_session.post(f'{BASE_URL}/api/appointments', json=data)
        assert response.status_code == 400, \
            f'字段[{field}]值为[{invalid_value}]，期望400，实际{response.status_code}'
        assert expected_error in response.json().get('error', ''), \
            f'期望错误信息包含"{expected_error}"，实际为: {response.json()}'

    def test_create_appointment_empty_body(self, api_session):
        """空请求体 - 应返回400"""
        response = api_session.post(f'{BASE_URL}/api/appointments', json=None)
        assert response.status_code == 400

    def test_create_appointment_invalid_doctor(self, api_session, sample_appointment_data):
        """TC-011: 选择不存在的医生 - 应返回404"""
        data = sample_appointment_data.copy()
        data['doctor_id'] = 999
        response = api_session.post(f'{BASE_URL}/api/appointments', json=data)
        assert response.status_code == 404
        assert '医生不存在' in response.json()['error']

    def test_get_all_appointments(self, api_session):
        """TC-021: 获取所有预约记录"""
        response = api_session.get(f'{BASE_URL}/api/appointments')
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list), '返回值应为数组'

    def test_cancel_appointment(self, api_session, sample_appointment_data):
        """TC-013: 正常取消预约"""
        # 先创建一个预约
        create_resp = api_session.post(
            f'{BASE_URL}/api/appointments',
            json=sample_appointment_data
        )
        assert create_resp.status_code == 201
        appt_id = create_resp.json()['appointment_id']

        # 再取消它
        cancel_resp = api_session.delete(f'{BASE_URL}/api/appointments/{appt_id}')
        assert cancel_resp.status_code == 200
        assert '取消预约成功' in cancel_resp.json()['message']

    def test_cancel_already_cancelled(self, api_session, sample_appointment_data):
        """TC-014: 重复取消 - 应返回400"""
        # 创建并取消
        create_resp = api_session.post(
            f'{BASE_URL}/api/appointments',
            json=sample_appointment_data
        )
        appt_id = create_resp.json()['appointment_id']
        api_session.delete(f'{BASE_URL}/api/appointments/{appt_id}')

        # 再次取消
        cancel_again = api_session.delete(f'{BASE_URL}/api/appointments/{appt_id}')
        assert cancel_again.status_code == 400
        assert '已经被取消' in cancel_again.json()['error']

    def test_cancel_nonexistent_appointment(self, api_session):
        """TC-015: 取消不存在的预约 - 应返回404"""
        response = api_session.delete(f'{BASE_URL}/api/appointments/99999')
        assert response.status_code == 404
        assert '不存在' in response.json()['error']


# ============================================================
# 搜索接口测试
# ============================================================
class TestSearchAPI:
    """测试搜索接口"""

    def test_search_by_name(self, api_session, sample_appointment_data):
        """TC-022: 按姓名搜索预约"""
        # 先创建一条预约
        api_session.post(f'{BASE_URL}/api/appointments', json=sample_appointment_data)

        # 搜索
        response = api_session.get(
            f'{BASE_URL}/api/appointments/search',
            params={'name': '测试患者'}
        )
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) >= 1, '应该至少找到1条匹配记录'
        # 所有结果应包含搜索关键词
        for item in data:
            assert '测试患者' in item['patient_name']

    def test_search_no_result(self, api_session):
        """搜索不存在的姓名 - 应返回空数组"""
        response = api_session.get(
            f'{BASE_URL}/api/appointments/search',
            params={'name': '不存在的名字XYZ'}
        )
        assert response.status_code == 200
        assert response.json() == []

    def test_search_empty_keyword(self, api_session):
        """空关键词搜索 - 应返回400"""
        response = api_session.get(
            f'{BASE_URL}/api/appointments/search',
            params={'name': ''}
        )
        assert response.status_code == 400
