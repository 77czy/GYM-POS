"""
Database models and helper functions for MAUI'S Fitness GYM
"""
import mysql.connector
from mysql.connector import Error
from config import Config
from datetime import datetime, date, timedelta
from werkzeug.security import generate_password_hash, check_password_hash


def get_db_connection():
    """Create and return a database connection"""
    try:
        connection = mysql.connector.connect(
            host=Config.MYSQL_HOST,
            user=Config.MYSQL_USER,
            password=Config.MYSQL_PASSWORD,
            database=Config.MYSQL_DATABASE,
            port=Config.MYSQL_PORT
        )
        return connection
    except Error as e:
        print(f"Error connecting to MySQL: {e}")
        return None


def init_db():
    """Initialize database connection and check if tables exist"""
    try:
        # First connect without database to create it if needed
        connection = mysql.connector.connect(
            host=Config.MYSQL_HOST,
            user=Config.MYSQL_USER,
            password=Config.MYSQL_PASSWORD,
            port=Config.MYSQL_PORT
        )
        cursor = connection.cursor()
        cursor.execute(f"CREATE DATABASE IF NOT EXISTS {Config.MYSQL_DATABASE}")
        cursor.close()
        connection.close()
        return True
    except Error as e:
        print(f"Error initializing database: {e}")
        return False


# =====================================================
# MEMBER OPERATIONS
# =====================================================

def get_all_members(search=None, status=None):
    """Get all members with optional search and filter"""
    conn = get_db_connection()
    if not conn:
        return []
    
    cursor = conn.cursor(dictionary=True)
    query = """
        SELECT m.*, 
               ms.end_date as subscription_end,
               sp.name as plan_name
        FROM members m
        LEFT JOIN member_subscriptions ms ON m.id = ms.member_id AND ms.status = 'Active'
        LEFT JOIN subscription_plans sp ON ms.plan_id = sp.id
        WHERE 1=1
    """
    params = []
    
    if search:
        query += " AND (m.first_name LIKE %s OR m.last_name LIKE %s OR m.email LIKE %s)"
        search_param = f"%{search}%"
        params.extend([search_param, search_param, search_param])
    
    if status:
        query += " AND m.status = %s"
        params.append(status)
    
    query += " ORDER BY m.created_at DESC"
    
    cursor.execute(query, params)
    members = cursor.fetchall()
    cursor.close()
    conn.close()
    return members


def get_member_by_id(member_id):
    """Get a single member by ID"""
    conn = get_db_connection()
    if not conn:
        return None
    
    cursor = conn.cursor(dictionary=True)
    cursor.execute("""
        SELECT m.*, 
               ms.id as subscription_id,
               ms.start_date,
               ms.end_date,
               ms.status as subscription_status,
               sp.name as plan_name,
               sp.price as plan_price
        FROM members m
        LEFT JOIN member_subscriptions ms ON m.id = ms.member_id AND ms.status = 'Active'
        LEFT JOIN subscription_plans sp ON ms.plan_id = sp.id
        WHERE m.id = %s
    """, (member_id,))
    member = cursor.fetchone()
    cursor.close()
    conn.close()
    return member


def create_member(data):
    """Create a new member"""
    conn = get_db_connection()
    if not conn:
        return None
    
    cursor = conn.cursor()
    query = """
        INSERT INTO members (first_name, last_name, email, phone, address, 
                           date_of_birth, gender, emergency_contact, emergency_phone, notes)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
    """
    values = (
        data.get('first_name'),
        data.get('last_name'),
        data.get('email'),
        data.get('phone'),
        data.get('address'),
        data.get('date_of_birth') or None,
        data.get('gender'),
        data.get('emergency_contact'),
        data.get('emergency_phone'),
        data.get('notes')
    )
    
    try:
        cursor.execute(query, values)
        conn.commit()
        member_id = cursor.lastrowid
        cursor.close()
        conn.close()
        return member_id
    except Error as e:
        print(f"Error creating member: {e}")
        cursor.close()
        conn.close()
        return None


