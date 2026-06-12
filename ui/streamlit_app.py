import streamlit as st
import requests
import os
from datetime import datetime

st.set_page_config(page_title="مساعد سنا - Streamlit", layout='wide')

API_DEFAULT = os.getenv('CHAT_API_URL', 'http://localhost:7860/api/chat')

if 'messages' not in st.session_state:
    st.session_state.messages = []
if 'session_id' not in st.session_state:
    st.session_state.session_id = os.getenv('SANAA_SESSION_ID', '')

with st.sidebar:
    st.title('إعدادات')
    api_url = st.text_input('API URL', API_DEFAULT)
    sid = st.text_input('Session ID (اختياري)', st.session_state.session_id)
    if sid:
        st.session_state.session_id = sid
    if st.button('مسح السجل المحلي'):
        st.session_state.messages = []

st.title('مساعد سنا — واجهة دردشة (Streamlit)')

def append(role, text):
    st.session_state.messages.append({'role': role, 'text': text, 'ts': datetime.utcnow().isoformat()})

def send_message(text):
    payload = {'message': text}
    if st.session_state.session_id:
        payload['session_id'] = st.session_state.session_id
    try:
        resp = requests.post(api_url, json=payload, timeout=30)
        data = resp.json()
        return data.get('reply', 'لا توجد استجابة')
    except Exception as e:
        return f'خطأ في الاتصال: {e}'

cols = st.columns((3,1))
with cols[0]:
    user_input = st.text_input('اكتب رسالتك هنا...', key='user_input')
with cols[1]:
    if st.button('إرسال'):
        if user_input:
            append('user', user_input)
            reply = send_message(user_input)
            append('assistant', reply)
            st.session_state.user_input = ''

st.markdown('---')

for msg in st.session_state.messages:
    role = msg['role']
    text = msg['text']
    ts = msg.get('ts')
    if role == 'user':
        st.markdown(f"**أنت** <span style='color:#9aa6b2;font-size:12px'> {ts}</span>\n\n{text}", unsafe_allow_html=True)
    else:
        st.markdown(f"**المساعد** <span style='color:#9aa6b2;font-size:12px'> {ts}</span>\n\n{text}", unsafe_allow_html=True)
