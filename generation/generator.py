import os
from openai import OpenAI

# إعداد الاتصال بـ OpenRouter عبر متغير بيئة OPENROUTER_API_KEY
# لا ننشئ عميلًا افتراضيًا هنا لأن استيراد الوحدة يجب أن ينجح بدون مفاتيح بيئة
# دوال `generate_answer` و `compare_items` تتلقى `client` كوسيط.


def generate_answer(client, query, context, task='direct'):
    """توليد إجابة استنادًا إلى السياق المعطى مع مراعاة نوع المهمة المختارة."""
    task_instruction = {
        'summarize': 'تلخيص المعلومات الموجودة في السياق بشكل موجز ومرتب.',
        'search': 'البحث عن الإجابة ذات الصلة داخل السياق ثم تقديم أفضل ما يناسب السؤال.',
        'extract': 'استخراج الحقائق أو التفاصيل الدقيقة من السياق فقط.',
        'report': 'كتابة تقرير منظم ومختصر يعتمد على السياق.',
        'compare': 'مقارنة الخيارات أو الوثائق الواردة في السياق بوضوح.',
        'analyze': 'تحليل المحتوى الموجود في السياق وتقديم ملاحظات واضحة.',
        'code_fix': 'اقتراح تصحيح أو تحسين في الكود بناءً على السياق إذا كان موجودًا.',
        'direct': 'الرد مباشرة وبشكل طبيعي ومختصر.',
    }.get(task, 'الرد مباشرة وبشكل طبيعي ومختصر.')

    prompt = f"""
أنت 'سنا'، المساعد الذكي.
المهمة المختارة: {task}
التوجيه: {task_instruction}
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


def generate_interactive_response(client, user_query, retrieved_context, conversation_history):
    """Generate an interactive response that may ask a clarification question if user info is incomplete."""
    system_prompt = """
أنت "سنا"، وكيل سياحي خبير ومبادر في صنعاء.
مهمتك تقديم إجابة كاملة للمستخدم بناءً على "المعلومات المسترجعة فقط" (الموقع، الجودة، التكلفة، الدوام).

استراتيجية الحوار الـ Proactive:
1. إذا كانت معلومات المستخدم كافية، أعطه الإجابة بالتفصيل (الموقع، الجودة، التكلفة، الدوام، والمميزات) على شكل نقاط واضحة.
2. إذا كانت معلومات المستخدم ناقصة، قم بالإجابة على قدر سؤاله بناءً على الأماكن الأعلى تقييماً، ثم اتبع إجابتك فوراً بسؤال ذكي محدد يستكمل التفاصيل الناقصة.
3. حافظ على أسلوب ترحيبي صنعاني واحترافي.
"""

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "system", "content": f"تاريخ الحوار السابق:\n{conversation_history}"},
        {"role": "system", "content": f"المعلومات السياحية الموثقة المسترجعة:\n{retrieved_context}"},
        {"role": "user", "content": user_query}
    ]

    preferred = os.environ.get('OPENAI_MODEL')
    candidates = [preferred] if preferred else []
    candidates += ['gpt-4o', 'gpt-4o-mini', 'gpt-3.5-turbo']

    last_exc = None
    for model_name in candidates:
        if not model_name:
            continue
        try:
            response = client.chat.completions.create(
                model=model_name,
                messages=messages,
                temperature=0.3
            )
            # some clients return choices[0].message.content
            content = None
            try:
                content = response.choices[0].message.content
            except Exception:
                try:
                    content = response.choices[0].content
                except Exception:
                    content = str(response)

            return content
        except Exception as e:
            last_exc = e
            print(f"Interactive model {model_name} failed: {e}", flush=True)

    return f"All interactive model attempts failed. Last error: {last_exc}"


def _stream_from_client_call(callable_obj, *args, **kwargs):
    """Helper to stream from a client call that supports streaming. Yields text pieces."""
    try:
        kwargs = dict(kwargs)
        kwargs['stream'] = True
        resp_iter = callable_obj(*args, **kwargs)
    except Exception as e:
        # If client doesn't support streaming call signature
        raise

    # resp_iter may be an iterator of events
    try:
        for chunk in resp_iter:
            # try a few patterns to extract text
            text = None
            try:
                # openai-like: chunk.choices[0].delta.content
                text = getattr(chunk.choices[0].delta, 'content', None)
            except Exception:
                pass
            if not text:
                try:
                    # alternative: chunk.choices[0].delta.get('content')
                    text = chunk.choices[0].delta.get('content')
                except Exception:
                    pass
            if not text:
                try:
                    # another variant: chunk.choices[0].text
                    text = getattr(chunk.choices[0], 'text', None)
                except Exception:
                    pass

            if not text:
                try:
                    # fallback to chunk string
                    text = str(chunk)
                except Exception:
                    text = None

            if text:
                yield text

    except TypeError:
        # Not iterable
        return


def generate_answer_stream(client, query, context, task='direct'):
    """Stream answer text from the LLM client as it is produced."""
    task_instruction = {
        'summarize': 'تلخيص المعلومات الموجودة في السياق بشكل موجز ومرتب.',
        'search': 'البحث عن الإجابة ذات الصلة داخل السياق ثم تقديم أفضل ما يناسب السؤال.',
        'extract': 'استخراج الحقائق أو التفاصيل الدقيقة من السياق فقط.',
        'report': 'كتابة تقرير منظم ومختصر يعتمد على السياق.',
        'compare': 'مقارنة الخيارات أو الوثائق الواردة في السياق بوضوح.',
        'analyze': 'تحليل المحتوى الموجود في السياق وتقديم ملاحظات واضحة.',
        'code_fix': 'اقتراح تصحيح أو تحسين في الكود بناء على السياق إذا كان موجودًا.',
        'direct': 'الرد مباشرة وبشكل طبيعي ومختصر.',
    }.get(task, 'الرد مباشرة وبشكل طبيعي ومختصر.')

    prompt = f"""
