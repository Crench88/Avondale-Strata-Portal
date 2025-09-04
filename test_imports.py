#!/usr/bin/env python3
"""
Test script to check for import errors
"""

print("Testing imports...")

try:
    print("1. Testing Flask...")
    from flask import Flask
    print("   ✓ Flask imported successfully")
except Exception as e:
    print(f"   ✗ Flask import failed: {e}")

try:
    print("2. Testing SQLAlchemy...")
    from flask_sqlalchemy import SQLAlchemy
    print("   ✓ SQLAlchemy imported successfully")
except Exception as e:
    print(f"   ✗ SQLAlchemy import failed: {e}")

try:
    print("3. Testing models...")
    from models import User
    print("   ✓ Models imported successfully")
except Exception as e:
    print(f"   ✗ Models import failed: {e}")

try:
    print("4. Testing auth blueprint...")
    from auth import auth_bp
    print("   ✓ Auth blueprint imported successfully")
except Exception as e:
    print(f"   ✗ Auth blueprint import failed: {e}")

try:
    print("5. Testing forms...")
    from forms import RegistrationForm
    print("   ✓ Forms imported successfully")
except Exception as e:
    print(f"   ✗ Forms import failed: {e}")

print("\nImport test completed!")
