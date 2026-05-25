from flask_sqlalchemy import SQLAlchemy
from datetime import datetime, timezone
import json

db = SQLAlchemy()


class User(db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    nickname = db.Column(db.String(50), nullable=False)
    role = db.Column(db.String(10), nullable=False, default='student')
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    exams = db.relationship('Exam', backref='teacher', lazy=True)
    records = db.relationship('ExamRecord', backref='student', lazy=True)

    def to_dict(self):
        return {
            'id': self.id,
            'username': self.username,
            'nickname': self.nickname,
            'role': self.role,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }


class Question(db.Model):
    __tablename__ = 'questions'
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    type = db.Column(db.String(20), nullable=False)
    content = db.Column(db.Text, nullable=False)
    options = db.Column(db.Text, nullable=True)
    answer = db.Column(db.Text, nullable=False)
    score = db.Column(db.Integer, default=5)
    teacher_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    def to_dict(self):
        return {
            'id': self.id,
            'type': self.type,
            'content': self.content,
            'options': json.loads(self.options) if self.options else None,
            'answer': json.loads(self.answer) if self.answer else [],
            'score': self.score,
            'teacher_id': self.teacher_id,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }

    def to_dict_safe(self):
        """返回不含正确答案的题目"""
        d = self.to_dict()
        d.pop('answer', None)
        return d


class Exam(db.Model):
    __tablename__ = 'exams'
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, default='')
    teacher_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    duration = db.Column(db.Integer, nullable=False, default=60)
    start_time = db.Column(db.DateTime, nullable=True)
    end_time = db.Column(db.DateTime, nullable=True)
    status = db.Column(db.String(20), nullable=False, default='pending')
    total_score = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    exam_questions = db.relationship('ExamQuestion', backref='exam',
                                     lazy=True, cascade='all, delete-orphan')
    records = db.relationship('ExamRecord', backref='exam', lazy=True)

    def to_dict(self):
        return {
            'id': self.id,
            'title': self.title,
            'description': self.description,
            'teacher_id': self.teacher_id,
            'duration': self.duration,
            'start_time': self.start_time.isoformat() if self.start_time else None,
            'end_time': self.end_time.isoformat() if self.end_time else None,
            'status': self.status,
            'total_score': self.total_score,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'question_count': len(self.exam_questions) if self.exam_questions else 0
        }

    def to_dict_detail(self):
        d = self.to_dict()
        d['questions'] = [eq.to_dict() for eq in
                          sorted(self.exam_questions, key=lambda x: x.sort_order)]
        return d


class ExamQuestion(db.Model):
    __tablename__ = 'exam_questions'
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    exam_id = db.Column(db.Integer, db.ForeignKey('exams.id'), nullable=False)
    question_id = db.Column(db.Integer, db.ForeignKey('questions.id'), nullable=False)
    sort_order = db.Column(db.Integer, default=0)

    question = db.relationship('Question', lazy=True)

    def to_dict(self):
        return self.question.to_dict()


class ExamRecord(db.Model):
    __tablename__ = 'exam_records'
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    exam_id = db.Column(db.Integer, db.ForeignKey('exams.id'), nullable=False)
    student_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    status = db.Column(db.String(20), nullable=False, default='in_progress')
    start_time = db.Column(db.DateTime, nullable=True)
    submit_time = db.Column(db.DateTime, nullable=True)
    score = db.Column(db.Integer, nullable=True)
    cheat_count = db.Column(db.Integer, default=0)

    answers = db.relationship('Answer', backref='record', lazy=True)

    def to_dict(self):
        student = User.query.get(self.student_id)
        return {
            'id': self.id,
            'exam_id': self.exam_id,
            'student_id': self.student_id,
            'student_name': student.nickname if student else '',
            'student_username': student.username if student else '',
            'status': self.status,
            'start_time': self.start_time.isoformat() if self.start_time else None,
            'submit_time': self.submit_time.isoformat() if self.submit_time else None,
            'score': self.score,
            'cheat_count': self.cheat_count
        }


class Answer(db.Model):
    __tablename__ = 'answers'
    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    record_id = db.Column(db.Integer, db.ForeignKey('exam_records.id'), nullable=False)
    question_id = db.Column(db.Integer, db.ForeignKey('questions.id'), nullable=False)
    student_answer = db.Column(db.Text, default='[]')
    is_correct = db.Column(db.Boolean, default=False)
    score = db.Column(db.Integer, default=0)

    question = db.relationship('Question', lazy=True)

    def to_dict(self):
        return {
            'id': self.id,
            'record_id': self.record_id,
            'question_id': self.question_id,
            'student_answer': json.loads(self.student_answer) if self.student_answer else [],
            'is_correct': self.is_correct,
            'score': self.score,
            'question': self.question.to_dict() if self.question else None
        }
