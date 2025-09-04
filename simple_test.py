#!/usr/bin/env python3
"""
Simple Flask test app
"""

from flask import Flask, render_template_string

app = Flask(__name__)
app.config['SECRET_KEY'] = 'test-secret-key'

@app.route('/')
def index():
    return render_template_string('''
        <!DOCTYPE html>
        <html>
        <head>
            <title>Simple Test</title>
        </head>
        <body>
            <h1>Flask is working!</h1>
            <p>Basic Flask setup is functional.</p>
            <a href="/test">Test Route</a>
        </body>
        </html>
    ''')

@app.route('/test')
def test():
    return render_template_string('''
        <!DOCTYPE html>
        <html>
        <head>
            <title>Test Route</title>
        </head>
        <body>
            <h1>Test Route Works!</h1>
            <p>Routing is working correctly.</p>
            <a href="/">Back to Home</a>
        </body>
        </html>
    ''')

if __name__ == '__main__':
    print("Starting simple Flask test app...")
    app.run(debug=True, port=5001)
