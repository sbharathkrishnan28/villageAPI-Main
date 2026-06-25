import hashlib
import secrets
from flask import Blueprint, request, jsonify
from db import get_db

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/register', methods=['POST'])
def register():
    data = request.get_json() or {}
    email = data.get('email','').lower().strip()
    password = data.get('password','')
    name = data.get('name','')
    company = data.get('company','')
    
    if not email or not password or not name:
        return jsonify({'error': 'Email, password, and name required'}), 400
        
    db = get_db()
    existing = db.execute('SELECT id FROM users WHERE email=?', (email,)).fetchone()
    if existing:
        return jsonify({'error': 'Email already registered'}), 409
        
    pw_hash = hashlib.sha256(password.encode()).hexdigest()
    api_key = 'ak_' + secrets.token_hex(16)
    api_secret = secrets.token_hex(32)
    
    db.execute('''INSERT INTO users (email,password_hash,name,company,api_key,api_secret)
                  VALUES (?,?,?,?,?,?)''', (email, pw_hash, name, company, api_key, api_secret))
    db.commit()
    
    user = db.execute('SELECT * FROM users WHERE email=?', (email,)).fetchone()
    u = dict(user)
    return jsonify({
        'message': 'Account created successfully',
        'user': {
            'id': u['id'], 'email': u['email'], 'name': u['name'],
            'company': u['company'], 'role': u['role'], 'plan': u['plan']
        },
        'api_key': api_key,
        'api_secret': api_secret,
    }), 201

@auth_bp.route('/login', methods=['POST'])
def login():
    data = request.get_json() or {}
    email = data.get('email','').lower().strip()
    password = data.get('password','')
    if not email or not password:
        return jsonify({'error': 'Email and password required'}), 400
    
    pw_hash = hashlib.sha256(password.encode()).hexdigest()
    db = get_db()
    user = db.execute('SELECT * FROM users WHERE email=? AND password_hash=? AND is_active=1',
                      (email, pw_hash)).fetchone()
    if not user:
        return jsonify({'error': 'Invalid credentials'}), 401
    
    u = dict(user)
    return jsonify({
        'user': {
            'id': u['id'], 'email': u['email'], 'name': u['name'],
            'company': u['company'], 'role': u['role'], 'plan': u['plan'],
        },
        'api_key': u['api_key'],
        'api_secret': u['api_secret'],
    })

@auth_bp.route('/admin/login', methods=['POST'])
def admin_login():
    data = request.get_json() or {}
    email = data.get('email','').lower().strip()
    password = data.get('password','')
    pw_hash = hashlib.sha256(password.encode()).hexdigest()
    db = get_db()
    user = db.execute("SELECT * FROM users WHERE email=? AND password_hash=? AND role='admin' AND is_active=1",
                      (email, pw_hash)).fetchone()
    if not user:
        return jsonify({'error': 'Invalid credentials'}), 401
    u = dict(user)
    return jsonify({'token': u['api_secret'], 'user': {'email': u['email'], 'name': u['name'], 'role': u['role']}})
