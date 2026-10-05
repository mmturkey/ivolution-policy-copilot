from app.generation.authority import DocumentAuthorityCatalog, parse_document_metadata
from app.generation.service import GroundedGenerationService
from app.ingestion import DocumentChunk
from app.retrieval.models import RetrievalResult


def chunk(source, suffix, text):
    return DocumentChunk(chunk_id=f"{source}-{suffix}", text=text, source_filename=f"{source}.pdf", source_path=f"synthetic://{source}.pdf", metadata={"chunk_index": int(suffix)})


def result(chunk):
    return RetrievalResult(chunk_id=chunk.chunk_id, chunk=chunk, rank=1, score=1)


def version(source, version, effective, value):
    return [chunk(source, "0001", f"Document: Synthetic Leave Policy\nVersion: {version}\nEffective: {effective}\nOwner: People"), chunk(source, "0002", f"Employees receive {value} annual leave days.")]


def test_metadata_parser_whitespace_case_and_nonfirst_chunk():
    item = chunk("sample", "0009", "  dOcUmEnT : Synthetic Policy\n VERSION: v2.1\n Effective: 2025-01-01\n Owner: People ")
    parsed = parse_document_metadata(item)
    assert parsed.document_name == "Synthetic Policy"
    assert parsed.version == (2, 1)
    assert parsed.effective_date.isoformat() == "2025-01-01"
    assert parsed.owner == "People"
    assert parsed.metadata_chunk_id == item.chunk_id


def test_missing_invalid_metadata_does_not_crash():
    assert parse_document_metadata(chunk("sample", "0001", "Ordinary policy text")) is None
    parsed = parse_document_metadata(chunk("sample", "0001", "Version: unknown\nEffective: invalid"))
    assert parsed.version is None and parsed.effective_date is None


def test_structured_metadata_does_not_require_chunk_suffix():
    item = chunk("sample", "0007", "")
    item.metadata["document_metadata"] = {"document_name": "Synthetic Policy", "version": "3", "effective_date": "2025-03-01"}
    assert parse_document_metadata(item).version == (3,)


def test_authority_metadata_outside_top_k_selects_current_content_only():
    old, new = version("old", "1", "2024-01-01", 21), version("new", "2", "2025-01-01", 24)
    catalog = DocumentAuthorityCatalog(old + new)
    decision = catalog.resolve("How many annual leave days?", [result(old[1]), result(new[1])])
    assert decision.status == "selected"
    assert [item.chunk_id for item in decision.evidence] == [new[1].chunk_id]


def test_historical_scope_uses_effective_date_not_latest_version():
    old, new = version("old", "1", "2024-01-01", 21), version("new", "2", "2025-01-01", 24)
    catalog = DocumentAuthorityCatalog(old + new)
    decision = catalog.resolve("How many leave days in 2024?", [result(old[1]), result(new[1])])
    assert [item.chunk_id for item in decision.evidence] == [old[1].chunk_id]
    assert catalog.resolve("Leave days as of 2023-01-01?", [result(old[1])]).status == "conflict"


def test_ambiguous_versions_and_misleading_filenames_fail_closed():
    old, new = version("old", "2", "2024-01-01", 21), version("new", "1", "2025-01-01", 24)
    catalog = DocumentAuthorityCatalog(old + new)
    assert catalog.resolve("How many leave days?", [result(old[1]), result(new[1])]).status == "conflict"


def marked_versions():
    active = version("SYN-101_Leave_Policy", "2", "2025-01-01", 24)
    obsolete = version("SYN-202_Leave_Policy_superseded", "1", "2024-01-01", 21)
    active[0].text = active[0].text.replace("Synthetic Leave Policy", "Synthetic Leave Policy (Current)")
    obsolete[0].text = obsolete[0].text.replace("Synthetic Leave Policy", "Synthetic Leave Policy (Previous Edition)")
    return active, obsolete