def update_member(member_id, data):
    """Update an existing member"""
    conn = get_db_connection()
    if not conn:
        return False
    
    cursor = conn.cursor()
    query = """
        UPDATE members SET
            first_name = %s,
            last_name = %s,
            email = %s,
            phone = %s,
            address = %s,
            date_of_birth = %s,
            gender = %s,
            emergency_contact = %s,
            emergency_phone = %s,
            status = %s,
            notes = %s
        WHERE id = %s
    """
    values = (
        data.get('first_name'),
        data.get('last_name'),
        data.get('email'),
        data.get('phone'),
        data.get('address'),
        data.get('date_of_birth') or None,
        data.get('gender'),
        data.get('emergency_contact'),
        data.get('emergency_phone'),
        data.get('status', 'Active'),
        data.get('notes'),
        member_id
    )
    
    try:
        cursor.execute(query, values)
        conn.commit()
        cursor.close()
        conn.close()
        return True
    except Error as e:
        print(f"Error updating member: {e}")
        cursor.close()
        conn.close()
        return False


def delete_member(member_id):
    """Delete a member"""
    conn = get_db_connection()
    if not conn:
        return False
    
    cursor = conn.cursor()
    try:
        cursor.execute("DELETE FROM members WHERE id = %s", (member_id,))
        conn.commit()
        cursor.close()
        conn.close()
        return True
    except Error as e:
        print(f"Error deleting member: {e}")
        cursor.close()
        conn.close()
        return False


# =====================================================
# ATTENDANCE OPERATIONS
# =====================================================

def check_in_member(member_id, notes=None):
    """Check in a member"""
    conn = get_db_connection()
    if not conn:
        return None
    
    cursor = conn.cursor()
    
    # Check if member is already checked in today
    cursor.execute("""
        SELECT id FROM attendance 
        WHERE member_id = %s AND DATE(check_in) = CURDATE() AND check_out IS NULL
    """, (member_id,))
    
    if cursor.fetchone():
        cursor.close()
        conn.close()
        return "already_checked_in"
    
    try:
        cursor.execute("""
            INSERT INTO attendance (member_id, check_in, notes)
            VALUES (%s, NOW(), %s)
        """, (member_id, notes))
        conn.commit()
        attendance_id = cursor.lastrowid
        cursor.close()
        conn.close()
        return attendance_id
    except Error as e:
        print(f"Error checking in: {e}")
        cursor.close()
        conn.close()
        return None


def check_out_member(member_id):
    """Check out a member"""
    conn = get_db_connection()
    if not conn:
        return False
    
    cursor = conn.cursor()
    try:
        cursor.execute("""
            UPDATE attendance 
            SET check_out = NOW()
            WHERE member_id = %s AND DATE(check_in) = CURDATE() AND check_out IS NULL
        """, (member_id,))
        conn.commit()
        affected = cursor.rowcount
        cursor.close()
        conn.close()
        return affected > 0
    except Error as e:
        print(f"Error checking out: {e}")
        cursor.close()
        conn.close()
        return False


def get_todays_attendance():
    """Get today's attendance records"""
    conn = get_db_connection()
    if not conn:
        return []
    
    cursor = conn.cursor(dictionary=True)
    cursor.execute("""
        SELECT a.*, m.first_name, m.last_name, m.phone
        FROM attendance a
        JOIN members m ON a.member_id = m.id
        WHERE DATE(a.check_in) = CURDATE()
        ORDER BY a.check_in DESC
    """)
    records = cursor.fetchall()
    cursor.close()
    conn.close()
    return records


def get_attendance_history(start_date=None, end_date=None, member_id=None):
    """Get attendance history with filters"""
    conn = get_db_connection()
    if not conn:
        return []
    
    cursor = conn.cursor(dictionary=True)
    query = """
        SELECT a.*, m.first_name, m.last_name
        FROM attendance a
        JOIN members m ON a.member_id = m.id
        WHERE 1=1
    """
    params = []
    
    if start_date:
        query += " AND DATE(a.check_in) >= %s"
        params.append(start_date)
    
    if end_date:
        query += " AND DATE(a.check_in) <= %s"
        params.append(end_date)
    
    if member_id:
        query += " AND a.member_id = %s"
        params.append(member_id)
    
    query += " ORDER BY a.check_in DESC LIMIT 100"
    
    cursor.execute(query, params)
    records = cursor.fetchall()
    cursor.close()
    conn.close()
    return records


