#!/usr/bin/env python3
"""
Migration script to move existing files from filesystem to BLOB storage in database.
This script will:
1. Find all documents with file_path but no file_data
2. Read the file from filesystem and store as BLOB
3. Update the database record
4. Optionally clean up the filesystem files
"""

import os
import sys
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

# Add the current directory to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Initialize Flask app (same as main app)
app = Flask(__name__)
app.config['SECRET_KEY'] = 'dev-secret-key-change-in-production'
app.config['SQLALCHEMY_DATABASE_URI'] = f'sqlite:///{os.path.join(os.getcwd(), "avondale_strata.db")}'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Initialize SQLAlchemy
db = SQLAlchemy(app)

# Bylaw model (same as main app)
class Bylaw(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    content = db.Column(db.Text, nullable=False)
    category = db.Column(db.String(50))
    effective_date = db.Column(db.Date)
    file_name = db.Column(db.String(255))
    file_path = db.Column(db.String(500))
    file_size = db.Column(db.Integer)
    file_type = db.Column(db.String(100))
    file_data = db.Column(db.LargeBinary)
    created_at = db.Column(db.DateTime, default=datetime.now)
    updated_at = db.Column(db.DateTime, default=datetime.now, onupdate=datetime.now)

def migrate_files_to_blob(cleanup_files=False):
    """Migrate files from filesystem to BLOB storage"""
    
    print("Starting migration of files to BLOB storage...")
    
    # Find documents with file_path but no file_data
    documents_to_migrate = Bylaw.query.filter(
        Bylaw.file_path.isnot(None),
        Bylaw.file_data.is_(None)
    ).all()
    
    print(f"Found {len(documents_to_migrate)} documents to migrate")
    
    migrated_count = 0
    error_count = 0
    
    for document in documents_to_migrate:
        try:
            print(f"Processing: {document.title} (ID: {document.id})")
            
            # Check if file exists on filesystem
            if not os.path.exists(document.file_path):
                print(f"  WARNING: File not found: {document.file_path}")
                error_count += 1
                continue
            
            # Read file data
            with open(document.file_path, 'rb') as f:
                file_data = f.read()
            
            # Update document with BLOB data
            document.file_data = file_data
            document.file_size = len(file_data)
            
            # Update the database
            db.session.commit()
            
            print(f"  SUCCESS: Migrated {document.file_name} ({len(file_data)} bytes)")
            migrated_count += 1
            
            # Optionally clean up filesystem file
            if cleanup_files:
                try:
                    os.remove(document.file_path)
                    print(f"  CLEANED: Removed {document.file_path}")
                except Exception as e:
                    print(f"  WARNING: Could not remove {document.file_path}: {e}")
            
        except Exception as e:
            print(f"  ERROR: Failed to migrate {document.title}: {e}")
            db.session.rollback()
            error_count += 1
    
    print(f"\nMigration completed!")
    print(f"Successfully migrated: {migrated_count} documents")
    print(f"Errors: {error_count} documents")
    
    if cleanup_files:
        print("Filesystem files have been cleaned up.")
    else:
        print("Filesystem files have been preserved. Run with cleanup_files=True to remove them.")

def verify_migration():
    """Verify that migration was successful"""
    print("\nVerifying migration...")
    
    # Count documents with BLOB data
    blob_count = Bylaw.query.filter(Bylaw.file_data.isnot(None)).count()
    
    # Count documents with file_path but no BLOB data
    filesystem_count = Bylaw.query.filter(
        Bylaw.file_path.isnot(None),
        Bylaw.file_data.is_(None)
    ).count()
    
    print(f"Documents with BLOB data: {blob_count}")
    print(f"Documents still on filesystem: {filesystem_count}")
    
    if filesystem_count == 0:
        print("✅ Migration verification successful - all files migrated to BLOB storage!")
    else:
        print("⚠️  Some files still need migration")

if __name__ == '__main__':
    with app.app_context():
        print("File to BLOB Migration Script")
        print("=" * 40)
        
        # Ask user for confirmation
        response = input("Do you want to proceed with migration? (y/N): ").strip().lower()
        if response != 'y':
            print("Migration cancelled.")
            sys.exit(0)
        
        # Ask about cleanup
        cleanup = input("Do you want to remove filesystem files after migration? (y/N): ").strip().lower()
        cleanup_files = cleanup == 'y'
        
        # Run migration
        migrate_files_to_blob(cleanup_files=cleanup_files)
        
        # Verify migration
        verify_migration()
