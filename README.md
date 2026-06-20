# 医疗预约挂号系统 - 自动化测试平台

## 项目简介

本项目是一个完整的软件测试实战项目，包含：

- **被测系统**：使用 Flask 构建的在线医疗预约挂号Web应用
- **API自动化测试**：基于 pytest + requests 的接口测试框架
- **UI自动化测试**：基于 Selenium WebDriver + Page Object 模式的Web自动化测试
- **测试文档**：23条功能测试用例，覆盖正常流程、异常处理和边界条件

## 技术栈

| 类别 | 技术 | 说明 |
|------|------|------|
| 编程语言 | Python 3.9+ | 测试脚本开发 |
| Web框架 | Flask | 被测系统开发 |
| 数据库 | SQLite | 被测系统数据存储 |
| UI自动化 | Selenium WebDriver | 浏览器自动化测试 |
| 接口测试 | pytest + requests | HTTP API测试 |
| 测试框架 | pytest | 测试用例管理与执行 |
| 测试报告 | pytest-html | 可视化测试报告 |
| 浏览器驱动 | webdriver-manager | ChromeDriver自动管理 |
| 设计模式 | Page Object | UI测试架构模式 |

## 项目结构

```
medical-testing-project/
├── app/                        # 被测系统
│   ├── app.py                  # Flask主程序（API + 页面路由）
│   └── templates/              # HTML页面模板
│       ├── index.html          # 医生列表页
│       ├── register.html       # 挂号页面
│       └── my_appointments.html # 我的预约页
├── tests/                      # 测试套件（核心！）
│   ├── test_cases.md           # 手动测试用例文档（23条）
│   ├── conftest.py             # pytest配置 + fixtures
│   ├── test_api.py             # API接口自动化测试（15条）
│   └── test_ui.py              # UI自动化测试（9条，Page Object模式）
├── reports/                    # 测试报告输出目录
├── requirements.txt            # Python依赖
└── README.md                   # 项目说明
```

## 快速开始

### 1. 环境准备

```bash
# 克隆项目（或直接使用）
cd medical-testing-project

# 安装依赖
pip install -r requirements.txt

# 确保已安装Chrome浏览器（Selenium UI测试需要）
```

### 2. 启动被测系统

```bash
cd app
python app.py
```

浏览器访问 http://127.0.0.1:5000 查看系统。

### 3. 运行API自动化测试

```bash
# 新开一个终端，确保app仍运行
cd tests

# 运行全部API测试（-v 显示详细信息）
pytest test_api.py -v

# 运行并生成HTML报告
pytest test_api.py -v --html=../reports/api_report.html --self-contained-html
```

### 4. 运行UI自动化测试

```bash
cd tests

# 运行UI测试（后台模式，不需要看到浏览器）
pytest test_ui.py -v

# 如需看到浏览器实际操作过程，修改test_ui.py中的 --headless 为注释
```

### 5. 运行全部测试

```bash
cd tests
pytest -v --html=../reports/full_report.html --self-contained-html
```

## 测试用例概览

### API测试覆盖（test_api.py）
- 医生列表查询（正常/不存在）
- 预约创建（正常/各种无效输入/参数化测试）
- 预约查询与搜索
- 预约取消（正常/重复取消/不存在的预约）
- 输入验证（7种异常场景的参数化测试）

### UI测试覆盖（test_ui.py）
- 首页加载与医生列表展示
- 挂号按钮导航
- 完整挂号流程（端到端）
- 前端表单验证（空姓名、错误手机号）
- 预约列表展示
- 取消预约操作

### 手动测试用例（test_cases.md）
- 23条详细测试用例
- 按功能模块分类（医生列表/挂号/预约管理/API）
- P0核心流程12条 + P1边界异常11条

## 简历亮点

项目名称：**医疗预约系统自动化测试平台**

- 独立搭建Flask医疗预约Web应用作为被测系统（5位医生、预约管理功能）
- 设计并编写23条功能测试用例，覆盖核心流程与异常场景
- 使用 Selenium WebDriver + Page Object 设计模式实现Web UI自动化测试
- 使用 pytest + requests 构建API接口自动化测试框架，包含参数化数据驱动测试
- 集成 pytest-html 生成可视化测试报告
- 项目托管于GitHub，包含完整的README和文档

## 作者

[你的名字] - 医学信息工程专业

## 许可证

MIT License - 本项目仅供学习和展示使用
