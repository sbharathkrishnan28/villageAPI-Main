import time
import json
import queue
from flask import Blueprint, request, jsonify, Response
from db import get_db
from utils.decorators import require_api_key

geo_bp = Blueprint('geo', __name__)

# 🔔 Real-Time Notifications (SSE)
@geo_bp.route('/notifications/stream')
def stream_notifications():
    """SSE endpoint for real-time notifications"""
    from utils.notif_bus import user_notifications
    api_key = request.args.get('api_key')
    if not api_key:
        return jsonify({'error': 'API key required'}), 401
    
    db = get_db()
    user = db.execute('SELECT id FROM users WHERE api_key=?', (api_key,)).fetchone()
    if not user:
        return jsonify({'error': 'Invalid API key'}), 401
    
    user_id = user['id']
    if user_id not in user_notifications:
        user_notifications[user_id] = queue.Queue(maxsize=10)
        
    def event_stream():
        # Initial heartbeat
        yield f"data: {json.dumps({'type': 'system', 'message': 'connected'})}\n\n"
        while True:
            try:
                # Wait for a notification
                msg = user_notifications[user_id].get(timeout=20)
                yield f"data: {json.dumps(msg)}\n\n"
            except queue.Empty:
                # Heartbeat to keep connection alive
                yield ": keep-alive\n\n"
            except Exception:
                break
                
    return Response(event_stream(), mimetype="text/event-stream")

@geo_bp.route('/states', methods=['GET'])
@require_api_key
def get_states():
    db = get_db()
    states = db.execute('''
        SELECT code, name, name_lower 
        FROM states 
        ORDER BY name ASC
    ''').fetchall()
    return jsonify({'states': [dict(s) for s in states]})

@geo_bp.route('/states/<state_id>/districts', methods=['GET'])
@require_api_key
def get_districts(state_id):
    db = get_db()
    state = db.execute('SELECT * FROM states WHERE id=? OR code=?', (state_id, state_id)).fetchone()
    if not state:
        return jsonify({'error': 'State not found'}), 404
        
    districts = db.execute('''
        SELECT d.id, d.code, d.name, COUNT(sd.id) as subdistrict_count
        FROM districts d
        LEFT JOIN subdistricts sd ON sd.district_id = d.id
        WHERE d.state_id=?
        GROUP BY d.id ORDER BY d.name
    ''', (state['id'],)).fetchall()
    
    result = [{'id': r['id'], 'code': r['code'], 'name': r['name'], 'subdistricts': r['subdistrict_count']} for r in districts]
    return jsonify({'state': {'id': state['id'], 'name': state['name']}, 'data': result, 'total': len(result)})

@geo_bp.route('/districts/<district_id>/subdistricts', methods=['GET'])
@require_api_key
def get_subdistricts(district_id):
    db = get_db()
    district = db.execute('SELECT * FROM districts WHERE id=? OR code=?', (district_id, district_id)).fetchone()
    if not district:
        return jsonify({'error': 'District not found'}), 404
        
    subs = db.execute('''
        SELECT sd.id, sd.code, sd.name
        FROM subdistricts sd
        WHERE sd.district_id=?
        ORDER BY sd.name
    ''', (district['id'],)).fetchall()
    
    result = [{'id': r['id'], 'code': r['code'], 'name': r['name']} for r in subs]
    return jsonify({'district': {'id': district['id'], 'name': district['name']}, 'data': result, 'total': len(result)})

@geo_bp.route('/villages/search', methods=['GET'])
@require_api_key
def search_villages():
    q = request.args.get('q', '').strip()
    limit = min(int(request.args.get('limit', 10)), 100)
    page = max(int(request.args.get('page', 1)), 1)
    offset = (page - 1) * limit
    
    if not q:
        return jsonify({'error': 'Query parameter "q" is required'}), 400
        
    db = get_db()
    
    # We use LIKE for simple prefix search, but we could use FTS5 for full-text
    # FTS5 approach (assuming we have villages_fts):
    try:
        results = db.execute('''
            SELECT v.code, v.name, v.formatted_address,
                   s.name as state, d.name as district, sd.name as subdistrict
            FROM villages v
            JOIN states s ON v.state_id = s.id
            JOIN districts d ON v.district_id = d.id
            JOIN subdistricts sd ON v.subdistrict_id = sd.id
            WHERE v.name_lower LIKE ?
            ORDER BY v.name ASC
            LIMIT ? OFFSET ?
        ''', (f'{q.lower()}%', limit, offset)).fetchall()
    except Exception as e:
        return jsonify({'error': str(e)}), 500
        
    return jsonify({
        'query': q,
        'page': page,
        'limit': limit,
        'results': [dict(r) for r in results]
    })

