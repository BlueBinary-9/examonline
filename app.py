import json
import random
from datetime import datetime, timedelta, timezone
from functools import wraps

import bcrypt
import jwt
from flask import Flask, request, jsonify, g
from flask_cors import CORS
from flask_socketio import SocketIO, emit, join_room, leave_room

import config
from models import db, User, Question, Exam, ExamQuestion, ExamRecord, Answer

app = Flask(__name__)
app.config.from_object(config)
db.init_app(app)
CORS(app, supports_credentials=True)
socketio = SocketIO(app, cors_allowed_origins="*", async_mode='threading')


# ============================================================
# 工具函数
# ============================================================

def make_token(user):
    payload = {
        'user_id': user.id,
        'username': user.username,
        'role': user.role,
        'exp': datetime.now(timezone.utc) + timedelta(hours=config.JWT_EXPIRATION_HOURS)
    }
    return jwt.encode(payload, config.SECRET_KEY, algorithm='HS256')


def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        token = request.headers.get('Authorization', '').replace('Bearer ', '')
        if not token:
            return jsonify({'code': 1, 'message': '请先登录'}), 401
        try:
            payload = jwt.decode(token, config.SECRET_KEY, algorithms=['HS256'])
            g.current_user = User.query.get(payload['user_id'])
            if not g.current_user:
                return jsonify({'code': 1, 'message': '用户不存在'}), 401
        except jwt.ExpiredSignatureError:
            return jsonify({'code': 1, 'message': '登录已过期，请重新登录'}), 401
        except jwt.InvalidTokenError:
            return jsonify({'code': 1, 'message': '无效的认证信息'}), 401
        return f(*args, **kwargs)
    return decorated


def teacher_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if g.current_user.role != 'teacher':
            return jsonify({'code': 1, 'message': '仅教师可操作'}), 403
        return f(*args, **kwargs)
    return decorated


def grade_answer(question, student_answer_list):
    """自动评分"""
    correct = json.loads(question.answer) if question.answer else []
    if not isinstance(student_answer_list, list):
        student_answer_list = [student_answer_list]

    if question.type in ('single', 'judge'):
        if student_answer_list and student_answer_list[0] == correct[0]:
            return True, question.score
        return False, 0

    elif question.type == 'multiple':
        correct_set = set(correct)
        student_set = set(student_answer_list)
        if correct_set == student_set:
            return True, question.score
        elif student_set and student_set.issubset(correct_set):
            return False, int(question.score * 0.5)
        return False, 0

    elif question.type == 'fill':
        if student_answer_list and correct:
            sa = student_answer_list[0].strip().lower()
            ca = correct[0].strip().lower()
            if sa == ca:
                return True, question.score
        return False, 0

    return False, 0


# ============================================================
# 认证模块
# ============================================================

@app.route('/api/auth/register', methods=['POST'])
def register():
    data = request.get_json()
    username = data.get('username', '').strip()
    password = data.get('password', '').strip()
    nickname = data.get('nickname', '').strip()
    role = data.get('role', 'student')

    if not username or not password or not nickname:
        return jsonify({'code': 1, 'message': '请填写完整信息'})
    if len(username) < 3 or len(password) < 6:
        return jsonify({'code': 1, 'message': '用户名至少3位，密码至少6位'})
    if role not in ('teacher', 'student'):
        role = 'student'

    if User.query.filter_by(username=username).first():
        return jsonify({'code': 1, 'message': '用户名已存在'})

    pw_hash = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
    user = User(username=username, password_hash=pw_hash, nickname=nickname, role=role)
    db.session.add(user)
    db.session.commit()

    token = make_token(user)
    return jsonify({'code': 0, 'message': '注册成功', 'data': {'token': token, 'user': user.to_dict()}})


@app.route('/api/auth/login', methods=['POST'])
def login():
    data = request.get_json()
    username = data.get('username', '').strip()
    password = data.get('password', '').strip()

    if not username or not password:
        return jsonify({'code': 1, 'message': '请输入用户名和密码'})

    user = User.query.filter_by(username=username).first()
    if not user or not bcrypt.checkpw(password.encode('utf-8'), user.password_hash.encode('utf-8')):
        return jsonify({'code': 1, 'message': '用户名或密码错误'})

    token = make_token(user)
    return jsonify({'code': 0, 'message': '登录成功', 'data': {'token': token, 'user': user.to_dict()}})


