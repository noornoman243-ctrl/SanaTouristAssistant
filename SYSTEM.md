# SYSTEM.md — توثيق النظام والتهيئة

## نظرة عامة على المكونات
- `embedding/embedder.py`: توليد المتجهات (embeddings) من النصوص.
- `retrieval/search_engine.py`: إنشاء / تحميل فهرس FAISS والبحث.
- `generation/generator.py`: منطق توليد الإجابات باستخدام مزوّد LLM.
- `ui/app.py`: تطبيق Flask الذي يشغّل الخادم وواجهة المستخدم.
- `agents/agent_router.py`: توجيه المهام/تصنيف الطلبات بين المكونات.
- `storage.py`: تخزين واسترجاع سجل المحادثة.
- `processing/data_loader.py`: تحميل وتنظيف البيانات المصدر.

## متطلبات بيئية ومتغيرات
- `OPENROUTER_API_KEY` (مطلوب لتوصيل موفّر LLM). لا تضمه للمستودع.
- إذا استُخدمت قواعد بيانات محلية أو ملفات، تحقق من صلاحيات الكتابة للمجلدات.

## تسلسل التشغيل
1. عيّن متغير البيئة `OPENROUTER_API_KEY` أو استخدم `.env` مع `python-dotenv`.
2. شغّل التطبيق: `python ui/app.py` — عند البداية، إذا لم يجد التطبيق `vectors.npy` و`faiss.index` سَيُنشئهما.
3. الوصول إلى الواجهة على `http://localhost:7860`.

## إعادة بناء المتجهات والفهرس يدوياً
- لإعادة إنشاء المتجهات والفهرس اليدويّة:
  1. احذف `vectors.npy` و `faiss.index` إن وجدا.
  2. شغّل `python ui/app.py` أو نفّذ سكربت التضمين إذا وُجد.

## إدارة الملفات الكبيرة
- استخدم Git LFS لتتبع الملفات الكبيرة:
```powershell
git lfs install
git lfs track "*.npy"
git add .gitattributes
git commit -m "Track large files with Git LFS"
```

## CI
- توجد ملفات إعدادية في `.github/workflows/` لتشغيل اختبار سريع عند كل Push/PR.

## أمن وسريّة
- إذا ظهر إن Push محظور بسبب اكتشاف سرّ، يمكنك:
  - إلغاء الحظر مؤقتاً من صفحة الأمان في GitHub (ليس حلاً دائماً).
  - أو إزالة السرّ من تاريخ Git باستخدام `git-filter-repo`:

```powershell
python -m pip install --upgrade git-filter-repo
# أنشئ replacements.txt مع سطر مثل:
# literal:sk-or-xxxxxxxxxxxxxxxxxxxxxxxx==>[REDACTED]
git clone --mirror . ../repo-mirror.git
cd ../repo-mirror.git
git filter-repo --replace-text ../replacements.txt
git push --force --all origin
git push --force --tags origin
```

ملاحظة: إعادة كتابة التاريخ تغيّر معرفات الكوميتات وتستدعي من المساهمين إعادة استنساخ المستودع أو المزامة اليدوية.

## استكشاف الأخطاء وإصلاحها
- تأكد من أن `OPENROUTER_API_KEY` مضبوط:
```powershell
python -c "import os; print(bool(os.getenv('OPENROUTER_API_KEY')))
```
- راجع سجلات التطبيق في الطرفية لرسائل الخطأ.

