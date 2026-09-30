from app.retrieval.synthetic import build_synthetic_corpus
from app.retrieval.text import chunk_to_index_text, tokenize


def test_tokenize_preserves_part_like_terms():
    assert tokenize("Valve VX-9 torque is 18 Nm.") == ["valve", "vx-9", "torque", "is", "18", "nm"]


def test_chunk_to_index_text_associates_table_rows_with_headers():
    table_chunk = next(chunk for chunk in build_synthetic_corpus() if chunk.chunk_id == "equipment-table-0001")

    index_text = chunk_to_index_text(table_chunk)

    assert "Equipment Inspection Table" in index_text
    assert "Table columns: Tag; Component; Inspection Interval; Torque" in index_text
    assert "Tag = VX-9; Component = Isolation Valve; Inspection Interval = Quarterly; Torque = 18 Nm" in index_text
