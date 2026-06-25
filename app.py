#!/usr/bin/env python3
"""
VillageAPI - India Village Data REST API
Production-grade SaaS platform
"""

import time
import secrets
from datetime import datetime
import json
import queue
from flask import Flask, request, g, Response, jsonify, send_from_directory
from flask_cors import CORS
from db import get_db, close_db

from routes.auth import auth_bp
from routes.geo import geo_bp
from routes.user import user_bp
from utils.decorators import require_api_key

app = Flask(__name__, static_url_path='', static_folder='static')
app.config['SECRET_KEY'] = secrets.token_hex(32)
CORS(app, origins='*')

@app.route('/')
def index():
    return send_from_directory('static', 'index.html')

from utils.notif_bus import user_notifications, push_notification

# Register teardown
app.teardown_appcontext(close_db)

# Register Blueprints
app.register_blueprint(auth_bp, url_prefix='/api/v1/auth')
app.register_blueprint(geo_bp, url_prefix='/api/v1')
app.register_blueprint(user_bp, url_prefix='/api/v1')

@app.before_request
def start_timer():
    g.start_time = time.time()

@app.after_request
def log_request(response):
    # Only log requests that were authenticated (have g.user) and hit /api/v1/
    if request.path.startswith('/api/v1/') and hasattr(g, 'user'):
        try:
            db = get_db()
            ms = int((time.time() - g.start_time) * 1000)
            today = datetime.now().strftime('%Y-%m-%d')
            db.execute('INSERT INTO api_logs (user_id, endpoint, status_code, response_ms) VALUES (?,?,?,?)',
                       (g.user['id'], request.path, response.status_code, ms))
            
            # Note: requests_today count is already updated by the @require_api_key decorator
            # But we can update requests_total here
            db.execute('UPDATE users SET requests_total=requests_total+1 WHERE id=?', (g.user['id'],))
            db.commit()
        except Exception as e:
            print("Error logging request:", e)
            
    return response

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
