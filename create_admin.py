#!/usr/bin/env python3
"""
Script to create BobAdmin account directly in the database
"""

from app import app, db, User
from werkzeug.security import generate_password_hash

def create_bob_admin():
    with app.app_context():
        # Check if BobAdmin already exists
        existing_user = User.query.filter_by(username='BobAdmin').first()
        if existing_user:
            print("BobAdmin account already exists!")
            return
        
        # Create BobAdmin user
        bob_admin = User(
            username='BobAdmin',
            email='bobadmin@avondale.com',
            password_hash=generate_password_hash('HappyDEV2025!'),
            first_name='Bob',
            last_name='Admin',
            unit_number='Admin',
            phone='',
            role='admin'
        )
        
        db.session.add(bob_admin)
        db.session.commit()
        
        print("✅ BobAdmin account created successfully!")
        print("Username: BobAdmin")
        print("Password: HappyDEV2025!")
        print("Role: admin")

if __name__ == '__main__':
    create_bob_admin()
