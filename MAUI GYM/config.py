"""
Configuration settings for MAUI'S Fitness GYM application
"""
import os

class Config:
    # Flask settings
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'maui-gym-secret-key-2024'
    
    # MySQL Database settings (XAMPP)
    MYSQL_HOST = os.environ.get('MYSQL_HOST') or 'localhost'
    MYSQL_USER = os.environ.get('MYSQL_USER') or 'root'
    MYSQL_PASSWORD = os.environ.get('MYSQL_PASSWORD') or ''
    MYSQL_DATABASE = os.environ.get('MYSQL_DATABASE') or 'maui_gym'
    MYSQL_PORT = int(os.environ.get('MYSQL_PORT') or 3306)
    
    # Application settings
    APP_NAME = "MAUI'S Fitness GYM"
    ITEMS_PER_PAGE = 10
