"""初始化数据库 + 插入种子数据"""
import json
import bcrypt

from app import app, db
from models import User, Question, Exam, ExamQuestion, ExamRecord, Answer


def hash_password(password):
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')


def init():
    with app.app_context():
        db.drop_all()
        db.create_all()

        # 创建用户
        users = [
            User(username='teacher1', password_hash=hash_password('123456'),
                 nickname='张老师', role='teacher'),
            User(username='student1', password_hash=hash_password('123456'),
                 nickname='张三', role='student'),
            User(username='student2', password_hash=hash_password('123456'),
                 nickname='李四', role='student'),
            User(username='student3', password_hash=hash_password('123456'),
                 nickname='王五', role='student'),
        ]
        db.session.add_all(users)
        db.session.flush()

        teacher = User.query.filter_by(username='teacher1').first()

        # 题库：10道题
        questions_data = [
            {
                'type': 'single', 'content': 'Python 中用于定义函数的关键字是？',
                'options': ['func', 'def', 'function', 'define'],
                'answer': ['def'], 'score': 5
            },
            {
                'type': 'single', 'content': '下列哪个不是 Python 的基本数据类型？',
                'options': ['int', 'list', 'array', 'dict'],
                'answer': ['array'], 'score': 5
            },
            {
                'type': 'single', 'content': 'HTTP 状态码 404 表示什么？',
                'options': ['服务器错误', '重定向', '未找到资源', '请求成功'],
                'answer': ['未找到资源'], 'score': 5
            },
            {
                'type': 'multiple', 'content': '以下哪些是合法的 HTTP 请求方法？（多选）',
                'options': ['GET', 'POST', 'SEND', 'DELETE'],
                'answer': ['GET', 'POST', 'DELETE'], 'score': 10
            },
            {
                'type': 'multiple', 'content': '以下哪些属于关系型数据库？（多选）',
                'options': ['MySQL', 'MongoDB', 'PostgreSQL', 'Redis'],
                'answer': ['MySQL', 'PostgreSQL'], 'score': 10
            },
            {
                'type': 'multiple', 'content': 'Vue3 中以下哪些是 Composition API 的钩子函数？（多选）',
                'options': ['onMounted', 'created', 'watch', 'computed'],
                'answer': ['onMounted', 'watch', 'computed'], 'score': 10
            },
            {
                'type': 'judge', 'content': 'JavaScript 中 "==" 和 "===" 的行为完全相同。',
                'options': ['正确', '错误'],
                'answer': ['错误'], 'score': 5
            },
            {
                'type': 'judge', 'content': 'TCP 是一种面向连接的传输层协议。',
                'options': ['正确', '错误'],
                'answer': ['正确'], 'score': 5
            },
            {
                'type': 'fill', 'content': 'CSS 中，将元素设置为绝对定位使用的属性值是 ____ 。',
                'options': None,
                'answer': ['absolute'], 'score': 5
            },
            {
                'type': 'fill', 'content': 'Git 中用于将暂存区内容提交到本地仓库的命令是 git ____ 。',
                'options': None,
                'answer': ['commit'], 'score': 5
            },
        ]

        questions = []
        for qd in questions_data:
            q = Question(
                type=qd['type'],
                content=qd['content'],
                options=json.dumps(qd['options'], ensure_ascii=False) if qd['options'] else None,
                answer=json.dumps(qd['answer'], ensure_ascii=False),
                score=qd['score'],
                teacher_id=teacher.id
            )
            db.session.add(q)
            questions.append(q)
        db.session.flush()

        # 创建一场示例考试（pending状态，教师可手动开始）
        import random
        exam = Exam(
            title='程序设计基础期中测验',
            description='本次考试涵盖 Python 基础、Web 基础、Git 等内容，共10题，满分65分。考试时长30分钟。',
            teacher_id=teacher.id,
            duration=30,
            status='pending',
            total_score=65
        )
        db.session.add(exam)
        db.session.flush()

        shuffled = list(questions)
        random.shuffle(shuffled)
        for idx, q in enumerate(shuffled):
            eq = ExamQuestion(exam_id=exam.id, question_id=q.id, sort_order=idx + 1)
            db.session.add(eq)

        db.session.commit()
        print('Database initialized!')
        print('Teacher: teacher1 / 123456')
        print('Students: student1, student2, student3 / 123456')


if __name__ == '__main__':
    init()
