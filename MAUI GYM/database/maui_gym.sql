-- MAUI'S Fitness GYM Database Schema
-- Import this file into phpMyAdmin after creating the database 'maui_gym'

-- Create database if not exists
CREATE DATABASE IF NOT EXISTS maui_gym;
USE maui_gym;

-- =====================================================
-- MEMBERS TABLE
-- =====================================================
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
);

-- =====================================================
-- SUBSCRIPTION PLANS TABLE
-- =====================================================
CREATE TABLE IF NOT EXISTS subscription_plans (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    description TEXT,
    duration_days INT NOT NULL,
    price DECIMAL(10, 2) NOT NULL,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

-- =====================================================
-- MEMBER SUBSCRIPTIONS TABLE
-- =====================================================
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
);

-- =====================================================
-- ATTENDANCE TABLE
-- =====================================================
CREATE TABLE IF NOT EXISTS attendance (
    id INT AUTO_INCREMENT PRIMARY KEY,
    member_id INT NOT NULL,
    check_in DATETIME NOT NULL,
    check_out DATETIME,
    notes TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (member_id) REFERENCES members(id) ON DELETE CASCADE
);

-- =====================================================
-- PAYMENTS TABLE
-- =====================================================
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
);

-- =====================================================
-- USERS TABLE (Admin/Staff)
-- =====================================================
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
);

-- =====================================================
-- INSERT DEFAULT DATA
-- =====================================================

-- Default subscription plans
INSERT INTO subscription_plans (name, description, duration_days, price) VALUES
('Daily Pass', 'Single day access to all gym facilities', 1, 100.00),
('Weekly Pass', '7 days of unlimited gym access', 7, 500.00),
('Monthly', '30 days of unlimited gym access with locker', 30, 1500.00),
('Quarterly', '90 days of unlimited access with personal training session', 90, 4000.00),
('Semi-Annual', '180 days of premium membership', 180, 7500.00),
('Annual', '365 days of premium membership with exclusive benefits', 365, 12000.00);

-- Default admin user (password: admin123)
-- Password hash generated using werkzeug.security.generate_password_hash
INSERT INTO users (username, password_hash, full_name, role) VALUES
('admin', 'pbkdf2:sha256:600000$salt$hash', 'System Administrator', 'Admin');

-- Sample members for testing
INSERT INTO members (first_name, last_name, email, phone, gender, status) VALUES
('Juan', 'Dela Cruz', 'juan@email.com', '09171234567', 'Male', 'Active'),
('Maria', 'Santos', 'maria@email.com', '09189876543', 'Female', 'Active'),
('Pedro', 'Reyes', 'pedro@email.com', '09201112233', 'Male', 'Active');
