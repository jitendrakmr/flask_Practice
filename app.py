import os
from flask import Flask, render_template, request, redirect, url_for, jsonify
from flask_pymongo import PyMongo
from bson.objectid import ObjectId
from bson.errors import InvalidId
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
app.config['MONGO_URI'] = os.getenv('MONGO_URI', 'mongodb://localhost:27017/test_student_db')
app.secret_key = os.getenv('SECRET_KEY', 'change-me-in-production')
mongo = PyMongo(app)

@app.route('/')
def index():
    students = mongo.db.students.find()
    return render_template('index.html', students=students)

@app.route('/add', methods=['GET', 'POST'])
def add_student():
    if request.method == 'POST':
        mongo.db.students.insert_one({
            'name': request.form['name'],
            'email': request.form['email'],
            'course': request.form['course'],
        })
        return redirect(url_for('index'))
    return render_template('add_student.html')

@app.route('/update/<student_id>', methods=['GET', 'POST'])
def update_student(student_id):
    try:
        oid = ObjectId(student_id)
    except InvalidId:
        return 'Invalid student id', 400
    student = mongo.db.students.find_one({'_id': oid})
    if student is None:
        return 'Student not found', 404
    if request.method == 'POST':
        mongo.db.students.update_one({'_id': oid}, {'$set': {
            'name': request.form['name'],
            'email': request.form['email'],
            'course': request.form['course'],
        }})
        return redirect(url_for('index'))
    return render_template('update_student.html', student=student)

@app.route('/delete/<student_id>')
def delete_student(student_id):
    try:
        mongo.db.students.delete_one({'_id': ObjectId(student_id)})
    except InvalidId:
        return 'Invalid student id', 400
    return redirect(url_for('index'))

@app.route('/health')
def health():
    """Deployment gate: return 200 only when MongoDB answers a ping."""
    try:
        mongo.cx.admin.command('ping')
        return jsonify(status='healthy', database='connected'), 200
    except Exception:
        app.logger.exception('MongoDB health check failed')
        return jsonify(status='unhealthy', database='disconnected'), 503

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=False)