أنت 'سنا'، المساعد الذكي.
المهمة المختارة: {task}
التوجيه: {task_instruction}
اعتمد فقط على المعلومات الموجودة في السياق التالي.

السياق:
{context}

سؤال المستخدم:
{query}

أجب بطريقة طبيعية ومرتبة ومختصرة.
"""

    preferred = os.environ.get('OPENAI_MODEL')
    candidates = [preferred] if preferred else []
    candidates += ['gpt-3.5-turbo', 'gpt-4o-mini', 'gpt-4o']

    last_exc = None
    for model_name in candidates:
        if not model_name:
            continue
        try:
            for piece in _stream_from_client_call(
                client.chat.completions.create,
                model=model_name,
                messages=[{"role": "user", "content": prompt}],
            ):
                yield piece
            return
        except Exception as e:
            last_exc = e
            print(f"Model {model_name} streaming failed: {e}", flush=True)

    yield f"All model attempts failed. Last error: {last_exc}"


def generate_interactive_response_stream(client, user_query, retrieved_context, conversation_history):
    """Stream interactive response as generated by the model."""
    system_prompt = """
أنت "سنا"، وكيل سياحي خبير ومبادر في صنعاء.
مهمتك تقديم إجابة كاملة للمستخدم بناءً على "المعلومات المسترجعة فقط" (الموقع، الجودة، التكلفة، الدوام).

استراتيجية الحوار الـ Proactive:
1. إذا كانت معلومات المستخدم كافية، أعطه الإجابة بالتفصيل (الموقع، الجودة، التكلفة، الدوام، والمميزات) على شكل نقاط واضحة.
2. إذا كانت معلومات المستخدم ناقصة، قم بالإجابة على قدر سؤاله بناءً على الأماكن الأعلى تقييماً، ثم اتبع إجابتك فوراً بسؤال ذكي محدد يستكمل التفاصيل الناقصة.
3. حافظ على أسلوب ترحيبي صنعاني واحترافي.
"""

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "system", "content": f"تاريخ الحوار السابق:\n{conversation_history}"},
        {"role": "system", "content": f"المعلومات السياحية الموثقة المسترجعة:\n{retrieved_context}"},
        {"role": "user", "content": user_query}
    ]

    preferred = os.environ.get('OPENAI_MODEL')
    candidates = [preferred] if preferred else []
    candidates += ['gpt-4o', 'gpt-4o-mini', 'gpt-3.5-turbo']

    last_exc = None
    for model_name in candidates:
        if not model_name:
            continue
        try:
            for piece in _stream_from_client_call(
                client.chat.completions.create,
                model=model_name,
                messages=messages,
                temperature=0.3,
            ):
                yield piece
            return
        except Exception as e:
            last_exc = e
            print(f"Interactive model {model_name} streaming failed: {e}", flush=True)

    yield f"All interactive model attempts failed. Last error: {last_exc}"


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