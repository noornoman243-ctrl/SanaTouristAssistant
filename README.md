# SanaTourismAssistant

مستودع مساعد سياحي مبني على استرجاع المعلومات (RAG)، تضمين النصوص، ومحرك بحث محلي باستعمال FAISS.

## الهدف
هذا المشروع يوفّر مساعداً سياحياً مخصصاً لمدينة صنعاء مع مكونات قابلة لإعادة الاستخدام: محرك تضمين، قاعدة معرفة محلية، طبقة استرجاع، ومولد إجابات.

## تشغيل سريع (محلي)
1. أنشئ بيئة افتراضية ونشطها:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

2. ثبت الاعتماديات:

```powershell
pip install -r requirements.txt
```

3. عيّن متغير البيئة لمفتاح OpenRouter (لا تضف المفتاح إلى المستودع):

```powershell
setx OPENROUTER_API_KEY "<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>"
# أو مؤقتاً في الجلسة الحالية:
$env:OPENROUTER_API_KEY = "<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>"
```

4. شغّل التطبيق (Flask):

```powershell
python ui/app.py
```

5. افتح المتصفح على http://localhost:7860

## بناء الحزم وتشغيل باستخدام Docker
```powershell
docker build -t sana-tourism-assistant .
docker run -e OPENROUTER_API_KEY="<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>" -p 7860:7860 sana-tourism-assistant
```

## إعادة بناء المتجهات والفهرس (إذا لزم)
- احذف الملفات `vectors.npy` و `faiss.index` ثم أعد تشغيل التطبيق؛ سيحاول التطبيق إعادة إنشاء المتجهات والفهرس تلقائياً.

### حفظ واستعادة المتجهات والفهرس
- عند تشغيل سكربت بناء الفهرس `scripts/build_faiss_index.py` سيتم حفظ المتجهات في `vectors.npy` والميتا في `sanaa_docs.jsonl`، كما يحفظ الفهرس في `sanaa_tourism.index` (أسماء افتراضية يمكن تخصيصها).
- عند بدء تشغيل التطبيق، يحاول النظام تحميل `vectors.npy` أولاً لتجنّب استدعاءات API مكلفة. إذا وُجد `vectors.npy` ولم يُوجد `faiss.index`، فسيُنشأ الفهرس محلياً من `vectors.npy` ويُحفظ.
- إذا كانت أبعاد المتجهات المحفوظة لا تتطابق مع أبعاد نموذج الـ embedding الحالي، فسيُعاد توليد المتجهات تلقائياً من البيانات المصدرية (`data/places_enriched.csv` أو المصادر المحمّلة) ثم تُحفظ `vectors.npy` و `faiss.index` جديدتان.

مثال: بناء الفهرس وحفظ المتجهات

```powershell
python scripts/build_faiss_index.py --csv data/places_enriched.csv --index sanaa_tourism.index --meta sanaa_docs.jsonl --metric cosine
```

خيارات مفيدة:

- `--mock`: توليد متجهات محلية محددة (deterministic) لا تستدعي API — مفيد للااختبارات أو عندما لا يتوفر مفتاح.
- `--meta-fields`: قائمة مفصولة بفواصل من أسماء أعمدة CSV التي تريد تضمينها في ملف الميتاداتا. إذا لم تحدد، فسيتم تضمين كل الأعمدة.
- `--vectors`: مسار لحفظ `vectors.npy` (افتراضي `vectors.npy`).
- `--batch-size`: حجم دفعة الطلب لنداءات الـ API.

- `--meta-format`: صيغة ملف الميتاداتا الناتج (`jsonl` (افتراضي), `csv`, أو `sqlite`).

مثال لتصدير الميتاداتا كـ CSV:

```powershell
python scripts/build_faiss_index.py --csv data/places_enriched.csv --vectors vectors.npy --meta meta.csv --meta-format csv
```

مثال لتصدير الميتاداتا إلى SQLite:

```powershell
python scripts/build_faiss_index.py --csv data/places_enriched.csv --vectors vectors.npy --meta meta.db --meta-format sqlite
```

مثال (اختبار بدون مفتاح):

```powershell
python scripts/build_faiss_index.py --csv data/places_enriched.csv --mock --vectors test_vectors.npy --meta test_meta.jsonl --batch-size 32
```

Indexing additional fields separately

If you want separate embeddings per CSV column (for example `description` and `location`), use `--index-fields`:

```powershell
python scripts/build_faiss_index.py --csv data/places_enriched.csv --index-fields description,location --meta meta.jsonl --vectors vectors.npy
```

This produces one vector with `source_field='full'` and additional vectors for each listed field; the `meta` output records `doc_id` and `source_field` so you can trace each vector back to its document and field.

تشغيل التطبيق المحلي بعد وجود `vectors.npy` و/أو `faiss.index` يقلّل من زمن البدء وتكاليف استدعاءات واجهة الـ API.

## ملاحظات أمان
- لا تُدرج مفاتيح API أو أسراراً في الكوميتات. استخدم متغيرات البيئة أو ملفات `.env` التي تضاف إلى `.gitignore`.
- للملفات الكبيرة (مثل `vectors.npy`, `faiss.index`) استخدم Git LFS.
- إذا اكتشف GitHub مفتاحاً داخل التاريخ، اتبع إرشادات GitHub لإلغاء الحظر أو استخدم `git-filter-repo` لإزالة السرّ من السجل.

## تشغيل الاختبارات السريعة
```powershell
python scripts/ci_smoke_test.py
```

## مساهمة
- افتح فرعاً جديداً، أجرِ تغييراتك، ثم افتح Pull Request إلى `main`.


لمزيد من التفاصيل الفنية والتشغيلية، راجع SYSTEM.md
