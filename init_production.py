"""Create database tables and the first admin user for a new server."""
import getpass
import os

from werkzeug.security import generate_password_hash

from app import User, app, db


def main():
    with app.app_context():
        db.create_all()
        if User.query.filter_by(role='admin').first():
            print('An admin account already exists. You can sign in.')
            return

        username = (os.environ.get('ADMIN_USERNAME') or input('Admin username: ')).strip()
        email = (os.environ.get('ADMIN_EMAIL') or input('Admin email: ')).strip()
        first_name = (os.environ.get('ADMIN_FIRST_NAME') or input('First name: ')).strip() or 'Admin'
        last_name = (os.environ.get('ADMIN_LAST_NAME') or input('Last name: ')).strip() or 'User'
        password = os.environ.get('ADMIN_PASSWORD') or getpass.getpass('Admin password: ')
        if not username or not email or not password:
            raise SystemExit('Username, email, and password are required.')
        if User.query.filter_by(username=username).first() or User.query.filter_by(email=email).first():
            raise SystemExit('That username or email is already in use.')

        user = User(
            username=username,
            email=email,
            password_hash=generate_password_hash(password),
            first_name=first_name,
            last_name=last_name,
            role='admin',
            is_active=True,
        )
        db.session.add(user)
        db.session.commit()
        print(f'Created admin user {username}. You can sign in now.')


if __name__ == '__main__':
    main()
