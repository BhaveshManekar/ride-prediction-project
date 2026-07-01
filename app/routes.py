from email.message import EmailMessage
from email_validator import EmailNotValidError, validate_email
from flask import Blueprint, render_template, request, redirect, url_for, flash, session, current_app, jsonify
from werkzeug.security import generate_password_hash, check_password_hash
from app import mongo
import joblib
import pandas as pd
import random
import smtplib
from datetime import datetime, timedelta

main_routes = Blueprint('main_routes', __name__)
_model_cache = {'path': None, 'model': None, 'loaded': False}

ZONE_COORDINATES = {
    1: {'lat': 18.5204, 'lng': 73.8567, 'name': 'Pune City Center'},
    2: {'lat': 18.5330, 'lng': 73.8485, 'name': 'Koregaon Park'},
    3: {'lat': 18.6298, 'lng': 73.7997, 'name': 'Balewadi Tech Hub'},
    4: {'lat': 18.4386, 'lng': 73.8678, 'name': 'Kondhwa Residential'},
    5: {'lat': 19.0896, 'lng': 72.8656, 'name': 'Mumbai Central Business District'}
}

def get_db():
    return mongo.db

def current_user():
    user_id = session.get('user_id')
    if not user_id:
        return None
    try:
        return get_db().users.find_one({'username': session.get('username')})
    except Exception:
        return None

def user_is_admin(user=None):
    if user is None and 'is_admin' in session:
        return bool(session.get('is_admin'))
    user = user or current_user()
    return bool(user and (user.get('is_admin') or user.get('username') == 'admin'))

def load_forecast_model():
    model_path = current_app.config.get('MODEL_PATH')
    if _model_cache['path'] == model_path and _model_cache['loaded']:
        return _model_cache['model']
    try:
        _model_cache.update({'path': model_path, 'model': joblib.load(model_path), 'loaded': True})
    except Exception:
        _model_cache.update({'path': model_path, 'model': None, 'loaded': False})
    return _model_cache['model']

def clamp_number(value, minimum, maximum, fallback):
    try:
        number = int(value)
    except (TypeError, ValueError):
        return fallback
    return max(minimum, min(maximum, number))

def estimate_demand(zone, hour, day_of_week):
    weekday_factor = 1.18 if day_of_week < 5 else 1.06
    evening_peak = max(0, 8 - abs(hour - 18))
    morning_peak = max(0, 5 - abs(hour - 9))
    zone_factor = 7 + zone * 2.2
    return max(round((zone_factor + evening_peak * 1.7 + morning_peak * 1.1) * weekday_factor, 1), 0.0)

def fetch_user_logs(limit=None):
    try:
        query = get_db().forecast_logs.find({'username': session.get('username')}).sort('timestamp', -1)
        if limit:
            query = query.limit(limit)
        return list(query)
    except Exception:
        return []

def summarize_logs(logs):
    if not logs:
        return {
            'total': 0,
            'avg_demand': 0,
            'highest_surge': 0,
            'peak_zone': 'Zone 1',
            'most_used_zone': 'Zone 1',
            'latest': None
        }

    total = len(logs)
    avg_demand = round(sum(float(log.get('predicted_demand', 0) or 0) for log in logs) / total, 1)
    highest_surge = round(max(float(log.get('simulated_surge', 0) or 0) for log in logs), 2)
    zone_counts = {}
    for log in logs:
        zone_id = log.get('zone_id', 1)
        zone_counts[zone_id] = zone_counts.get(zone_id, 0) + 1
    most_used_zone = max(zone_counts, key=zone_counts.get)
    peak_log = max(logs, key=lambda item: float(item.get('predicted_demand', 0) or 0))

    return {
        'total': total,
        'avg_demand': avg_demand,
        'highest_surge': highest_surge,
        'peak_zone': f"Zone {peak_log.get('zone_id', 1)}",
        'most_used_zone': f"Zone {most_used_zone}",
        'latest': logs[0]
    }

def require_login():
    if 'user_id' not in session:
        return redirect(url_for('main_routes.auth'))
    return None

