import pytest

from agents.agent_router import detect_task
from generation.generator import generate_interactive_response


def test_detect_task_heuristics():
    # client None uses offline heuristics
    assert detect_task(None, 'ما هي تكلفة الفندق؟') == 'budget_planner'
    assert detect_task(None, 'ما أوقات الدوام؟') == 'timing_verifier'
    assert detect_task(None, 'كيف تقييم هذا المكان؟') == 'quality_check'
    assert detect_task(None, 'أكمل المعلومات الناقصة') == 'info_completer'


class DummyResponse:
    def __init__(self, text):
        class C:
            def __init__(self, content):
                self.message = type('m', (), {'content': content})
        self.choices = [C(text)]


class MockClient:
    def __init__(self, reply_text='مرحبًا هذا رد تجريبي'):
        self.reply_text = reply_text

    class chat:
        pass

    def _create(self, model, messages, temperature=0.3):
        return DummyResponse(self.reply_text)

    @property
    def chat(self):
        class C:
            def __init__(self, outer):
                self.outer = outer

            def completions(self):
                return None

            def __getattr__(self, name):
                if name == 'completions':
                    return type('X', (), {'create': lambda *a, **k: DummyResponse('هذا رد تجريبي من الاختبار')})
                raise AttributeError

        return C(self)


def test_generate_interactive_response_mock():
    client = MockClient()
    user_query = 'أين أذهب؟'
    retrieved_context = 'مكان: باب اليمن\nوصف: سوق تقليدي'
    history = ''
    resp = generate_interactive_response(client, user_query, retrieved_context, history)
    assert isinstance(resp, str)
    assert len(resp) > 0
