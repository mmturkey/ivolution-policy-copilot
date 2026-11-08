"""Reservation subject/relation binding on synthetic evidence only."""
import pytest

from app.generation.evidence import EvidenceUnit
from app.generation.timing_binding import timing_payment_bound
from app.generation.coverage_planning import plan_candidate_coverage
from app.ingestion import DocumentChunk


def unit(text, key='u', heading='Timing'):
    return EvidenceUnit(key,text,DocumentChunk(chunk_id=key,text=text,source_filename='Synthetic.pdf',
                       source_path='Synthetic.pdf',section_path=[heading]))


def test_correct_subject_timing_is_bound():
    assert timing_payment_bound('When must an instrument grant application be submitted?',
                                unit('Instrument grant applications must be submitted within 17 days.'))


class WrongSubjectScores:
    def predict(self,pairs):
        # The unrelated document can rank highly on full-question relevance,
        # while the independent subject probe correctly supplies no support.
        return [-10 if text.startswith(('The requested','No relevant')) else
                20 if q.startswith('When') else -20 for q,text in pairs]


def test_higher_raw_score_wrong_subject_is_not_bound():
    assert not timing_payment_bound('When must an instrument grant application be submitted?',
        unit('Equipment calibration must be completed within 17 days.'),WrongSubjectScores())


def test_only_requested_subject_in_two_timing_rules():
    question='When must an instrument grant application be submitted?'
    rows=[unit('Instrument grant applications must be submitted within 17 days.','a'),
          unit('Equipment calibration must be completed within 3 days.','b')]
    assert [u.unit_id for u in rows if timing_payment_bound(question,u)]==['a']


def test_amount_and_payment_timing_are_distinguished():
    amount=unit('The instrument grant amount is 230 credits.')
    timing=unit('The instrument grant is paid after approval.')
    assert not timing_payment_bound('When is the instrument grant paid?',amount)
    assert timing_payment_bound('When is the instrument grant paid?',timing)
    assert timing_payment_bound('What is the instrument grant amount?',amount)
    assert not timing_payment_bound('What is the instrument grant amount?',timing)


def test_deadline_and_duration_are_not_interchangeable():
    deadline=unit('Operator permits must be submitted within 17 days.')
    duration=unit('Operator permits are valid for 23 days.')
    assert timing_payment_bound('When must operator permits be submitted?',deadline)
    assert not timing_payment_bound('When must operator permits be submitted?',duration)
    assert timing_payment_bound('How long are operator permits valid?',duration)
    assert not timing_payment_bound('How long are operator permits valid?',deadline)


def test_shared_vocabulary_without_a_concrete_relation_does_not_bind():
    assert not timing_payment_bound('When are service vouchers paid?',
        unit('The timing of service vouchers will be announced later.'))


class ParaphraseScores:
    def predict(self,pairs):
        return [-10 if t.startswith(('The requested','No relevant')) else
                8 if 'vouchers' in q else 6 if q=='service voucher' else 2 for q,t in pairs]


def test_subject_paraphrase_can_use_owned_semantic_scorer():
    assert timing_payment_bound('When are service vouchers paid?',
        unit('Support credits are disbursed after approval.'),ParaphraseScores())


def test_no_valid_evidence_creates_no_timing_reservation():
    q='Who is eligible for an instrument grant and when must its application be submitted?'
    plan=plan_candidate_coverage(q,[(20,unit('Equipment calibration must be completed within 17 days.'))],
        dominant=None,max_statements=6,max_chars=6000)
    assert not any(g.reason=='requested_timing_or_payment_rule' for g in plan.groups)


def test_non_timing_component_does_not_bind_extra_timing_subject():
    q='What color is the dial and when must operator permits be submitted?'
    assert timing_payment_bound(q,unit('Operator permits must be submitted within 17 days.'))
    assert not timing_payment_bound(q,unit('Dial inspection occurs every 3 days.'))


def test_valid_existing_timing_reservation_is_preserved():
    q='Who is eligible for an instrument grant and when must instrument grant applications be submitted?'
    u=unit('Instrument grant applications must be submitted within 17 days.')
    plan=plan_candidate_coverage(q,[(10,u)],dominant=None,max_statements=6,max_chars=6000)
    assert any(g.reason=='requested_timing_or_payment_rule' and u.unit_id in g.reserved_unit_ids for g in plan.groups)


def test_scoring_failure_abstains_without_removing_candidate():
    class Broken:
        def predict(self,pairs):raise RuntimeError('offline')
    assert not timing_payment_bound('When are service vouchers paid?',
        unit('Support credits are disbursed after approval.'),Broken())
