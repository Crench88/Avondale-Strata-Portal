"""
Migration script to add ref column to Contact table
and create ContractorContract table
"""

from app import app, db, Contact, ContractorContract

def migrate():
    with app.app_context():
        # Add ref column to Contact table if it doesn't exist
        try:
            from sqlalchemy import text
            
            # Check if ref column exists
            inspector = db.inspect(db.engine)
            columns = [col['name'] for col in inspector.get_columns('contact')]
            
            if 'ref' not in columns:
                print("Adding 'ref' column to Contact table...")
                with db.engine.connect() as conn:
                    conn.execute(text("ALTER TABLE contact ADD COLUMN ref VARCHAR(10) DEFAULT ''"))
                    conn.commit()
                print("[OK] 'ref' column added successfully")
            else:
                print("[OK] 'ref' column already exists")
            
            # Create ContractorContract table if it doesn't exist
            if not inspector.has_table('contractor_contract'):
                print("Creating ContractorContract table...")
                db.create_all()
                print("[OK] ContractorContract table created successfully")
            else:
                print("[OK] ContractorContract table already exists")
            
            print("\n[OK] Migration completed successfully!")
            
        except Exception as e:
            print(f"[ERROR] Error during migration: {str(e)}")
            db.session.rollback()

if __name__ == '__main__':
    print("Starting migration...")
    migrate()

