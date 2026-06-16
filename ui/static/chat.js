const form = document.getElementById('chat-form');
const input = document.getElementById('message-input');
const messages = document.getElementById('messages');
const clearBtn = document.getElementById('clear-btn');
const tasksList = document.getElementById('tasks-list');

function uuidv4(){
  return ([1e7]+-1e3+-4e3+-8e3+-1e11).replace(/[018]/g,c=>(
    c ^ crypto.getRandomValues(new Uint8Array(1))[0] & 15 >> c / 4
  ).toString(16));
}

let session_id = localStorage.getItem('sanaa_session_id');
if(!session_id){ session_id = uuidv4(); localStorage.setItem('sanaa_session_id', session_id); }

// toggle for showing retrieved snippets
let showRetrieved = localStorage.getItem('sanaa_show_retrieved');
if(showRetrieved === null) showRetrieved = '1';
showRetrieved = showRetrieved === '1';

function updateToggleButton(){
  const btn = document.getElementById('toggle-retrieved-btn');
  if(!btn) return;
  btn.textContent = showRetrieved ? 'إخفاء المقتطفات' : 'عرض المقتطفات';
  btn.setAttribute('aria-checked', showRetrieved ? 'true' : 'false');
  btn.classList.toggle('active', showRetrieved);
}

document.addEventListener('DOMContentLoaded', ()=>{
  const btn = document.getElementById('toggle-retrieved-btn');
  if(btn){
    updateToggleButton();
    btn.addEventListener('click', ()=>{
      showRetrieved = !showRetrieved;
      localStorage.setItem('sanaa_show_retrieved', showRetrieved ? '1' : '0');
      updateToggleButton();
    });
  }
});

const quickPrompts = [
  { label: '🔍 ابحث عن وجهات سياحية', prompt: 'أريد اقتراحات لأفضل وجهات سياحية في اليمن مع تفاصيل عن الأنشطة والمواصلات.' },
  { label: '📋 خطط رحلة متكاملة', prompt: 'خطط لي رحلة سياحية لمدة 4 أيام في صنعاء مع ميزانية معتدلة.' },
  { label: '⚖️ قارن بين الخيارات', prompt: 'قارن بين فندق موفنبيك وفندق برج صنعاء من حيث الموقع والسعر والخدمات.' },
  { label: '🗺️ ابنِ جدول السفر', prompt: 'أنشئ جدول سفر لمدة 3 أيام في صنعاء يشمل معالم سياحية ومطاعم.' },
  { label: '💰 احسب الميزانية', prompt: 'ساعدني في تقدير ميزانية رحلة سياحية لشخصين لمدة 5 أيام في صنعاء.' },
];

function renderQuickPrompts(){
  const quickPromptsList = document.getElementById('quick-prompts');
  if(!quickPromptsList) return;
  quickPromptsList.innerHTML = '';
  quickPrompts.forEach(item => {
    const el = document.createElement('li');
    el.textContent = item.label;
    el.dataset.prompt = item.prompt;
    el.addEventListener('click', () => {
      input.value = item.prompt;
      input.focus();
    });
    quickPromptsList.appendChild(el);
  });
}

// تحميل قائمة المهام
async function loadTasks(){
  try{
    const res = await fetch('/api/tasks');
    const data = await res.json();
    if(data.tasks && tasksList){
      tasksList.innerHTML = '';
      Object.entries(data.tasks).forEach(([key, label]) => {
        const el = document.createElement('div');
        el.className = 'task-item';
        el.innerHTML = `<span class="task-key">${key}</span><br><small>${label}</small>`;
        el.addEventListener('click', () => {
          input.value = '';
          input.placeholder = `اسأل عن: ${label}`;
          input.focus();
        });
        tasksList.appendChild(el);
      });
    }
  }catch(e){
    console.warn('tasks load failed', e);
  }
}

async function loadHistory(){
  try{
    const res = await fetch('/api/history', {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({session_id})});
    const data = await res.json();
    if(data.ok && data.messages.length > 0){
      messages.innerHTML = ''; // clear welcome
      data.messages.forEach(m=>{
        appendMessage(m.content, m.role==='user' ? 'user' : 'assistant', m.created_at);
      })
    }
  }catch(e){console.warn('history load failed', e)}
}

