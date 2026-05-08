"""
Setup script for MAUI'S Fitness GYM application
Run this script to initialize the database and create admin user
"""
import mysql.connector
from mysql.connector import Error
from werkzeug.security import generate_password_hash
from config import Config
import os


def create_database():
    """Create the database if it doesn't exist"""
    try:
        connection = mysql.connector.connect(
            host=Config.MYSQL_HOST,
            user=Config.MYSQL_USER,
            password=Config.MYSQL_PASSWORD,
            port=Config.MYSQL_PORT
        )
        cursor = connection.cursor()
        cursor.execute(f"CREATE DATABASE IF NOT EXISTS {Config.MYSQL_DATABASE}")
        print(f"✓ Database '{Config.MYSQL_DATABASE}' created/verified")
        cursor.close()
        connection.close()
        return True
    except Error as e:
        print(f"✗ Error creating database: {e}")
        return False


def create_tables():
    """Create all tables"""
    try:
        connection = mysql.connector.connect(
            host=Config.MYSQL_HOST,
            user=Config.MYSQL_USER,
            password=Config.MYSQL_PASSWORD,
            database=Config.MYSQL_DATABASE,
            port=Config.MYSQL_PORT
        )
        cursor = connection.cursor()
        
        # Members table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS members (
                id INT AUTO_INCREMENT PRIMARY KEY,
                first_name VARCHAR(50) NOT NULL,
                last_name VARCHAR(50) NOT NULL,
                email VARCHAR(100) UNIQUE,
                phone VARCHAR(20),
                address TEXT,
                date_of_birth DATE,
                gender ENUM('Male', 'Female', 'Other'),
                emergency_contact VARCHAR(100),
                emergency_phone VARCHAR(20),
                photo_url VARCHAR(255),
                status ENUM('Active', 'Inactive', 'Suspended') DEFAULT 'Active',
                notes TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
            )
        """)
        print("✓ Members table created")
        
        # Subscription plans table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS subscription_plans (
                id INT AUTO_INCREMENT PRIMARY KEY,
                name VARCHAR(100) NOT NULL,
                description TEXT,
                duration_days INT NOT NULL,
                price DECIMAL(10, 2) NOT NULL,
                is_active BOOLEAN DEFAULT TRUE,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
            )
        """)
        print("✓ Subscription plans table created")
        
        # Member subscriptions table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS member_subscriptions (
                id INT AUTO_INCREMENT PRIMARY KEY,
                member_id INT NOT NULL,
                plan_id INT NOT NULL,
                start_date DATE NOT NULL,
                end_date DATE NOT NULL,
                status ENUM('Active', 'Expired', 'Cancelled') DEFAULT 'Active',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (member_id) REFERENCES members(id) ON DELETE CASCADE,
                FOREIGN KEY (plan_id) REFERENCES subscription_plans(id) ON DELETE RESTRICT
            )
        """)
        print("✓ Member subscriptions table created")
        
        # Attendance table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS attendance (
                id INT AUTO_INCREMENT PRIMARY KEY,
                member_id INT NOT NULL,
                check_in DATETIME NOT NULL,
                check_out DATETIME,
                notes TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (member_id) REFERENCES members(id) ON DELETE CASCADE
            )
        """)
        print("✓ Attendance table created")
        
        # Payments table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS payments (
                id INT AUTO_INCREMENT PRIMARY KEY,
                member_id INT NOT NULL,
                subscription_id INT,
                amount DECIMAL(10, 2) NOT NULL,
                payment_date DATETIME DEFAULT CURRENT_TIMESTAMP,
                payment_method ENUM('Cash', 'Card', 'GCash', 'Bank Transfer', 'Other') DEFAULT 'Cash',
                reference_number VARCHAR(100),
                notes TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (member_id) REFERENCES members(id) ON DELETE CASCADE,
                FOREIGN KEY (subscription_id) REFERENCES member_subscriptions(id) ON DELETE SET NULL
            )
        """)
        print("✓ Payments table created")
        
        # Users table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INT AUTO_INCREMENT PRIMARY KEY,
                username VARCHAR(50) UNIQUE NOT NULL,
                password_hash VARCHAR(255) NOT NULL,
                full_name VARCHAR(100),
                role ENUM('Admin', 'Staff') DEFAULT 'Staff',
                is_active BOOLEAN DEFAULT TRUE,
                last_login DATETIME,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
            )
        """)
        print("✓ Users table created")
        
        connection.commit()
        cursor.close()
        connection.close()
        return True
    except Error as e:
        print(f"✗ Error creating tables: {e}")
        return False


