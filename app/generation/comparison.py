"""Explicit current/prior comparison scopes; ordinary authority is untouched."""
from collections import defaultdict
import re

from app.generation.authority import (
    AuthorityDecision, DocumentAuthorityCatalog, _answer_evidence, _document_families,
    document_key,
)
from app.generation.conflicts import analyze_conflicts
from app.generation.extractive import construct_extractive_answer
from app.generation.evidence import extract_evidence_units, focus_table_units
from app.generation.grounding import GenerationValidationError
from app.generation.intent import detect_query_intent
from app.generation.models import GroundedAnswer
from app.generation.coverage import validate_comparison_pairs
from app.generation.table_projection import normalized_words
from app.retrieval.models import RetrievalResult


def _version_key(version):
    value = tuple(version)
    while len(value) > 1 and value[-1] == 0:
        value = value[:-1]
    return value


def resolve_version_comparison(question, evidence, catalog: DocumentAuthorityCatalog) -> AuthorityDecision:
    """Prove current authority first, then admit only provably older same-family rules."""
    current = catalog.resolve("Current policy", evidence)
    if current.status == "conflict":
        return current
    chunks = {chunk.chunk_id: chunk for chunk in catalog.chunks}
    chunks.update({item.chunk_id: item.chunk for item in evidence})
    documents = defaultdict(list)
    for chunk in chunks.values():
        documents[document_key(chunk)].append(chunk)
    proof_catalog = catalog if catalog.chunks else DocumentAuthorityCatalog(tuple(chunks.values()), as_of=catalog.as_of)
    requested = {_version_key(map(int, value.split("."))) for value in re.findall(r"\bversions?\s+v?(\d+(?:\.\d+)*)", question, re.IGNORECASE)}
    plural = re.search(r"\bversions\s+v?(\d+(?:\.\d+)*)\s+(?:and|versus|vs)\s+v?(\d+(?:\.\d+)*)", question, re.IGNORECASE)
    if plural:
        requested.update(_version_key(map(int, value.split("."))) for value in plural.groups())
    dates = re.findall(r"\b\d{4}-\d{2}-\d{2}\b", question)
    years = set(re.findall(r"\b20\d{2}\b", question))
    selected = []
    for family in _document_families(documents, proof_catalog.metadata):
        family_evidence = [item for item in evidence if document_key(item.chunk) in family]
        current_keys = {document_key(item.chunk) for item in current.evidence if document_key(item.chunk) in family}
        if len(current_keys) != 1:
            continue
        current_key = next(iter(current_keys))
        old_keys = {document_key(item.chunk) for item in family_evidence} - current_keys
        current_meta = proof_catalog.metadata.get(current_key)
        if re.search(r"\ball\b.*\bversions\b", question, re.IGNORECASE) and current_meta and current_meta.effective_date:
            known_prior = {key for key in family if proof_catalog.metadata.get(key)
                           and proof_catalog.metadata[key].effective_date
                           and proof_catalog.metadata[key].effective_date < current_meta.effective_date}
            if not known_prior <= old_keys:
                continue
        comparable = set()
        for key in old_keys:
            meta = proof_catalog.metadata.get(key)
            if meta and meta.effective_date and meta.effective_date > proof_catalog.as_of:
                continue
            if meta and meta.effective_date and current_meta and current_meta.effective_date:
                historical = proof_catalog.resolve(f"As of {meta.effective_date.isoformat()}", family_evidence)
                if historical.status != "conflict" and meta.effective_date < current_meta.effective_date and any(
                    document_key(item.chunk) == key for item in historical.evidence
                ):
                    comparable.add(key)
            elif len(family) == 2 and current.reason in {"explicit_supersession", "filename_supersession"}:
                comparable.add(key)
        if requested:
            family_requested = set(requested)
            if current_meta and current_meta.version and re.search(r"\b(?:current|latest)\b", question, re.IGNORECASE):
                family_requested.add(_version_key(current_meta.version))
            if not current_meta or not current_meta.version or _version_key(current_meta.version) not in family_requested:
                continue
            comparable = {key for key in comparable if proof_catalog.metadata.get(key)
                          and proof_catalog.metadata[key].version
                          and _version_key(proof_catalog.metadata[key].version) in family_requested}
            found = {_version_key(current_meta.version)} | {_version_key(proof_catalog.metadata[key].version) for key in comparable}
            if found != family_requested:
                continue
        if dates or len(years) > 1:
            scoped_keys = set()
            for scope in dates or sorted(years):
                historical = proof_catalog.resolve(f"As of {scope}", family_evidence)
                if historical.status == "conflict" or not historical.evidence:
                    return AuthorityDecision((), "conflict", "unresolved_conflict:authority", current.conflict_ids)
                scoped_keys.update(document_key(item.chunk) for item in historical.evidence)
            if current_key not in scoped_keys:
                continue
            comparable.intersection_update(scoped_keys)
        elif not requested and re.search(r"\b(?:previous|prior)\b", question, re.IGNORECASE) and comparable:
            dated = [key for key in family if key != current_key and proof_catalog.metadata.get(key)
                     and proof_catalog.metadata[key].effective_date and current_meta and current_meta.effective_date
                     and proof_catalog.metadata[key].effective_date < current_meta.effective_date]
            if dated:
                predecessor = max(dated, key=lambda key: proof_catalog.metadata[key].effective_date)
                comparable.intersection_update({predecessor})
        if not comparable:
            continue
        for item in family_evidence:
            key = document_key(item.chunk)
            if key != current_key and key not in comparable:
                continue
            cleaned = _answer_evidence(item)
            if cleaned is None:
                continue
            meta = proof_catalog.metadata.get(key)
            label = "Current version" if key == current_key else "Historical comparison only"
            if meta and meta.version:
                label += " (version " + ".".join(map(str, meta.version)) + ")"
            if meta and meta.effective_date:
                label += " [effective " + meta.effective_date.isoformat() + "]"
            metadata = {**cleaned.chunk.metadata, "comparison_scope": key,
                        "comparison_family": tuple(sorted(family)),
                        "authority_role": "current" if key == current_key else "comparison_only",
                        "comparison_label": label}
            selected.append(cleaned.model_copy(update={"chunk": cleaned.chunk.model_copy(update={"metadata": metadata})}))
    return AuthorityDecision(tuple(selected), "selected", "version_comparison" if selected else "insufficient_comparison_evidence")