def get_member_checked_in_status(member_id):
    """Check if a member is currently checked in"""
    conn = get_db_connection()
    if not conn:
        return False
    
    cursor = conn.cursor()
    cursor.execute("""
        SELECT id FROM attendance 
        WHERE member_id = %s AND DATE(check_in) = CURDATE() AND check_out IS NULL
    """, (member_id,))
    result = cursor.fetchone()
    cursor.close()
    conn.close()
    return result is not None


# =====================================================
# SUBSCRIPTION OPERATIONS
# =====================================================

def get_all_plans():
    """Get all subscription plans"""
    conn = get_db_connection()
    if not conn:
        return []
    
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM subscription_plans WHERE is_active = TRUE ORDER BY duration_days")
    plans = cursor.fetchall()
    cursor.close()
    conn.close()
    return plans


def get_plan_by_id(plan_id):
    """Get a subscription plan by ID"""
    conn = get_db_connection()
    if not conn:
        return None
    
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM subscription_plans WHERE id = %s", (plan_id,))
    plan = cursor.fetchone()
    cursor.close()
    conn.close()
    return plan


def create_plan(data):
    """Create a new subscription plan"""
    conn = get_db_connection()
    if not conn:
        return None
    
    cursor = conn.cursor()
    try:
        cursor.execute("""
            INSERT INTO subscription_plans (name, description, duration_days, price)
            VALUES (%s, %s, %s, %s)
        """, (data['name'], data.get('description'), data['duration_days'], data['price']))
        conn.commit()
        plan_id = cursor.lastrowid
        cursor.close()
        conn.close()
        return plan_id
    except Error as e:
        print(f"Error creating plan: {e}")
        cursor.close()
        conn.close()
        return None


def update_plan(plan_id, data):
    """Update a subscription plan"""
    conn = get_db_connection()
    if not conn:
        return False
    
    cursor = conn.cursor()
    try:
        cursor.execute("""
            UPDATE subscription_plans SET
                name = %s,
                description = %s,
                duration_days = %s,
                price = %s,
                is_active = %s
            WHERE id = %s
        """, (data['name'], data.get('description'), data['duration_days'], 
              data['price'], data.get('is_active', True), plan_id))
        conn.commit()
        cursor.close()
        conn.close()
        return True
    except Error as e:
        print(f"Error updating plan: {e}")
        cursor.close()
        conn.close()
        return False


def assign_subscription(member_id, plan_id, start_date=None):
    """Assign a subscription to a member"""
    conn = get_db_connection()
    if not conn:
        return None
    
    plan = get_plan_by_id(plan_id)
    if not plan:
        return None
    
    if not start_date:
        start_date = date.today()
    elif isinstance(start_date, str):
        start_date = datetime.strptime(start_date, '%Y-%m-%d').date()
    
    end_date = start_date + timedelta(days=plan['duration_days'])
    
    cursor = conn.cursor()
    
    # Expire any existing active subscription
    cursor.execute("""
        UPDATE member_subscriptions 
        SET status = 'Expired' 
        WHERE member_id = %s AND status = 'Active'
    """, (member_id,))
    
    try:
        cursor.execute("""
            INSERT INTO member_subscriptions (member_id, plan_id, start_date, end_date, status)
            VALUES (%s, %s, %s, %s, 'Active')
        """, (member_id, plan_id, start_date, end_date))
        conn.commit()
        subscription_id = cursor.lastrowid
        cursor.close()
        conn.close()
        return subscription_id
    except Error as e:
        print(f"Error assigning subscription: {e}")
        cursor.close()
        conn.close()
        return None


