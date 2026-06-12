import os
from openai import OpenAI

# إعداد الاتصال بـ OpenRouter عبر متغير بيئة OPENROUTER_API_KEY
# لا ننشئ عميلًا افتراضيًا هنا لأن استيراد الوحدة يجب أن ينجح بدون مفاتيح بيئة
# دوال `generate_answer` و `compare_items` تتلقى `client` كوسيط.


def generate_answer(client, query, context):
    """توليد إجابة استنادًا إلى السياق المعطى."""
    prompt = f"""
أنت 'سنا'، المساعد السياحي الذكي.
اعتمد فقط على المعلومات الموجودة في السياق التالي.

السياق:
{context}

سؤال المستخدم:
{query}

أجب بطريقة طبيعية ومرتبة ومختصرة.
"""

    # حاول عدة نماذج احتياطية عند الفشل
    preferred = os.environ.get('OPENAI_MODEL')
    candidates = [preferred] if preferred else []
    # نماذج آمنة للتجربة بالترتيب
    candidates += ['gpt-3.5-turbo', 'gpt-4o-mini', 'gpt-4o']

    last_exc = None
    for model_name in candidates:
        if not model_name:
            continue
        try:
            response = client.chat.completions.create(
                model=model_name,
                messages=[{"role": "user", "content": prompt}]
            )
            content = response.choices[0].message.content
            # إذا أجاب النموذج بأنه لا يملك معلومات، استخدم السياق مباشرة كخلاصة بديلة
            if isinstance(content, str) and ("لم أجد" in content or "لا أملك" in content or len(content.strip()) < 10):
                # أعد توليد إجابة بسيطة تعتمد على السياق
                ctx_preview = context if context else ""
                fallback = f"المعلومات المتاحة من السياق:\n{ctx_preview[:1500]}"
                return fallback

            return content
        except Exception as e:
            last_exc = e
            print(f"Model {model_name} failed: {e}", flush=True)

    return f"All model attempts failed. Last error: {last_exc}"


def compare_items(client, query, context):
    """مقارنة بين عناصر استنادًا إلى السياق."""
    prompt = f"""
أنت مساعد ذكي لمقارنة الخيارات.

السياق:
{context}

طلب المستخدم:
{query}

نرجو عرض المميزات، العيوب، السعر، التقييم والخدمات بشكل منظم.
"""

    preferred = os.environ.get('OPENAI_MODEL')
    candidates = [preferred] if preferred else []
    candidates += ['gpt-3.5-turbo', 'gpt-4o-mini', 'gpt-4o']

    last_exc = None
    for model_name in candidates:
        if not model_name:
            continue
        try:
            response = client.chat.completions.create(
                model=model_name,
                messages=[{"role": "user", "content": prompt}]
            )
            content = response.choices[0].message.content
            if isinstance(content, str) and ("لم أجد" in content or "لا أملك" in content or len(content.strip()) < 10):
                ctx_preview = context if context else ""
                fallback = f"المعلومات المتاحة من السياق:\n{ctx_preview[:1500]}"
                return fallback

            return content
        except Exception as e:
            last_exc = e
            print(f"Model {model_name} failed: {e}", flush=True)

    return f"All model attempts failed. Last error: {last_exc}"


def test_reasoning_feature():
    """مثال لاختبار ميزة التفكير إن كان النموذج يدعمها."""
    api_key = os.environ.get("OPENROUTER_API_KEY")
    if not api_key:
        raise RuntimeError("OPENROUTER_API_KEY not set — لا يمكن تشغيل اختبار التفكير بدون مفتاح API")

    local_client = OpenAI(base_url="https://openrouter.ai/api/v1", api_key=api_key)

    response = local_client.chat.completions.create(
        model="google/gemini-3.1-flash-lite-preview",
        messages=[{"role": "user", "content": "How many r's are in the word 'strawberry'?"}],
        extra_body={"reasoning": {"enabled": True}}
    )

    print(response.choices[0].message.content)