def test_filename_family_remains_available_with_different_metadata_titles():
    active, obsolete = marked_versions()
    catalog = DocumentAuthorityCatalog(active + obsolete)
    selected = catalog.resolve("Current leave days?", [result(active[1]), result(obsolete[1])])
    assert selected.status == "selected"
    assert [item.chunk_id for item in selected.evidence] == [active[1].chunk_id]
    historical = catalog.resolve("Leave days in 2024?", [result(active[1]), result(obsolete[1])])
    assert [item.chunk_id for item in historical.evidence] == [obsolete[1].chunk_id]


def test_same_family_marker_fallback_without_comparable_metadata():
    active, obsolete = marked_versions()
    for item in [active[0], obsolete[0]]:
        item.text = item.text.split("\nVersion:")[0]
    selected = DocumentAuthorityCatalog(active + obsolete).resolve("Current leave days?", [result(active[1]), result(obsolete[1]), result(active[0])])
    assert selected.status == "selected"
    assert selected.reason == "filename_supersession"
    assert [item.chunk_id for item in selected.evidence] == [active[1].chunk_id]


def test_explicit_metadata_beats_misleading_superseded_marker():
    active, obsolete = marked_versions()
    active[0].text = active[0].text.replace("Version: 2", "Version: 1").replace("2025-01-01", "2024-01-01")
    obsolete[0].text = obsolete[0].text.replace("Version: 1", "Version: 2").replace("2024-01-01", "2025-01-01")
    selected = DocumentAuthorityCatalog(active + obsolete).resolve("Current leave days?", [result(active[1]), result(obsolete[1])])
    assert selected.reason == "metadata_authority"
    assert [item.chunk_id for item in selected.evidence] == [obsolete[1].chunk_id]


def test_marker_cannot_override_conflicting_metadata():
    active, obsolete = marked_versions()
    obsolete[0].text = obsolete[0].text.replace("Version: 1", "Version: 3")
    selected = DocumentAuthorityCatalog(active + obsolete).resolve("Current leave days?", [result(active[1]), result(obsolete[1])])
    assert selected.status == "conflict"
    assert not selected.evidence


def test_explicit_separate_supersession_preserves_service_reason_and_filters_prompt():
    import json
    from app.generation.conflicts import analyze_conflicts
    active, obsolete = marked_versions()
    statement = chunk("SYN-101_Leave_Policy", "0003", "This policy supersedes version 1.")
    evidence = [result(active[1]), result(obsolete[1])]
    class Generator:
        def generate(self, prompt):
            assert obsolete[1].chunk_id not in prompt
            assert active[0].chunk_id not in prompt
            return json.dumps({"status": "answered", "answer": active[1].text, "citation_chunk_ids": [active[1].chunk_id]})
    service = GroundedGenerationService(Generator(), generation_mode="freeform", authority_chunks=active + obsolete + [statement])
    answer = service.answer("Current leave days?", evidence)
    assert answer.status == "answered"
    assert answer.reason == "explicit_supersession"
    assert [citation.chunk_id for citation in answer.citations] == [active[1].chunk_id]
    decision = analyze_conflicts("Current leave days?", [*evidence, result(statement), result(active[0]), result(obsolete[0])])
    assert decision.status == "superseded"
    assert obsolete[1].chunk_id not in decision.chunk_ids


def test_marker_cannot_establish_family_or_historical_scope_alone():
    a = chunk("leave", "0002", "Employees receive 24 annual leave days.")
    b = chunk("travel_obsolete", "0002", "Travel allowance is 21 USD.")
    selected = DocumentAuthorityCatalog().resolve("Current leave days?", [result(a), result(b)])
    assert selected.status == "unchanged"
    assert len(selected.evidence) == 2
    old = chunk("leave_obsolete", "0002", "Employees receive 21 annual leave days.")
    assert DocumentAuthorityCatalog().resolve("Leave days in 2024?", [result(a), result(old)]).status == "conflict"