def get_member_subscriptions(member_id):
    """Get all subscriptions for a member"""
    conn = get_db_connection()
    if not conn:
        return []
    
    cursor = conn.cursor(dictionary=True)
    cursor.execute("""
        SELECT ms.*, sp.name as plan_name, sp.price
        FROM member_subscriptions ms
        JOIN subscription_plans sp ON ms.plan_id = sp.id
        WHERE ms.member_id = %s
        ORDER BY ms.start_date DESC
    """, (member_id,))
    subscriptions = cursor.fetchall()
    cursor.close()
    conn.close()
    return subscriptions


def get_expiring_subscriptions(days=7):
    """Get subscriptions expiring within given days"""
    conn = get_db_connection()
    if not conn:
        return []
    
    cursor = conn.cursor(dictionary=True)
    cursor.execute("""
        SELECT ms.*, m.first_name, m.last_name, m.phone, sp.name as plan_name
        FROM member_subscriptions ms
        JOIN members m ON ms.member_id = m.id
        JOIN subscription_plans sp ON ms.plan_id = sp.id
        WHERE ms.status = 'Active' 
        AND ms.end_date BETWEEN CURDATE() AND DATE_ADD(CURDATE(), INTERVAL %s DAY)
        ORDER BY ms.end_date
    """, (days,))
    subscriptions = cursor.fetchall()
    cursor.close()
    conn.close()
    return subscriptions


# =====================================================
# PAYMENT OPERATIONS
# =====================================================

def create_payment(data):
    """Create a new payment record"""
    conn = get_db_connection()
    if not conn:
        return None
    
    cursor = conn.cursor()
    try:
        cursor.execute("""
            INSERT INTO payments (member_id, subscription_id, amount, payment_method, reference_number, notes)
            VALUES (%s, %s, %s, %s, %s, %s)
        """, (data['member_id'], data.get('subscription_id'), data['amount'],
              data.get('payment_method', 'Cash'), data.get('reference_number'), data.get('notes')))
        conn.commit()
        payment_id = cursor.lastrowid
        cursor.close()
        conn.close()
        return payment_id
    except Error as e:
        print(f"Error creating payment: {e}")
        cursor.close()
        conn.close()
        return None


def get_all_payments(start_date=None, end_date=None, member_id=None):
    """Get payment records with filters"""
    conn = get_db_connection()
    if not conn:
        return []
    
    cursor = conn.cursor(dictionary=True)
    query = """
        SELECT p.*, m.first_name, m.last_name, sp.name as plan_name
        FROM payments p
        JOIN members m ON p.member_id = m.id
        LEFT JOIN member_subscriptions ms ON p.subscription_id = ms.id
        LEFT JOIN subscription_plans sp ON ms.plan_id = sp.id
        WHERE 1=1
    """
    params = []
    
    if start_date:
        query += " AND DATE(p.payment_date) >= %s"
        params.append(start_date)
    
    if end_date:
        query += " AND DATE(p.payment_date) <= %s"
        params.append(end_date)
    
    if member_id:
        query += " AND p.member_id = %s"
        params.append(member_id)
    
    query += " ORDER BY p.payment_date DESC LIMIT 100"
    
    cursor.execute(query, params)
    payments = cursor.fetchall()
    cursor.close()
    conn.close()
    return payments


def get_revenue_summary(start_date=None, end_date=None):
    """Get revenue summary"""
    conn = get_db_connection()
    if not conn:
        return {'total': 0, 'by_method': []}
    
    cursor = conn.cursor(dictionary=True)
    
    query = "SELECT SUM(amount) as total FROM payments WHERE 1=1"
    params = []
    
    if start_date:
        query += " AND DATE(payment_date) >= %s"
        params.append(start_date)
    
    if end_date:
        query += " AND DATE(payment_date) <= %s"
        params.append(end_date)
    
    cursor.execute(query, params)
    result = cursor.fetchone()
    total = result['total'] or 0
    
    # Get breakdown by payment method
    query2 = """
        SELECT payment_method, SUM(amount) as amount, COUNT(*) as count
        FROM payments WHERE 1=1
    """
    if start_date:
        query2 += " AND DATE(payment_date) >= %s"
    if end_date:
        query2 += " AND DATE(payment_date) <= %s"
    query2 += " GROUP BY payment_method"
    
    cursor.execute(query2, params)
    by_method = cursor.fetchall()
    
    cursor.close()
    conn.close()
    
    return {'total': float(total), 'by_method': by_method}


