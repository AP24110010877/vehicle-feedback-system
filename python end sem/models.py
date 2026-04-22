from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from datetime import datetime

db = SQLAlchemy()

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(150), unique=True, nullable=False) # Primary login
    username = db.Column(db.String(150), nullable=True) # Optional for owners
    password_hash = db.Column(db.String(150), nullable=False)
    role = db.Column(db.String(50), nullable=False) # 'admin' or 'owner'
    contact = db.Column(db.String(50), nullable=True) 

    vehicles = db.relationship('Vehicle', backref='owner', lazy=True)
    responses = db.relationship('Response', backref='author', lazy=True)
    
class Vehicle(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    registration_number = db.Column(db.String(50), unique=True, nullable=False)
    type = db.Column(db.String(50), nullable=False) # e.g. Bus, Car, Bike
    category = db.Column(db.String(50), nullable=False) # e.g. Private, Government
    owner_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=True)

    feedbacks = db.relationship('Feedback', backref='vehicle', lazy=True)

class Feedback(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    vehicle_id = db.Column(db.Integer, db.ForeignKey('vehicle.id'), nullable=False)
    
    submitter_name = db.Column(db.String(150), nullable=False)
    submitter_mobile = db.Column(db.String(20), nullable=False)
    
    issue_description = db.Column(db.Text, nullable=False)
    rating = db.Column(db.Integer, nullable=False)
    location = db.Column(db.String(150), nullable=False)
    date = db.Column(db.DateTime, default=datetime.utcnow)
    image_path = db.Column(db.String(200), nullable=True)
    status = db.Column(db.String(50), default='Open') # 'Open', 'Responded', 'Resolved', 'Under Investigation'

    responses = db.relationship('Response', backref='feedback', cascade='all, delete-orphan', lazy=True)

class Response(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    feedback_id = db.Column(db.Integer, db.ForeignKey('feedback.id'), nullable=False)
    owner_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    message = db.Column(db.Text, nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
