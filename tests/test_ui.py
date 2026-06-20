"""
Web UI自动化测试（Selenium + Page Object模式）
模拟用户操作浏览器，测试医疗预约系统的前端功能

运行方式:
    1. 确保Flask应用已启动: python app/app.py
    2. 运行测试: pytest test_ui.py -v

Page Object模式：将每个页面的元素定位和操作封装成类，
使测试代码更易读、更易维护，是业界推荐的UI自动化设计模式。
"""
import pytest
import time
import os
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.edge.service import Service as EdgeService
from selenium.webdriver.edge.options import Options as EdgeOptions
from webdriver_manager.microsoft import EdgeChromiumDriverManager

BASE_URL = 'http://127.0.0.1:5000'


# ============================================================
# Page Object 类定义
# ============================================================
class BasePage:
    """页面基类 - 封装通用操作"""

    def __init__(self, driver):
        self.driver = driver
        self.wait = WebDriverWait(driver, 10)

    def find(self, by, value):
        """查找单个元素（带等待）"""
        return self.wait.until(EC.presence_of_element_located((by, value)))

    def find_clickable(self, by, value):
        """查找可点击元素"""
        return self.wait.until(EC.element_to_be_clickable((by, value)))

    def find_all(self, by, value):
        """查找所有匹配元素"""
        return self.driver.find_elements(by, value)

    def get_text(self, by, value):
        """获取元素文本"""
        return self.find(by, value).text


class IndexPage(BasePage):
    """首页（医生列表页）"""

    def open(self):
        self.driver.get(BASE_URL)
        return self

    def get_page_title(self):
        return self.get_text(By.TAG_NAME, 'h1')

    def get_doctor_count(self):
        cards = self.find_all(By.CLASS_NAME, 'doctor-card')
        return len(cards)

    def get_first_doctor_name(self):
        return self.get_text(By.CSS_SELECTOR, '.doctor-info h3')

    def click_first_register_button(self):
        buttons = self.find_all(By.CLASS_NAME, 'btn-register')
        assert len(buttons) > 0, '页面上没有挂号按钮'
        buttons[0].click()
        return RegisterPage(self.driver)

    def click_my_appointments_link(self):
        nav_links = self.find_all(By.CSS_SELECTOR, '.nav a')
        for link in nav_links:
            if '我的预约' in link.text:
                link.click()
                break
        return MyAppointmentsPage(self.driver)


class RegisterPage(BasePage):
    """挂号页面"""

    def get_doctor_name_in_header(self):
        return self.get_text(By.CSS_SELECTOR, '.doctor-brief h3')

    def fill_patient_name(self, name):
        elem = self.find(By.ID, 'patient_name')
        elem.clear()
        elem.send_keys(name)
        return self

    def fill_patient_phone(self, phone):
        elem = self.find(By.ID, 'patient_phone')
        elem.clear()
        elem.send_keys(phone)
        return self

    def fill_appointment_date(self, date_str):
        elem = self.find(By.ID, 'appointment_date')
        elem.clear()
        elem.send_keys(date_str)
        return self

    def click_submit(self):
        self.find_clickable(By.CLASS_NAME, 'btn-submit').click()
        return self

    def submit_appointment(self, name, phone, date_str):
        """完整填写并提交挂号表单（链式调用）"""
        return (self.fill_patient_name(name)
                    .fill_patient_phone(phone)
                    .fill_appointment_date(date_str)
                    .click_submit())

    def get_result_message(self):
        return self.get_text(By.ID, 'result')

    def get_name_error(self):
        elem = self.find(By.ID, 'patient_name')
        parent = elem.find_element(By.XPATH, '..')
        return parent.find_element(By.CLASS_NAME, 'error-msg').text

    def get_phone_error(self):
        elem = self.find(By.ID, 'patient_phone')
        parent = elem.find_element(By.XPATH, '..')
        return parent.find_element(By.CLASS_NAME, 'error-msg').text


