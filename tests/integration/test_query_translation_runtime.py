"""Exercise translation around real evidence selection, grounding, and citations."""
import json
from io import BytesIO
from unittest.mock import Mock

import pytest

from app.api.streaming import stream_grounded_answer
from app.services.query_translation import TranslationDiagnostics
from test_generation_runtime import runtime, scenario


@pytest.mark.parametrize("name,arabic", [
    ("broad", "إيه المزايا المتاحة؟"),
    ("classification", "إيه اللي بيحدد تصنيف الخطورة؟"),
    ("eligibility", "مين مؤهل يقدم طلبات؟"),
    ("comparison", "إيه الفرق بين النسخة الحالية والقديمة؟"),
])
@pytest.mark.parametrize("refused", [False, True])
def test_translation_preserves_extractive_evidence_and_citations(tmp_path, monkeypatch, name, arabic, refused):
    data = scenario(name)
    observed = []
    for enabled, question in [(False, data.question), (True, data.question), (True, arabic)]:
        rag, model, scores, retriever, captured, _, selector = runtime(tmp_path, monkeypatch, data, refused=refused)
        if not enabled:
            rag._translation_service = None
        transport = Mock(return_value=BytesIO(json.dumps({"response": data.question}).encode()))
        monkeypatch.setattr("urllib.request.urlopen", transport)
        search = Mock(wraps=retriever.search)
        monkeypatch.setattr(retriever, "search", search)
        select = Mock(wraps=selector.select)
        monkeypatch.setattr(selector, "select", select)
        trace = TranslationDiagnostics()
        answer = rag.query(question, translation_diagnostics=trace)
        search.assert_called_once_with(data.question, top_k=12)
        assert select.call_args.args[0] == data.question
        assert trace.translation_llm_calls == transport.call_count == int(question == arabic)
        assert len(model.prompts) == 1
        assert answer.status == ("refused" if refused else "answered")
        observed.append((answer.model_dump(), list(stream_grounded_answer(answer)), model.prompts,
                         [unit.unit_id for unit in captured.pack.units], scores.calls))
    assert observed[0] == observed[1] == observed[2]
