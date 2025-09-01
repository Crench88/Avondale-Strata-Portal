#!/usr/bin/env python3
"""
Standalone database creation script for Avondale Strata Portal
"""

from flask import Flask
from flask_sqlalchemy import SQLAlchemy
import os

# Create a minimal Flask app for database creation
app = Flask(__name__)
app.config['SECRET_KEY'] = 'dev-secret-key'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///avondale_strata.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Initialize SQLAlchemy
db = SQLAlchemy(app)

# Import models after db initialization
from models import User, Contact, Bylaw, RenovationApp, CouncilMember, Note, Duty, Budget, ClubhouseBooking, Event, PlayParkRule, MaintenanceLog, GarbageTote, Utility, Security, Insurance, Parking

def create_database():
    with app.app_context():
        print("Creating database tables...")
        db.create_all()
        print("Database tables created successfully!")
        
        # Check if admin user already exists
        admin_user = User.query.filter_by(username='admin').first()
        if admin_user:
            print("Admin user already exists in database.")
            return
        
        print("Creating sample data...")
        
        # Create admin user
        from werkzeug.security import generate_password_hash
        from datetime import date
        
        admin_user = User(
            username='admin',
            email='admin@avondale.com',
            password_hash=generate_password_hash('admin123'),
            first_name='Admin',
            last_name='User',
            unit_number='A1',
            phone='555-0001',
            role='admin'
        )
        db.session.add(admin_user)
        
        # Create council user
        council_user = User(
            username='council',
            email='council@avondale.com',
            password_hash=generate_password_hash('council123'),
            first_name='Council',
            last_name='Member',
            unit_number='B2',
            phone='555-0002',
            role='council'
        )
        db.session.add(council_user)
        
        # Create regular resident
        resident_user = User(
            username='resident',
            email='resident@avondale.com',
            password_hash=generate_password_hash('resident123'),
            first_name='Regular',
            last_name='Resident',
            unit_number='C3',
            phone='555-0003',
            role='resident'
        )
        db.session.add(resident_user)
        
        # Commit users first
        db.session.commit()
        print("Users created successfully!")
        
        # Create sample contacts
        contacts = [
            Contact(
                name='Emergency Services',
                role='Emergency Contact',
                phone='911',
                is_emergency_contact=True
            ),
            Contact(
                name='Property Manager',
                role='Property Manager',
                email='manager@avondale.com',
                phone='555-1000'
            ),
            Contact(
                name='Security Company',
                role='Security Provider',
                email='security@avondale.com',
                phone='555-2000'
            )
        ]
        for contact in contacts:
            db.session.add(contact)
        
        # Create sample bylaws
        bylaws = [
            Bylaw(
                title='Quiet Hours',
                content='Quiet hours are from 10:00 PM to 7:00 AM. Please be considerate of your neighbors during these hours.',
                category='Noise',
                effective_date=date(2023, 1, 1)
            ),
            Bylaw(
                title='Pet Policy',
                content='Pets are allowed with a maximum of 2 per unit. All pets must be leashed in common areas.',
                category='Pets',
                effective_date=date(2023, 1, 1)
            ),
            Bylaw(
                title='Parking Regulations',
                content='Each unit is assigned one parking spot. Visitor parking is available in designated areas.',
                category='Parking',
                effective_date=date(2023, 1, 1)
            )
        ]
        for bylaw in bylaws:
            db.session.add(bylaw)
        
        # Commit all changes
        db.session.commit()
        
        print("Sample data created successfully!")
        print("\nDefault login credentials:")
        print("Admin: admin / admin123")
        print("Council: council / council123")
        print("Resident: resident / resident123")

if __name__ == '__main__':
    create_database()