def comparison_conflict(question, evidence):
    """Different proven versions can differ; conflicts within one version still veto."""
    by_scope = defaultdict(list)
    for item in evidence:
        by_scope[item.chunk.metadata["comparison_scope"]].append(item)
    return next((conflict for scope in by_scope.values()
                 if (conflict := analyze_conflicts(question, scope, resolve_authority=False))), None)


def expand_comparison_sections(question, decision, catalog, *, excluded_chunk_ids=(), max_chunks=24):
    """Expand only a proven two-version family for a broad comparison.

    Titles (ignoring leading ordinals) must match across both versions. No guessed
    semantic pairing, third version, metadata-only chunk or excluded footer is
    admitted. This is independent of generic neighbor expansion.
    """
    intent = detect_query_intent(question)
    evidence = decision.evidence
    if not intent.comparison or not intent.broad or decision.status == "conflict" or not evidence or len(evidence) >= max_chunks:
        return evidence
    family = evidence[0].chunk.metadata.get("comparison_family")
    members = [item for item in evidence if item.chunk.metadata.get("comparison_family") == family]
    scopes = {item.chunk.metadata.get("comparison_scope") for item in members}
    roles = {item.chunk.metadata.get("authority_role") for item in members}
    if len(scopes) != 2 or roles != {"current", "comparison_only"}:
        return evidence

    def title(chunk):
        if not chunk.section_path:
            return ()
        parts = [normalized_words(re.sub(r"^\s*(?:section\s+)?\d+(?:\.\d+)*[.)\-:]?\s*", "", part, flags=re.I))
                 for part in chunk.section_path]
        # Preserve parent sections. Only a proven document-name root can shed its
        # version suffix; original paths are never rewritten for citations.
        meta = catalog.metadata.get(document_key(chunk))
        if len(parts) > 1 and meta and meta.document_name:
            root = re.sub(r"\s+(?:version|v)\s*\d+(?:\s+\d+)*$", "", parts[0])
            if root == normalized_words(meta.document_name):
                parts[0] = root
        return tuple(parts) if any(parts) else ()

    excluded = set(excluded_chunk_ids)
    sections = defaultdict(lambda: defaultdict(list))
    for chunk in catalog.chunks:
        if document_key(chunk) not in scopes or chunk.chunk_id in excluded:
            continue
        if any(chunk.metadata.get(key) for key in ("retrieval_excluded", "metadata_only", "header_only", "is_metadata_only", "is_header_only")):
            continue
        item = _answer_evidence(RetrievalResult(rank=1, score=0, chunk_id=chunk.chunk_id, chunk=chunk))
        if item is not None and title(chunk):
            sections[title(chunk)][document_key(chunk)].append(item)
    combined = list(evidence)
    seen = {item.chunk_id for item in combined}
    # Round-robin matched sections avoids letting a long section consume the cap.
    matched = [by_scope for by_scope in sections.values() if set(by_scope) == scopes]
    for offset in range(min(max_chunks, max((len(rows) for group in matched for rows in group.values()), default=0))):
        for by_scope in matched:
            pair = [by_scope[scope][offset] for scope in sorted(scopes) if offset < len(by_scope[scope])]
            missing = [item for item in pair if item.chunk_id not in seen]
            if len(combined) + len(missing) > max_chunks:
                continue
            combined.extend(missing)
            seen.update(item.chunk_id for item in missing)
        if len(combined) >= max_chunks:
            break
    checked = resolve_version_comparison(question, combined, catalog)
    if checked.status == "conflict" or not scopes <= {item.chunk.metadata.get("comparison_scope") for item in checked.evidence}:
        return evidence
    return tuple(item.model_copy(update={"chunk": item.chunk.model_copy(update={
        "metadata": {**item.chunk.metadata, "comparison_section_key": title(item.chunk)}
    })}) for item in checked.evidence)


