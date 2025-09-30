from app import app, db
from sqlalchemy import text

def add_resident_name_column():
    with app.app_context():
        try:
            # Check if the column already exists
            with db.engine.connect() as conn:
                result = conn.execute(text("PRAGMA table_info(rv_rental)"))
                columns = [row[1] for row in result]
                
                if 'resident_name' in columns:
                    print("Column 'resident_name' already exists in rv_rental table")
                    return
                
                # Add the resident_name column
                conn.execute(text("ALTER TABLE rv_rental ADD COLUMN resident_name VARCHAR(100)"))
                conn.commit()
                print("Successfully added 'resident_name' column to rv_rental table")
                
        except Exception as e:
            print(f"Error adding column: {e}")

if __name__ == "__main__":
    add_resident_name_column()