@app.route('/api/auth/me', methods=['GET'])
@login_required
def get_me():
    return jsonify({'code': 0, 'data': g.current_user.to_dict()})


# ============================================================
# 题库模块（教师）
# ============================================================

@app.route('/api/questions', methods=['GET'])
@login_required
@teacher_required
def get_questions():
    page = request.args.get('page', 1, type=int)
    page_size = request.args.get('pageSize', 10, type=int)
    q_type = request.args.get('type', '')
    keyword = request.args.get('keyword', '')

    query = Question.query.filter_by(teacher_id=g.current_user.id)
    if q_type:
        query = query.filter_by(type=q_type)
    if keyword:
        query = query.filter(Question.content.contains(keyword))

    total = query.count()
    questions = query.order_by(Question.created_at.desc()) \
        .offset((page - 1) * page_size).limit(page_size).all()

    return jsonify({
        'code': 0,
        'data': {
            'list': [q.to_dict() for q in questions],
            'total': total,
            'page': page,
            'pageSize': page_size
        }
    })


@app.route('/api/questions', methods=['POST'])
@login_required
@teacher_required
def create_question():
    data = request.get_json()
    q_type = data.get('type', 'single')
    content = data.get('content', '').strip()
    options = data.get('options')
    answer = data.get('answer', [])
    score = data.get('score', 5)

    if not content:
        return jsonify({'code': 1, 'message': '请输入题目内容'})
    if q_type in ('single', 'multiple', 'judge') and not options:
        return jsonify({'code': 1, 'message': '请填写选项'})
    if not answer:
        return jsonify({'code': 1, 'message': '请填写正确答案'})

    q = Question(
        type=q_type,
        content=content,
        options=json.dumps(options, ensure_ascii=False) if options else None,
        answer=json.dumps(answer, ensure_ascii=False),
        score=score,
        teacher_id=g.current_user.id
    )
    db.session.add(q)
    db.session.commit()
    return jsonify({'code': 0, 'message': '添加成功', 'data': q.to_dict()})


@app.route('/api/questions/<int:qid>', methods=['PUT'])
@login_required
@teacher_required
def update_question(qid):
    q = Question.query.filter_by(id=qid, teacher_id=g.current_user.id).first()
    if not q:
        return jsonify({'code': 1, 'message': '题目不存在'}), 404

    data = request.get_json()
    q.type = data.get('type', q.type)
    q.content = data.get('content', q.content)
    opts = data.get('options')
    if opts is not None:
        q.options = json.dumps(opts, ensure_ascii=False) if opts else None
    ans = data.get('answer')
    if ans is not None:
        q.answer = json.dumps(ans, ensure_ascii=False)
    q.score = data.get('score', q.score)

    db.session.commit()
    return jsonify({'code': 0, 'message': '修改成功', 'data': q.to_dict()})


@app.route('/api/questions/<int:qid>', methods=['DELETE'])
@login_required
@teacher_required
def delete_question(qid):
    q = Question.query.filter_by(id=qid, teacher_id=g.current_user.id).first()
    if not q:
        return jsonify({'code': 1, 'message': '题目不存在'}), 404
    ExamQuestion.query.filter_by(question_id=qid).delete()
    db.session.delete(q)
    db.session.commit()
    return jsonify({'code': 0, 'message': '删除成功'})


@app.route('/api/questions/batch-delete', methods=['POST'])
@login_required
@teacher_required
def batch_delete_questions():
    ids = request.get_json().get('ids', [])
    if not ids:
        return jsonify({'code': 1, 'message': '请选择要删除的题目'})
    ExamQuestion.query.filter(ExamQuestion.question_id.in_(ids)).delete(synchronize_session='fetch')
    Question.query.filter(Question.id.in_(ids), Question.teacher_id == g.current_user.id) \
        .delete(synchronize_session='fetch')
    db.session.commit()
    return jsonify({'code': 0, 'message': f'已删除 {len(ids)} 道题目'})


