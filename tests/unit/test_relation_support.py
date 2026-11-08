"""Synthetic relation and matrix regressions; no private corpus or model downloads."""
import pytest

from app.generation.answerability import CONTENT_FREE_RESPONSES, selection_answers_question, support_requirements
from app.generation.evidence import StatementEvidenceSelector, extract_evidence_units
from app.generation.service import GroundedGenerationService
from test_evidence_completeness import Generator, Scorer, item


class RelationScores:
    """Simulate a topical encoder that distinguishes the isolated action."""
    def __init__(self, action_supported):
        self.action_supported = action_supported
        self.calls = []

    def predict(self, pairs):
        self.calls.append(pairs)
        return [0 if text in CONTENT_FREE_RESPONSES else
                (-2 if q.lower().startswith(('can ', 'may ')) and not self.action_supported else 5)
                for q, text in pairs]


@pytest.mark.parametrize('verb', ['transfer', 'donate', 'sell'])
def test_topic_quantity_cannot_supply_an_unsupported_action(verb):
    question = f'How many annual leave days may a worker {verb} to a colleague?'
    source = item('allowance', 'Workers receive 23 annual leave days.', 'Annual allowance')
    scorer = RelationScores(False)
    service = GroundedGenerationService(Generator(ids=['E1']), evidence_selector=StatementEvidenceSelector(scorer))
    result = service.answer(question, [source])
    assert result.status == 'refused' and not result.citations
    assert result.reason == 'insufficient_question_support'
    assert len(scorer.calls) == 2  # selection + one batched support call


@pytest.mark.parametrize('verb', ['transfer', 'donate', 'sell'])
def test_explicit_action_support_passes_the_same_guard(verb):
    question = f'How many annual leave days may a worker {verb} to a colleague?'
    source = item('rule', f'Workers may {verb} up to 7 annual leave days to a colleague.', 'Rules')
    service = GroundedGenerationService(Generator(ids=['E1']), evidence_selector=StatementEvidenceSelector(RelationScores(True)))
    result = service.answer(question, [source])
    assert result.status == 'answered' and '7 annual' in result.answer and result.citations


def test_action_projection_preserves_negation_actor_and_conditions():
    q = 'How much equipment can a visitor not remove unless a supervisor agrees?'
    assert support_requirements(q) == (q.rstrip('?'), 'can a visitor not remove unless a supervisor agrees')
    assert support_requirements('How much equipment?') == ('How much equipment',)


def test_low_overlap_duration_documentation_uses_semantic_support():
    selected = extract_evidence_units([item('record', 'For outages exceeding two shifts, submit a signed engineering attestation.', 'Records')])
    question = 'After machinery has been unavailable for three work periods, what paperwork is needed?'
    assert selection_answers_question(question, selected, Scorer())
    assert len(support_requirements(question)) == 1  # no missing-word veto


def test_high_topic_overlap_unsupported_paraphrase_is_refused():
    source = item('rule', 'Workers receive 23 vacation days each year.', 'Allowance')
    question = 'How much vacation time can staff give away to teammates?'
    result = GroundedGenerationService(Generator(ids=['E1']), evidence_selector=StatementEvidenceSelector(RelationScores(False))).answer(question, [source])
    assert result.status == 'refused'


@pytest.mark.parametrize('complete', [False, True])
def test_complementary_components_each_need_support(complete):
    selected = extract_evidence_units([item('a', 'Members can transfer seven credits.', 'Transfer')])
    if complete:
        selected += extract_evidence_units([item('b', 'The registrar approves transfers.', 'Approval')])
    class Components:
        def predict(self, pairs):
            return [0 if t in CONTENT_FREE_RESPONSES else
                    (5 if ('who' not in q.lower() or 'registrar' in t) else -2)
                    for q, t in pairs]
    assert selection_answers_question('How many credits can members transfer and who approves transfers?', selected, Components()) == complete


def test_every_class_requirements_preserve_all_cells_despite_higher_ranked_pointer():
    records = [{'Class': label, 'Definition': meaning, 'Response target': target,
                'Update interval': interval, 'Escalation': owner}
               for label, meaning, target, interval, owner in [
                   ('A', 'Unavailable', '8 minutes', '20 minutes', 'Supervisor'),
                   ('B', 'Impaired', '40 minutes', '80 minutes', 'Team lead'),
                   ('C', 'Cosmetic', '2 days', 'None', 'None')]]
    table = item('matrix', '', 'Service classes', 'Synthetic Matrix.pdf',
                 {'tables': [{'headers': list(records[0]), 'row_records': records, 'self_ref': '#/tables/0'}]})
    pointer = item('pointer', 'Follow the response target specified in the class table.', 'Operations', 'Synthetic Handbook.pdf')
    generator = Generator(ids=['E1'])
    selector = StatementEvidenceSelector(Scorer({'Follow the response': 20}))
    answer = GroundedGenerationService(generator, evidence_selector=selector).answer(
        'What response requirements apply at each service class?', [pointer, table])
    assert answer.status == 'answered'
    for row in records:
        for key, value in row.items():
            assert f'{key} = {value}' in answer.answer
    assert any(c.chunk_id == 'matrix' for c in answer.citations)


def test_short_list_remains_whole():
    source = item('list', '- Books.\n- Courses.\n- Exams.\n- Workshops.', 'Eligible purchases')
    result = GroundedGenerationService(Generator(ids=['E1']), evidence_selector=StatementEvidenceSelector(Scorer())).answer('List all eligible purchases.', [source])
    assert result.status == 'answered'
    assert all(value in result.answer for value in ['Books.', 'Courses.', 'Exams.', 'Workshops.'])

def test_topic_and_action_cannot_be_borrowed_from_different_windows():
    selected = extract_evidence_units([
        item('allowance', 'Members receive seven study credits.', 'Allowance', 'Allowance.pdf'),
        item('sale', 'Members can sell used equipment.', 'Sales', 'Sales.pdf')])
    class Separate:
        def predict(self, pairs):
            return [0 if text in CONTENT_FREE_RESPONSES else
                    (5 if ('study credits' in text if q.startswith('How') else 'sell used equipment' in text) else -2)
                    for q, text in pairs]
    assert not selection_answers_question('How many study credits can members sell?', selected, Separate())


def test_subject_question_projects_action_without_guessing_copulas():
    assert support_requirements('Who authorizes purchases?') == ('Who authorizes purchases', 'who authorizes')
    assert support_requirements('Who is eligible?') == ('Who is eligible',)


def test_approver_component_cannot_be_supported_by_process_existence():
    selected = extract_evidence_units([item('process', 'Members can transfer seven credits.', 'Transfers')])
    class MissingActor:
        def predict(self, pairs):
            return [0 if t in CONTENT_FREE_RESPONSES else -2 if q == 'who approves' else 5 for q, t in pairs]
    assert not selection_answers_question('How many credits can members transfer and who approves transfers?', selected, MissingActor())