def test_filename_family_normalization_ignores_identifier_and_state_marker():
    from app.generation.authority import family_key
    assert family_key("SYN-101_Leave_Policy.pdf") == family_key("SYN-202_Leave_Policy_superseded.pdf") == "leave policy"


def test_filename_fallback_keeps_existing_direct_call_supersession_contract():
    from app.generation.conflicts import analyze_conflicts
    active = chunk("SYN-101_Leave_Policy", "0002", "Employees receive 24 annual leave days.")
    obsolete = chunk("SYN-202_Leave_Policy_superseded", "0002", "Employees receive 21 annual leave days.")
    decision = analyze_conflicts("Current leave days?", [result(active), result(obsolete)])
    assert decision.status == "superseded"
    assert decision.chunk_ids == [active.chunk_id]


def test_partial_contradictory_metadata_and_explicit_negation_block_marker():
    active, obsolete = marked_versions()
    active[0].text = "Document: Synthetic Leave Policy\nVersion: 1"
    obsolete[0].text = "Document: Synthetic Leave Policy\nVersion: 2"
    assert DocumentAuthorityCatalog(active + obsolete).resolve("Current leave days?", [result(active[1]), result(obsolete[1])]).status == "conflict"
    active[0].text = "Document: Synthetic Leave Policy"
    obsolete[0].text = "Document: Synthetic Leave Policy"
    active.append(chunk("SYN-101_Leave_Policy", "0003", "This policy does not supersede the previous version."))
    assert DocumentAuthorityCatalog(active + obsolete).resolve("Current leave days?", [result(active[1]), result(obsolete[1])]).status == "conflict"


def test_explicit_supersession_in_separate_chunk_has_precedence():
    old, new = version("old", "1", "2024-01-01", 21), version("new", "2", "2025-01-01", 24)
    statement = chunk("new", "0003", "This policy replaces version 1.")
    catalog = DocumentAuthorityCatalog(old + new + [statement])
    decision = catalog.resolve("Leave days?", [result(old[1]), result(new[1])])
    assert decision.reason == "explicit_supersession"
    assert [item.chunk_id for item in decision.evidence] == [new[1].chunk_id]


def test_obsolete_numbers_and_metadata_never_reach_generator():
    import json
    old, new = version("old", "1", "2024-01-01", 21), version("new", "2", "2025-01-01", 24)
    class Generator:
        def generate(self, prompt):
            assert "21 annual" not in prompt
            assert "Version: 2" not in prompt
            return json.dumps({"status": "answered", "answer": "Employees receive 24 annual leave days.", "citation_chunk_ids": [new[1].chunk_id]})
    service = GroundedGenerationService(Generator(), generation_mode="freeform", authority_chunks=old + new)
    answer = service.answer("How many leave days?", [result(old[1]), result(new[0]), result(new[1])])
    assert answer.status == "answered"
    assert [citation.chunk_id for citation in answer.citations] == [new[1].chunk_id]


def test_negated_supersession_is_not_authority():
    old, new = version("old", "2", "2024-01-01", 21), version("new", "1", "2025-01-01", 24)
    new.append(chunk("new", "0003", "This policy does not replace version 2."))
    assert DocumentAuthorityCatalog(old + new).resolve("Leave days?", [result(old[1]), result(new[1])]).status == "conflict"


def test_future_policy_is_not_current_and_year_scope_does_not_guess_midyear():
    from datetime import date
    old, new = version("old", "1", "2024-01-01", 21), version("new", "2", "2025-07-01", 24)
    catalog = DocumentAuthorityCatalog(old + new, as_of=date(2025, 1, 1))
    assert catalog.resolve("Current leave days?", [result(old[1]), result(new[1])]).evidence[0].chunk_id == old[1].chunk_id
    assert catalog.resolve("Leave days in 2025?", [result(old[1]), result(new[1])]).status == "conflict"
    assert catalog.resolve("Leave days on 2025-08-01?", [result(old[1]), result(new[1])]).evidence[0].chunk_id == new[1].chunk_id


