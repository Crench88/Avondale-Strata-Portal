#!/usr/bin/env python3
"""
Comprehensive script to fix database and set up BobAdmin with sample data
"""

import sqlite3
import os
from datetime import datetime
from werkzeug.security import generate_password_hash

def fix_and_setup_db():
    db_path = 'instance/avondale_strata.db'
    
    print("🔧 Fixing and setting up Avondale Strata Portal Database...")
    print("=" * 60)
    
    # Delete existing database if it exists
    if os.path.exists(db_path):
        print("🗑️  Removing old database...")
        os.remove(db_path)
        print("✅ Old database removed")
    
    print("\n🏗️  Creating new database...")
    
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Create User table
        cursor.execute('''
            CREATE TABLE user (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username VARCHAR(80) UNIQUE NOT NULL,
                email VARCHAR(120) UNIQUE NOT NULL,
                password_hash VARCHAR(120) NOT NULL,
                role VARCHAR(20) DEFAULT 'resident',
                first_name VARCHAR(50) NOT NULL,
                last_name VARCHAR(50) NOT NULL,
                unit_number VARCHAR(10),
                phone VARCHAR(20),
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                is_active BOOLEAN DEFAULT 1
            )
        ''')
        print("✅ User table created")
        
        # Create Contact table with all required columns
        cursor.execute('''
            CREATE TABLE contact (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name VARCHAR(100) NOT NULL,
                role VARCHAR(50) NOT NULL,
                email VARCHAR(120),
                phone VARCHAR(20),
                unit_number VARCHAR(10),
                category VARCHAR(50) DEFAULT '',
                notes TEXT DEFAULT '',
                is_emergency_contact BOOLEAN DEFAULT 0,
                created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        print("✅ Contact table created")
        
        # Create BobAdmin user
        admin_password_hash = generate_password_hash('HappyDEV2025!')
        cursor.execute('''
            INSERT INTO user (username, email, password_hash, role, first_name, last_name, unit_number, phone)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', ('BobAdmin', 'bob.admin@avondale.com', admin_password_hash, 'admin', 'Bob', 'Administrator', 'Admin', '(555) 000-0000'))
        print("✅ BobAdmin account created")
        
        # Create sample contacts
        sample_contacts = [
            ('John Smith', 'Property Manager', 'john.smith@avondale.com', '(555) 123-4567', '', 'management', 'Main property manager for Avondale Strata', 1),
            ('Sarah Johnson', 'Maintenance Supervisor', 'sarah.johnson@avondale.com', '(555) 234-5678', '', 'maintenance', 'Handles all maintenance requests and repairs', 1),
            ('Mike Chen', 'Security Officer', 'mike.chen@avondale.com', '(555) 345-6789', '', 'security', 'Night security and building access control', 1),
            ('Lisa Rodriguez', 'Council President', 'lisa.rodriguez@avondale.com', '(555) 456-7890', '15', 'management', 'Elected council president, resident of Unit 15', 0),
            ('David Wilson', 'Pool Maintenance', 'david.wilson@poolcare.com', '(555) 567-8901', '', 'maintenance', 'External contractor for pool and spa maintenance', 0),
            ('Jennifer Brown', 'Landscaping', 'jennifer.brown@greenearth.com', '(555) 678-9012', '', 'maintenance', 'Weekly landscaping and garden maintenance', 0),
            ('Robert Davis', 'Electrician', 'robert.davis@powertech.com', '(555) 789-0123', '', 'utilities', 'Licensed electrician for electrical issues', 1),
            ('Amanda Lee', 'Plumber', 'amanda.lee@waterworks.com', '(555) 890-1234', '', 'utilities', 'Emergency plumbing services', 1),
            ('Tom Martinez', 'HVAC Technician', 'tom.martinez@climatecontrol.com', '(555) 901-2345', '', 'utilities', 'Heating, ventilation, and air conditioning', 0),
            ('Emily Taylor', 'Insurance Agent', 'emily.taylor@securestrata.com', '(555) 012-3456', '', 'management', 'Strata insurance and claims management', 0)
        ]
        
        cursor.executemany('''
            INSERT INTO contact (name, role, email, phone, unit_number, category, notes, is_emergency_contact)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', sample_contacts)
        print(f"✅ {len(sample_contacts)} sample contacts created")
        
        conn.commit()
        conn.close()
        
        print("\n" + "=" * 60)
        print("🎉 Database setup complete!")
        print("\n📋 Login Credentials:")
        print("   Username: BobAdmin")
        print("   Password: HappyDEV2025!")
        print("\n🔗 You can now:")
        print("   1. Run the Flask app: py app.py")
        print("   2. Login as BobAdmin")
        print("   3. Access the admin panel at /admin")
        print("   4. Manage contacts at /contacts")
        
    except Exception as e:
        print(f"❌ Error setting up database: {e}")
        return False
    
    return True

if __name__ == '__main__':
    fix_and_setup_db()