# ============================================================
# 考试管理模块（教师）
# ============================================================

@app.route('/api/exams', methods=['GET'])
@login_required
@teacher_required
def get_exams():
    page = request.args.get('page', 1, type=int)
    page_size = request.args.get('pageSize', 10, type=int)

    query = Exam.query.filter_by(teacher_id=g.current_user.id)
    total = query.count()
    exams = query.order_by(Exam.created_at.desc()) \
        .offset((page - 1) * page_size).limit(page_size).all()

    return jsonify({
        'code': 0,
        'data': {
            'list': [e.to_dict() for e in exams],
            'total': total,
            'page': page,
            'pageSize': page_size
        }
    })


@app.route('/api/exams', methods=['POST'])
@login_required
@teacher_required
def create_exam():
    data = request.get_json()
    title = data.get('title', '').strip()
    description = data.get('description', '').strip()
    duration = data.get('duration', 60)
    question_ids = data.get('question_ids', [])

    if not title:
        return jsonify({'code': 1, 'message': '请输入考试名称'})
    if not question_ids:
        return jsonify({'code': 1, 'message': '请选择题目'})

    # 计算总分
    questions = Question.query.filter(Question.id.in_(question_ids)).all()
    total_score = sum(q.score for q in questions)

    exam = Exam(
        title=title,
        description=description,
        teacher_id=g.current_user.id,
        duration=duration,
        total_score=total_score,
        status='pending'
    )
    db.session.add(exam)
    db.session.flush()

    # 随机排列题目顺序
    shuffled = list(question_ids)
    random.shuffle(shuffled)
    for idx, qid in enumerate(shuffled):
        eq = ExamQuestion(exam_id=exam.id, question_id=qid, sort_order=idx + 1)
        db.session.add(eq)

    db.session.commit()
    return jsonify({'code': 0, 'message': '创建成功', 'data': exam.to_dict_detail()})


@app.route('/api/exams/<int:eid>', methods=['GET'])
@login_required
@teacher_required
def get_exam_detail(eid):
    exam = Exam.query.filter_by(id=eid, teacher_id=g.current_user.id).first()
    if not exam:
        return jsonify({'code': 1, 'message': '考试不存在'}), 404
    return jsonify({'code': 0, 'data': exam.to_dict_detail()})


@app.route('/api/exams/<int:eid>', methods=['PUT'])
@login_required
@teacher_required
def update_exam(eid):
    exam = Exam.query.filter_by(id=eid, teacher_id=g.current_user.id).first()
    if not exam:
        return jsonify({'code': 1, 'message': '考试不存在'}), 404
    if exam.status != 'pending':
        return jsonify({'code': 1, 'message': '考试已开始或已结束，无法修改'})

    data = request.get_json()
    exam.title = data.get('title', exam.title)
    exam.description = data.get('description', exam.description)
    exam.duration = data.get('duration', exam.duration)

    if 'question_ids' in data:
        question_ids = data['question_ids']
        ExamQuestion.query.filter_by(exam_id=eid).delete()
        questions = Question.query.filter(Question.id.in_(question_ids)).all()
        exam.total_score = sum(q.score for q in questions)
        shuffled = list(question_ids)
        random.shuffle(shuffled)
        for idx, qid in enumerate(shuffled):
            eq = ExamQuestion(exam_id=eid, question_id=qid, sort_order=idx + 1)
            db.session.add(eq)

    db.session.commit()
    return jsonify({'code': 0, 'message': '修改成功', 'data': exam.to_dict_detail()})


@app.route('/api/exams/<int:eid>', methods=['DELETE'])
@login_required
@teacher_required
def delete_exam(eid):
    exam = Exam.query.filter_by(id=eid, teacher_id=g.current_user.id).first()
    if not exam:
        return jsonify({'code': 1, 'message': '考试不存在'}), 404
    if exam.status == 'running':
        return jsonify({'code': 1, 'message': '进行中的考试无法删除'})
    db.session.delete(exam)
    db.session.commit()
    return jsonify({'code': 0, 'message': '删除成功'})


