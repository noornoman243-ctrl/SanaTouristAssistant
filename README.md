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
setx OPENROUTER_API_KEY "<your_key_here>"
# أو مؤقتاً في الجلسة الحالية:
$env:OPENROUTER_API_KEY = "<your_key_here>"
```

4. شغّل التطبيق (Flask):

```powershell
python ui/app.py
```

5. افتح المتصفح على http://localhost:7860

## بناء الحزم وتشغيل باستخدام Docker
```powershell
docker build -t sana-tourism-assistant .
docker run -e OPENROUTER_API_KEY="<your_key>" -p 7860:7860 sana-tourism-assistant
```

## إعادة بناء المتجهات والفهرس (إذا لزم)
- احذف الملفات `vectors.npy` و `faiss.index` ثم أعد تشغيل التطبيق؛ سيحاول التطبيق إعادة إنشاء المتجهات والفهرس تلقائياً.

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
