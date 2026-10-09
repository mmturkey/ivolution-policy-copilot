"""Public garden table through the production runtime and answerability gate."""
import pytest

from app.generation.answerability import CONTENT_FREE_RESPONSES, _context, _without_absent_subject
from app.generation.relevance import question_components
from app.generation.service import GenerationDiagnostics
from test_generation_runtime import Scenario, chunk, runtime


CASES = [
    ("direct", "What watering interval applies to the Sunny zone?", "answered"),
    ("paraphrase", "What irrigation requirements apply to the Sunny category?", "answered"),
    ("classification", "What determines garden zone classification?", "answered"),
    ("unrelated", "How do I bake a chocolate cake?", "refused"),
    ("overlap", "What watering interval applies to orbital navigation?", "refused"),
    ("partial_compound", "What watering interval applies to the Sunny zone and when is orbital navigation training scheduled?", "refused"),
    ("supported_compound", "What watering interval applies to the Sunny zone and what plant group grows in the Sunny zone?", "answered"),
]


def garden_runtime(tmp_path, monkeypatch, question):
    records = [
        {"Zone category": "Sunny", "Definition": "Direct sunlight", "Watering interval": "2 days", "Plant group": "Herbs"},
        {"Zone category": "Shaded", "Definition": "Partial shade", "Watering interval": "5 days", "Plant group": "Ferns"},
        {"Zone category": "Covered", "Definition": "Protected indoors", "Watering interval": "7 days", "Plant group": "Succulents"},
    ]
    source = chunk("public-garden", "", "Garden zones", "Synthetic Garden Handbook.pdf",
                   tables=[{"headers": list(records[0]), "row_records": records, "self_ref": "#/tables/0"}])
    data = Scenario(question, [source], [source], {}, "Sunny", 0, set())
    service, model, scorer, retriever, captured, generation, selector = runtime(tmp_path, monkeypatch, data)
    components = question_components(question)
    def predict(pairs):
        scorer.calls += 1
        if not any(text in CONTENT_FREE_RESPONSES for _, text in pairs):
            return [10 if "Sunny" in text else 8 for _, text in pairs]
        values = []
        for q, text in pairs:
            if text in CONTENT_FREE_RESPONSES:
                values.append([-9, -8, -6][CONTENT_FREE_RESPONSES.index(text)])
            elif "orbital navigation" in q:
                values.append(-2 if "watering" in q else -12)
            elif "chocolate cake" in q:
                values.append(-12)
            elif q not in components:
                values.append(7 if "orbital navigation" in question else
                              -3 if "Synthetic Garden Handbook.pdf" in text else -1)
            else:
                # A responsive text view is diluted by headings; generic request
                # facets must not create a spurious absent-subject control.
                values.append(-7 if "Synthetic Garden Handbook.pdf" in text else -3)
        return values
    monkeypatch.setattr(scorer, "predict", predict)
    generation.evidence_selector = selector
    return service, model, scorer, retriever, captured, generation


@pytest.mark.parametrize("label,question,status", CASES)
def test_garden_table_runtime(tmp_path, monkeypatch, label, question, status):
    service, model, scorer, retriever, captured, generation = garden_runtime(tmp_path, monkeypatch, question)
    trace = GenerationDiagnostics()
    original = generation.answer
    monkeypatch.setattr(generation, "answer", lambda *a, **kw: original(*a, **kw, diagnostics=trace))
    result = service.query(question)
    assert all(unit.kind == "table_row" for unit in captured.pack.units)
    assert result.status == status
    assert len(model.prompts) == trace.generation_calls == 1
    assert scorer.calls == 2 and retriever.calls == [12]
    if status == "answered":
        assert result.citations and "Zone category = Sunny" in result.answer
        assert trace.final_grounding_reason == "supported"
        if label == "classification":
            assert all(label in result.answer for label in ("Sunny", "Shaded", "Covered"))
    else:
        assert result.answer is None and not result.citations
        assert trace.final_grounding_reason == "insufficient_question_support"
    if label == "paraphrase":
        selected = [unit for unit in captured.pack.units if "Sunny" in unit.text]
        assert _without_absent_subject(question_components(question)[0], selected, _context(selected)) is None
