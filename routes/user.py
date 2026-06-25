import secrets
import csv
import json
import queue
from io import StringIO
from datetime import datetime, timedelta
from flask import Blueprint, request, jsonify, g, Response
from db import get_db
from utils.decorators import require_api_key, PLAN_LIMITS
from utils.notif_bus import user_notifications, push_notification



user_bp = Blueprint('user', __name__)

@user_bp.route('/profile', methods=['GET'])
@require_api_key
def get_profile():
    u = g.user
    plan_info = PLAN_LIMITS.get(u['plan'], PLAN_LIMITS['free'])
    today = datetime.now().strftime('%Y-%m-%d')
    req_today = u['requests_today'] if u.get('last_request_date') == today else 0
    # Assuming requests_total might not exist, but let's default to 0 if it doesn't
    req_total = u.get('requests_total', req_today)
    
    return jsonify({
        'id': u['id'], 'email': u['email'], 'name': u['name'],
        'company': u['company'], 'plan': u['plan'],
        'api_key': u['api_key'],
        'usage': {
            'today': req_today,
            'total': req_total,
            'daily_limit': plan_info['daily'],
            'remaining': max(0, plan_info['daily'] - req_today) if plan_info['daily'] != -1 else -1,
        }
    })

# UNIQUE FEATURE: Update Profile (Enhanced)
@user_bp.route('/profile', methods=['PATCH', 'PUT'])
@require_api_key
def update_profile():
    data = request.get_json() or {}
    updates = []
    params = []
    
    # Supported fields
    fields = {
        'name': 'name',
        'company': 'company',
        'notification_prefs': 'notification_prefs',
        'default_page_size': 'default_page_size'
    }
    
    for key, col in fields.items():
        if key in data:
            updates.append(f"{col} = ?")
            params.append(data[key])
            
    if not updates:
        return jsonify({'message': 'No changes provided'}), 400
        
    params.append(g.user['id'])
    db = get_db()
    db.execute(f"UPDATE users SET {', '.join(updates)} WHERE id = ?", params)
    db.commit()
    
    return jsonify({'message': 'Profile updated successfully'})

# UNIQUE FEATURE: Submit Feedback
@user_bp.route('/feedback', methods=['POST'])
@require_api_key
def submit_feedback():
    data = request.get_json() or {}
    rating = data.get('rating')
    message = data.get('message')
    endpoint = data.get('endpoint')
    
    if not rating or not message:
        return jsonify({'error': 'Rating and message required'}), 400
        
    db = get_db()
    db.execute('''INSERT INTO feedback (user_id, rating, message, endpoint) 
                  VALUES (?, ?, ?, ?)''', (g.user['id'], rating, message, endpoint))
    db.commit()
    
    return jsonify({'message': 'Thank you for your feedback!'}), 201

# ADMIN: Broadcast Notification
@user_bp.route('/admin/broadcast', methods=['POST'])
@require_api_key
def admin_broadcast():
    if g.user['role'] != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403
    
    data = request.get_json() or {}
    message = data.get('message')
    msg_type = data.get('type', 'info')
    
    if not message:
        return jsonify({'error': 'Message required'}), 400
        
    count = 0
    for uid in user_notifications:
        push_notification(uid, message, msg_type)
        count += 1
        
    return jsonify({'message': f'Broadcast sent to {count} active users'})

# ADMIN: View Feedback
@user_bp.route('/admin/feedback', methods=['GET'])
@require_api_key
def get_admin_feedback():
    if g.user['role'] != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403
        
    db = get_db()
    feedback = db.execute('''
        SELECT f.*, u.email, u.name 
        FROM feedback f 
        JOIN users u ON f.user_id = u.id 
        ORDER BY f.created_at DESC
    ''').fetchall()
    
    return jsonify({'feedback': [dict(f) for f in feedback]})

# UNIQUE FEATURE: Rotate API Key
@user_bp.route('/keys/rotate', methods=['POST'])
@require_api_key
def rotate_key():
    db = get_db()
    new_key = 'ak_' + secrets.token_hex(16)
    db.execute('UPDATE users SET api_key=? WHERE id=?', (new_key, g.user['id']))
    db.commit()
    return jsonify({'message': 'API key rotated successfully', 'new_api_key': new_key})

