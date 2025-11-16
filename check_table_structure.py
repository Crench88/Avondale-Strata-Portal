#!/usr/bin/env python3
"""
Script to check the structure of the resident_contract table.
"""

import sqlite3
import os

def check_table_structure():
    # Path to the database file
    db_path = "avondale_strata.db"
    
    if not os.path.exists(db_path):
        print(f"Error: Database file {db_path} not found!")
        return False
    
    try:
        # Connect to the database
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Get table structure
        cursor.execute("PRAGMA table_info(resident_contract)")
        columns = cursor.fetchall()
        
        print("Structure of resident_contract table:")
        for col in columns:
            print(f"  {col[1]} {col[2]} {'NOT NULL' if col[3] else 'NULL'} {'DEFAULT ' + str(col[4]) if col[4] is not None else ''}")
        
        # Check if there are any records
        cursor.execute("SELECT COUNT(*) FROM resident_contract")
        count = cursor.fetchone()[0]
        print(f"\nNumber of records: {count}")
        
        conn.close()
        return True
        
    except sqlite3.Error as e:
        print(f"SQLite error: {e}")
        return False
    except Exception as e:
        print(f"Unexpected error: {e}")
        return False

if __name__ == "__main__":
    check_table_structure()