@app.route('/api/exams/<int:eid>/start', methods=['POST'])
@login_required
@teacher_required
def start_exam(eid):
    exam = Exam.query.filter_by(id=eid, teacher_id=g.current_user.id).first()
    if not exam:
        return jsonify({'code': 1, 'message': '考试不存在'}), 404
    if exam.status != 'pending':
        return jsonify({'code': 1, 'message': '考试状态不正确'})

    now = datetime.now(timezone.utc)
    exam.status = 'running'
    exam.start_time = now
    exam.end_time = now + timedelta(minutes=exam.duration)
    db.session.commit()

    # SocketIO 广播：考试开始
    socketio.emit('exam_started', {
        'exam_id': eid,
        'title': exam.title,
        'end_time': exam.end_time.isoformat()
    }, room=f'exam_{eid}', namespace='/exam')

    return jsonify({'code': 0, 'message': '考试已开始', 'data': exam.to_dict_detail()})


@app.route('/api/exams/<int:eid>/end', methods=['POST'])
@login_required
@teacher_required
def end_exam(eid):
    exam = Exam.query.filter_by(id=eid, teacher_id=g.current_user.id).first()
    if not exam:
        return jsonify({'code': 1, 'message': '考试不存在'}), 404
    if exam.status != 'running':
        return jsonify({'code': 1, 'message': '考试未在进行中'})

    exam.status = 'ended'
    exam.end_time = datetime.now(timezone.utc)
    db.session.commit()

    # 自动提交所有还在答题的学生
    in_progress = ExamRecord.query.filter_by(exam_id=eid, status='in_progress').all()
    for record in in_progress:
        auto_submit_record(record)

    # SocketIO 通知
    socketio.emit('exam_ended', {
        'exam_id': eid,
        'message': '考试已结束'
    }, room=f'exam_{eid}', namespace='/exam')

    return jsonify({'code': 0, 'message': '考试已结束'})


def auto_submit_record(record):
    """自动提交（时间到）"""
    record.status = 'submitted'
    record.submit_time = datetime.now(timezone.utc)
    total = 0
    for ans in record.answers:
        if ans.student_answer and ans.student_answer != '[]':
            correct, score = grade_answer(ans.question, json.loads(ans.student_answer))
            ans.is_correct = correct
            ans.score = score
        else:
            ans.is_correct = False
            ans.score = 0
        total += ans.score
    record.score = total
    db.session.commit()


# ============================================================
# 监考模块（教师）
# ============================================================

@app.route('/api/exams/<int:eid>/monitor', methods=['GET'])
@login_required
@teacher_required
def monitor_exam(eid):
    exam = Exam.query.filter_by(id=eid, teacher_id=g.current_user.id).first()
    if not exam:
        return jsonify({'code': 1, 'message': '考试不存在'}), 404

    records = ExamRecord.query.filter_by(exam_id=eid).all()
    students_data = []
    submitted = 0
    in_progress = 0
    total_students = len(records)

    for r in records:
        student = User.query.get(r.student_id)
        students_data.append({
            'record_id': r.id,
            'student_name': student.nickname if student else '',
            'student_username': student.username if student else '',
            'status': r.status,
            'start_time': r.start_time.isoformat() if r.start_time else None,
            'submit_time': r.submit_time.isoformat() if r.submit_time else None,
            'score': r.score,
            'cheat_count': r.cheat_count
        })
        if r.status == 'submitted':
            submitted += 1
        else:
            in_progress += 1

    return jsonify({
        'code': 0,
        'data': {
            'exam': exam.to_dict(),
            'students': students_data,
            'summary': {
                'total': total_students,
                'submitted': submitted,
                'in_progress': in_progress
            }
        }
    })


# ============================================================
# 成绩模块（教师）
# ============================================================

