"""Synthetic boundaries for the opt-in experiment; model decisions are stubs.

These verify backend safety/packing, not real LLM reasoning. Live A/B does that.
"""
import json
import pytest

from app.generation.full_context import ContextBudget, FullContextDecision, FullContextPacker, exact_deduplicate
from app.generation.evidence import StatementEvidenceSelector, extract_evidence_units
from app.generation.extractive import select_evidence_ids
from app.generation.grounding import GenerationValidationError
from app.generation.service import GroundedGenerationService
from app.generation.answerability import CONTENT_FREE_RESPONSES
from test_evidence_completeness import Generator, Scorer, item
from test_relation_support import RelationScores


def packer(budget=None):
    # A deliberately conservative byte upper bound keeps tests independent of
    # tokenizer downloads. The live experiment uses the Ollama model vocabulary.
    return FullContextPacker(lambda s:len(s.encode()),budget or ContextBudget(16000,9000,1024,256))


def service(ids, scorer=None):
    return GroundedGenerationService(Generator(ids=ids), evidence_selector=StatementEvidenceSelector(scorer or Scorer()),
                                    evidence_mode='full_context',full_context_packer=packer())


@pytest.mark.parametrize('location',[0,14])
def test_buried_or_last_fact_reaches_model_and_is_constructed(location):
    rows=[item(f'n{i}',f'Expense receipt reference {i} is retained.', 'Expenses') for i in range(14)]
    rows.insert(location,item('gold','Managers approve expense claims.', 'Expenses'))
    answer=service([f'E{location+1}']).answer('Who approves expense claims?',rows)
    assert answer.status=='answered' and answer.answer=='Managers approve expense claims.'
    assert answer.citations[0].chunk_id=='gold'


@pytest.mark.parametrize('many',[False,True])
def test_topical_entitlement_does_not_support_donation(many):
    rows=[item('a','Workers receive 23 annual leave days.', 'Annual leave')]
    if many:rows += [item(f'd{i}',f'Annual leave reference number {i} is recorded.', 'Annual leave') for i in range(12)]
    answer=service(['E1'],RelationScores(False)).answer('How many annual leave days may a worker donate to a colleague?',rows)
    assert answer.status=='refused' and not answer.citations


@pytest.mark.parametrize('complete',[False,True])
def test_multipart_support_gate_is_preserved(complete):
    rows=[item('a','Members can transfer seven credits.', 'Transfer')]
    if complete:rows.append(item('b','The registrar approves transfers.', 'Approval'))
    class Components:
        def predict(self,pairs):
            return [0 if t in CONTENT_FREE_RESPONSES else (5 if 'who' not in q.lower() or 'registrar' in t else -2) for q,t in pairs]
    answer=service(['E1','E2'] if complete else ['E1'],Components()).answer('How many credits can members transfer and who approves transfers?',rows)
    assert (answer.status=='answered')==complete


def test_table_rows_are_full_and_model_ids_above_eight_work():
    records=[{'Grade':f'G{i}','Allowance':f'{i+10} credits'} for i in range(12)]
    table=item('matrix','', 'Grade allowances',metadata={'tables':[{'headers':['Grade','Allowance'],'row_records':records}]})
    answer=service(['E10','E12']).answer('What allowance applies to G9 and G11?', [table])
    assert answer.status=='answered' and 'G9' in answer.answer and 'G11' in answer.answer
    assert 'G8;' not in answer.answer


def test_exact_overlap_and_cell_dedup_retains_complement_and_qualified_rule():
    rows=[item('a','Written approval is required.\n20 days\n20 days if a director approves.', 'Work abroad',
               metadata={'tables':[{'headers':['Limit'],'row_records':[{'Limit':'20 days'}]}]}),
          item('b','Written approval is required.\nWork abroad is limited to 20 calendar days.', 'Work abroad')]
    units=exact_deduplicate(extract_evidence_units(rows))
    text=[u.text for u in units]
    assert text.count('Written approval is required.')==1
    assert '20 days' not in text and '20 days if a director approves.' in text
    assert 'Work abroad is limited to 20 calendar days.' in text


