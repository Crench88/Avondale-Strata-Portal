#!/usr/bin/env python3
"""
Simple script to add the file_data BLOB column to the existing database.
Run this before running the file migration script.
"""

import os
import sys
import sqlite3

def add_blob_column():
    """Add file_data BLOB column to the bylaws table"""
    
    db_path = os.path.join(os.getcwd(), "avondale_strata.db")
    
    if not os.path.exists(db_path):
        print(f"Database not found: {db_path}")
        return False
    
    try:
        # Connect to database
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Check if column already exists
        cursor.execute("PRAGMA table_info(bylaw)")
        columns = [column[1] for column in cursor.fetchall()]
        
        if 'file_data' in columns:
            print("file_data column already exists!")
            return True
        
        # Add the BLOB column
        print("Adding file_data BLOB column...")
        cursor.execute("ALTER TABLE bylaw ADD COLUMN file_data BLOB")
        
        # Commit changes
        conn.commit()
        print("✅ Successfully added file_data BLOB column!")
        
        return True
        
    except Exception as e:
        print(f"❌ Error adding column: {e}")
        return False
        
    finally:
        if 'conn' in locals():
            conn.close()

if __name__ == '__main__':
    print("Adding BLOB column to database...")
    success = add_blob_column()
    
    if success:
        print("\nNext steps:")
        print("1. Run the main application to test the new BLOB functionality")
        print("2. Run migrate_files_to_blob.py to migrate existing files")
    else:
        print("\nFailed to add BLOB column. Please check the error above.")
        sys.exit(1)
