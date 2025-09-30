#!/usr/bin/env python3
"""
Script to initialize the ClubhouseTerm table in the database.
This creates the table and populates it with initial terms.
"""

import sys
import os

# Add the current directory to Python path so we can import from app
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import app, db, ClubhouseTerm

def init_terms():
    """Initialize the ClubhouseTerm table and populate with initial terms"""
    
    initial_terms = [
        {
            "term_number": 1,
            "content": "The clubhouse is available for use by residents only."
        },
        {
            "term_number": 2,
            "content": "Maximum capacity is 50 people."
        },
        {
            "term_number": 3,
            "content": "Maximum rental duration is 4 hours."
        },
        {
            "term_number": 4,
            "content": "24-hour advance notice is required for all bookings."
        },
        {
            "term_number": 5,
            "content": "The renter is responsible for cleaning up after the event."
        },
        {
            "term_number": 6,
            "content": "No loud music after 9:00 PM."
        },
        {
            "term_number": 7,
            "content": "No smoking or alcohol without proper permits."
        },
        {
            "term_number": 8,
            "content": "Any damage must be reported immediately."
        },
        {
            "term_number": 9,
            "content": "The renter is responsible for the conduct of all guests."
        },
        {
            "term_number": 10,
            "content": "The strata council reserves the right to cancel bookings for violations of these terms."
        },
        {
            "term_number": 11,
            "content": "PARKING: All guests must park in designated visitor parking areas only. No parking is permitted in resident parking spaces, fire lanes, or blocking access roads. Violation of parking rules may result in immediate termination of the rental agreement."
        },
        {
            "term_number": 12,
            "content": "The renter acknowledges that they have read and understood all terms and conditions and agree to comply with all strata bylaws and rules."
        }
    ]
    
    with app.app_context():
        try:
            print("Creating database tables...")
            # Create all tables (this will create the clubhouse_term table)
            db.create_all()
            print("✅ Database tables created successfully!")
            
            # Check if terms already exist
            existing_terms = ClubhouseTerm.query.filter_by(is_active=True).count()
            if existing_terms > 0:
                print(f"Found {existing_terms} existing terms. Skipping population.")
                print("If you want to repopulate, first deactivate existing terms.")
                return True
            
            print("Adding initial clubhouse terms...")
            # Add each term
            for term_data in initial_terms:
                term = ClubhouseTerm(
                    term_number=term_data["term_number"],
                    content=term_data["content"],
                    is_active=True
                )
                db.session.add(term)
                print(f"Added term {term_data['term_number']}: {term_data['content'][:50]}...")
            
            # Commit all changes
            db.session.commit()
            print(f"\n✅ Successfully populated {len(initial_terms)} clubhouse terms!")
            print("The terms are now available for editing through the admin interface.")
            
            return True
            
        except Exception as e:
            db.session.rollback()
            print(f"❌ Error initializing terms: {str(e)}")
            return False

if __name__ == "__main__":
    print("🏠 Initializing Clubhouse Terms")
    print("=" * 40)
    
    success = init_terms()
    
    if success:
        print("\n" + "=" * 40)
        print("✅ Clubhouse terms initialization completed successfully!")
        print("You can now manage terms through the admin interface at /admin")
    else:
        print("❌ Failed to initialize clubhouse terms.")
        sys.exit(1)