@main_routes.route('/', methods=['GET', 'POST'])
def auth():
    if request.method == 'GET':
        active_tab = request.args.get('tab', 'login')
        return render_template('login.html', active_tab=active_tab)

    action = request.form.get('action')
    tab = request.form.get('tab', 'login')
    username = request.form.get('username', '').strip()
    email = request.form.get('email', '').strip().lower()
    password = request.form.get('password', '')
    confirm_password = request.form.get('confirm_password', '')
    otp = request.form.get('otp', '').strip()

    db_users = get_db().users

    def redirect_tab(name):
        return redirect(url_for('main_routes.auth', tab=name))

    def send_otp_email(to_address: str, otp_code: str) -> bool:
        mail_server = current_app.config.get('MAIL_SERVER', 'smtp.gmail.com')
        mail_port = int(current_app.config.get('MAIL_PORT', 587))
        mail_username = current_app.config.get('MAIL_USERNAME')
        mail_password = current_app.config.get('MAIL_PASSWORD')
        mail_use_tls = current_app.config.get('MAIL_USE_TLS', True)

        if not mail_username or not mail_password:
            return False

        message = EmailMessage()
        message['Subject'] = 'Your SmartRide OTP Code'
        message['From'] = mail_username
        message['To'] = to_address
        message.set_content(
            f"Your SmartRide OTP is {otp_code}. It expires in 10 minutes.\n\n" \
            "If you did not request this, please ignore this message."
        )

        try:
            with smtplib.SMTP(mail_server, mail_port, timeout=10) as smtp:
                if mail_use_tls:
                    smtp.starttls()
                smtp.login(mail_username, mail_password)
                smtp.send_message(message)
            return True
        except Exception:
            return False

    if action == 'login':
        if not username or not password:
            flash('Username and password are required.', 'error')
            return redirect_tab('login')

        user = db_users.find_one({'$or': [{'username': username}, {'email': username}]})
        if user and check_password_hash(user['password'], password):
            session['user_id'] = str(user['_id'])
            session['username'] = user['username']
            session['is_admin'] = user_is_admin(user)
            flash('Successfully logged in!', 'success')
            return redirect(url_for('main_routes.dashboard'))

        flash('Invalid username or password.', 'error')
        return redirect_tab('login')

    if action == 'register':
        if not email or not username or not password or not confirm_password:
            flash('All fields are required for registration.', 'error')
            return redirect_tab('register')

        try:
            valid = validate_email(email)
            email = valid.email.lower()
        except EmailNotValidError:
            flash('Enter a valid email address.', 'error')
            return redirect_tab('register')

        if len(password) < 6:
            flash('Password must be at least 6 characters long.', 'error')
            return redirect_tab('register')

        if password != confirm_password:
            flash('Passwords do not match.', 'error')
            return redirect_tab('register')

        existing_user = db_users.find_one({'$or': [{'username': username}, {'email': email}]})
        if existing_user:
            flash('This username or email is already registered.', 'error')
            return redirect_tab('register')

        db_users.insert_one({
            'email': email,
            'username': username,
            'password': generate_password_hash(password),
            'is_admin': False,
            'created_at': datetime.utcnow()
        })

        session['user_id'] = str(db_users.find_one({'email': email})['_id'])
        session['username'] = username
        session['is_admin'] = False
        flash('Your account was created and you are now logged in.', 'success')
        return redirect(url_for('main_routes.dashboard'))

    if action == 'forgot_password':
        if not email:
            flash('Email is required to request an OTP.', 'error')
            return redirect_tab('forgot')

        try:
            valid = validate_email(email)
            email = valid.email.lower()
        except EmailNotValidError:
            flash('Enter a valid email address.', 'error')
            return redirect_tab('forgot')

        user = db_users.find_one({'email': email})
        if not user:
            flash('If that email exists, an OTP has been sent.', 'success')
            return redirect_tab('forgot')

        if otp:
            saved_otp = user.get('password_reset_otp')
            expires = user.get('otp_expires')
            if saved_otp == otp and expires and expires > datetime.utcnow():
                session['user_id'] = str(user['_id'])
                session['username'] = user['username']
                session['is_admin'] = user_is_admin(user)
                db_users.update_one({'_id': user['_id']}, {'$unset': {'password_reset_otp': '', 'otp_expires': ''}})
                flash('OTP verified. You are now logged in.', 'success')
                return redirect(url_for('main_routes.dashboard'))

            flash('Invalid or expired OTP. Request a new code if needed.', 'error')
            return redirect_tab('forgot')

        otp_code = f"{random.randint(100000, 999999)}"
        expires_at = datetime.utcnow() + timedelta(minutes=10)
        db_users.update_one({'_id': user['_id']}, {'$set': {'password_reset_otp': otp_code, 'otp_expires': expires_at}})

        if send_otp_email(email, otp_code):
            flash('OTP has been sent to your email address.', 'success')
        else:
            flash('Unable to send OTP email. Check SMTP settings in your environment.', 'error')
        return redirect_tab('forgot')

    return redirect(url_for('main_routes.auth'))

