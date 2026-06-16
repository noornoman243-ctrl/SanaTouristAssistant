import streamlit as st
import requests
import os
import sys
import time
import json
from datetime import datetime

# Guard for running with `python` vs `streamlit run`
try:
    from streamlit.runtime.scriptrunner import get_script_run_ctx
    if get_script_run_ctx() is None:
        print("Please run this app with: streamlit run ui/streamlit_app.py")
        sys.exit(0)
except Exception:
    pass

st.set_page_config(page_title="مساعد سنا - دردشة", layout='wide')

ROOT = os.path.dirname(__file__)
STATIC_CSS = os.path.join(ROOT, 'static', 'style.css')
css = ''
if os.path.exists(STATIC_CSS):
    try:
        with open(STATIC_CSS, 'r', encoding='utf-8') as f:
            css = f.read()
    except Exception:
        css = ''

# --- Backend initialization (moved from ui/app.py) ---
import numpy as np
try:
    from dotenv import load_dotenv
except Exception:
    load_dotenv = None

if load_dotenv:
    load_dotenv(override=True)

sys.path.insert(0, os.path.dirname(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from processing.data_loader import load_data
import json as _json
from embedding.embedder import create_embeddings
from retrieval.search_engine import (
    create_faiss_index,
    load_index,
    save_index,
    search,
)

from agents.agent_router import detect_task, TASK_CATEGORIES

from generation.generator import (
    generate_answer,
    compare_items,
    generate_interactive_response,
)
from generation.generator import (
    generate_answer_stream,
    generate_interactive_response_stream,
)

from embedding.embedder import get_client
from storage import init_db, save_message, clear_history, get_messages

# Create shared client (reads OPENROUTER_API_KEY from env)
client = get_client()

def check_llm_api():
    if client is None:
        return {'ok': False, 'msg': 'OpenRouter client not initialized (set OPENROUTER_API_KEY)'}
    return {'ok': True, 'msg': 'OpenRouter client present'}

# Startup: load data, embeddings and index similar to app.py
all_texts = load_data()
all_embeddings = None
main_index = None
all_meta = None

meta_path = os.environ.get('KB_META') or 'sanaa_docs.jsonl'
if os.path.exists(meta_path):
    try:
        with open(meta_path, 'r', encoding='utf-8') as f:
            all_meta = [ _json.loads(l) for l in f if l.strip() ]
    except Exception:
        all_meta = None

# load vectors if present
if os.path.exists('vectors.npy'):
    try:
        all_embeddings = np.load('vectors.npy')
        if os.path.exists('faiss.index'):
            main_index = load_index('faiss.index')
        else:
            main_index = create_faiss_index(all_embeddings)
            save_index(main_index)
    except Exception:
        all_embeddings = None
        main_index = None

if main_index is None:
    try:
        all_embeddings = create_embeddings(all_texts, task_type='RETRIEVAL_DOCUMENT')
        np.save('vectors.npy', all_embeddings)
        main_index = create_faiss_index(all_embeddings)
        save_index(main_index)
    except Exception:
        all_embeddings = None
        main_index = None

init_db()


def process_message(message, session_id='default', stream=False):
    """Local replacement for /api/chat logic. Returns dict with reply, task and retrieved list."""
    if not message:
        return {"reply": "اكتب رسالة لتلقي رد."}
    if client is None:
        return {"reply": "مفتاح OpenRouter غير مهيأ. عيّن متغيّر البيئة OPENROUTER_API_KEY ثم أعد تشغيل التطبيق."}

    try:
        task = detect_task(client, message)

        history_messages = get_messages(session_id, limit=20)
        history_text = "\n".join(
            f"{('المستخدم' if msg['role']=='user' else 'المساعد')}: {msg['content']}" for msg in history_messages
        )

        context = ""
        retrieved = []
        try:
            query_embedding = create_embeddings([message], task_type='RETRIEVAL_QUERY')
            if main_index is not None and query_embedding is not None:
                distances, indices = search(main_index, query_embedding)
                for rank, i in enumerate(indices[0]):
                    score = float(distances[0][rank]) if distances is not None else None
                    if all_meta is not None and i < len(all_meta):
                        m = all_meta[i]
                        source_field = m.get('source_field', 'full')
                        if source_field == 'full':
                            snippet = m.get('description') or ' '.join([str(m.get(k, '')) for k in ['place_name','location','cost']])
                        else:
                            snippet = m.get(source_field) or ''
                        retrieved.append({'doc_id': m.get('doc_id', m.get('id')), 'place_name': m.get('place_name'), 'source_field': source_field, 'snippet': snippet, 'score': score})
                        context += (snippet or '') + "\n\n"
                    else:
                        if i < len(all_texts):
                            snippet = all_texts[i]
                            retrieved.append({'doc_id': i, 'place_name': None, 'source_field': 'full', 'snippet': snippet, 'score': score})
                            context += snippet + "\n\n"
        except Exception:
            pass

        if history_text:
            context = f"سجل المحادثة السابقة:\n{history_text}\n\nالمعلومات المسترجعة:\n{context}"
        else:
            context = f"المعلومات المسترجعة:\n{context}"

        try:
            save_message(session_id, 'user', message)
        except Exception:
            pass

        interactive_condition = False
        try:
            if task == 'info_completer':
                interactive_condition = True
            if len(message.split()) < 5 or len(message) < 40:
                interactive_condition = True
        except Exception:
            interactive_condition = False

        if task == 'compare':
            answer = compare_items(client, message, context)
        elif interactive_condition:
            try:
                answer = generate_interactive_response(client, message, context, history_text)
            except Exception:
                answer = generate_answer(client, message, context, task=task)
        else:
            answer = generate_answer(client, message, context, task=task)

        try:
            save_message(session_id, 'assistant', str(answer))
        except Exception:
            pass

        try:
            return {"reply": str(answer), "task": task, "retrieved": retrieved}
        except Exception:
            return {"reply": str(answer), "task": task}

    except Exception as e:
        error_str = str(e)
        if 'openrouter' in error_str.lower():
            return {"reply": error_str}
        return {"reply": "عذراً، حدث خطأ في المعالجة: " + error_str}


def process_message_stream(message, session_id='default'):
    """Streamed version of message processing. Yields text chunks as they arrive."""
    if not message:
        yield "اكتب رسالة لتلقي رد."
        return
    if client is None:
        yield "مفتاح OpenRouter غير مهيأ. عيّن متغيّر البيئة OPENROUTER_API_KEY ثم أعد تشغيل التطبيق."
        return

    try:
        task = detect_task(client, message)

        history_messages = get_messages(session_id, limit=20)
        history_text = "\n".join(
            f"{('المستخدم' if msg['role']=='user' else 'المساعد')}: {msg['content']}" for msg in history_messages
        )

        context = ""
        retrieved = []
        try:
            query_embedding = create_embeddings([message], task_type='RETRIEVAL_QUERY')
            if main_index is not None and query_embedding is not None:
                distances, indices = search(main_index, query_embedding)
                for rank, i in enumerate(indices[0]):
                    score = float(distances[0][rank]) if distances is not None else None
                    if all_meta is not None and i < len(all_meta):
                        m = all_meta[i]
                        source_field = m.get('source_field', 'full')
                        if source_field == 'full':
                            snippet = m.get('description') or ' '.join([str(m.get(k, '')) for k in ['place_name','location','cost']])
                        else:
                            snippet = m.get(source_field) or ''
                        retrieved.append({'doc_id': m.get('doc_id', m.get('id')), 'place_name': m.get('place_name'), 'source_field': source_field, 'snippet': snippet, 'score': score})
                        context += (snippet or '') + "\n\n"
                    else:
                        if i < len(all_texts):
                            snippet = all_texts[i]
                            retrieved.append({'doc_id': i, 'place_name': None, 'source_field': 'full', 'snippet': snippet, 'score': score})
                            context += snippet + "\n\n"
        except Exception:
            pass

        if history_text:
            context = f"سجل المحادثة السابقة:\n{history_text}\n\nالمعلومات المسترجعة:\n{context}"
        else:
            context = f"المعلومات المسترجعة:\n{context}"

        try:
            save_message(session_id, 'user', message)
        except Exception:
            pass

        interactive_condition = False
        try:
            if task == 'info_completer':
                interactive_condition = True
            if len(message.split()) < 5 or len(message) < 40:
                interactive_condition = True
        except Exception:
            interactive_condition = False

        # choose streaming generator
        gen = None
        if task == 'compare':
            # no streaming comparator; use synchronous
            full = compare_items(client, message, context)
            yield full
            try:
                save_message(session_id, 'assistant', str(full))
            except Exception:
                pass
            return
        elif interactive_condition:
            try:
                gen = generate_interactive_response_stream(client, message, context, history_text)
            except Exception:
                gen = generate_answer_stream(client, message, context, task=task)
        else:
            gen = generate_answer_stream(client, message, context, task=task)

        full_answer = ''
        try:
            for piece in gen:
                try:
                    txt = str(piece)
                except Exception:
                    txt = ''
                full_answer += txt
                yield txt
        finally:
            try:
                save_message(session_id, 'assistant', str(full_answer))
            except Exception:
                pass

    except Exception as e:
        error_str = str(e)
        if 'openrouter' in error_str.lower():
            yield error_str
            return
        yield "عذراً، حدث خطأ في المعالجة: " + error_str

# --- End backend init ---

# Avatar and minor tweaks CSS
avatar_css = '''
.avatar{width:36px;height:36px;border-radius:50%;display:inline-flex;align-items:center;justify-content:center;margin-right:10px}
.msg-row{display:flex;align-items:flex-start;gap:10px}
.msg.user .avatar{order:2;margin-left:10px;margin-right:0}
.msg.user .msg-content{border-top-right-radius:4px}
'''

# Inject CSS
if css:
    st.markdown(f"<style>{css}\n{avatar_css}</style>", unsafe_allow_html=True)
else:
    st.markdown(f"<style>{avatar_css}</style>", unsafe_allow_html=True)

API_DEFAULT = os.getenv('CHAT_API_URL', 'internal')
if 'messages' not in st.session_state:
    st.session_state.messages = []
if 'session_id' not in st.session_state:
    st.session_state.session_id = os.getenv('SANAA_SESSION_ID', '')

# Sidebar
with st.sidebar:
    st.markdown('<div class="brand">مساعد سنا</div>', unsafe_allow_html=True)
    api_url = st.text_input('API URL', API_DEFAULT)
    sid = st.text_input('Session ID (اختياري)', st.session_state.get('session_id', ''))
    if sid:
        st.session_state.session_id = sid
    theme = st.selectbox('النمط', options=['داكن','فاتح'], index=0)
    if st.button('مسح السجل المحلي'):
        st.session_state.messages = []
    st.markdown('---')
    st.markdown('<h3>مهام سريعة</h3>', unsafe_allow_html=True)
    tasks = []
    try:
        # local tasks
        tasks = list(TASK_CATEGORIES.items())
    except Exception:
        tasks = []
    if tasks:
        for key, label in tasks[:6]:
            if st.button(f'{label} ({key})'):
                st.session_state.composer_text = f"{label}"

    st.markdown('<small>اضغط زر إرسال أو استخدم Enter</small>', unsafe_allow_html=True)

# Layout
cols = st.columns([1,3])
with cols[0]:
    st.empty()
with cols[1]:
    st.markdown('<div class="app"><div class="chat-panel">', unsafe_allow_html=True)
    st.markdown('<div class="chat-header"><div class="header-content"><h2>مساعد سنا</h2><p>اسأل عن الأماكن والخدمات السياحية</p></div><div class="header-actions"><button class="btn-clear" id="clear-js">مسح</button></div></div>', unsafe_allow_html=True)

    messages_container = st.container()
    with messages_container:
        msgs = get_messages(st.session_state.get('session_id') or 'default')
        if not msgs and not st.session_state.messages:
            st.markdown("""
            <div class="welcome-message">
              <h3>👋 أهلاً وسهلاً!</h3>
              <p>اسألني عن أي شيء يتعلق برحلتك.</p>
              <ul id="quick-prompts" class="quick-prompts"></ul>
            </div>
            """, unsafe_allow_html=True)
        else:
            # combine persisted history with current session messages
            for m in msgs:
                role = m.get('role')
                text = m.get('content')
                ts = m.get('created_at')
                avatar = '🧑' if role == 'user' else '🤖'
                if role == 'user':
                    st.markdown(f"<div class=\"msg-row\"><div class=\"msg user\"><div style='display:flex;align-items:center;gap:10px'><div class=\"msg-content\">{text}</div><div class=\"avatar\">{avatar}</div></div><span class=\"ts\">{ts}</span></div></div>", unsafe_allow_html=True)
                else:
                    st.markdown(f"<div class=\"msg-row\"><div class=\"msg assistant\"><div style='display:flex;align-items:center;gap:10px'><div class=\"avatar\">{avatar}</div><div class=\"msg-content\">{text}</div></div><span class=\"ts\">{ts}</span></div></div>", unsafe_allow_html=True)
            for m in st.session_state.messages:
                role = m.get('role')
                text = m.get('text')
                ts = m.get('ts')
                avatar = '🧑' if role == 'user' else '🤖'
                if role == 'user':
                    st.markdown(f"<div class=\"msg-row\"><div class=\"msg user\"><div style='display:flex;align-items:center;gap:10px'><div class=\"msg-content\">{text}</div><div class=\"avatar\">{avatar}</div></div><span class=\"ts\">{ts}</span></div></div>", unsafe_allow_html=True)
                else:
                    st.markdown(f"<div class=\"msg-row\"><div class=\"msg assistant\"><div style='display:flex;align-items:center;gap:10px'><div class=\"avatar\">{avatar}</div><div class=\"msg-content\">{text}</div></div><span class=\"ts\">{ts}</span></div></div>", unsafe_allow_html=True)

    st.markdown('</div></div>', unsafe_allow_html=True)

    composer_col1, composer_col2 = st.columns([5,1])
    with composer_col1:
        st.text_input('', key='user_input', placeholder='اكتب رسالتك هنا...')
    # define callback that is allowed to modify the widget key
    def handle_send_cb():
        msg = st.session_state.get('user_input', '').strip()
        if not msg:
            return
        # clear widget value inside callback (allowed)
        st.session_state['user_input'] = ''
        # append user message and mark pending
        st.session_state.messages.append({'role':'user','text':msg,'ts':datetime.utcnow().isoformat()})
        st.session_state['pending_msg'] = msg
        st.session_state['pending'] = True

    with composer_col2:
        st.button('إرسال', on_click=handle_send_cb)

    # If pending, perform backend call and streaming display (runs in main script, not callback)
    if st.session_state.get('pending'):
        placeholder = st.empty()
        placeholder.markdown("<div class='msg assistant typing'><span class='typing-indicator'>⏳ جاري التفكير...</span></div>", unsafe_allow_html=True)
        try:
            msg = st.session_state.pop('pending_msg', '')
            st.session_state['pending'] = False
            session_id = st.session_state.get('session_id') or 'default'
            # If client is configured, stream directly from the LLM; otherwise use synchronous fallback
            stream_placeholder = st.empty()
            display = ''
            if client is not None:
                for piece in process_message_stream(msg, session_id=session_id):
                    display += piece
                    html_display = display.replace('\n', '<br>')
                    stream_placeholder.markdown(f"<div class='msg assistant'><div class='msg-content'>{html_display}</div><span class='ts'>{datetime.utcnow().isoformat()}</span></div>", unsafe_allow_html=True)
                    time.sleep(0.01)
                st.session_state.messages.append({'role':'assistant','text':display,'ts':datetime.utcnow().isoformat()})
                placeholder.empty()
            else:
                data = process_message(msg, session_id=session_id, stream=False)
                reply = data.get('reply', 'لا توجد استجابة')
                # streaming reveal (local simulated)
                stream_placeholder = st.empty()
                display = ''
                for ch in reply:
                    display += ch
                    html_display = display.replace('\n', '<br>')
                    stream_placeholder.markdown(f"<div class='msg assistant'><div class='msg-content'>{html_display}</div><span class='ts'>{datetime.utcnow().isoformat()}</span></div>", unsafe_allow_html=True)
                    time.sleep(0.01)
                st.session_state.messages.append({'role':'assistant','text':reply,'ts':datetime.utcnow().isoformat()})
                placeholder.empty()
        except Exception as e:
            placeholder.markdown(f"<div class='msg assistant'><div class='msg-content'>خطأ في الاتصال: {e}</div><span class='ts'>{datetime.utcnow().isoformat()}</span></div>", unsafe_allow_html=True)

    # export
    if st.button('تصدير المحادثة'):
        data = json.dumps(st.session_state.messages, ensure_ascii=False, indent=2)
        st.download_button('تحميل JSON', data, file_name='conversation.json', mime='application/json')

st.markdown('<div style="height:8px"></div>', unsafe_allow_html=True)
