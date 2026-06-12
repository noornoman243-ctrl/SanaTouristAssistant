# ملف التوافق مع قالب المشاريع — Sanaa Travel RAG

هذا الملف يطابق بنية المشروع مع القالب الإلزامي ويقدم خطوات سريعة للتشغيل والتحسين.

## 1) Knowledge Base
- موقع الملفات: `data/`
- أمثلة: `places_enriched.csv`, `places_enriched.jsonl`, `sanaa_detailed_50.csv`, `yemen_tourism_generated.csv`.

حالة: موجودة.

## 2) Data Processing Pipeline
- ملف رئيسي: `processing/data_loader.py` يحتوي على:
  - `load_data()` لقراءة CSV/JSONL/XLSX.
  - `clean_dataframe()` و`create_documents()` و`chunk_text()` لتحضير الـ chunks.

حالة: موجودة ومتكاملة.

## 3) Embeddings & Vector Store
- ملف التضمين: `embedding/embedder.py` (OpenRouter/embeddings).
- مكتبة الفهرسة: `retrieval/search_engine.py` (FAISS create/search/save/load).
- ملفات محفوظة: `vectors.npy`, `faiss.index` (مستبعدة في `.gitignore`).

حالة: موجودة.

## 4) RAG Pipeline
- المَجمُوع: `main.py` يدمج التحميل → التضمين → الفهرسة → البحث → بناء السياق → التوليد.
- وظائف التوليد: `generation/generator.py` (generate_answer, compare_items).

حالة: موجودة.

## 5) AI Agent
- ملف: `agents/agent_router.py` يحتوي `detect_task()` وفئات المهام.
- يُستخدم في `main.py` و`ui/app.py` لتحديد نوع المعالجة.

حالة: موجودة.

## 6) Web Interface
- Backend: `ui/app.py` (Flask, API: `/api/chat`).
- Frontend: `ui/streamlit_app.py` (Streamlit client) و`ui/templates/index.html` + `ui/static/chat.js`.

حالة: موجودة.

## 7) Deployment
- `Dockerfile` لبناء صورة تشغّل `main.py`.
- `requirements.txt` وقالب CI في `.github/workflows/ci.yml` و`scripts/ci_smoke_test.py`.

حالة: موجودة.

## ملفات مساعدة
- `storage.py` يحفظ المحادثات في `data/chat_history.json`.
- `scripts/configure_openrouter.py` لإعداد متغيّر البيئة.

## الصيغة المقترحة لعنوان التكليف النهائي
نقترح العنوان التالي للاستخدام في صفحة المشروع أو في ملف التكليف:

> نظام استرجاع المعرفة وتوليد الردود لمساعد "سنا" — Sanaa Travel RAG

## خطوات تشغيل سريعة
1. إعداد بيئة افتراضية وتثبيت الاعتماديات:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

2. تعيين مفتاح OpenRouter:
```powershell
python scripts/configure_openrouter.py "sk-...YOUR_KEY..."
```

3. تشغيل الواجهة (Flask):
```powershell
python ui/app.py
```

4. فتح واجهة Streamlit (اختياري):
```powershell
streamlit run ui/streamlit_app.py
```

## اقتراحات لتحسينات مستقبلية
- إضافة ملف `CONTRIBUTING.md` و`USAGE.md` و`tests/` مع اختبارات وحدات.
- إضافة وصف حقول بيانات (data schema) وملف عينة `data/sample_preview.jsonl` صغير.
- توثيق واجهات الـ API (مثلاً عبر Swagger أو ملف API_DOCS.md).

---
ملف آليّ الصنع لتسهيل تسليم المشروع وفق القالب. في حال رغبت بتعديلات إضافية (اختبارات، مستندات، أو تحسين CI)، أخبرني وسأنفذها.