@main_routes.route('/dashboard')
def dashboard():
    login_redirect = require_login()
    if login_redirect:
        return login_redirect
    logs = fetch_user_logs(limit=6)
    summary = summarize_logs(logs)
    return render_template(
        'dashboard.html',
        username=session.get('username'),
        is_admin=session.get('is_admin'),
        recent_logs=logs,
        summary=summary
    )

@main_routes.route('/predict')
def predict():
    if 'user_id' not in session:
        return jsonify(status='error', message='Login required'), 401

    zone = clamp_number(request.args.get('zone'), 1, 5, 1)
    hour = clamp_number(request.args.get('hour'), 0, 23, 12)
    minute = clamp_number(request.args.get('minute'), 0, 59, 0)
    period = request.args.get('period', '').upper()
    if period in ('AM', 'PM'):
        if period == 'PM' and hour < 12:
            hour += 12
        if period == 'AM' and hour == 12:
            hour = 0

    date_value = request.args.get('date')
    day_of_week = clamp_number(request.args.get('day_of_week'), 0, 6, datetime.utcnow().weekday())
    if date_value:
        try:
            day_of_week = datetime.strptime(date_value, '%Y-%m-%d').weekday()
        except ValueError:
            return jsonify(status='error', message='Select a valid date.'), 400

    zone_info = ZONE_COORDINATES[zone]
    feature_names = [
        'pickup_latitude',
        'pickup_longitude',
        'dropoff_latitude',
        'dropoff_longitude',
        'hour',
        'day_of_week',
        'zone'
    ]
    features = pd.DataFrame([[
        zone_info['lat'],
        zone_info['lng'],
        zone_info['lat'],
        zone_info['lng'],
        hour,
        day_of_week,
        zone
    ]], columns=feature_names)

    load_forecast_model()
    predicted_demand = estimate_demand(zone, hour, day_of_week)
    surge_multiplier = round(1.0 + min(max((predicted_demand / 28.0), 0.0), 1.25), 2)
    weather_conditions = ['Clear', 'Cloudy', 'Rain', 'Stormy', 'Windy']
    weather_index = (zone + hour + day_of_week) % len(weather_conditions)
    weather_condition = weather_conditions[weather_index]
    temp_c = 20 + ((hour + zone * 2 + day_of_week * 3) % 15)

    try:
        get_db().forecast_logs.insert_one({
            'username': session.get('username'),
            'timestamp': datetime.utcnow(),
            'zone_id': zone,
            'hour': hour,
            'day_of_week': day_of_week,
            'weather_condition': weather_condition,
            'predicted_demand': predicted_demand,
            'simulated_surge': surge_multiplier
        })
    except Exception:
        pass

    return jsonify(
        status='success',
        predicted_rides=predicted_demand,
        predicted_demand=predicted_demand,
        surge_multiplier=surge_multiplier,
        model_loaded=_model_cache['loaded'],
        zone_name=zone_info['name'],
        weather={'condition': weather_condition, 'temp_c': temp_c, 'temp_f': round(temp_c * 9 / 5 + 32)},
        inputs={'zone': zone, 'hour': hour, 'minute': minute, 'day_of_week': day_of_week}
    )

@main_routes.route('/history')
def history():
    login_redirect = require_login()
    if login_redirect:
        return login_redirect
    logs = fetch_user_logs()
    return render_template('history.html', logs=logs)

