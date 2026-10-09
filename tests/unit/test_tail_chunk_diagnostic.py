import json

import pytest

from app.evaluation.tail_chunks import diagnose_tail_chunks
from app.ingestion.documents import DocumentChunk
from app.retrieval.boilerplate import mark_boilerplate
from app.retrieval.synthetic_boilerplate import build_footer_experiment
from scripts import diagnose_tail_chunks as cli


def chunk(index, text, filename="synthetic-policy.pdf", **updates):
    values = dict(chunk_id=f"synthetic-{filename}-{index}", text=text,
                  source_filename=filename, source_path=f"synthetic://{filename}",
                  metadata={"chunk_index": index})
    values.update(updates)
    return DocumentChunk(**values)


def test_only_last_three_rows_in_ordinal_order_and_distances():
    records = [chunk(index, "Synthetic policy content.") for index in range(1, 6)]
    report = diagnose_tail_chunks(list(reversed(records)))
    assert [row["chunk_index"] for row in report["rows"]] == [5, 4, 3]
    assert [row["distance_from_document_end"] for row in report["rows"]] == [0, 1, 2]
    assert [row["document_chunk_position"] for row in report["rows"]] == [5, 4, 3]
    assert report["aggregate"]["english_tail_chunks_inspected"] == 3


def test_input_order_fallback_and_small_documents():
    records = [chunk(index, "Synthetic policy.", metadata={}) for index in range(2)]
    rows = diagnose_tail_chunks(records)["rows"]
    assert len(rows) == 2
    assert all(row["order_basis"] == "input_order" and row["chunk_index"] is None for row in rows)


def test_generic_candidates_fail_full_line_match_without_exclusion():
    text = "Synthetic Policy Heading\nConfidential\nPrinted copies are uncontrolled."
    report = diagnose_tail_chunks([chunk(1, text, section_path=["Synthetic Policy Heading"])])
    row = report["rows"][0]
    assert row["generic_indicators_fired"] is True
    assert row["current_filter_excluded"] is False
    assert row["matching_footer_line_count"] == 2
    assert row["unmatched_line_count"] == 1
    assert row["header_context_present"] is True
    assert row["retention_reasons"] == ["meaningful_header_context", "not_single_nonblank_line"]
    assert report["aggregate"]["candidate_retention_reasons"] == {"meaningful_header_context": 1, "not_single_nonblank_line": 1}
    assert report["aggregate"]["indicator_candidates_retained"] == 1


@pytest.mark.parametrize("filename", ["synthetic-arabic-a.pdf", "synthetic-arabic-b.pdf", "synthetic-arabic-c.pdf"])
def test_named_arabic_documents_never_mark_position_as_safe(filename):
    row = diagnose_tail_chunks(
        [chunk(1, "Synthetic English-looking footer.", filename)],
        known_arabic_documents=[filename],
    )["rows"][0]
    assert row["known_arabic_document"] is True
    assert row["positional_exclusion_allowed"] is False
    assert row["positional_safety_warning"] is True


def test_known_arabic_configuration_matches_basename_case_without_changing_filter():
    records = [chunk(1, "Confidential", "synthetic-arabic-a.pdf")]
    default = diagnose_tail_chunks(records)["rows"][0]
    configured = diagnose_tail_chunks(
        records, known_arabic_documents=["synthetic-folder/SYNTHETIC-ARABIC-A.PDF"],
    )["rows"][0]
    assert default["known_arabic_document"] is False
    assert configured["known_arabic_document"] is True
    assert configured["current_filter_excluded"] == default["current_filter_excluded"]
    assert configured["current_filter_reason"] == default["current_filter_reason"]


def test_arabic_script_detection_and_content_only_decision():
    report = diagnose_tail_chunks([chunk(1, "\u0633\u0631\u064a"), chunk(2, "\u064a\u062c\u0628 \u062d\u0641\u0638 \u0627\u0644\u0625\u064a\u0635\u0627\u0644\u0627\u062a.")])
    rows = report["rows"]
    assert all(row["detected_language"] == "arabic" and not row["positional_exclusion_allowed"] for row in rows)
    assert rows[1]["current_filter_reason"] == "content_boilerplate"
    assert report["aggregate"]["arabic_tail_chunks_inspected"] == 2


def test_language_uses_document_script_statistics_not_just_english_tail():
    records = [chunk(1, "\u8bf7\u4fdd\u7559\u6536\u636e"), chunk(2, "First rule."),
               chunk(3, "Second rule."), chunk(4, "Confidential")]
    report = diagnose_tail_chunks(records)
    assert report["rows"][0]["detected_language"] == "unknown"
    assert report["rows"][0]["current_filter_excluded"] is False


def test_structured_table_authority_and_header_flags():
    records = [chunk(1, "Confidential", metadata={"chunk_index": 1, "tables": [{"rows": [["synthetic"]]}]}),
               chunk(2, "Document: Synthetic\nVersion: 2\nOwner: HR"),
               chunk(3, "Synthetic Heading", section_path=["Synthetic Heading"])]
    rows = diagnose_tail_chunks(records)["rows"]
    assert rows[0]["header_only"] is True
    assert rows[1]["metadata_only"] is True
    assert "authority_metadata" in rows[1]["retention_reasons"]
    assert rows[2]["is_table"] is True
    assert "table_or_pipe_content" in rows[2]["retention_reasons"]
    assert not any(row["current_filter_excluded"] for row in rows)


