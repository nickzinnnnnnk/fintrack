from database.db import db
from datetime import datetime


class PiggyBank(db.Model):
    __tablename__ = 'piggy_banks'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    current_value = db.Column(db.Float, default=0.0)
    target_value = db.Column(db.Float, nullable=False)
    description = db.Column(db.Text, nullable=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    user = db.relationship('User', backref=db.backref('piggy_banks', lazy=True))

    @property
    def progress(self):
        if self.target_value > 0:
            return min((self.current_value / self.target_value) * 100, 100)
        return 0

    def __repr__(self):
        return f'<PiggyBank {self.name}>'
