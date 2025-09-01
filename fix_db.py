#!/usr/bin/env python3
"""
Script to fix the existing database by adding missing columns to the Contact table.
This preserves existing data while adding the new columns we need.
"""

from app import app, db

def fix_database():
    with app.app_context():
        print("Fixing database structure...")
        
        # Add missing columns to Contact table
        try:
            # Add category column
            db.engine.execute("ALTER TABLE contact ADD COLUMN category VARCHAR(50)")
            print("✓ Added 'category' column")
        except Exception as e:
            print(f"  'category' column already exists or error: {e}")
        
        try:
            # Add notes column
            db.engine.execute("ALTER TABLE contact ADD COLUMN notes TEXT")
            print("✓ Added 'notes' column")
        except Exception as e:
            print(f"  'notes' column already exists or error: {e}")
        
        try:
            # Add updated_at column
            db.engine.execute("ALTER TABLE contact ADD COLUMN updated_at DATETIME")
            print("✓ Added 'updated_at' column")
        except Exception as e:
            print(f"  'updated_at' column already exists or error: {e}")
        
        # Update existing records to set updated_at to created_at
        try:
            db.engine.execute("UPDATE contact SET updated_at = created_at WHERE updated_at IS NULL")
            print("✓ Updated existing records with updated_at timestamp")
        except Exception as e:
            print(f"  Error updating timestamps: {e}")
        
        print("\nDatabase structure fixed successfully!")
        print("You can now run the application without errors.")

if __name__ == '__main__':
    fix_database()
