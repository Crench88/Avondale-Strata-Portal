#!/usr/bin/env python3
"""
Script to check what tables exist in the database.
"""

import sqlite3
import os

def check_database_tables():
    # Path to the database file
    db_path = "avondale_strata.db"
    
    if not os.path.exists(db_path):
        print(f"Error: Database file {db_path} not found!")
        return False
    
    try:
        # Connect to the database
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()
        
        # Get all table names
        cursor.execute("""
            SELECT name FROM sqlite_master 
            WHERE type='table'
            ORDER BY name
        """)
        
        tables = cursor.fetchall()
        
        print("Tables in the database:")
        for table in tables:
            print(f"  - {table[0]}")
        
        # Check specifically for resident_contract table (case insensitive)
        cursor.execute("""
            SELECT name FROM sqlite_master 
            WHERE type='table' AND LOWER(name) LIKE '%resident%contract%'
        """)
        
        resident_tables = cursor.fetchall()
        
        if resident_tables:
            print(f"\nFound resident contract related tables:")
            for table in resident_tables:
                print(f"  - {table[0]}")
        else:
            print(f"\nNo resident contract related tables found.")
        
        conn.close()
        return True
        
    except sqlite3.Error as e:
        print(f"SQLite error: {e}")
        return False
    except Exception as e:
        print(f"Unexpected error: {e}")
        return False

if __name__ == "__main__":
    check_database_tables()