def test_repeated_short_tail_with_context_retained():
    records = [chunk(1, "Wear goggles.", section_path=["Safety"]), chunk(2, "Wear goggles.", section_path=["Safety"])]
    report = diagnose_tail_chunks(records)
    assert report["aggregate"]["candidates_by_signal"]["repeated_short_tail_text"] == 2
    assert report["aggregate"]["excluded_by_current_filter"] == 0


def test_repeated_line_requires_different_tail_chunks():
    row = diagnose_tail_chunks([chunk(1, "Confidential\nconfidential")])["rows"][0]
    assert "repeated_generic_footer_line" not in row["indicator_names"]
    rows = diagnose_tail_chunks([chunk(1, "Confidential"), chunk(2, "confidential")])["rows"]
    assert all("repeated_generic_footer_line" in row["indicator_names"] for row in rows)


def test_contact_matches_and_policy_values_are_not_serialized():
    text = "Contact: synthetic-secret@example.invalid\nVersion: synthetic-secret-version\nEffective: 2099-12-31\nSynthetic allowance is 912345 credits."
    report = diagnose_tail_chunks([chunk(1, text)])
    encoded = json.dumps(report)
    for sensitive_value in ("synthetic-secret@example.invalid", "synthetic-secret-version", "2099-12-31", "912345 credits"):
        assert sensitive_value not in encoded
    assert "contact_marker" in report["rows"][0]["indicator_names"]


def test_decisions_match_current_filter_and_no_records_mutated():
    records, _, _ = build_footer_experiment()
    before = [record.model_dump() for record in records]
    marked = mark_boilerplate(records)
    decisions = {(item.source_filename, item.metadata["chunk_index"]): item.metadata.get("retrieval_excluded") is True for item in marked}
    report = diagnose_tail_chunks(records)
    for row in report["rows"]:
        assert row["current_filter_excluded"] == decisions[(row["source_filename"], row["chunk_index"])]
    assert before == [record.model_dump() for record in records]
    assert report["aggregate"]["document_count"] == 9
    assert report["aggregate"]["tail_chunks_inspected"] == 27
    assert report["aggregate"]["excluded_by_current_filter"] == 17


def test_allowlisted_output_does_not_leak_text_paths_metadata_or_matched_phrases():
    sentinel = "SYNTHETIC_SENSITIVE_SENTINEL_912345"
    record = chunk(1, f"Confidential\n{sentinel}", source_path=f"C:/hidden/{sentinel}.pdf",
                   section_path=[sentinel], content_type=sentinel,
                   metadata={"chunk_index": sentinel, "language": sentinel,
                             "retrieval_excluded": True, "retrieval_exclusion_reason": sentinel,
                             "notes": sentinel, "question": sentinel, "answer": sentinel})
    row = diagnose_tail_chunks([record])["rows"][0]
    encoded = json.dumps(row)
    assert sentinel not in encoded
    assert "C:/hidden" not in encoded
    assert "Confidential" not in encoded
    assert row["content_type"] == "other"
    assert row["chunk_index"] is None
    assert row["current_filter_reason"] == "other_existing_exclusion"
    assert row["character_count"] == len(record.text)
    assert row["line_count"] == 2


def test_filename_output_removes_paths_and_control_characters():
    record = chunk(1, "Synthetic policy.", filename="C:\\hidden\\synthetic\n.pdf")
    assert diagnose_tail_chunks([record])["rows"][0]["source_filename"] == "synthetic.pdf"


def test_cli_emits_rows_and_aggregate_only(tmp_path, capsys):
    sentinel = "SYNTHETIC_DO_NOT_PRINT_TEXT"
    path = tmp_path / "synthetic.jsonl"
    path.write_text(chunk(1, f"Confidential\n{sentinel}").model_dump_json(), encoding="utf-8")
    assert cli.main(["--chunks-file", str(path)]) == 0
    output = capsys.readouterr()
    records = [json.loads(line) for line in output.out.splitlines()]
    assert [record["record_type"] for record in records] == ["tail_chunk", "aggregate"]
    assert sentinel not in output.out + output.err
    assert str(path) not in output.out + output.err


def test_cli_malformed_input_errors_are_sanitized(tmp_path, capsys):
    sentinel = "SYNTHETIC_INVALID_RECORD_SECRET"
    path = tmp_path / "synthetic.jsonl"
    path.write_text(sentinel, encoding="utf-8")
    assert cli.main(["--chunks-file", str(path)]) == 1
    output = capsys.readouterr()
    assert sentinel not in output.out + output.err
    assert str(path) not in output.out + output.err
    assert json.loads(output.err)["reason"] == "invalid_chunks_or_diagnostic_failure"


def test_cli_argument_errors_never_echo_values(capsys):
    with pytest.raises(SystemExit) as error:
        cli.main(["--unexpected", "SYNTHETIC_ARGUMENT_SECRET"])
    assert error.value.code == 2
    assert "SYNTHETIC_ARGUMENT_SECRET" not in capsys.readouterr().err


def test_empty_aggregates_and_length_distribution():
    empty = diagnose_tail_chunks([])
    assert empty["rows"] == []
    assert empty["aggregate"]["tail_chunks_inspected"] == 0
    report = diagnose_tail_chunks([chunk(1, ""), chunk(2, "Synthetic " * 120)])
    assert report["aggregate"]["tail_length_distribution"]["empty"] == 1
    assert report["aggregate"]["tail_length_distribution"]["over_1000"] == 1
