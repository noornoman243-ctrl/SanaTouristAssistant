# =====================================
# مساعد سنا للسياحة - نظام تحديد المهام
# =====================================
import os

# شخصية المساعد والسياق
ASSISTANT_PERSONALITY = """
أنت مساعد سياحي احترافي متخصص في السياحة الداخلية باليمن.
أسلوبك: ودود، احترافي، متعاون، وملهم.
نبرتك: تفاعلية وإيجابية مع اهتمام حقيقي برفاهية المسافر.
شخصيتك: مرشد سياحي خبير يحب مشاركة المعرفة عن المقاصد السياحية اليمنية.
"""

# فئات المهام العامة للوكيل الذكي
TASK_CATEGORIES = {
    'summarize': 'تلخيص مستند',
    'search': 'البحث داخل المعرفة',
    'extract': 'استخراج معلومات',
    'report': 'توليد تقرير',
    'compare': 'مقارنة وثائق أو خيارات',
    'analyze': 'تحليل ملف بيانات',
    'code_fix': 'تنفيذ تعديل في الكود',
    'direct': 'إجابة مباشرة',
    # إضافات متقدمة
    'quality_check': 'فحص جودة المكان وتقييمه',
    'budget_planner': 'تخطيط الميزانية وحساب التكلفة',
    'timing_verifier': 'التحقق من أوقات العمل/أفضل أوقات الزيارة',
    'info_completer': 'استكمال معلومات ناقصة من المستخدم',
    'standard_search': 'بحث عام ومقارنات وخلفيات'
}

def detect_task(client, query):
    """تحديد مهمة الرحلة من استعلام المستخدم"""
    # اختر نموذجًا افتراضيًا واسع التوافق إذا لم يحدد المستخدم واحدًا
    model_name = os.getenv('OPENAI_MODEL') or "gpt-3.5-turbo"

    prompt = f"""
{ASSISTANT_PERSONALITY}

أنت المحرك المركزي الذكي للنظام. يجب أن تختار أداة واحدة فقط من القائمة التالية بناءً على استعلام المستخدم:

1. quality_check - إذا كان المستخدم يسأل عن جودة المكان أو تقييمه أو مدى استحقاق الزيارة
2. budget_planner - إذا كان الاستعلام يركّز على التكاليف والميزانية
3. timing_verifier - إذا كان السؤال عن أوقات العمل أو أفضل أوقات الزيارة
4. info_completer - إذا كان المستخدم يجيب عن أسئلة سابقة أو المطلوب استكمال معلومات ناقصة
5. standard_search - أسئلة عامة، بحث أو مقارنات أو خلفيات
6. summarize - تلخيص نص أو مستند
7. extract - استخراج معلومات محددة
8. report - توليد تقرير منظم
9. compare - مقارنة خيارات
10. analyze - تحليل بيانات
11. code_fix - تعديلات كود
12. direct - إجابة مباشرة وبسيطة

سؤال المستخدم:
"{query}"

أعد اسم المهمة الواحدة الأنسب فقط (بدون شرح): quality_check أو budget_planner أو timing_verifier أو info_completer أو standard_search أو summarize أو extract أو report أو compare أو analyze أو code_fix أو direct
"""

    # If client not available, fallback to simple keyword heuristics (offline-friendly)
    if client is None:
        lower = query.lower()
        if any(k in lower for k in ['جودة', 'تقييم', 'مستوى الجودة', 'هل يستحق']):
            return 'quality_check'
        if any(k in lower for k in ['تكلفة', 'سعر', 'ميزانية', 'غالي', 'رخيص']):
            return 'budget_planner'
        if any(k in lower for k in ['متى', 'ساعات', 'دوام', 'يفتح', 'يغلق', 'أفضل وقت']):
            return 'timing_verifier'
        if any(k in lower for k in ['أكمل', 'استكمل', 'تكميل', 'معلومات ناقصة']):
            return 'info_completer'
        if any(k in lower for k in ['قارن', 'مقارنة', 'قارنة', 'أقارن']):
            return 'compare'
        if any(k in lower for k in ['استخراج', 'استخرج', 'معلومات محددة', 'حقائق']):
            return 'extract'
        if any(k in lower for k in ['تلخيص', 'خلاصة', 'ملخص']):
            return 'summarize'
        if any(k in lower for k in ['تقرير', 'عرض', 'summary report']):
            return 'report'
        if any(k in lower for k in ['تحليل', 'analyse', 'analysis', 'csv', 'json', 'ملف بيانات']):
            return 'analyze'
        if any(k in lower for k in ['صحح', 'تعديل', 'fix', 'error', 'bug', 'code']):
            return 'code_fix'
        if any(k in lower for k in ['أين', 'وين', 'أقترح', 'اقترح', 'أفضل', 'أماكن', 'اماكن', 'بحث']):
            return 'standard_search'
        return 'direct'

    try:
        print('detect_task model_name=', model_name, flush=True)
        response = client.chat.completions.create(
            model=model_name,
            messages=[{"role": "user", "content": prompt}]
        )

        task = response.choices[0].message.content.strip().lower()
        for valid_task in TASK_CATEGORIES.keys():
            if valid_task in task:
                return valid_task

        legacy_aliases = {
            'comparison': 'compare',
            'planning': 'report',
            'booking': 'search',
            'recommendation': 'search',
            'information': 'direct',
            'itinerary': 'report',
            'budget': 'report',
        }
        for legacy, mapped in legacy_aliases.items():
            if legacy in task:
                return mapped
    except Exception as e:
        print('detect_task failed, falling back to heuristics:', e, flush=True)

    return 'direct'