def construct_comparison_answer(units, evidence, *, min_token_overlap, required_scopes, scope_families=None):
    """Keep provenance labels separate and apply unchanged gates in each version scope."""
    if not units:
        return GroundedAnswer(status="refused", reason="model_refused")
    if scope_families is not None:
        selected_families = {unit.chunk.metadata["comparison_family"] for unit in units}
        required_scopes = {scope for scope in required_scopes if scope_families[scope] in selected_families}
    covered = {unit.chunk.metadata["comparison_scope"] for unit in units}
    if not required_scopes <= covered:
        raise GenerationValidationError("incomplete_version_comparison")
    validate_comparison_pairs(units)
    scopes = defaultdict(list)
    for unit in units:
        scopes[unit.chunk.metadata["comparison_scope"]].append(unit)
    answers, citations, chunk_ids = [], {}, []
    ordered = sorted(scopes.values(), key=lambda units: (
        units[0].chunk.metadata["authority_role"] != "current", units[0].chunk.metadata["comparison_label"]))
    for scope_units in ordered:
        scope = scope_units[0].chunk.metadata["comparison_scope"]
        scoped_evidence = [item for item in evidence if item.chunk.metadata["comparison_scope"] == scope]
        answer = construct_extractive_answer(scope_units, scoped_evidence, min_token_overlap=min_token_overlap,
                                             reason="version_comparison")
        answers.append(scope_units[0].chunk.metadata["comparison_label"] + ":\n" + answer.answer)
        chunk_ids.extend(answer.statement_chunk_ids)
        citations.update({citation.chunk_id: citation for citation in answer.citations})
    return GroundedAnswer(status="answered", answer="\n\n".join(answers), citations=list(citations.values()),
                          reason="version_comparison", statement_chunk_ids=chunk_ids)


def comparison_answer_is_supported(question, answer, evidence, catalog=None):
    """Audit exact rendering, authoritative scope labels and original-source support."""
    if answer.status != "answered" or answer.reason != "version_comparison" or not answer.answer or not detect_query_intent(question).comparison:
        return False
    try:
        catalog = catalog or DocumentAuthorityCatalog()
        decision = resolve_version_comparison(question, evidence, catalog)
        if decision.status == "conflict" or not decision.evidence:
            return False
        expanded = expand_comparison_sections(question, decision, catalog)
        candidates = focus_table_units(question, extract_evidence_units(expanded))
        labels = defaultdict(set)
        for item in expanded:
            labels[item.chunk.metadata["comparison_label"]].add(item.chunk.metadata["comparison_scope"])
        selected = []
        position = 0
        cited_ids = {citation.chunk_id for citation in answer.citations}
        for block in answer.answer.split("\n\n"):
            label, separator, body = block.partition(":\n")
            if not separator or len(labels.get(label, ())) != 1:
                return False
            scope = next(iter(labels[label]))
            # Decode using complete original units, not arbitrary sentence fragments.
            while body:
                matches = [unit for unit in candidates if unit.chunk.metadata["comparison_scope"] == scope
                           and unit.chunk.chunk_id in cited_ids and (body == unit.text or body.startswith(unit.text + "\n"))]
                if answer.statement_chunk_ids:
                    if position >= len(answer.statement_chunk_ids):
                        return False
                    matches = [unit for unit in matches if unit.chunk.chunk_id == answer.statement_chunk_ids[position]]
                if not matches:
                    return False
                unit = max(matches, key=lambda unit: len(unit.text))
                selected.append(unit)
                position += 1
                body = body[len(unit.text):]
                if body:
                    body = body[1:]
        scopes = {item.chunk.metadata["comparison_scope"] for item in expanded}
        if answer.statement_chunk_ids and position != len(answer.statement_chunk_ids):
            return False
        families = {item.chunk.metadata["comparison_scope"]: item.chunk.metadata["comparison_family"] for item in expanded}
        rebuilt = construct_comparison_answer(selected, expanded, min_token_overlap=.65,
                                               required_scopes=scopes, scope_families=families)
        return (rebuilt.answer == answer.answer
                and {citation.chunk_id for citation in rebuilt.citations} == cited_ids
                and all(citation in rebuilt.citations for citation in answer.citations))
    except Exception:
        return False