@app.route('/api/exams/<int:eid>/results', methods=['GET'])
@login_required
@teacher_required
def exam_results(eid):
    exam = Exam.query.filter_by(id=eid, teacher_id=g.current_user.id).first()
    if not exam:
        return jsonify({'code': 1, 'message': '考试不存在'}), 404

    records = ExamRecord.query.filter_by(exam_id=eid, status='submitted') \
        .order_by(ExamRecord.score.desc()).all()

    results = []
    for r in records:
        student = User.query.get(r.student_id)
        results.append({
            'record_id': r.id,
            'student_name': student.nickname if student else '',
            'student_username': student.username if student else '',
            'score': r.score,
            'total_score': exam.total_score,
            'start_time': r.start_time.isoformat() if r.start_time else None,
            'submit_time': r.submit_time.isoformat() if r.submit_time else None,
            'cheat_count': r.cheat_count,
            'used_time': int((r.submit_time - r.start_time).total_seconds() / 60) if r.start_time and r.submit_time else 0
        })

    return jsonify({'code': 0, 'data': {'exam_title': exam.title, 'total_score': exam.total_score, 'list': results}})


@app.route('/api/exams/<int:eid>/results/export', methods=['GET'])
@login_required
@teacher_required
def export_results(eid):
    import io
    from openpyxl import Workbook

    exam = Exam.query.filter_by(id=eid, teacher_id=g.current_user.id).first()
    if not exam:
        return jsonify({'code': 1, 'message': '考试不存在'}), 404

    records = ExamRecord.query.filter_by(exam_id=eid, status='submitted') \
        .order_by(ExamRecord.score.desc()).all()

    wb = Workbook()
    ws = wb.active
    ws.title = '成绩单'
    ws.append(['排名', '学号', '姓名', '得分', '总分', '用时(分钟)', '切屏次数', '交卷时间'])

    for idx, r in enumerate(records, 1):
        student = User.query.get(r.student_id)
        used = int((r.submit_time - r.start_time).total_seconds() / 60) if r.start_time and r.submit_time else 0
        ws.append([
            idx,
            student.username if student else '',
            student.nickname if student else '',
            r.score or 0,
            exam.total_score,
            used,
            r.cheat_count,
            r.submit_time.strftime('%Y-%m-%d %H:%M:%S') if r.submit_time else ''
        ])

    output = io.BytesIO()
    wb.save(output)
    output.seek(0)

    from flask import send_file
    return send_file(
        output,
        mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        as_attachment=True,
        download_name=f'{exam.title}_成绩单.xlsx'
    )


# ============================================================
# 学生模块
# ============================================================

@app.route('/api/student/exams', methods=['GET'])
@login_required
def student_exams():
    if g.current_user.role != 'student':
        return jsonify({'code': 1, 'message': '仅学生可访问'}), 403

    all_exams = Exam.query.filter(Exam.status.in_(['pending', 'running'])).order_by(Exam.created_at.desc()).all()

    exam_list = []
    for exam in all_exams:
        record = ExamRecord.query.filter_by(exam_id=exam.id, student_id=g.current_user.id).first()
        exam_list.append({
            'id': exam.id,
            'title': exam.title,
            'description': exam.description,
            'duration': exam.duration,
            'total_score': exam.total_score,
            'status': exam.status,
            'start_time': exam.start_time.isoformat() if exam.start_time else None,
            'end_time': exam.end_time.isoformat() if exam.end_time else None,
            'question_count': exam.exam_questions.count(),
            'my_status': record.status if record else 'not_started',
            'my_score': record.score if record and record.status == 'submitted' else None,
            'record_id': record.id if record else None
        })

    return jsonify({'code': 0, 'data': exam_list})