@geo_bp.route('/villages/autocomplete', methods=['GET'])
@require_api_key
def autocomplete_villages():
    q = request.args.get('q', '').strip()
    limit = min(int(request.args.get('limit', 5)), 20)
    
    if len(q) < 2:
        return jsonify({'suggestions': []})
        
    db = get_db()
    try:
        # FTS5 search
        results = db.execute('''
            SELECT code, name, formatted_address,
                   bm25(villages_fts) as score
            FROM villages_fts
            WHERE villages_fts MATCH ?
            ORDER BY score
            LIMIT ?
        ''', (f'{q}*', limit)).fetchall()
        
        return jsonify({
            'suggestions': [{'label': r['name'], 'formatted_address': r['formatted_address'], 'code': r['code']} for r in results]
        })
    except Exception as e:
        # Fallback to standard LIKE with context
        results = db.execute('''
            SELECT v.code, v.name, v.formatted_address,
                   s.name as state, d.name as district
            FROM villages v
            JOIN states s ON v.state_id = s.id
            JOIN districts d ON v.district_id = d.id
            WHERE v.name_lower LIKE ?
            ORDER BY v.name ASC
            LIMIT ?
        ''', (f'{q.lower()}%', limit)).fetchall()
        return jsonify({
            'suggestions': [{
                'label': r['name'], 
                'formatted_address': r['formatted_address'], 
                'code': r['code'],
                'state': r['state'],
                'district': r['district']
            } for r in results]
        })

@geo_bp.route('/villages/<village_code>', methods=['GET'])
@require_api_key
def get_village(village_code):
    db = get_db()
    v = db.execute('''
        SELECT v.code, v.name, v.formatted_address,
               s.code as state_code, s.name as state_name,
               d.code as district_code, d.name as district_name,
               sd.code as subdistrict_code, sd.name as subdistrict_name
        FROM villages v
        JOIN states s ON v.state_id = s.id
        JOIN districts d ON v.district_id = d.id
        JOIN subdistricts sd ON v.subdistrict_id = sd.id
        WHERE v.code = ?
    ''', (str(village_code),)).fetchone()
    
    if not v:
        return jsonify({'error': 'Village not found'}), 404
        
    v = dict(v)
    return jsonify({
        'village': {
            'code': v['code'], 'name': v['name'], 'formatted_address': v['formatted_address'],
            'state': {'code': v['state_code'], 'name': v['state_name']},
            'district': {'code': v['district_code'], 'name': v['district_name']},
            'subdistrict': {'code': v['subdistrict_code'], 'name': v['subdistrict_name']}
        }
    })

# UNIQUE FEATURE: Advanced Geo-Filtering
@geo_bp.route('/villages/advanced-search', methods=['GET'])
@require_api_key
def advanced_search():
    state = request.args.get('state', '').strip()
    district = request.args.get('district', '').strip()
    keyword = request.args.get('keyword', '').strip()
    limit = min(int(request.args.get('limit', 20)), 100)
    
    db = get_db()
    query = '''
        SELECT v.code, v.name, v.formatted_address,
               s.name as state, d.name as district
        FROM villages v
        JOIN states s ON v.state_id = s.id
        JOIN districts d ON v.district_id = d.id
        WHERE 1=1
    '''
    params = []
    
    if state:
        query += ' AND s.name_lower = ?'
        params.append(state.lower())
    if district:
        query += ' AND d.name_lower = ?'
        params.append(district.lower())
    if keyword:
        query += ' AND v.name_lower LIKE ?'
        params.append(f'%{keyword.lower()}%')
        
    query += ' ORDER BY v.name ASC LIMIT ?'
    params.append(limit)
    
    results = db.execute(query, params).fetchall()
    return jsonify({'results': [dict(r) for r in results], 'count': len(results)})
