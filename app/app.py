"""
医疗预约挂号系统 - 被测系统 (System Under Test)
一个精简的在线医疗预约Web应用，用于软件测试练习。
"""
from flask import Flask, render_template, request, redirect, url_for, jsonify
import sqlite3
from datetime import datetime

app = Flask(__name__)

# ============================================================
# 数据库初始化
# ============================================================
def init_db():
    """初始化数据库，创建表并插入示例数据"""
    conn = sqlite3.connect('medical.db')
    c = conn.cursor()
    # 医生表
    c.execute('''CREATE TABLE IF NOT EXISTS doctors (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        department TEXT NOT NULL,
        title TEXT NOT NULL,
        fee REAL NOT NULL,
        available INTEGER DEFAULT 1
    )''')
    # 预约表
    c.execute('''CREATE TABLE IF NOT EXISTS appointments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        patient_name TEXT NOT NULL,
        patient_phone TEXT NOT NULL,
        doctor_id INTEGER NOT NULL,
        appointment_date TEXT NOT NULL,
        status TEXT DEFAULT '已预约',
        created_at TEXT DEFAULT (datetime('now','localtime')),
        FOREIGN KEY (doctor_id) REFERENCES doctors(id)
    )''')
    # 插入示例医生数据（如果表为空）
    c.execute('SELECT COUNT(*) FROM doctors')
    if c.fetchone()[0] == 0:
        doctors = [
            ('张伟', '心内科', '主任医师', 50.0),
            ('李娜', '皮肤科', '副主任医师', 30.0),
            ('王强', '骨科', '主治医师', 20.0),
            ('赵敏', '儿科', '主任医师', 40.0),
            ('陈静', '眼科', '副主任医师', 35.0),
        ]
        c.executemany(
            'INSERT INTO doctors (name, department, title, fee) VALUES (?, ?, ?, ?)',
            doctors
        )
    conn.commit()
    conn.close()


def get_db():
    """获取数据库连接"""
    conn = sqlite3.connect('medical.db')
    conn.row_factory = sqlite3.Row  # 使查询结果可以通过列名访问
    return conn


# ============================================================
# Web路由 - 页面
# ============================================================
@app.route('/')
def index():
    """首页：医生列表"""
    conn = get_db()
    doctors = conn.execute('SELECT * FROM doctors').fetchall()
    conn.close()
    return render_template('index.html', doctors=doctors)


@app.route('/register/<int:doctor_id>')
def register_page(doctor_id):
    """挂号页面"""
    conn = get_db()
    doctor = conn.execute('SELECT * FROM doctors WHERE id = ?', (doctor_id,)).fetchone()
    conn.close()
    if not doctor:
        return '医生不存在', 404
    return render_template('register.html', doctor=doctor)


@app.route('/my-appointments')
def my_appointments():
    """我的预约页面"""
    conn = get_db()
    appointments = conn.execute('''
        SELECT a.*, d.name as doctor_name, d.department, d.title
        FROM appointments a
        JOIN doctors d ON a.doctor_id = d.id
        ORDER BY a.created_at DESC
    ''').fetchall()
    conn.close()
    return render_template('my_appointments.html', appointments=appointments)


# ============================================================
# API接口 - 供前端和测试调用
# ============================================================

@app.route('/api/doctors', methods=['GET'])
def api_get_doctors():
    """API: 获取所有医生列表"""
    conn = get_db()
    doctors = conn.execute('SELECT * FROM doctors').fetchall()
    conn.close()
    return jsonify([dict(row) for row in doctors])


@app.route('/api/doctors/<int:doctor_id>', methods=['GET'])
def api_get_doctor(doctor_id):
    """API: 获取单个医生信息"""
    conn = get_db()
    doctor = conn.execute('SELECT * FROM doctors WHERE id = ?', (doctor_id,)).fetchone()
    conn.close()
    if not doctor:
        return jsonify({'error': '医生不存在'}), 404
    return jsonify(dict(doctor))


