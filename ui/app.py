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
import json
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
    generate_interactive_response,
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

# Prefer loading precomputed vectors if available; if index missing, build it from vectors
all_embeddings = None
main_index = None
all_meta = None

# try load metadata file produced by build script
meta_path = os.environ.get('KB_META') or 'sanaa_docs.jsonl'
if os.path.exists(meta_path):
    try:
        with open(meta_path, 'r', encoding='utf-8') as f:
            all_meta = [json.loads(l) for l in f if l.strip()]
        print(f'Loaded metadata from {meta_path} (count={len(all_meta)})', flush=True)
    except Exception as e:
        print('Warning: failed to load metadata file:', e, flush=True)

if os.path.exists("vectors.npy"):
    try:
        all_embeddings = np.load("vectors.npy")
        print(f'Loaded embeddings from vectors.npy (shape={all_embeddings.shape})', flush=True)
        if os.path.exists("faiss.index"):
            main_index = load_index("faiss.index")
            print('Loaded FAISS index from faiss.index', flush=True)
        else:
            main_index = create_faiss_index(all_embeddings)
            save_index(main_index)
            print('Created and saved FAISS index from vectors.npy', flush=True)
    except Exception as e:
        print('Warning: failed to load saved embeddings/index:', e, flush=True)
        all_embeddings = None
        main_index = None

        # Verify embedding dimension matches current model; if not, rebuild embeddings
        try:
            sample = "اختبار البعد"
            expected = None
            try:
                sample_vec = create_embeddings([sample], task_type="RETRIEVAL_DOCUMENT")
                expected = sample_vec.shape[1]
            except Exception:
                expected = None

            if expected is not None and all_embeddings is not None and all_embeddings.ndim == 2 and all_embeddings.shape[1] != expected:
                print(f'Embedding dimension mismatch: saved={all_embeddings.shape[1]} expected={expected}; rebuilding embeddings...', flush=True)
                all_embeddings = create_embeddings(
                    all_texts,
                    task_type="RETRIEVAL_DOCUMENT"
                )
                np.save("vectors.npy", all_embeddings)
                main_index = create_faiss_index(all_embeddings)
                save_index(main_index)
        except Exception as e:
            print('Warning: dimension check or rebuild failed:', e, flush=True)

if main_index is None:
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
            retrieved = []
            if main_index is not None and query_embedding is not None:
                distances, indices = search(main_index, query_embedding)
                for rank, i in enumerate(indices[0]):
                    score = float(distances[0][rank]) if distances is not None else None
                    # prefer metadata-backed snippet with source_field
                    if all_meta is not None and i < len(all_meta):
                        m = all_meta[i]
                        source_field = m.get('source_field', 'full')
                        if source_field == 'full':
                            # prefer description if present
                            snippet = m.get('description') or ' '.join([str(m.get(k, '')) for k in ['place_name', 'location', 'cost']])
                        else:
                            snippet = m.get(source_field) or ''
                        retrieved.append({'doc_id': m.get('doc_id', m.get('id')), 'place_name': m.get('place_name'), 'source_field': source_field, 'snippet': snippet, 'score': score})
                        context += (snippet or '') + "\n\n"
                    else:
                        # fallback to original documents list
                        if i < len(all_texts):
                            snippet = all_texts[i]
                            retrieved.append({'doc_id': i, 'place_name': None, 'source_field': 'full', 'snippet': snippet, 'score': score})
                            context += snippet + "\n\n"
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
        interactive_condition = False
        try:
            # call interactive generator when task indicates completion or when query is short/ambiguous
            if task == 'info_completer':
                interactive_condition = True
            if len(message.split()) < 5 or len(message) < 40:
                interactive_condition = True
        except Exception:
            interactive_condition = False

        if task == "compare":
            answer = compare_items(client, message, context)
        elif interactive_condition:
            try:
                answer = generate_interactive_response(client, message, context, history_text)
            except Exception as e:
                print('Interactive generation failed, falling back to normal generation:', e, flush=True)
                answer = generate_answer(client, message, context, task=task)
        else:
            answer = generate_answer(client, message, context, task=task)

        # save history
        try:
            save_message(session_id, 'assistant', str(answer))
        except Exception:
            pass

        # include retrieved docs metadata in response for UI display
        try:
            return jsonify({"reply": str(answer), "task": task, "retrieved": retrieved})
        except Exception:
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
    # Exclude developer/code-related tasks from public task list
    filtered = {k: v for k, v in TASK_CATEGORIES.items() if k not in ('analyze', 'code_fix')}
    return jsonify({
        'tasks': filtered,
        'description': 'فئات المهام المتاحة للمساعد السياحي'
    })


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=7860, debug=True)