def test_exact_flattened_row_cells_removed_but_appended_condition_kept():
    source=item('a','Gold, Limit = 12 credits.\nGold, Limit = 12 credits if approved.', 'Limits',
                metadata={'tables':[{'headers':['Tier','Limit'],'row_records':[{'Tier':'Gold','Limit':'12 credits'}]}]})
    units=exact_deduplicate(extract_evidence_units([source]))
    assert [u.text for u in units]==['Gold, Limit = 12 credits if approved.', 'Table row: Tier = Gold; Limit = 12 credits']


def test_budget_is_deterministic_whole_units_and_no_coverage_reservations():
    rows=[item(f'r{i}','Receipt '+('x '*150)+str(i), 'Expenses') for i in range(18)]
    p=packer(ContextBudget(6000,1600,1024,256))
    first=p.select('What receipts are required?',rows)
    second=p.select('What receipts are required?',rows)
    assert first.units==second.units and len(first.units)<18
    assert p.last_metrics['evidence_tokens']<=1600
    assert p.last_metrics['prompt_tokens']+1024+256<=6000
    assert not first.coverage_plan.groups
    assert all(u.text in [r.chunk.text for r in rows] for u in first.units)


def test_pathological_source_does_not_exclude_next_source():
    rows=[item('large','\n'.join(f'Allowance statement {i} '+('x '*45) for i in range(30)), 'Allowance'),
          item('other','Managers approve expense claims.', 'Expense approvals','Other.pdf')]
    p=packer(ContextBudget(6000,1600,1024,256))
    assert any(u.chunk.chunk_id=='other' for u in p.select('Who approves expense claims?',rows).units)


@pytest.mark.parametrize('raw',['{"status":"answered","evidence_ids":["E999"]}',
                               '{"status":"refused","evidence_ids":["E1"]}',
                               '{"status":"answered","evidence_ids":["E1"],"answer":"invented"}'])
def test_invalid_ids_or_output_fail_closed(raw):
    units=extract_evidence_units([item('a','Receipts required.', 'Expenses')])
    with pytest.raises(GenerationValidationError):select_evidence_ids(raw,units,decision_schema=FullContextDecision)


def test_model_refusal_is_preserved():
    s=service([])
    s.generator.refused=True
    answer=s.answer('Who approves expense claims?', [item('a','Managers approve expense claims.', 'Expenses')])
    assert answer.status=='refused'


def test_oversized_question_fails_closed_without_generation():
    s=service(['E1'])
    s.full_context_packer=packer(ContextBudget(4096,1000,1024,256))
    assert s.answer('Who approves '+('claims '*2000),[item('a','Managers approve claims.', 'Expenses')]).reason=='evidence_selection_failed'


def test_default_remains_selector_and_requires_explicit_budget_for_experiment():
    assert GroundedGenerationService(Generator(ids=[])).evidence_mode=='selector'
    with pytest.raises(ValueError):GroundedGenerationService(Generator(ids=[]),evidence_mode='full_context')


def test_authority_and_metadata_exclusions_precede_full_context_packing():
    from app.evaluation.evidence_selection import synthetic_selection_cases
    from app.retrieval.models import RetrievalResult
    case=next(c for c in synthetic_selection_cases() if c.category=='versioned')
    rows=[RetrievalResult(rank=i,score=1,chunk_id=c.chunk_id,chunk=c) for i,c in enumerate(case.chunks,1)]
    s=GroundedGenerationService(Generator(ids=['E1']),evidence_selector=StatementEvidenceSelector(Scorer()),
        authority_chunks=[*case.chunks,*case.metadata_chunks],evidence_mode='full_context',full_context_packer=packer())
    answer=s.answer(case.question,rows)
    assert answer.status=='answered' and answer.citations[0].chunk_id=='syn-current'
    assert '18 days' not in s.generator.prompts[0] and 'Version:' not in s.generator.prompts[0]
    assert '24 days' in answer.answer
