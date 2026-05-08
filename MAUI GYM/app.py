"""
MAUI'S Fitness GYM - Main Flask Application
"""
from flask import Flask, render_template, request, jsonify, redirect, url_for, session, flash
from functools import wraps
from config import Config
from models import (
    init_db, get_db_connection,
    # Members
    get_all_members, get_member_by_id, create_member, update_member, delete_member,
    # Attendance
    check_in_member, check_out_member, get_todays_attendance, get_attendance_history,
    get_member_checked_in_status,
    # Subscriptions
    get_all_plans, get_plan_by_id, create_plan, update_plan,
    assign_subscription, get_member_subscriptions, get_expiring_subscriptions,
    # Payments
    create_payment, get_all_payments, get_revenue_summary,
    # Dashboard
    get_dashboard_stats,
    # Auth
    get_user_by_username, verify_password, update_last_login
)
from datetime import datetime, date

app = Flask(__name__)
app.config.from_object(Config)


# =====================================================
# AUTHENTICATION DECORATOR
# =====================================================

def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function


# =====================================================
# AUTH ROUTES
# =====================================================

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        user = get_user_by_username(username)
        if user and verify_password(user['password_hash'], password):
            session['user_id'] = user['id']
            session['username'] = user['username']
            session['full_name'] = user['full_name']
            session['role'] = user['role']
            update_last_login(user['id'])
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid username or password', 'error')
    
    return render_template('login.html')


@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))


# =====================================================
# MAIN PAGES
# =====================================================

@app.route('/')
@login_required
def dashboard():
    stats = get_dashboard_stats()
    todays_attendance = get_todays_attendance()[:5]  # Last 5
    expiring = get_expiring_subscriptions(7)[:5]  # Next 5 expiring
    return render_template('dashboard.html', stats=stats, 
                         todays_attendance=todays_attendance,
                         expiring_subscriptions=expiring)


@app.route('/members')
@login_required
def members():
    search = request.args.get('search', '')
    status = request.args.get('status', '')
    members_list = get_all_members(search=search, status=status if status else None)
    plans = get_all_plans()
    return render_template('members.html', members=members_list, plans=plans,
                         search=search, status=status)


@app.route('/attendance')
@login_required
def attendance():
    todays = get_todays_attendance()
    members_list = get_all_members(status='Active')
    
    # Add checked-in status to each member
    for member in members_list:
        member['is_checked_in'] = get_member_checked_in_status(member['id'])
    
    return render_template('attendance.html', todays_attendance=todays, 
                         members=members_list)


@app.route('/subscriptions')
@login_required
def subscriptions():
    plans = get_all_plans()
    expiring = get_expiring_subscriptions(14)  # Next 14 days
    return render_template('subscriptions.html', plans=plans, 
                         expiring_subscriptions=expiring)


@app.route('/payments')
@login_required
def payments():
    start_date = request.args.get('start_date', '')
    end_date = request.args.get('end_date', '')
    
    payments_list = get_all_payments(
        start_date=start_date if start_date else None,
        end_date=end_date if end_date else None
    )
    revenue = get_revenue_summary(
        start_date=start_date if start_date else None,
        end_date=end_date if end_date else None
    )
    members_list = get_all_members(status='Active')
    plans = get_all_plans()
    
    return render_template('payments.html', payments=payments_list, 
                         revenue=revenue, members=members_list, plans=plans,
                         start_date=start_date, end_date=end_date)


@app.route('/reports')
@login_required
def reports():
    stats = get_dashboard_stats()
    return render_template('reports.html', stats=stats)


# =====================================================
# API ENDPOINTS - MEMBERS
# =====================================================

@app.route('/api/members', methods=['POST'])
@login_required
def api_create_member():
    data = request.get_json()
    member_id = create_member(data)
    
    if member_id:
        # If subscription plan is included, assign it
        if data.get('plan_id'):
            subscription_id = assign_subscription(member_id, data['plan_id'])
            if subscription_id and data.get('amount'):
                create_payment({
                    'member_id': member_id,
                    'subscription_id': subscription_id,
                    'amount': data['amount'],
                    'payment_method': data.get('payment_method', 'Cash'),
                    'notes': 'Initial subscription payment'
                })
        
        return jsonify({'success': True, 'id': member_id})
    return jsonify({'success': False, 'error': 'Failed to create member'}), 400


@app.route('/api/members/<int:member_id>', methods=['GET'])
@login_required
def api_get_member(member_id):
    member = get_member_by_id(member_id)
    if member:
        # Convert date objects to strings
        if member.get('date_of_birth'):
            member['date_of_birth'] = member['date_of_birth'].strftime('%Y-%m-%d')
        if member.get('start_date'):
            member['start_date'] = member['start_date'].strftime('%Y-%m-%d')
        if member.get('end_date'):
            member['end_date'] = member['end_date'].strftime('%Y-%m-%d')
        return jsonify(member)
    return jsonify({'error': 'Member not found'}), 404


@app.route('/api/members/<int:member_id>', methods=['PUT'])
@login_required
def api_update_member(member_id):
    data = request.get_json()
    if update_member(member_id, data):
        return jsonify({'success': True})
    return jsonify({'success': False, 'error': 'Failed to update member'}), 400


@app.route('/api/members/<int:member_id>', methods=['DELETE'])
@login_required
def api_delete_member(member_id):
    if delete_member(member_id):
        return jsonify({'success': True})
    return jsonify({'success': False, 'error': 'Failed to delete member'}), 400


