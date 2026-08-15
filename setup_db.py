#!/usr/bin/env python3
"""
Setup script for Avondale NW 3332 Strata Handbook
Initializes the database with sample data
"""

from app import app, db, User, Council, CouncilMeeting, Bylaw
from datetime import datetime, date
from flask_bcrypt import Bcrypt

bcrypt = Bcrypt(app)

def create_sample_data():
    """Create sample data for the strata handbook"""
    
    with app.app_context():
        # Clear existing data
        print("Clearing existing data...")
        db.drop_all()
        db.create_all()
        
        print("Creating sample users...")
        
        # Create admin user
        admin = User(
            first_name="Admin",
            last_name="User",
            email="admin@avondale.ca",
            unit_number="101",
            phone_number="604-555-0101",
            role="admin",
            emergency_contact="Emergency: 604-555-9999"
        )
        admin.set_password("admin123")
        db.session.add(admin)
        
        # Create council members
        council_members = [
            {
                "first_name": "John",
                "last_name": "Smith",
                "email": "president@avondale.ca",
                "unit_number": "205",
                "phone_number": "604-555-0205",
                "role": "council_member",
                "council_position": "President",
                "emergency_contact": "Emergency: 604-555-9999"
            },
            {
                "first_name": "Sarah",
                "last_name": "Johnson",
                "email": "vicepresident@avondale.ca",
                "unit_number": "312",
                "phone_number": "604-555-0312",
                "role": "council_member",
                "council_position": "Vice President",
                "emergency_contact": "Emergency: 604-555-9999"
            },
            {
                "first_name": "Michael",
                "last_name": "Brown",
                "email": "treasurer@avondale.ca",
                "unit_number": "108",
                "phone_number": "604-555-0108",
                "role": "council_member",
                "council_position": "Treasurer",
                "emergency_contact": "Emergency: 604-555-9999"
            },
            {
                "first_name": "Lisa",
                "last_name": "Davis",
                "email": "secretary@avondale.ca",
                "unit_number": "401",
                "phone_number": "604-555-0401",
                "role": "council_member",
                "council_position": "Secretary",
                "emergency_contact": "Emergency: 604-555-9999"
            },
            {
                "first_name": "David",
                "last_name": "Wilson",
                "email": "member@avondale.ca",
                "unit_number": "215",
                "phone_number": "604-555-0215",
                "role": "council_member",
                "council_position": "Council Member",
                "emergency_contact": "Emergency: 604-555-9999"
            }
        ]
        
        council_users = []
        for member_data in council_members:
            user = User(**member_data)
            user.set_password("council123")
            db.session.add(user)
            council_users.append(user)
        
        # Create sample residents
        residents = [
            {
                "first_name": "Jennifer",
                "last_name": "Taylor",
                "email": "resident1@avondale.ca",
                "unit_number": "102",
                "phone_number": "604-555-0102",
                "role": "resident",
                "emergency_contact": "Emergency: 604-555-9999"
            },
            {
                "first_name": "Robert",
                "last_name": "Anderson",
                "email": "resident2@avondale.ca",
                "unit_number": "103",
                "phone_number": "604-555-0103",
                "role": "resident",
                "emergency_contact": "Emergency: 604-555-9999"
            },
            {
                "first_name": "Emily",
                "last_name": "Martinez",
                "email": "resident3@avondale.ca",
                "unit_number": "201",
                "phone_number": "604-555-0201",
                "role": "resident",
                "emergency_contact": "Emergency: 604-555-9999"
            },
            {
                "first_name": "Christopher",
                "last_name": "Garcia",
                "email": "resident4@avondale.ca",
                "unit_number": "202",
                "phone_number": "604-555-0202",
                "role": "resident",
                "emergency_contact": "Emergency: 604-555-9999"
            },
            {
                "first_name": "Amanda",
                "last_name": "Rodriguez",
                "email": "resident5@avondale.ca",
                "unit_number": "203",
                "phone_number": "604-555-0203",
                "role": "resident",
                "emergency_contact": "Emergency: 604-555-9999"
            }
        ]
        
        for resident_data in residents:
            user = User(**resident_data)
            user.set_password("resident123")
            db.session.add(user)
        
        db.session.commit()
        
        print("Creating council positions...")
        
        # Create council positions for 2025
        council_positions = [
            {
                "year": 2025,
                "position": "President",
                "user_id": council_users[0].id,
                "duties": "Preside over council meetings, represent the strata corporation, oversee major decisions",
                "contact_info": "Email: president@avondale.ca, Phone: 604-555-0205"
            },
            {
                "year": 2025,
                "position": "Vice President",
                "user_id": council_users[1].id,
                "duties": "Assist president, act as president when president is unavailable",
                "contact_info": "Email: vicepresident@avondale.ca, Phone: 604-555-0312"
            },
            {
                "year": 2025,
                "position": "Treasurer",
                "user_id": council_users[2].id,
                "duties": "Manage finances, prepare budgets, oversee strata fees",
                "contact_info": "Email: treasurer@avondale.ca, Phone: 604-555-0108"
            },
            {
                "year": 2025,
                "position": "Secretary",
                "user_id": council_users[3].id,
                "duties": "Record meeting minutes, maintain records, handle correspondence",
                "contact_info": "Email: secretary@avondale.ca, Phone: 604-555-0401"
            },
            {
                "year": 2025,
                "position": "Council Member",
                "user_id": council_users[4].id,
                "duties": "Participate in council decisions, represent resident interests",
                "contact_info": "Email: member@avondale.ca, Phone: 604-555-0215"
            }
        ]
        
        for position_data in council_positions:
            council = Council(**position_data)
            db.session.add(council)
        
        print("Creating sample meetings...")
        
        # Create sample council meetings
        meetings = [
            {
                "title": "January 2025 Council Meeting",
                "date": datetime(2025, 1, 15, 19, 0),
                "location": "Clubhouse",
                "agenda": "Budget review, maintenance updates, resident concerns",
                "notes": "Discussed upcoming landscaping project, approved new security measures"
            },
            {
                "title": "February 2025 Council Meeting",
                "date": datetime(2025, 2, 12, 19, 0),
                "location": "Clubhouse",
                "agenda": "Insurance renewal, bylaw updates, social committee report",
                "notes": "Insurance rates increased 5%, new social events planned for spring"
            },
            {
                "title": "March 2025 Council Meeting",
                "date": datetime(2025, 3, 19, 19, 0),
                "location": "Clubhouse",
                "agenda": "Annual general meeting planning, maintenance schedule",
                "notes": "AGM scheduled for April 15th, spring maintenance to begin next week"
            }
        ]
        
        for meeting_data in meetings:
            meeting = CouncilMeeting(**meeting_data)
            db.session.add(meeting)
        
        print("Creating sample bylaws...")
        
        # Create sample bylaws
        bylaws = [
            {
                "title": "Pet Policy",
                "category": "Pets",
                "content": "Residents may keep up to 2 pets per unit. All pets must be registered with the council. Dogs must be leashed in common areas. Pet waste must be cleaned up immediately.",
                "document_url": "/documents/pet-policy.pdf"
            },
            {
                "title": "Noise Regulations",
                "category": "Noise",
                "content": "Quiet hours are from 10:00 PM to 7:00 AM. No loud music or parties during quiet hours. Construction work is permitted from 8:00 AM to 6:00 PM on weekdays only.",
                "document_url": "/documents/noise-regulations.pdf"
            },
            {
                "title": "Parking Rules",
                "category": "Parking",
                "content": "Each unit is allocated one parking space. Visitor parking is available in designated areas. No overnight parking in visitor spots without permission. Towing will be enforced for violations.",
                "document_url": "/documents/parking-rules.pdf"
            },
            {
                "title": "Renovation Guidelines",
                "category": "Renovations",
                "content": "All renovations require council approval. Structural changes are prohibited. Cosmetic changes must be approved in writing. Contractors must provide proof of insurance.",
                "document_url": "/documents/renovation-guidelines.pdf"
            },
            {
                "title": "Common Area Usage",
                "category": "Common Areas",
                "content": "Clubhouse bookings require 48-hour notice. Play park is for children under 12 only. No smoking in common areas. Barbecues are permitted in designated areas only.",
                "document_url": "/documents/common-area-usage.pdf"
            }
        ]
        
        for bylaw_data in bylaws:
            bylaw = Bylaw(**bylaw_data)
            db.session.add(bylaw)
        
        db.session.commit()
        
        print("\n" + "="*50)
        print("DATABASE SETUP COMPLETE!")
        print("="*50)
        print("\nSample login credentials:")
        print("\nAdmin Account:")
        print("  Email: admin@avondale.ca")
        print("  Password: admin123")
        print("\nCouncil Member Accounts:")
        print("  Email: president@avondale.ca")
        print("  Password: council123")
        print("  Email: vicepresident@avondale.ca")
        print("  Password: council123")
        print("  Email: treasurer@avondale.ca")
        print("  Password: council123")
        print("  Email: secretary@avondale.ca")
        print("  Password: council123")
        print("  Email: member@avondale.ca")
        print("  Password: council123")
        print("\nResident Accounts:")
        print("  Email: resident1@avondale.ca")
        print("  Password: resident123")
        print("  Email: resident2@avondale.ca")
        print("  Password: resident123")
        print("  Email: resident3@avondale.ca")
        print("  Password: resident123")
        print("  Email: resident4@avondale.ca")
        print("  Password: resident123")
        print("  Email: resident5@avondale.ca")
        print("  Password: resident123")
        print("\nDatabase file: avondale_strata.db")
        print("="*50)

if __name__ == "__main__":
    create_sample_data()