# =====================================================
# DASHBOARD STATISTICS
# =====================================================

def get_dashboard_stats():
    """Get statistics for dashboard"""
    conn = get_db_connection()
    if not conn:
        return {}
    
    cursor = conn.cursor(dictionary=True)
    stats = {}
    
    # Total members
    cursor.execute("SELECT COUNT(*) as count FROM members WHERE status = 'Active'")
    stats['total_members'] = cursor.fetchone()['count']
    
    # Active subscriptions
    cursor.execute("""
        SELECT COUNT(*) as count FROM member_subscriptions 
        WHERE status = 'Active' AND end_date >= CURDATE()
    """)
    stats['active_subscriptions'] = cursor.fetchone()['count']
    
    # Today's check-ins
    cursor.execute("""
        SELECT COUNT(*) as count FROM attendance 
        WHERE DATE(check_in) = CURDATE()
    """)
    stats['todays_checkins'] = cursor.fetchone()['count']
    
    # Currently checked in
    cursor.execute("""
        SELECT COUNT(*) as count FROM attendance 
        WHERE DATE(check_in) = CURDATE() AND check_out IS NULL
    """)
    stats['currently_in_gym'] = cursor.fetchone()['count']
    
    # This month's revenue
    cursor.execute("""
        SELECT COALESCE(SUM(amount), 0) as total FROM payments 
        WHERE MONTH(payment_date) = MONTH(CURDATE()) 
        AND YEAR(payment_date) = YEAR(CURDATE())
    """)
    stats['monthly_revenue'] = float(cursor.fetchone()['total'])
    
    # Expiring soon (within 7 days)
    cursor.execute("""
        SELECT COUNT(*) as count FROM member_subscriptions 
        WHERE status = 'Active' 
        AND end_date BETWEEN CURDATE() AND DATE_ADD(CURDATE(), INTERVAL 7 DAY)
    """)
    stats['expiring_soon'] = cursor.fetchone()['count']
    
    # New members this month
    cursor.execute("""
        SELECT COUNT(*) as count FROM members 
        WHERE MONTH(created_at) = MONTH(CURDATE()) 
        AND YEAR(created_at) = YEAR(CURDATE())
    """)
    stats['new_members_month'] = cursor.fetchone()['count']
    
    cursor.close()
    conn.close()
    
    return stats


# =====================================================
# USER AUTHENTICATION
# =====================================================

def get_user_by_username(username):
    """Get user by username"""
    conn = get_db_connection()
    if not conn:
        return None
    
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM users WHERE username = %s AND is_active = TRUE", (username,))
    user = cursor.fetchone()
    cursor.close()
    conn.close()
    return user


def verify_password(stored_hash, password):
    """Verify a password against its hash"""
    return check_password_hash(stored_hash, password)


def update_last_login(user_id):
    """Update user's last login time"""
    conn = get_db_connection()
    if not conn:
        return
    
    cursor = conn.cursor()
    cursor.execute("UPDATE users SET last_login = NOW() WHERE id = %s", (user_id,))
    conn.commit()
    cursor.close()
    conn.close()


def create_user(username, password, full_name, role='Staff'):
    """Create a new user"""
    conn = get_db_connection()
    if not conn:
        return None
    
    password_hash = generate_password_hash(password)
    cursor = conn.cursor()
    
    try:
        cursor.execute("""
            INSERT INTO users (username, password_hash, full_name, role)
            VALUES (%s, %s, %s, %s)
        """, (username, password_hash, full_name, role))
        conn.commit()
        user_id = cursor.lastrowid
        cursor.close()
        conn.close()
        return user_id
    except Error as e:
        print(f"Error creating user: {e}")
        cursor.close()
        conn.close()
        return None