@app.route('/api/appointments', methods=['GET'])
def api_get_appointments():
    """API: 获取所有预约记录"""
    conn = get_db()
    appointments = conn.execute('''
        SELECT a.*, d.name as doctor_name, d.department
        FROM appointments a JOIN doctors d ON a.doctor_id = d.id
        ORDER BY a.created_at DESC
    ''').fetchall()
    conn.close()
    return jsonify([dict(row) for row in appointments])


@app.route('/api/appointments', methods=['POST'])
def api_create_appointment():
    """API: 创建预约（挂号）
    请求体: {"patient_name": "张三", "patient_phone": "13800138000",
             "doctor_id": 1, "appointment_date": "2026-06-25"}
    """
    data = request.get_json()

    # ---- 输入验证 ----
    if not data:
        return jsonify({'error': '请求体不能为空'}), 400

    patient_name = data.get('patient_name', '').strip()
    patient_phone = data.get('patient_phone', '').strip()
    doctor_id = data.get('doctor_id')
    appointment_date = data.get('appointment_date', '').strip()

    # 验证姓名
    if not patient_name:
        return jsonify({'error': '患者姓名不能为空'}), 400
    if len(patient_name) > 20:
        return jsonify({'error': '姓名长度不能超过20个字符'}), 400

    # 验证手机号
    if not patient_phone:
        return jsonify({'error': '手机号不能为空'}), 400
    if not patient_phone.isdigit() or len(patient_phone) != 11:
        return jsonify({'error': '请输入正确的11位手机号'}), 400

    # 验证医生ID
    if not doctor_id:
        return jsonify({'error': '请选择医生'}), 400
    conn = get_db()
    doctor = conn.execute('SELECT * FROM doctors WHERE id = ?', (doctor_id,)).fetchone()
    if not doctor:
        conn.close()
        return jsonify({'error': '所选医生不存在'}), 404

    # 验证日期
    if not appointment_date:
        return jsonify({'error': '预约日期不能为空'}), 400

    # 创建预约
    conn.execute(
        'INSERT INTO appointments (patient_name, patient_phone, doctor_id, appointment_date) VALUES (?, ?, ?, ?)',
        (patient_name, patient_phone, doctor_id, appointment_date)
    )
    conn.commit()
    new_id = conn.execute('SELECT last_insert_rowid()').fetchone()[0]
    conn.close()

    return jsonify({
        'message': '预约成功',
        'appointment_id': new_id,
        'patient_name': patient_name,
        'doctor_name': doctor['name'],
        'appointment_date': appointment_date
    }), 201


@app.route('/api/appointments/<int:appointment_id>', methods=['DELETE'])
def api_cancel_appointment(appointment_id):
    """API: 取消预约"""
    conn = get_db()
    appointment = conn.execute(
        'SELECT * FROM appointments WHERE id = ?', (appointment_id,)
    ).fetchone()

    if not appointment:
        conn.close()
        return jsonify({'error': '预约记录不存在'}), 404

    if appointment['status'] == '已取消':
        conn.close()
        return jsonify({'error': '该预约已经被取消'}), 400

    conn.execute(
        "UPDATE appointments SET status = '已取消' WHERE id = ?",
        (appointment_id,)
    )
    conn.commit()
    conn.close()

    return jsonify({'message': '取消预约成功', 'appointment_id': appointment_id})


@app.route('/api/appointments/search', methods=['GET'])
def api_search_appointments():
    """API: 按患者姓名搜索预约"""
    name = request.args.get('name', '').strip()
    if not name:
        return jsonify({'error': '搜索关键词不能为空'}), 400

    conn = get_db()
    appointments = conn.execute(
        """SELECT a.*, d.name as doctor_name, d.department
           FROM appointments a JOIN doctors d ON a.doctor_id = d.id
           WHERE a.patient_name LIKE ?""",
        (f'%{name}%',)
    ).fetchall()
    conn.close()
    return jsonify([dict(row) for row in appointments])


# ============================================================
# 启动应用
# ============================================================
if __name__ == '__main__':
    init_db()
    print('=' * 60)
    print('医疗预约挂号系统已启动')
    print('请在浏览器中访问: http://127.0.0.1:5000')
    print('=' * 60)
    app.run(debug=True, host='127.0.0.1', port=5000)
