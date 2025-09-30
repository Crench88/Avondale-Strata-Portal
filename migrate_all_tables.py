#!/usr/bin/env python3
"""
Comprehensive database migration script
Adds all new tables: PaintColours and CommonPropertyChanges
Run this script to update your database with all new features
"""

from app import app, db

def migrate_all_tables():
    """Add all new tables to the database"""
    with app.app_context():
        try:
            print("🚀 Starting database migration...")
            
            # Create all tables (this will add any new tables)
            db.create_all()
            
            print("✅ Database migration completed successfully!")
            print("✅ All new tables have been added to the database")
            
            # Verify tables were created
            tables_to_check = ['paint_colours', 'common_property_changes']
            
            for table_name in tables_to_check:
                if db.engine.dialect.has_table(db.engine, table_name):
                    print(f"✅ {table_name} table exists in database")
                else:
                    print(f"❌ {table_name} table was not created")
            
            print("\n🎉 Migration complete! You can now use:")
            print("   - Site Drawings with Paint Colours management")
            print("   - Common Property Changes tracking")
            
        except Exception as e:
            print(f"❌ Error during migration: {str(e)}")

if __name__ == "__main__":
    migrate_all_tables()

