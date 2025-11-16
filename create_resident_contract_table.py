#!/usr/bin/env python3
"""
Script to create the resident_contract table in the existing database.
Run this script to add the missing table for assumption letters functionality.
"""

import sqlite3
import os

def create_resident_contract_table():
    # Path to the database file
    db_path = "avondale_strata.db"
    
    if not os.path.exists(db_path):
        print(f"Error: Database file {db_path} not found!")
        return False
    
    try:
        # Connect to the database
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Check if the table already exists
        cursor.execute("""
            SELECT name FROM sqlite_master 
            WHERE type='table' AND name='resident_contract'
        """)
        
        if cursor.fetchone():
            print("Table 'resident_contract' already exists. No action needed.")
            conn.close()
            return True
        
        # Create the resident_contract table
        cursor.execute("""
            CREATE TABLE resident_contract (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                contact_id INTEGER NOT NULL,
                contract_name VARCHAR(200) NOT NULL,
                original_filename VARCHAR(255) NOT NULL,
                file_size INTEGER,
                file_type VARCHAR(100),
                file_data BLOB,
                uploaded_by INTEGER NOT NULL,
                uploaded_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (contact_id) REFERENCES contact (id),
                FOREIGN KEY (uploaded_by) REFERENCES user (id)
            )
        """)
        
        # Create an index on contact_id for better performance
        cursor.execute("""
            CREATE INDEX ix_resident_contract_contact_id ON resident_contract (contact_id)
        """)
        
        # Create an index on uploaded_at for better performance
        cursor.execute("""
            CREATE INDEX ix_resident_contract_uploaded_at ON resident_contract (uploaded_at)
        """)
        
        # Commit the changes
        conn.commit()
        
        print("Successfully created 'resident_contract' table with indexes!")
        print("The assumption letters functionality should now work properly.")
        
        conn.close()
        return True
        
    except sqlite3.Error as e:
        print(f"SQLite error: {e}")
        return False
    except Exception as e:
        print(f"Unexpected error: {e}")
        return False

if __name__ == "__main__":
    print("Creating resident_contract table...")
    success = create_resident_contract_table()
    
    if success:
        print("\nDatabase update completed successfully!")
        print("You can now use the assumption letters functionality.")
    else:
        print("\nDatabase update failed!")
        print("Please check the error messages above and try again.")
