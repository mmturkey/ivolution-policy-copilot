"""Explicitly invoked packing experiment; never wired into production settings.

`current` is the default and delegates to the existing packer unchanged. The
experimental branch sees only already-filtered units and source/retrieval order.
It cannot restore fields removed by extraction/projection or alter coverage plans.
"""
from collections import Counter
from dataclasses import dataclass
import re


@dataclass(frozen=True)
class PackingResult:
    units: tuple
    dropped: tuple[tuple[str, str], ...]


def _ordinal(unit):
    match = re.search(r':s(\d+)$', unit.unit_id)
    if match:
        return (0, int(match[1]), 0)
    match = re.search(r':t(\d+):r(\d+)$', unit.unit_id)
    return (1, int(match[1]), int(match[2])) if match else (2, 0, 0)


def _flattened(row):
    """Only exact source renderings; no approximate semantic deduplication."""
    forms = set()
    for record in (row.table or {}).get('row_records', []):
        if not record:
            continue
        label = str(next(iter(record.values())))
        for key, value in list(record.items())[1:]:
            text = f'{label}, {key} = {value}'
            forms.update((text, text + '.'))
    return forms


def pack_units(ranked, *, retrieval_rank, max_units=6, max_chars=6000, fits_tokens=None):
    """Stable retrieval/source-order allocation, with a bounded fairness pass.

    Whole rows replace their exact flattened cells at the first cell's position.
    If a row does not fit, its original flattened units remain eligible. A cell
    is removed only after an equivalent row has actually been retained.
    Lists are atomic supplied units. Text, metadata and IDs are never rewritten.
    """
    if max_units < 1 or max_chars < 1:
        raise ValueError('Positive packing limits required.')
    units = [u for _, u in ranked]
    if len({u.unit_id for u in units}) != len(units):
        raise ValueError('Duplicate evidence identifiers.')
    if any(u.chunk.chunk_id not in retrieval_rank for u in units):
        raise ValueError('Missing retrieval rank.')
    ordered = sorted(units, key=lambda u: (retrieval_rank[u.chunk.chunk_id], _ordinal(u), u.unit_id))
    rows = [u for u in ordered if u.table]
    replacements = {}
    for u in ordered:
        if u.table:
            continue
        for row in rows:
            if row.chunk.chunk_id == u.chunk.chunk_id and u.text in _flattened(row):
                replacements[u.unit_id] = row
                break
    proposed, scheduled = [], set()
    for u in ordered:
        preferred = replacements.get(u.unit_id, u)
        if preferred.unit_id not in scheduled:
            proposed.append(preferred);scheduled.add(preferred.unit_id)
        if preferred is not u and u.unit_id not in scheduled:
            # Leave the flattened fallback next to its row; admission will skip
            # it iff the row was actually retained, not just proposed.
            proposed.append(u);scheduled.add(u.unit_id)
    documents = {u.chunk.source_path or u.chunk.source_filename for u in ordered}
    source_cap = max_units if len(documents) <= 1 else max(1, (max_units + 1) // 2)
    selected, reasons, deferred = [], {}, []
    source_counts = Counter()
    exact = set()
    retained_cells = {}
    def admit(u):
        scope = u.chunk.metadata.get('comparison_scope')
        key = (scope, u.text)
        if key in exact:
            reasons[u.unit_id] = 'EXACT_DUPLICATE';return False
        if not u.table and u.text in retained_cells.get(u.chunk.chunk_id, set()):
            reasons[u.unit_id] = 'RETAINED_ROW_EQUIVALENT';return False
        trial = (*selected, u)
        if len(trial) > max_units:
            reasons[u.unit_id] = 'UNIT_COUNT_BUDGET';return False
        if sum(len(v.text) for v in trial) > max_chars:
            reasons[u.unit_id] = 'CHARACTER_BUDGET';return False
        if fits_tokens is not None and not fits_tokens(trial):
            reasons[u.unit_id] = 'TOKEN_BUDGET';return False
        selected.append(u);exact.add(key);reasons.pop(u.unit_id, None)
        source_counts[u.chunk.source_path or u.chunk.source_filename] += 1
        if u.table:retained_cells.setdefault(u.chunk.chunk_id, set()).update(_flattened(u))
        return True
    for u in proposed:
        source = u.chunk.source_path or u.chunk.source_filename
        if source_counts[source] >= source_cap:
            deferred.append(u);reasons[u.unit_id] = 'SOURCE_BALANCING'
        else:
            admit(u)
    # Fairness is a first-pass cap, not a permanent exclusion. Refill unused
    # capacity only after all sources had an opportunity in retrieval order.
    for u in deferred:
        admit(u)
    # Return selected units in the allocation order (retrieval/source order,
    # with a retained row taking the exact flattened representation's position).
    keep = {u.unit_id for u in selected}
    return PackingResult(tuple(selected), tuple((u.unit_id, reasons.get(u.unit_id, 'NOT_ADMITTED'))
                                               for u in ordered if u.unit_id not in keep))


def pack(question, ranked, *, mode='current', retrieval_rank=None,
         max_statements=6, max_chars=6000, coverage_groups=(), fits_tokens=None):
    """Standalone experiment switch. Production never imports this module."""
    if mode == 'current':
        from app.generation.evidence import pack_ranked_units
        return pack_ranked_units(question, ranked, max_statements=max_statements,
                                 max_chars=max_chars, coverage_groups=coverage_groups)
    if mode != 'coverage_preserving':
        raise ValueError('Unknown packing mode.')
    if retrieval_rank is None:
        raise ValueError('Experimental packing requires the original retrieval ranks.')
    return pack_units(ranked, retrieval_rank=retrieval_rank, max_units=max_statements,
                      max_chars=max_chars, fits_tokens=fits_tokens).units