# =====================================================
# API ENDPOINTS - ATTENDANCE
# =====================================================

@app.route('/api/attendance/checkin', methods=['POST'])
@login_required
def api_checkin():
    data = request.get_json()
    member_id = data.get('member_id')
    
    result = check_in_member(member_id, data.get('notes'))
    
    if result == "already_checked_in":
        return jsonify({'success': False, 'error': 'Member is already checked in'}), 400
    elif result:
        return jsonify({'success': True, 'id': result})
    return jsonify({'success': False, 'error': 'Failed to check in'}), 400


@app.route('/api/attendance/checkout', methods=['POST'])
@login_required
def api_checkout():
    data = request.get_json()
    member_id = data.get('member_id')
    
    if check_out_member(member_id):
        return jsonify({'success': True})
    return jsonify({'success': False, 'error': 'Failed to check out or not checked in'}), 400


@app.route('/api/attendance/history')
@login_required
def api_attendance_history():
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    member_id = request.args.get('member_id')
    
    records = get_attendance_history(start_date, end_date, member_id)
    
    # Convert datetime objects
    for record in records:
        if record.get('check_in'):
            record['check_in'] = record['check_in'].strftime('%Y-%m-%d %H:%M:%S')
        if record.get('check_out'):
            record['check_out'] = record['check_out'].strftime('%Y-%m-%d %H:%M:%S')
    
    return jsonify(records)


# =====================================================
# API ENDPOINTS - SUBSCRIPTIONS
# =====================================================

@app.route('/api/plans', methods=['GET'])
@login_required
def api_get_plans():
    plans = get_all_plans()
    return jsonify(plans)


@app.route('/api/plans', methods=['POST'])
@login_required
def api_create_plan():
    data = request.get_json()
    plan_id = create_plan(data)
    if plan_id:
        return jsonify({'success': True, 'id': plan_id})
    return jsonify({'success': False, 'error': 'Failed to create plan'}), 400


@app.route('/api/plans/<int:plan_id>', methods=['PUT'])
@login_required
def api_update_plan(plan_id):
    data = request.get_json()
    if update_plan(plan_id, data):
        return jsonify({'success': True})
    return jsonify({'success': False, 'error': 'Failed to update plan'}), 400


@app.route('/api/subscriptions/assign', methods=['POST'])
@login_required
def api_assign_subscription():
    data = request.get_json()
    subscription_id = assign_subscription(
        data['member_id'], 
        data['plan_id'],
        data.get('start_date')
    )
    
    if subscription_id:
        # Create payment if amount provided
        if data.get('amount'):
            create_payment({
                'member_id': data['member_id'],
                'subscription_id': subscription_id,
                'amount': data['amount'],
                'payment_method': data.get('payment_method', 'Cash'),
                'reference_number': data.get('reference_number'),
                'notes': data.get('notes')
            })
        return jsonify({'success': True, 'id': subscription_id})
    return jsonify({'success': False, 'error': 'Failed to assign subscription'}), 400


@app.route('/api/members/<int:member_id>/subscriptions')
@login_required
def api_member_subscriptions(member_id):
    subscriptions = get_member_subscriptions(member_id)
    for sub in subscriptions:
        if sub.get('start_date'):
            sub['start_date'] = sub['start_date'].strftime('%Y-%m-%d')
        if sub.get('end_date'):
            sub['end_date'] = sub['end_date'].strftime('%Y-%m-%d')
    return jsonify(subscriptions)


# =====================================================
# API ENDPOINTS - PAYMENTS
# =====================================================

@app.route('/api/payments', methods=['POST'])
@login_required
def api_create_payment():
    data = request.get_json()
    payment_id = create_payment(data)
    if payment_id:
        return jsonify({'success': True, 'id': payment_id})
    return jsonify({'success': False, 'error': 'Failed to create payment'}), 400


@app.route('/api/payments/revenue')
@login_required
def api_revenue():
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    revenue = get_revenue_summary(start_date, end_date)
    return jsonify(revenue)


# =====================================================
# ERROR HANDLERS
# =====================================================

@app.errorhandler(404)
def not_found(e):
    return render_template('404.html'), 404


@app.errorhandler(500)
def server_error(e):
    return render_template('500.html'), 500


# =====================================================
# TEMPLATE FILTERS
# =====================================================

@app.template_filter('currency')
def currency_filter(value):
    """Format a value as Philippine Peso"""
    if value is None:
        return '₱0.00'
    return f'₱{value:,.2f}'


@app.template_filter('datetime')
def datetime_filter(value, format='%b %d, %Y %I:%M %p'):
    """Format a datetime"""
    if value is None:
        return ''
    if isinstance(value, str):
        value = datetime.strptime(value, '%Y-%m-%d %H:%M:%S')
    return value.strftime(format)


@app.template_filter('date')
def date_filter(value, format='%b %d, %Y'):
    """Format a date"""
    if value is None:
        return ''
    if isinstance(value, str):
        value = datetime.strptime(value, '%Y-%m-%d').date()
    return value.strftime(format)


# =====================================================
# RUN APPLICATION
# =====================================================

if __name__ == '__main__':
    print(f"\n{'='*50}")
    print(f"  {Config.APP_NAME}")
    print(f"{'='*50}")
    print(f"  Starting server at http://localhost:5000")
    print(f"  Database: {Config.MYSQL_DATABASE}@{Config.MYSQL_HOST}")
    print(f"{'='*50}\n")
    
    # Initialize database
    init_db()
    
    app.run(debug=True, host='0.0.0.0', port=5000)