function appendMessage(text, cls, ts){
  const el = document.createElement('div');
  el.className = `msg ${cls}`;
  
  // تنسيق النص - معالجة الأرقام والنقاط
  let formatted = text;
  if(cls === 'assistant'){
    // جعل النص أكثر قراءة
    formatted = formatted
      .replace(/^\d+\.\s+/gm, '<strong>•</strong> ')
      .replace(/\n/g, '<br>');
  }
  
  const ts_str = ts ? new Date(ts).toLocaleString('ar-EG') : new Date().toLocaleString('ar-EG');
  el.innerHTML = `<div class="msg-content">${formatted}</div><span class="ts">${ts_str}</span>`;
  messages.appendChild(el);
  messages.scrollTop = messages.scrollHeight;
}

form.addEventListener('submit', async (e)=>{
  e.preventDefault();
  const text = input.value.trim();
  if(!text) return;
  
  appendMessage(text, 'user');
  input.value = '';

  const typing = document.createElement('div');
  typing.className = 'msg assistant typing';
  typing.innerHTML = '<span class="typing-indicator">⏳ جاري التفكير...</span>';
  messages.appendChild(typing);
  messages.scrollTop = messages.scrollHeight;

  try{
    const res = await fetch('/api/chat', {
      method:'POST',
      headers:{'Content-Type':'application/json'},
      body:JSON.stringify({message:text, session_id, stream: false})
    });

    const contentType = res.headers.get('Content-Type') || '';
    if(contentType.includes('application/json')){
      const data = await res.json();
      typing.remove();

      let taskInfo = '';
      if(data.task){
        taskInfo = ` <small style="color:#999">[${data.task}]</small>`;
      }
      appendMessage((data.reply || 'لا توجد استجابة') + taskInfo, 'assistant');

      // show retrieved snippets with descriptive Arabic labels for both place and source_field
      if(showRetrieved && data.retrieved && Array.isArray(data.retrieved) && data.retrieved.length){
        const FIELD_LABELS = {
          'full': 'المحتوى الكامل',
          'description': 'الوصف',
          'location': 'الموقع',
          'cost': 'التكلفة',
          'place_name': 'اسم المكان'
        };

        const container = document.createElement('div');
        container.className = 'retrieved-list';
        data.retrieved.forEach(item => {
          const itemEl = document.createElement('div');
          itemEl.className = 'retrieved-item';
          const src = item.source_field || 'full';
          const srcLabel = FIELD_LABELS[src] || src;
          const placeLabel = item.place_name ? `<strong>اسم المكان:</strong> ${item.place_name}` : '';
          const sourceLabelHtml = `<strong>المصدر:</strong> ${srcLabel}`;
          const header = placeLabel ? `${placeLabel} — ${sourceLabelHtml}` : sourceLabelHtml;
          itemEl.innerHTML = `<div class="retrieved-title">${header}</div><div class="retrieved-snippet">${(item.snippet||'').replace(/\n/g,'<br>')}</div>`;
          container.appendChild(itemEl);
        });
        messages.appendChild(container);
        messages.scrollTop = messages.scrollHeight;
      }
      return;
    }

    const reader = res.body.getReader();
    const decoder = new TextDecoder();
    let chunkText = '';
    const assistantEl = document.createElement('div');
    assistantEl.className = 'msg assistant';
    messages.appendChild(assistantEl);

    while(true){
      const {done, value} = await reader.read();
      if(done) break;
      chunkText += decoder.decode(value, {stream: true});
      assistantEl.innerHTML = `<div class="msg-content">${chunkText.replace(/\n/g,'<br>')}</div><span class="ts">${new Date().toLocaleString('ar-EG')}</span>`;
      messages.scrollTop = messages.scrollHeight;
    }

    typing.remove();
    if(!chunkText.trim()){
      assistantEl.innerHTML = '<div class="msg-content">لا توجد استجابة</div><span class="ts">' + new Date().toLocaleString('ar-EG') + '</span>';
    }
  }catch(err){
    typing.remove();
    appendMessage('❌ حدث خطأ أثناء الاتصال بالخادم. تحقق من الاتصال بالإنترنت.', 'assistant');
    console.error(err);
  }
});

clearBtn.addEventListener('click', async ()=>{
  if(!confirm('هل تريد مسح المحادثة كاملة؟')) return;
  try{
    await fetch('/api/clear_history', {method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify({session_id})});
    messages.innerHTML = `
      <div class="welcome-message">
        <h3>👋 أهلاً وسهلاً!</h3>
        <p>اسألني عن أي شيء يتعلق برحلتك:</p>
        <ul id="quick-prompts" class="quick-prompts"></ul>
      </div>
    `;
    renderQuickPrompts();
  }catch(e){
    appendMessage('❌ فشل مسح المحادثة.', 'assistant');
  }
});

// تحميل البيانات عند البدء
renderQuickPrompts();
loadTasks();
loadHistory();
