from flask import Flask, render_template, request, redirect, url_for, flash, session
import os
import pandas as pd
from models import db, Student
from werkzeug.security import check_password_hash, generate_password_hash
from flask import request, session, render_template, redirect, url_for, flash
from math import ceil
from dotenv import load_dotenv

def create_app():
    app = Flask(__name__)
    app.config['SECRET_KEY'] = 'your-secret-key-change-in-production'  # ⚠️ 生产环境务必更换！
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///grades.db'
    app.config['UPLOAD_FOLDER'] = 'uploads'
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

    # 加载 .env 文件中的环境变量
    load_dotenv()

    db.init_app(app)

    # 管理员账号（从 .env 文件读取）
    ADMIN_USERNAME = os.getenv('ADMIN_USERNAME')
    ADMIN_PASSWORD_HASH = generate_password_hash(os.getenv('ADMIN_PASSWORD_HASH'))  # 默认密码哈希

    with app.app_context():
        db.create_all()

    # ===== 登录路由 =====
    @app.route('/admin/login', methods=['GET', 'POST'])
    def admin_login():
        if request.method == 'POST':
            username = request.form.get('username')
            password = request.form.get('password')
            if username == ADMIN_USERNAME and check_password_hash(ADMIN_PASSWORD_HASH, password):
                session['admin_logged_in'] = True
                return redirect(url_for('admin'))
            else:
                flash("❌ 用户名或密码错误")
        return render_template('admin_login.html')

    @app.route('/admin/logout')
    def admin_logout():
        session.pop('admin_logged_in', None)
        flash("✅ 已退出管理员账户")
        return redirect(url_for('admin_login'))

    # ===== 主查询页 =====
   # 在原有的index路由中修改
    @app.route('/', methods=['GET', 'POST'])
    def index():
        if request.method == 'POST':
            name = request.form.get('name')
            exam_id = request.form.get('exam_id')
            # 查询学生的成绩记录
            students = Student.query.filter_by(name=name, exam_id=exam_id).order_by(Student.exam_name).all()
            
            if students:
                results = []
                # 为每个考试记录添加"考试总人数"
                for student in students:
                    # 统计当前考试的总人数（按考试名称分组）
                    exam_total = Student.query.filter_by(exam_name=student.exam_name).count()
                    # 转换为字典并添加新字段
                    record = student.to_dict()
                    record['exam_total'] = exam_total  # 新增考试总人数字段
                    results.append(record)
                
                return render_template('index.html', results=results)
            else:
                error = "未找到该学生的任何成绩记录，请检查姓名和准考证号。"
                return render_template('index.html', error=error)
        return render_template('index.html')

    # ===== 成绩单打印页 =====
    # 在原有的transcript路由中修改
    @app.route('/transcript/<name>/<exam_id>')
    def transcript(name, exam_id):
        students = Student.query.filter_by(name=name, exam_id=exam_id).order_by(Student.exam_name).all()
        if not students:
            return "未找到该学生的成绩记录", 404
        
        # 为每条记录添加考试总人数
        results = []
        for student in students:
            # 统计当前考试的总人数
            exam_total = Student.query.filter_by(exam_name=student.exam_name).count()
            record = student.to_dict()
            record['exam_total'] = exam_total  # 新增考试总人数字段
            results.append(record)
        
        return render_template('transcript.html', results=results)

    # ===== 上传页 =====
    @app.route('/admin/upload', methods=['GET', 'POST'])
    def upload():
        if request.method == 'POST':
            file = request.files.get('file')
            if not file or not file.filename.endswith('.xlsx'):
                flash("请上传有效的 Excel (.xlsx) 文件")
                return redirect(request.url)

            filepath = os.path.join(app.config['UPLOAD_FOLDER'], file.filename)
            file.save(filepath)

            try:
                df = pd.read_excel(filepath)

                # 必须包含的列（含新增三列）
                required_cols = [
                    '姓名', '准考证号', '考试名称', '年级',
                    '总成绩', '年级排名',
                    '语文', '数学', '外语', '物理', '化学',
                    '生物', '历史', '政治', '地理'
                ]
                if not all(col in df.columns for col in required_cols):
                    missing = [col for col in required_cols if col not in df.columns]
                    flash(f"Excel 缺少必要列: {', '.join(missing)}")
                    return redirect(request.url)

                for _, row in df.iterrows():
                    student = Student(
                        name=str(row['姓名']).strip(),
                        exam_id=str(row['准考证号']).strip(),
                        exam_name=str(row['考试名称']).strip(),
                        grade=str(row['年级']).strip(),
                        total_score=row.get('总成绩'),
                        rank_in_grade=row.get('年级排名'),
                        chinese=row.get('语文'),
                        math=row.get('数学'),
                        english=row.get('外语'),
                        physics=row.get('物理'),
                        chemistry=row.get('化学'),
                        biology=row.get('生物'),
                        history=row.get('历史'),
                        politics=row.get('政治'),
                        geography=row.get('地理')
                    )
                    # 使用 merge 避免重复（基于 UniqueConstraint）
                    db.session.merge(student)

                db.session.commit()
                flash("✅ 成绩上传成功！")
            except Exception as e:
                db.session.rollback()
                flash(f"❌ 上传失败: {str(e)}")
            finally:
                if os.path.exists(filepath):
                    os.remove(filepath)

            return redirect(url_for('upload'))
        return render_template('upload.html')

    

    # ===== 管理员总览页（带分页）=====
    @app.route('/admin', methods=['GET', 'POST'])
    def admin():
        if not session.get('admin_logged_in'):
            return redirect(url_for('admin_login'))

        # 获取筛选参数（支持 GET 和 POST）
        selected_exam = request.args.get('exam_name') or request.form.get('exam_name')
        selected_grade = request.args.get('grade') or request.form.get('grade')
        page = request.args.get('page', 1, type=int)
        per_page = 20  # 每页20条

        # 构建查询
        query = Student.query
        if selected_exam:
            query = query.filter(Student.exam_name == selected_exam)
        if selected_grade:
            query = query.filter(Student.grade == selected_grade)

        # 执行分页
        pagination = query.order_by(Student.grade, Student.rank_in_grade).paginate(
            page=page, per_page=per_page, error_out=False
        )
        results = pagination.items

        # 获取所有考试名称和年级（用于下拉框）
        exam_names = [e[0] for e in db.session.query(Student.exam_name).distinct().order_by(Student.exam_name)]
        grades = [g[0] for g in db.session.query(Student.grade).distinct().order_by(Student.grade)]

        return render_template(
            'admin.html',
            results=results,
            pagination=pagination,
            exam_names=exam_names,
            grades=grades,
            selected_exam=selected_exam,
            selected_grade=selected_grade,
            per_page=per_page
        )

    return app