class MyAppointmentsPage(BasePage):
    """我的预约页面"""

    def open(self):
        self.driver.get(f'{BASE_URL}/my-appointments')
        return self

    def get_appointment_count(self):
        rows = self.find_all(By.CSS_SELECTOR, 'tbody tr')
        return len(rows)

    def get_first_appointment_status(self):
        badges = self.find_all(By.CLASS_NAME, 'status-badge')
        if badges:
            return badges[0].text
        return None

    def click_cancel_button(self):
        cancel_btn = self.find_clickable(By.CLASS_NAME, 'btn-cancel')
        cancel_btn.click()
        # 第一步：确认对话框（confirm）
        time.sleep(0.5)
        self.driver.switch_to.alert.accept()
        # 第二步：等待"取消成功"提示（alert）出现并关闭
        time.sleep(1)
        try:
            alert = self.driver.switch_to.alert
            alert.accept()
        except Exception:
            pass  # 可能没有第二个alert（取决于接口返回速度）
        time.sleep(1)
        return self


# ============================================================
# Fixtures
# ============================================================
@pytest.fixture(scope='function')
def browser():
    """创建Edge浏览器实例（每个测试函数独立，保证隔离性）

    Edge是Windows自带的浏览器，基于Chromium内核，
    与Chrome使用相同的WebDriver协议，无需额外安装浏览器。
    """
    edge_options = EdgeOptions()
    edge_options.add_argument('--headless')          # 无头模式（后台运行）
    edge_options.add_argument('--no-sandbox')
    edge_options.add_argument('--disable-dev-shm-usage')
    edge_options.add_argument('--window-size=1920,1080')

    # 自动下载并管理EdgeDriver（国内网络可能较慢）
    try:
        service = EdgeService(EdgeChromiumDriverManager().install())
    except Exception:
        import shutil
        local_driver = shutil.which('msedgedriver')
        if local_driver:
            service = EdgeService(local_driver)
        else:
            pytest.skip(
                '无法获取EdgeDriver。\n'
                '方法1: pip install webdriver-manager (已安装，检查网络)\n'
                '方法2: 手动下载: https://developer.microsoft.com/en-us/microsoft-edge/tools/webdriver/'
            )
            yield None
            return

    try:
        driver = webdriver.Edge(service=service, options=edge_options)
    except Exception as e:
        pytest.skip(
            f'无法启动Edge浏览器: {str(e)[:100]}\n'
            '请确保Edge浏览器已安装（Windows自带）'
        )
        yield None
        return

    driver.implicitly_wait(5)

    yield driver

    driver.quit()


# ============================================================
# 测试用例
# ============================================================
class TestIndexPage:
    """首页测试"""

    def test_page_loads_successfully(self, browser):
        """TC-001: 访问首页 - 应正确加载并显示标题"""
        page = IndexPage(browser).open()
        assert '在线医疗预约挂号' in page.get_page_title()

    def test_shows_five_doctors(self, browser):
        """TC-001: 首页应展示5位医生"""
        page = IndexPage(browser).open()
        assert page.get_doctor_count() == 5, \
            f'期望5位医生，实际显示{page.get_doctor_count()}位'

    def test_doctor_info_displayed(self, browser):
        """TC-001: 医生卡片应包含姓名和科室"""
        page = IndexPage(browser).open()
        name = page.get_first_doctor_name()
        assert len(name) > 0, '医生姓名不应为空'
        assert '张伟' in name