def insert_default_data():
    """Insert default subscription plans and admin user"""
    try:
        connection = mysql.connector.connect(
            host=Config.MYSQL_HOST,
            user=Config.MYSQL_USER,
            password=Config.MYSQL_PASSWORD,
            database=Config.MYSQL_DATABASE,
            port=Config.MYSQL_PORT
        )
        cursor = connection.cursor()
        
        # Check if plans exist
        cursor.execute("SELECT COUNT(*) FROM subscription_plans")
        if cursor.fetchone()[0] == 0:
            plans = [
                ('Daily Pass', 'Single day access to all gym facilities', 1, 100.00),
                ('Weekly Pass', '7 days of unlimited gym access', 7, 500.00),
                ('Monthly', '30 days of unlimited gym access with locker', 30, 1500.00),
                ('Quarterly', '90 days of unlimited access with personal training session', 90, 4000.00),
                ('Semi-Annual', '180 days of premium membership', 180, 7500.00),
                ('Annual', '365 days of premium membership with exclusive benefits', 365, 12000.00)
            ]
            cursor.executemany(
                "INSERT INTO subscription_plans (name, description, duration_days, price) VALUES (%s, %s, %s, %s)",
                plans
            )
            print("✓ Default subscription plans created")
        
        # Check if admin exists
        cursor.execute("SELECT COUNT(*) FROM users WHERE username = 'admin'")
        if cursor.fetchone()[0] == 0:
            password_hash = generate_password_hash('admin123')
            cursor.execute(
                "INSERT INTO users (username, password_hash, full_name, role) VALUES (%s, %s, %s, %s)",
                ('admin', password_hash, 'System Administrator', 'Admin')
            )
            print("✓ Admin user created (username: admin, password: admin123)")
        else:
            print("✓ Admin user already exists")
        
        # Sample members
        cursor.execute("SELECT COUNT(*) FROM members")
        if cursor.fetchone()[0] == 0:
            members = [
                ('Juan', 'Dela Cruz', 'juan@email.com', '09171234567', 'Male', 'Active'),
                ('Maria', 'Santos', 'maria@email.com', '09189876543', 'Female', 'Active'),
                ('Pedro', 'Reyes', 'pedro@email.com', '09201112233', 'Male', 'Active')
            ]
            cursor.executemany(
                "INSERT INTO members (first_name, last_name, email, phone, gender, status) VALUES (%s, %s, %s, %s, %s, %s)",
                members
            )
            print("✓ Sample members created")
        
        connection.commit()
        cursor.close()
        connection.close()
        return True
    except Error as e:
        print(f"✗ Error inserting data: {e}")
        return False


def main():
    print("\n" + "=" * 50)
    print("  MAUI'S Fitness GYM - Database Setup")
    print("=" * 50 + "\n")
    
    print("Connecting to MySQL...")
    print(f"Host: {Config.MYSQL_HOST}:{Config.MYSQL_PORT}")
    print(f"User: {Config.MYSQL_USER}")
    print(f"Database: {Config.MYSQL_DATABASE}\n")
    
    if not create_database():
        print("\n✗ Setup failed. Please ensure XAMPP MySQL is running.")
        return
    
    if not create_tables():
        print("\n✗ Setup failed. Could not create tables.")
        return
    
    if not insert_default_data():
        print("\n✗ Setup failed. Could not insert default data.")
        return
    
    print("\n" + "=" * 50)
    print("  ✓ Setup completed successfully!")
    print("=" * 50)
    print("\nTo start the application:")
    print("  python app.py")
    print("\nThen open: http://localhost:5000")
    print("\nLogin credentials:")
    print("  Username: admin")
    print("  Password: admin123")
    print("=" * 50 + "\n")


if __name__ == "__main__":
    main()
