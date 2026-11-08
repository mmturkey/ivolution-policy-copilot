"""Question-independent packing contracts, synthetic data only."""
from app.generation.evidence import EvidenceUnit
from app.ingestion import DocumentChunk
from scripts.experiments.coverage_preserving_packing import pack_units,pack


def unit(key,text,*,chunk='one',source='one.pdf',kind='sentence',table=None):
    return EvidenceUnit(key,text,DocumentChunk(chunk_id=chunk,text=text,source_filename=source,
        source_path=source,section_path=['Synthetic']),kind,table)


def run(units,**kwargs):
    ranks={u.chunk.chunk_id:i for i,u in enumerate(units)}
    return pack_units([(100-i,u) for i,u in enumerate(units)],retrieval_rank=ranks,**kwargs)


def test_two_unique_facts_same_chunk_survive():
    a=unit('one:s1','The dial is blue.');b=unit('one:s2','The seal is round.')
    assert run([a,b]).units==(a,b)


def test_exact_duplicate_removed_unique_preserved():
    a=unit('one:s1','Dial blue.');b=unit('one:s2','Dial blue.');c=unit('one:s3','Seal round.')
    result=run([a,b,c]);assert result.units==(a,c)
    assert ('one:s2','EXACT_DUPLICATE') in result.dropped


def table_rows(n):
    rows=[]
    for i in range(n):
        record={'Device':f'X{i}','Setting':f'{i+1} units'}
        rows.append(unit(f'one:t1:r{i+1}',f'Table row: Device = X{i}; Setting = {i+1} units',
                         kind='table_row',table={'headers':list(record),'row_records':[record]}))
    return rows


def test_four_rows_preserved_under_budget():
    rows=table_rows(4);assert run(rows).units==tuple(rows)


def test_large_table_deterministic_full_rows():
    rows=table_rows(10);a=run(rows,max_units=4);b=run(list(reversed(rows)),max_units=4)
    assert a.units==b.units==tuple(rows[:4])
    assert all(u.table['row_records'] and u.text.endswith('units') for u in a.units)


def test_short_list_atomic():
    item=unit('one:s1','Inspect seal.\nRead dial.\nRecord result.',kind='list')
    assert run([item]).units==(item,)
    assert run([item],max_chars=10).units==()


def test_complementary_documents_both_represented():
    a=unit('one:s1','Dial blue.');b=unit('two:s1','Seal round.',chunk='two',source='two.pdf')
    assert run([a,b]).units==(a,b)


def test_long_document_does_not_starve_short_document():
    long=[unit(f'one:s{i}','Distinct measurement '+str(i)) for i in range(1,10)]
    short=unit('two:s1','One short rule.',chunk='two',source='two.pdf')
    result=run([*long,short],max_units=4)
    assert short in result.units and len(result.units)==4


def test_three_repeats_do_not_displace_unique_fact():
    rows=[unit(f'one:s{i}','Repeated fact.') for i in range(1,4)]
    unique=unit('one:s4','Unique fact.')
    assert run([*rows,unique],max_units=2).units==(rows[0],unique)


def test_exact_budget_full_is_stable():
    a=unit('one:s1','abc');b=unit('one:s2','def')
    assert run([a,b],max_chars=6).units==(a,b)
    assert run([b,a],max_chars=6).units==(a,b)


def test_budget_overflow_never_mutates_evidence_or_metadata():
    rows=table_rows(4);before=[u.chunk.model_dump() for u in rows]
    result=run(rows,fits_tokens=lambda units:sum(len(u.text) for u in units)<=len(rows[0].text))
    assert result.units==(rows[0],)
    assert before==[u.chunk.model_dump() for u in rows]


def test_flattened_copy_removed_only_if_equivalent_row_retained():
    row=table_rows(1)[0];cell=unit('one:s1','X0, Setting = 1 units.')
    assert run([cell,row]).units==(row,)
    assert run([cell,row],max_chars=len(cell.text)).units==(cell,)


def test_similar_qualified_fact_and_distinct_version_are_preserved():
    a=unit('one:s1','The seal is round.');b=unit('one:s2','The seal is round unless damaged.')
    old=unit('two:s1','The seal is round.',chunk='two',source='old.pdf')
    old.chunk.metadata['comparison_scope']='historical'
    assert len(run([a,b,old]).units)==3


def test_default_mode_is_original_packer():
    from app.generation.evidence import pack_ranked_units
    ranked=[(1,unit('one:s1','A synthetic fact.'))]
    assert pack('What applies?',ranked)==pack_ranked_units('What applies?',ranked,max_statements=6,max_chars=6000)
