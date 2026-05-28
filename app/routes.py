from flask import render_template, request, redirect, url_for, flash
from app import app, db
from app.models import Ride, User

@app.route('/')
def index():
    return render_template('dashboard.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        return redirect(url_for('index'))
    return render_template('login.html')

@app.route('/history')
def history():
    rides = Ride.query.all()
    return render_template('history.html', rides=rides)

@app.route('/admin')
def admin():
    return render_template('admin.html')
