#!/usr/bin/env python3
"""
Create ActiveMaintenanceRequest table migration script.

This script creates the new ActiveMaintenanceRequest table for storing
current/active maintenance requests separately from historical MaintenanceLog.
"""

import sqlite3
import os
from datetime import datetime

def create_active_maintenance_table():
    """Create the active_maintenance_request table"""
    
    # Database path
    db_path = 'instance/avondale_strata.db'
    
    # Ensure instance directory exists
    os.makedirs('instance', exist_ok=True)
    
    # Connect to database
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    try:
        # Create the active_maintenance_request table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS active_maintenance_request (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                area VARCHAR(100) NOT NULL,
                description TEXT NOT NULL,
                reported_by INTEGER NOT NULL,
                priority VARCHAR(20) DEFAULT 'medium',
                status VARCHAR(20) DEFAULT 'pending',
                reported_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                assigned_to VARCHAR(100),
                contact_info VARCHAR(200),
                notes TEXT,
                FOREIGN KEY (reported_by) REFERENCES user (id)
            )
        ''')
        
        # Create index on area for faster queries
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_active_maintenance_area 
            ON active_maintenance_request(area)
        ''')
        
        # Create index on status for faster filtering
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_active_maintenance_status 
            ON active_maintenance_request(status)
        ''')
        
        # Create index on reported_at for sorting
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_active_maintenance_reported_at 
            ON active_maintenance_request(reported_at)
        ''')
        
        conn.commit()
        print("SUCCESS: ActiveMaintenanceRequest table created successfully!")
        
        # Check if table was created
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='active_maintenance_request'")
        if cursor.fetchone():
            print("SUCCESS: Table verification: active_maintenance_request table exists")
        else:
            print("ERROR: Table verification failed: active_maintenance_request table not found")
            
    except Exception as e:
        print(f"ERROR: Error creating table: {e}")
        conn.rollback()
    finally:
        conn.close()

if __name__ == "__main__":
    print("Creating ActiveMaintenanceRequest table...")
    create_active_maintenance_table()
    print("Migration completed!")
