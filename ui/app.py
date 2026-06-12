from flask import Flask, render_template, request, jsonify, Response, stream_with_context
import os
import sys
import numpy as np

try:
    from dotenv import load_dotenv
except ImportError:
    load_dotenv = None

PLACEHOLDER_API_KEYS = {
    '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',
    'changeme',
    'replace_with_your_api_key',
    'none',
    'null',
    '***',
}


def _sanitize_api_key(value):
    if not value:
        return None
    value = str(value).strip()
    if not value:
        return None
    normalized = value.lower()
    if any(placeholder in normalized for placeholder in PLACEHOLDER_API_KEYS):
        return None
    return value

if load_dotenv:
    load_dotenv(override=True)

sys.path.insert(0, os.path.dirname(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from processing.data_loader import load_data
from embedding.embedder import create_embeddings
from retrieval.search_engine import (
    create_faiss_index,
    load_index,
    save_index,
    search
)

from agents.agent_router import detect_task, TASK_CATEGORIES

from generation.generator import (
    generate_answer,
    compare_items,
)

from embedding.embedder import get_client
from storage import init_db, save_message, clear_history, get_messages

app = Flask(__name__, template_folder="templates", static_folder="static")


# Use shared client factory from embedder (reads OPENROUTER_API_KEY)
client = get_client()


# ====== LLM API health check ======
def check_llm_api():
    # simple check: OpenRouter client created?
    if client is None:
        return {'ok': False, 'msg': 'OpenRouter client not initialized (set OPENROUTER_API_KEY)'}
    return {'ok': True, 'msg': 'OpenRouter client present'}


# check at startup and warn
_llm_status = check_llm_api()
if not _llm_status.get('ok'):
    print('تحذير: فحص OpenRouter API فشل:', _llm_status)


# ====== Load data and embeddings / index (one-time at startup) ======
all_texts = load_data()

if os.path.exists("vectors.npy") and os.path.exists("faiss.index"):
    all_embeddings = np.load("vectors.npy")
    main_index = load_index("faiss.index")
else:
    try:
        all_embeddings = create_embeddings(
            all_texts,
            task_type="RETRIEVAL_DOCUMENT"
        )
        np.save("vectors.npy", all_embeddings)
        main_index = create_faiss_index(all_embeddings)
        save_index(main_index)
    except Exception as e:
        print('Warning: failed to build embeddings at startup:', e, flush=True)
        all_embeddings = None
        main_index = None
init_db()


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/api/chat', methods=['POST'])
def chat():
    """معالج الرسائل الرئيسي"""
    data = request.get_json() or {}
    message = data.get('message', '').strip()
    session_id = data.get('session_id') or 'default'
    stream = bool(data.get('stream', False))
    print('api/chat called', {'message': message, 'session_id': session_id, 'stream': stream}, flush=True)
    if not message:
        return jsonify({"reply": "اكتب رسالة لتلقي رد."})

    # If OpenRouter client isn't configured, return a helpful error
    if client is None:
        return jsonify({"reply": "مفتاح OpenRouter غير مهيأ. عيّن متغيّر البيئة OPENROUTER_API_KEY ثم أعد تشغيل الخادم."})

    try:
        # تحديد المهمة
        task = detect_task(client, message)

        # تحميل سجل المحادثة السابق لتحسين السياق
        history_messages = get_messages(session_id, limit=20)
        history_text = "\n".join(
            f"{'المستخدم' if msg['role'] == 'user' else 'المساعد'}: {msg['content']}"
            for msg in history_messages
        )

        # البحث في قاعدة المعرفة
        context = ""
        try:
            query_embedding = create_embeddings([message], task_type="RETRIEVAL_QUERY")
            if main_index is not None and query_embedding is not None:
                distances, indices = search(main_index, query_embedding)
                for i in indices[0]:
                    context += all_texts[i] + "\n\n"
        except Exception as e:
            print('Warning: retrieval embedding failed:', e, flush=True)

        if history_text:
            context = f"سجل المحادثة السابقة:\n{history_text}\n\nالمعلومات المسترجعة:\n{context}"
        else:
            context = f"المعلومات المسترجعة:\n{context}"

        # حفظ رسالة المستخدم قبل المعالجة
        try:
            save_message(session_id, 'user', message)
        except Exception:
            pass

        # توليد الإجابة حسب المهمة (نستخدم دوال generator المباشرة)
        if task == "comparison":
            answer = compare_items(client, message, context)
        else:
            answer = generate_answer(client, message, context)

        # save history
        try:
            save_message(session_id, 'assistant', str(answer))
        except Exception:
            pass

        return jsonify({"reply": str(answer), "task": task})

    except Exception as e:
        error_str = str(e)
        if 'OpenRouter' in error_str or 'openrouter' in error_str:
            return jsonify({"reply": error_str})
        return jsonify({"reply": "عذراً، حدث خطأ في الاتصال. تأكد من إعداد متغيّر البيئة OPENROUTER_API_KEY وصلاحية المفتاح.\n\nالخطأ: " + error_str})

@app.route('/api/clear_history', methods=['POST'])
def api_clear_history():
    data = request.get_json() or {}
    session_id = data.get('session_id') or 'default'
    try:
        clear_history(session_id)
        return jsonify({'ok': True})
    except Exception as e:
        return jsonify({'ok': False, 'error': str(e)})


@app.route('/api/llm_status', methods=['GET'])
def api_llm_status():
    return jsonify(check_llm_api())


@app.route('/api/debug_provider', methods=['GET'])
def api_debug_provider():
    try:
        return jsonify({'openrouter_key_set': bool(os.getenv('OPENROUTER_API_KEY'))})
    except Exception as e:
        return jsonify({'error': str(e)})


@app.route('/api/history', methods=['POST'])
def api_history():
    data = request.get_json() or {}
    session_id = data.get('session_id') or 'default'
    try:
        msgs = get_messages(session_id)
        return jsonify({'ok': True, 'messages': msgs})
    except Exception as e:
        return jsonify({'ok': False, 'error': str(e), 'messages': []})


@app.route('/api/tasks', methods=['GET'])
def api_tasks():
    """إرجاع قائمة المهام والتصنيفات المتاحة"""
    return jsonify({
        'tasks': TASK_CATEGORIES,
        'description': 'فئات المهام المتاحة للمساعد السياحي'
    })


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=7860, debug=True)