# UNIQUE FEATURE: Export Logs to CSV
@user_bp.route('/logs/export', methods=['GET'])
@require_api_key
def export_logs():
    db = get_db()
    logs = db.execute('''
        SELECT endpoint, status_code, response_ms, created_at 
        FROM api_logs 
        WHERE user_id=? 
        ORDER BY created_at DESC LIMIT 1000
    ''', (g.user['id'],)).fetchall()
    
    def generate():
        data = StringIO()
        writer = csv.writer(data)
        writer.writerow(('Timestamp', 'Endpoint', 'Status', 'Response Time (ms)'))
        yield data.getvalue()
        data.seek(0)
        data.truncate(0)
        
        for log in logs:
            writer.writerow((log['created_at'], log['endpoint'], log['status_code'], log['response_ms']))
            yield data.getvalue()
            data.seek(0)
            data.truncate(0)
            
    response = Response(generate(), mimetype='text/csv')
    response.headers.set('Content-Disposition', 'attachment', filename='api_logs.csv')
    return response

@user_bp.route('/admin/dashboard', methods=['GET'])
@require_api_key
def admin_dashboard():
    if g.user['role'] != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403
        
    db = get_db()
    total_users = db.execute('SELECT COUNT(*) FROM users').fetchone()[0]
    total_reqs = db.execute('SELECT COUNT(*) FROM api_logs').fetchone()[0]
    
    today = datetime.now().strftime('%Y-%m-%d')
    reqs_today = db.execute("SELECT COUNT(*) FROM api_logs WHERE date(created_at) = ?", (today,)).fetchone()[0]
    
    recent_users = db.execute('''
        SELECT id, email, name, company, plan, created_at
        FROM users ORDER BY created_at DESC LIMIT 5
    ''').fetchall()
    
    # 7-day analytics
    daily = db.execute('''
        SELECT date(created_at) as day, COUNT(*) as count
        FROM api_logs
        WHERE created_at >= date('now', '-7 days')
        GROUP BY day ORDER BY day ASC
    ''').fetchall()
    
    top_endpoints = db.execute('''
        SELECT endpoint, COUNT(*) as count, AVG(response_ms) as avg_ms
        FROM api_logs
        GROUP BY endpoint ORDER BY count DESC LIMIT 10
    ''').fetchall()
    
    return jsonify({
        'overview': {
            'total_users': total_users,
            'total_requests': total_reqs,
            'requests_today': reqs_today
        },
        'recent_users': [dict(u) for u in recent_users],
        'analytics': {
            'daily_requests': [dict(d) for d in daily],
            'top_endpoints': [dict(e) for e in top_endpoints]
        }
    })

@user_bp.route('/admin/users', methods=['GET'])
@require_api_key
def get_admin_users():
    if g.user['role'] != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403
    
    db = get_db()
    per_page = int(request.args.get('per_page', 50))
    page = int(request.args.get('page', 1))
    offset = (page - 1) * per_page
    
    users = db.execute('''
        SELECT id, email, name, company, role, plan, is_active, created_at, requests_today, requests_total
        FROM users ORDER BY created_at DESC LIMIT ? OFFSET ?
    ''', (per_page, offset)).fetchall()
    
    return jsonify({'data': [dict(u) for u in users], 'page': page})

@user_bp.route('/admin/users/<int:user_id>', methods=['PATCH'])
@require_api_key
def update_admin_user(user_id):
    if g.user['role'] != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403
    
    data = request.get_json() or {}
    db = get_db()
    
    updates = []
    params = []
    for key in ['name', 'plan', 'is_active', 'role']:
        if key in data:
            updates.append(f"{key} = ?")
            params.append(data[key])
            
    if not updates:
        return jsonify({'error': 'No changes provided'}), 400
        
    params.append(user_id)
    db.execute(f"UPDATE users SET {', '.join(updates)} WHERE id = ?", params)
    db.commit()
    
    return jsonify({'message': 'User updated successfully'})
