import pytest

from app.generation.intent import detect_query_intent


@pytest.mark.parametrize("question", [
    "If I work three shifts in a row, when do I need a break?",
    "What approval is needed after several events in a row?",
    "How long can a machine run in a row?",
])
def test_consecutive_event_idiom_does_not_request_table(question):
    assert not detect_query_intent(question).table


@pytest.mark.parametrize("question", [
    "Show the table row for the overnight shift.",
    "Which column contains the approval deadline?",
    "Compare the rows for the first and second shifts.",
    "Which table lists machines that run three days in a row?",
    "Which row lists events occurring in a row?",
])
def test_explicit_table_reference_survives_idiom_filter(question):
    assert detect_query_intent(question).table
