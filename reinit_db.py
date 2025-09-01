#!/usr/bin/env python3
"""
Script to reinitialize the database with the new Contact model structure.
This will drop all tables and recreate them with sample data.
"""

import os
from app import app, db, User, Contact
from werkzeug.security import generate_password_hash

def reinit_db():
    with app.app_context():
        print("Dropping all existing tables...")
        db.drop_all()
        
        print("Creating new database tables...")
        db.create_all()
        
        print("Creating sample data...")
        
        # Create admin user
        admin_user = User(
            username='BobAdmin',
            email='bob.admin@avondale.com',
            password_hash=generate_password_hash('HappyDEV2025!'),
            role='admin',
            first_name='Bob',
            last_name='Administrator',
            unit_number='Admin',
            phone='(555) 000-0000'
        )
        db.session.add(admin_user)
        
        # Create sample contacts
        contacts = [
            Contact(
                name='John Smith',
                role='Property Manager',
                email='john.smith@avondale.com',
                phone='(555) 123-4567',
                category='management',
                notes='Main property manager for Avondale Strata',
                is_emergency_contact=True
            ),
            Contact(
                name='Sarah Johnson',
                role='Maintenance Supervisor',
                email='sarah.johnson@avondale.com',
                phone='(555) 234-5678',
                category='maintenance',
                notes='Handles all maintenance requests and repairs',
                is_emergency_contact=True
            ),
            Contact(
                name='Mike Chen',
                role='Security Officer',
                email='mike.chen@avondale.com',
                phone='(555) 345-6789',
                category='security',
                notes='Night security and building access control',
                is_emergency_contact=True
            ),
            Contact(
                name='Lisa Rodriguez',
                role='Council President',
                email='lisa.rodriguez@avondale.com',
                phone='(555) 456-7890',
                category='management',
                notes='Elected council president, resident of Unit 15',
                unit_number='15',
                is_emergency_contact=False
            ),
            Contact(
                name='David Wilson',
                role='Pool Maintenance',
                email='david.wilson@poolcare.com',
                phone='(555) 567-8901',
                category='maintenance',
                notes='External contractor for pool and spa maintenance',
                is_emergency_contact=False
            ),
            Contact(
                name='Jennifer Brown',
                role='Landscaping',
                email='jennifer.brown@greenearth.com',
                phone='(555) 678-9012',
                category='maintenance',
                notes='Weekly landscaping and garden maintenance',
                is_emergency_contact=False
            ),
            Contact(
                name='Robert Davis',
                role='Electrician',
                email='robert.davis@powertech.com',
                phone='(555) 789-0123',
                category='utilities',
                notes='Licensed electrician for electrical issues',
                is_emergency_contact=True
            ),
            Contact(
                name='Amanda Lee',
                role='Plumber',
                email='amanda.lee@waterworks.com',
                phone='(555) 890-1234',
                category='utilities',
                notes='Emergency plumbing services',
                is_emergency_contact=True
            ),
            Contact(
                name='Tom Martinez',
                role='HVAC Technician',
                email='tom.martinez@climatecontrol.com',
                phone='(555) 901-2345',
                category='utilities',
                notes='Heating, ventilation, and air conditioning',
                is_emergency_contact=False
            ),
            Contact(
                name='Emily Taylor',
                role='Insurance Agent',
                email='emily.taylor@securestrata.com',
                phone='(555) 012-3456',
                category='management',
                notes='Strata insurance and claims management',
                is_emergency_contact=False
            )
        ]
        
        for contact in contacts:
            db.session.add(contact)
        
        # Commit all changes
        db.session.commit()
        print("Database reinitialized successfully!")
        print(f"Created {len(contacts)} sample contacts")
        print("Admin user: BobAdmin / HappyDEV2025!")
        print("\nYou can now log in with:")
        print("Username: BobAdmin")
        print("Password: HappyDEV2025!")

if __name__ == '__main__':
    reinit_db()