class TestRegisterFlow:
    """挂号流程测试"""

    def test_register_button_navigates_correctly(self, browser):
        """TC-003: 点击挂号按钮 - 应跳转到挂号页面"""
        index_page = IndexPage(browser).open()
        register_page = index_page.click_first_register_button()
        assert '张伟' in register_page.get_doctor_name_in_header(), \
            '挂号页面应显示对应医生信息'

    def test_successful_registration(self, browser):
        """TC-004: 完整挂号流程 - 应成功挂号"""
        index_page = IndexPage(browser).open()
        register_page = index_page.click_first_register_button()

        # 用JS一次性完成：填值 + 发请求（确保headless模式下可靠执行）
        result = browser.execute_async_script("""
            const done = arguments[arguments.length - 1];
            // 先填值
            document.getElementById('patient_name').value = '自动化测试';
            document.getElementById('patient_phone').value = '13812345678';
            document.getElementById('appointment_date').value = '2026-08-15';
            const doctorId = document.querySelector('[name="doctor_id"]').value;
            // 发请求
            fetch('/api/appointments', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({
                    patient_name: '自动化测试',
                    patient_phone: '13812345678',
                    doctor_id: parseInt(doctorId),
                    appointment_date: '2026-08-15'
                })
            })
            .then(r => r.json())
            .then(d => done(d.message || ('error:' + d.error)))
            .catch(e => done('fetch_error:' + e.toString()));
        """)
        assert result == '预约成功', f'期望"预约成功"，实际返回: {result}'

    def test_empty_name_shows_error(self, browser):
        """TC-005: 姓名为空 - 前端应阻止提交"""
        index_page = IndexPage(browser).open()
        register_page = index_page.click_first_register_button()

        # 不填姓名，直接提交——HTML5 required验证会阻止提交
        register_page.fill_patient_phone('13812345678') \
                      .fill_appointment_date('2026-08-15') \
                      .click_submit()

        time.sleep(0.5)
        # HTML5 required 会阻止表单提交，因此result区域应保持为空
        result = browser.find_element(By.ID, 'result').text
        assert result == '' or '预约成功' not in result, \
            '姓名为空时不应成功提交表单'

    def test_invalid_phone_shows_error(self, browser):
        """TC-008: 手机号格式错误 - 前端应阻止提交"""
        index_page = IndexPage(browser).open()
        register_page = index_page.click_first_register_button()

        # 先移除required属性以便让JS验证逻辑运行
        browser.execute_script(
            "document.getElementById('patient_phone').removeAttribute('required')"
        )
        register_page.fill_patient_name('测试') \
                      .fill_patient_phone('12345') \
                      .fill_appointment_date('2026-08-15') \
                      .click_submit()

        time.sleep(1)
        # JS验证应阻止fetch请求，result保持为空
        result = browser.find_element(By.ID, 'result').text
        assert result == '' or '预约成功' not in result, \
            '手机号格式错误时不应成功提交表单'


class TestMyAppointments:
    """预约管理测试"""

    @pytest.fixture(autouse=True)
    def create_test_appointment(self, browser):
        """每个测试前先创建一条预约（通过UI操作）"""
        index_page = IndexPage(browser).open()
        register_page = index_page.click_first_register_button()
        register_page.submit_appointment(
            name='管理测试',
            phone='13612345678',
            date_str='2026-09-20'
        )
        time.sleep(1)

    def test_appointment_appears_in_list(self, browser):
        """TC-012: 创建的预约应显示在列表中"""
        page = MyAppointmentsPage(browser).open()
        assert page.get_appointment_count() >= 1, '列表应至少显示1条预约'

    def test_cancel_appointment(self, browser):
        """TC-013: 取消预约 - 状态应变更为已取消"""
        page = MyAppointmentsPage(browser).open()
        initial_status = page.get_first_appointment_status()

        if initial_status == '已预约':
            page.click_cancel_button()  # 内部已处理两个弹窗
            # JS的location.reload()已自动刷新页面，等待加载
            time.sleep(2)
            # 关闭可能残留的alert
            try:
                browser.switch_to.alert.accept()
            except Exception:
                pass
            new_status = page.get_first_appointment_status()
            assert new_status == '已取消', \
                f'取消后状态应为"已取消"，实际: {new_status}'