def test_metadata_and_answer_rule_in_same_chunk_preserves_only_rule():
    metadata, rule = version("single", "1", "2024-01-01", 24)
    metadata.text += "\n" + rule.text
    decision = DocumentAuthorityCatalog([metadata]).resolve("Leave days?", [result(metadata)])
    assert decision.evidence[0].chunk.text == rule.text


def test_unknown_authoritative_content_does_not_use_retrieved_obsolete_value():
    old, new = version("old", "1", "2024-01-01", 21), version("new", "2", "2025-01-01", 24)
    class NoGenerator:
        def generate(self, prompt):
            raise AssertionError("Generation must not receive obsolete-only evidence")
    answer = GroundedGenerationService(NoGenerator(), generation_mode="freeform", authority_chunks=old + new).answer("Leave days?", [result(old[1])])
    assert answer.status == "refused"


def test_authority_conflict_does_not_invoke_generator():
    old, new = version("old", "1", "2024-01-01", 21), version("new", "1", "2025-01-01", 24)
    class NoGenerator:
        def generate(self, prompt):
            raise AssertionError("No generator call for ambiguous authority")
    answer = GroundedGenerationService(NoGenerator(), generation_mode="freeform", authority_chunks=old + new).answer("Leave days?", [result(old[1]), result(new[1])])
    assert answer.status == "conflict"


def test_historical_service_preserves_catalogue_authority_after_metadata_removed():
    import json
    old, new = version("old", "1", "2024-01-01", 21), version("new", "2", "2025-01-01", 24)
    class Generator:
        def generate(self, prompt):
            assert "24 annual" not in prompt
            return json.dumps({"status": "answered", "answer": old[1].text, "citation_chunk_ids": [old[1].chunk_id]})
    answer = GroundedGenerationService(Generator(), generation_mode="freeform", authority_chunks=old + new).answer("Leave days in 2024?", [result(old[1]), result(new[1])])
    assert answer.status == "answered"


def test_version_one_does_not_match_version_ten_replacement():
    old, new = version("old", "1", "2024-01-01", 21), version("new", "1", "2025-01-01", 24)
    new.append(chunk("new", "0003", "This replaces version 10."))
    assert DocumentAuthorityCatalog(old + new).resolve("Leave days?", [result(old[1]), result(new[1])]).status == "conflict"


def test_circular_explicit_replacement_cannot_fall_back_to_newer_date():
    old, new = version("old", "1", "2024-01-01", 21), version("new", "2", "2025-01-01", 24)
    old.append(chunk("old", "0003", "This replaces version 2."))
    new.append(chunk("new", "0003", "This replaces version 1."))
    assert DocumentAuthorityCatalog(old + new).resolve("Leave days?", [result(old[1]), result(new[1])]).status == "conflict"


def test_conflicting_metadata_in_single_document_is_unresolved():
    items = version("single", "1", "2024-01-01", 21)
    items.append(chunk("single", "0003", "Document: Synthetic Leave Policy\nVersion: 2\nEffective: 2025-01-01\nOwner: People"))
    assert DocumentAuthorityCatalog(items).resolve("Leave days?", [result(items[1])]).status == "conflict"


def test_equivalent_numeric_versions_do_not_establish_new_authority():
    old, new = version("old", "1", "2024-01-01", 21), version("new", "1.0", "2025-01-01", 24)
    assert DocumentAuthorityCatalog(old + new).resolve("Leave days?", [result(old[1]), result(new[1])]).status == "conflict"


def test_empty_document_label_does_not_consume_version_label():
    parsed = parse_document_metadata(chunk("single", "0001", "Document: \nVersion: 2\nEffective: 2025-01-01"))
    assert parsed.document_name is None
    assert parsed.version == (2,)