@main_routes.route('/analytics')
def analytics():
    login_redirect = require_login()
    if login_redirect:
        return login_redirect
    logs = fetch_user_logs()
    summary = summarize_logs(logs)
    zone_metrics = []
    for zone_id, zone_info in ZONE_COORDINATES.items():
        zone_logs = [log for log in logs if log.get('zone_id') == zone_id]
        zone_metrics.append({
            'id': zone_id,
            'name': zone_info['name'],
            'count': len(zone_logs),
            'avg_demand': round(sum(float(log.get('predicted_demand', 0) or 0) for log in zone_logs) / len(zone_logs), 1) if zone_logs else 0,
            'max_surge': round(max((float(log.get('simulated_surge', 0) or 0) for log in zone_logs), default=0), 2)
        })
    return render_template('analytics.html', logs=logs[:12], summary=summary, zone_metrics=zone_metrics)

@main_routes.route('/reports')
def reports():
    login_redirect = require_login()
    if login_redirect:
        return login_redirect
    logs = fetch_user_logs()
    summary = summarize_logs(logs)
    return render_template('reports.html', logs=logs, summary=summary)

@main_routes.route('/ai-insights')
def ai_insights():
    login_redirect = require_login()
    if login_redirect:
        return login_redirect
    logs = fetch_user_logs()
    summary = summarize_logs(logs)
    insights = [
        {
            'level': 'high',
            'label': 'High Priority',
            'title': 'Balance supply around peak demand',
            'body': f"{summary['peak_zone']} is currently your strongest demand signal. Watch driver coverage before evening peaks."
        },
        {
            'level': 'medium',
            'label': 'Opportunity',
            'title': 'Compare surge with driver allocation',
            'body': f"Highest observed surge is {summary['highest_surge']}x. Use the fleet panel when repeated surge appears in the same zone."
        },
        {
            'level': 'low',
            'label': 'Stable Signal',
            'title': 'Forecast usage is building',
            'body': f"{summary['total']} forecasts are available for analysis. More logs will improve trend confidence."
        }
    ]
    return render_template('ai_insights.html', insights=insights, summary=summary)

@main_routes.route('/profile')
def profile():
    login_redirect = require_login()
    if login_redirect:
        return login_redirect
    logs = fetch_user_logs()
    summary = summarize_logs(logs)
    user = current_user() or {}
    return render_template('profile.html', user=user, summary=summary, username=session.get('username'))

@main_routes.route('/profile/settings')
def profile_settings():
    login_redirect = require_login()
    if login_redirect:
        return login_redirect
    user = current_user() or {}
    return render_template('profile_settings.html', user=user, username=session.get('username'))

@main_routes.route('/profile/statistics')
def profile_statistics():
    login_redirect = require_login()
    if login_redirect:
        return login_redirect
    logs = fetch_user_logs()
    summary = summarize_logs(logs)
    return render_template('profile_statistics.html', logs=logs[:10], summary=summary)

@main_routes.route('/admin')
def admin():
    if 'user_id' not in session:
        return redirect(url_for('main_routes.auth'))
    if not user_is_admin():
        flash('Admin access is restricted to fleet managers.', 'error')
        return redirect(url_for('main_routes.dashboard'))
    allocations = list(get_db().driver_allocations.find().sort('timestamp', -1))
    return render_template('admin.html', allocations=allocations)

@main_routes.route('/admin/allocate', methods=['POST'])
def allocate():
    if 'user_id' not in session:
        return redirect(url_for('main_routes.auth'))
    if not user_is_admin():
        flash('Admin access is restricted to fleet managers.', 'error')
        return redirect(url_for('main_routes.dashboard'))

    zone_id = clamp_number(request.form.get('zone_id'), 1, 5, 1)
    drivers_count = clamp_number(request.form.get('drivers_count'), 1, 100, 1)
    get_db().driver_allocations.insert_one({
        'zone_id': zone_id,
        'drivers_count': drivers_count,
        'timestamp': datetime.utcnow(),
        'created_by': session.get('username')
    })
    flash('Driver allocation recorded.', 'success')
    return redirect(url_for('main_routes.admin'))

@main_routes.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out.', 'success')
    return redirect(url_for('main_routes.auth'))
