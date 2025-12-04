from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

class Student(db.Model):
    __tablename__ = 'students'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), nullable=False)
    exam_id = db.Column(db.String(20), nullable=False)
    exam_name = db.Column(db.String(100), nullable=False)
    grade = db.Column(db.String(20), nullable=False)        # 年级（如：高一）
    total_score = db.Column(db.Float)                       # 总成绩（由Excel提供）
    rank_in_grade = db.Column(db.Integer)                   # 年级排名（由Excel提供）

    # 9科成绩
    chinese = db.Column(db.Float)
    math = db.Column(db.Float)
    english = db.Column(db.Float)
    physics = db.Column(db.Float)
    chemistry = db.Column(db.Float)
    biology = db.Column(db.Float)
    history = db.Column(db.Float)
    politics = db.Column(db.Float)
    geography = db.Column(db.Float)

    __table_args__ = (db.UniqueConstraint('exam_id', 'exam_name', name='uq_exam_student'),)

    def to_dict(self):
        return {
            'name': self.name,
            'exam_id': self.exam_id,
            'exam_name': self.exam_name,
            'grade': self.grade,
            'total_score': self.total_score,
            'rank_in_grade': self.rank_in_grade,
            'chinese': self.chinese,
            'math': self.math,
            'english': self.english,
            'physics': self.physics,
            'chemistry': self.chemistry,
            'biology': self.biology,
            'history': self.history,
            'politics': self.politics,
            'geography': self.geography,
        }