@app.route('/api/student/exams/<int:eid>/enter', methods=['GET'])
@login_required
def enter_exam(eid):
    if g.current_user.role != 'student':
        return jsonify({'code': 1, 'message': '仅学生可访问'}), 403

    exam = Exam.query.get(eid)
    if not exam:
        return jsonify({'code': 1, 'message': '考试不存在'}), 404
    if exam.status != 'running':
        return jsonify({'code': 1, 'message': '考试尚未开始或已结束'})

    # 已交卷不能重新进入
    record = ExamRecord.query.filter_by(exam_id=eid, student_id=g.current_user.id).first()
    if record and record.status == 'submitted':
        return jsonify({'code': 1, 'message': '你已交卷，不能再次进入'})

    # 创建或获取答题记录
    if not record:
        record = ExamRecord(
            exam_id=eid,
            student_id=g.current_user.id,
            status='in_progress',
            start_time=datetime.utcnow(),
            cheat_count=0
        )
        db.session.add(record)
        db.session.flush()

        # 创建空白答案记录
        for eq in exam.exam_questions:
            ans = Answer(record_id=record.id, question_id=eq.question_id, student_answer='[]')
            db.session.add(ans)
        db.session.commit()

    # 返回考试题目（不含答案）
    questions_data = []
    for eq in sorted(exam.exam_questions, key=lambda x: x.sort_order):
        qd = eq.question.to_dict_safe()
        qd['sort_order'] = eq.sort_order
        # 附带学生已有的答案
        existing = Answer.query.filter_by(record_id=record.id, question_id=eq.question_id).first()
        qd['student_answer'] = json.loads(existing.student_answer) if existing and existing.student_answer else []
        questions_data.append(qd)

    return jsonify({
        'code': 0,
        'data': {
            'record_id': record.id,
            'exam': {
                'id': exam.id,
                'title': exam.title,
                'description': exam.description,
                'duration': exam.duration,
                'total_score': exam.total_score,
                'end_time': exam.end_time.isoformat() if exam.end_time else None,
                'start_time': exam.start_time.isoformat() if exam.start_time else None,
            },
            'questions': questions_data
        }
    })


@app.route('/api/student/exams/<int:eid>/save', methods=['POST'])
@login_required
def save_answer(eid):
    if g.current_user.role != 'student':
        return jsonify({'code': 1, 'message': '仅学生可访问'}), 403

    data = request.get_json()
    question_id = data.get('question_id')
    answer = data.get('answer', [])

    record = ExamRecord.query.filter_by(exam_id=eid, student_id=g.current_user.id,
                                        status='in_progress').first()
    if not record:
        return jsonify({'code': 1, 'message': '答题记录不存在'})

    ans = Answer.query.filter_by(record_id=record.id, question_id=question_id).first()
    if ans:
        ans.student_answer = json.dumps(answer, ensure_ascii=False)
        db.session.commit()

    return jsonify({'code': 0, 'message': '已保存'})


@app.route('/api/student/exams/<int:eid>/submit', methods=['POST'])
@login_required
def submit_exam(eid):
    if g.current_user.role != 'student':
        return jsonify({'code': 1, 'message': '仅学生可访问'}), 403

    record = ExamRecord.query.filter_by(exam_id=eid, student_id=g.current_user.id,
                                        status='in_progress').first()
    if not record:
        return jsonify({'code': 1, 'message': '答题记录不存在'})

    record.status = 'submitted'
    record.submit_time = datetime.now(timezone.utc)

    total = 0
    for ans in record.answers:
        if ans.student_answer and ans.student_answer != '[]':
            correct, score = grade_answer(ans.question, json.loads(ans.student_answer))
            ans.is_correct = correct
            ans.score = score
        else:
            ans.is_correct = False
            ans.score = 0
        total += ans.score
    record.score = total
    db.session.commit()

    # SocketIO 通知教师
    student = g.current_user
    socketio.emit('new_submission', {
        'exam_id': eid,
        'student_name': student.nickname,
        'student_username': student.username,
        'score': total
    }, room=f'exam_{eid}_monitor', namespace='/exam')

    socketio.emit('student_status_update', {
        'exam_id': eid,
        'student_id': student.id,
        'student_name': student.nickname,
        'status': 'submitted',
        'score': total
    }, room=f'exam_{eid}_monitor', namespace='/exam')

    return jsonify({'code': 0, 'message': '交卷成功', 'data': {'score': total}})


