import os
import json
from threading import Lock

_history_path = os.path.join(os.path.dirname(__file__), 'data', 'chat_history.json')
_lock = Lock()

def init_db():
    os.makedirs(os.path.join(os.path.dirname(__file__), 'data'), exist_ok=True)
    if not os.path.exists(_history_path):
        with open(_history_path, 'w', encoding='utf-8') as f:
            json.dump({}, f, ensure_ascii=False, indent=2)


def _read_all():
    try:
        with _lock:
            with open(_history_path, 'r', encoding='utf-8') as f:
                return json.load(f)
    except Exception:
        return {}


def _write_all(data):
    with _lock:
        with open(_history_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)


def save_message(session_id, role, content):
    data = _read_all()
    msgs = data.get(session_id, [])
    msgs.append({'role': role, 'content': content})
    data[session_id] = msgs
    _write_all(data)


def get_messages(session_id, limit=None):
    data = _read_all()
    msgs = data.get(session_id, [])
    if limit:
        return msgs[-limit:]
    return msgs


def clear_history(session_id):
    data = _read_all()
    if session_id in data:
        data.pop(session_id)
        _write_all(data)
        return True
    return False
