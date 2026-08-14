"""
Send one test email using portal SMTP settings from .env

Usage:
  python send_test_email.py chrisgbow@gmail.com
"""
import sys
from types import SimpleNamespace

from app import app, _mail_server_configured, _resident_bulk_reply_to_email, _send_resident_emails_via_smtp


def main():
    to_addr = (sys.argv[1] if len(sys.argv) > 1 else '').strip()
    if not to_addr or '@' not in to_addr:
        print('Usage: python send_test_email.py recipient@example.com')
        sys.exit(1)

    with app.app_context():
        if not _mail_server_configured():
            print('Email is not configured.')
            print('Copy .env.example to .env, create avondalestrata@gmail.com, and set MAIL_PASSWORD (Google app password).')
            sys.exit(1)

        contact = SimpleNamespace(email=to_addr)
        reply_to = _resident_bulk_reply_to_email() or app.config.get('MAIL_DEFAULT_SENDER')
        ok, err, n = _send_resident_emails_via_smtp(
            [contact],
            'Strata Handbook — test email',
            'This is a test from the Strata Handbook portal. If you received this, Send from portal is working.',
            None,
            reply_to,
        )
        if ok and n:
            print(f'Sent test email to {to_addr}')
        else:
            print('Send failed:', err or 'unknown error')
            sys.exit(1)


if __name__ == '__main__':
    main()