@app.route('/api/student/exams/<int:eid>/cheat', methods=['POST'])
@login_required
def report_cheat(eid):
    if g.current_user.role != 'student':
        return jsonify({'code': 1, 'message': '仅学生可访问'}), 403

    record = ExamRecord.query.filter_by(exam_id=eid, student_id=g.current_user.id,
                                        status='in_progress').first()
    if record:
        record.cheat_count += 1
        db.session.commit()

        socketio.emit('cheat_alert', {
            'exam_id': eid,
            'student_name': g.current_user.nickname,
            'student_username': g.current_user.username,
            'cheat_count': record.cheat_count
        }, room=f'exam_{eid}_monitor', namespace='/exam')

    return jsonify({'code': 0, 'message': '已记录', 'data': {'cheat_count': record.cheat_count if record else 0}})


@app.route('/api/student/results', methods=['GET'])
@login_required
def student_results():
    if g.current_user.role != 'student':
        return jsonify({'code': 1, 'message': '仅学生可访问'}), 403

    records = ExamRecord.query.filter_by(student_id=g.current_user.id, status='submitted') \
        .order_by(ExamRecord.submit_time.desc()).all()

    results = []
    for r in records:
        exam = Exam.query.get(r.exam_id)
        results.append({
            'record_id': r.id,
            'exam_id': r.exam_id,
            'exam_title': exam.title if exam else '已删除的考试',
            'score': r.score,
            'total_score': exam.total_score if exam else 0,
            'submit_time': r.submit_time.isoformat() if r.submit_time else None,
            'cheat_count': r.cheat_count
        })

    return jsonify({'code': 0, 'data': results})


@app.route('/api/student/results/<int:rid>', methods=['GET'])
@login_required
def student_result_detail(rid):
    record = ExamRecord.query.filter_by(id=rid, student_id=g.current_user.id).first()
    if not record:
        return jsonify({'code': 1, 'message': '记录不存在'}), 404

    exam = Exam.query.get(record.exam_id)
    answers = Answer.query.filter_by(record_id=record.id).all()

    detail = []
    for ans in answers:
        detail.append({
            'question': ans.question.to_dict() if ans.question else None,
            'student_answer': json.loads(ans.student_answer) if ans.student_answer else [],
            'is_correct': ans.is_correct,
            'score': ans.score
        })

    return jsonify({
        'code': 0,
        'data': {
            'exam_title': exam.title if exam else '',
            'total_score': exam.total_score if exam else 0,
            'my_score': record.score,
            'submit_time': record.submit_time.isoformat() if record.submit_time else None,
            'cheat_count': record.cheat_count,
            'answers': detail
        }
    })


# ============================================================
# 教师统计接口
# ============================================================

@app.route('/api/teacher/stats', methods=['GET'])
@login_required
@teacher_required
def teacher_stats():
    q_count = Question.query.filter_by(teacher_id=g.current_user.id).count()
    e_count = Exam.query.filter_by(teacher_id=g.current_user.id).count()
    running = Exam.query.filter_by(teacher_id=g.current_user.id, status='running').count()
    return jsonify({
        'code': 0,
        'data': {
            'question_count': q_count,
            'exam_count': e_count,
            'running_count': running
        }
    })


# ============================================================
# SocketIO 事件
# ============================================================

@socketio.on('join_exam', namespace='/exam')
def on_join_exam(data):
    exam_id = data.get('exam_id')
    if exam_id:
        room = f'exam_{exam_id}'
        join_room(room)


@socketio.on('leave_exam', namespace='/exam')
def on_leave_exam(data):
    exam_id = data.get('exam_id')
    if exam_id:
        leave_room(f'exam_{exam_id}')


@socketio.on('teacher_join_monitor', namespace='/exam')
def on_teacher_join_monitor(data):
    exam_id = data.get('exam_id')
    if exam_id:
        join_room(f'exam_{exam_id}_monitor')


@socketio.on('teacher_leave_monitor', namespace='/exam')
def on_teacher_leave_monitor(data):
    exam_id = data.get('exam_id')
    if exam_id:
        leave_room(f'exam_{exam_id}_monitor')


@socketio.on('heartbeat', namespace='/exam')
def on_heartbeat(data):
    pass


# ============================================================
# 启动
# ============================================================

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    socketio.run(app, host='0.0.0.0', port=5000, debug=True)
