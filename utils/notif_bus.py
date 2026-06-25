import queue
from datetime import datetime

# Global storage for SSE notifications
user_notifications = {}

def push_notification(user_id, message, msg_type='info'):
    """Push a notification to a specific user's queue"""
    if user_id in user_notifications:
        try:
            user_notifications[user_id].put_nowait({
                'message': message,
                'type': msg_type,
                'timestamp': datetime.now().isoformat()
            })
        except queue.Full:
            # Drop oldest if full
            try:
                user_notifications[user_id].get_nowait()
                user_notifications[user_id].put_nowait({
                    'message': message,
                    'type': msg_type,
                    'timestamp': datetime.now().isoformat()
                })
            except: pass
