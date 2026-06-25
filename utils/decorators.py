from functools import wraps
from flask import request, jsonify, g
from datetime import datetime
from db import get_db

PLAN_LIMITS = {
    'free': {'daily': 100, 'rps': 5},
    'premium': {'daily': -1, 'rps': 50},
    'unlimited': {'daily': -1, 'rps': 100}
}

def require_api_key(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        api_key = request.headers.get('X-API-Key') or request.args.get('api_key')
        if not api_key:
            return jsonify({'error': 'API key required', 'code': 'AUTH_MISSING'}), 401
        
        db = get_db()
        user = db.execute('SELECT * FROM users WHERE api_key=? AND is_active=1', (api_key,)).fetchone()
        if not user:
            return jsonify({'error': 'Invalid API key', 'code': 'AUTH_INVALID'}), 401
        
        # Rate Limiting
        plan = user['plan']
        limit = PLAN_LIMITS.get(plan, PLAN_LIMITS['free'])
        today = datetime.now().strftime('%Y-%m-%d')
        
        last_date = user['last_request_date'] if 'last_request_date' in user.keys() else ''
        req_today = user['requests_today'] if last_date == today else 0
        
        # Check Daily Limit
        if limit['daily'] != -1 and req_today >= limit['daily']:
            response = jsonify({
                'error': f'Daily limit of {limit["daily"]} requests exceeded',
                'code': 'RATE_LIMIT',
                'plan': plan,
                'upgrade_url': 'https://villageapi.in/pricing'
            })
            response.headers['X-RateLimit-Limit'] = str(limit['daily'])
            response.headers['X-RateLimit-Remaining'] = '0'
            return response, 429
            
        # Update requests count
        new_count = req_today + 1
        db.execute('''UPDATE users SET requests_today=?, last_request_date=? WHERE id=?''', 
                   (new_count, today, user['id']))
        db.commit()

        # Quota Warnings (80%)
        if limit['daily'] != -1 and new_count == int(limit['daily'] * 0.8):
            try:
                from utils.notif_bus import push_notification
                push_notification(user['id'], f"Heads up: You've used 80% of your daily limit ({new_count}/{limit['daily']})", 'warning')
            except: pass
        
        g.user = dict(user)
        g.user['requests_today'] = new_count
        
        response = f(*args, **kwargs)
        
        # Add Rate Limit Headers if it's a valid Response object
        if hasattr(response, 'headers') and limit['daily'] != -1:
            response.headers['X-RateLimit-Limit'] = str(limit['daily'])
            remaining = max(0, limit['daily'] - new_count)
            response.headers['X-RateLimit-Remaining'] = str(remaining)
            
        return response
    return decorated
