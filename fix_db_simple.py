#!/usr/bin/env python3
"""
Simple script to fix the database columns issue
"""

import sqlite3
import os

def fix_db():
    db_path = 'instance/avondale_strata.db'
    
    if not os.path.exists(db_path):
        print("Database file not found. Creating new one...")
        return
    
    print("Fixing database columns...")
    
    try:
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Check if columns exist
        cursor.execute("PRAGMA table_info(contact)")
        columns = [col[1] for col in cursor.fetchall()]
        
        # Add missing columns
        if 'category' not in columns:
            cursor.execute("ALTER TABLE contact ADD COLUMN category TEXT DEFAULT ''")
            print("✓ Added 'category' column")
        
        if 'notes' not in columns:
            cursor.execute("ALTER TABLE contact ADD COLUMN notes TEXT DEFAULT ''")
            print("✓ Added 'notes' column")
        
        if 'updated_at' not in columns:
            cursor.execute("ALTER TABLE contact ADD COLUMN updated_at TEXT DEFAULT ''")
            print("✓ Added 'updated_at' column")
            
            # Set updated_at to created_at for existing records
            cursor.execute("UPDATE contact SET updated_at = created_at WHERE updated_at = ''")
            print("✓ Updated existing records")
        
        conn.commit()
        conn.close()
        
        print("\n✅ Database fixed successfully!")
        print("You can now run the application without errors.")
        
    except Exception as e:
        print(f"❌ Error fixing database: {e}")
        print("Try deleting the database file and restarting the app.")

if __name__ == '__main__':
    fix_db()
