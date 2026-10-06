"""Invented documents and gold labels for the isolated footer experiment."""

from app.evaluation.benchmark import BenchmarkCase
from app.ingestion.documents import DocumentChunk


def build_footer_experiment():
    topics = [
        ("leave", "annual leave", "Employees receive 24 days of annual leave.", "Annual leave requires manager approval."),
        ("travel", "business travel", "Business travel reimbursement requires receipts.", "Business travel bookings require advance approval."),
        ("safety", "workshop safety", "Workshop safety requires protective goggles.", "Workshop safety inspections occur every week."),
        ("payroll", "payroll processing", "Payroll processing occurs on the last working day.", "Payroll processing corrections require finance approval."),
        ("training", "employee training", "Employee training includes a two-day induction.", "Employee training attendance is mandatory."),
        ("equipment", "equipment maintenance", "Equipment maintenance occurs every 30 days.", "Equipment maintenance requires a shutdown permit."),
        ("security", "access security", "Access security requires individual badges.", "Access security visitors must sign in."),
        ("rates", "travel rates", "Travel rates depend on destination.", "| Destination | Daily rate |\n| --- | --- |\n| North | 80 credits |\n| South | 60 credits |"),
    ]
    chunks, cases, noise = [], [], set()
    for document, heading, rule, condition in topics:
        records = [rule, condition, "Synthetic imprint " + "a" * 50, "Synthetic contact " + "b" * 34]
        for index, text in enumerate(records, 1):
            chunk = DocumentChunk(
                chunk_id=f"synthetic-{document}-{index:04d}", text=text,
                source_filename=f"synthetic-{document}.pdf", source_path=f"synthetic://{document}.pdf",
                page_numbers=[index], section_path=[heading] if index <= 2 else [], metadata={"chunk_index": index},
            )
            if document == "rates" and index == 2:
                chunk.content_type = "table"
                chunk.metadata["tables"] = [{"headers": ["Destination", "Daily rate"], "rows": [["North", "80 credits"], ["South", "60 credits"]]}]
            chunks.append(chunk)
            if index > 2:
                noise.add(chunk.chunk_id)
        cases.append(BenchmarkCase(
            id=f"synthetic-{document}", category="table" if document == "rates" else "factual",
            question="What is the daily travel rate for North?" if document == "rates" else f"What is the rule for {heading}?",
            required_chunk_ids=[f"synthetic-{document}-{2 if document == 'rates' else 1:04d}"],
        ))
    cases.append(BenchmarkCase(id="synthetic-multi", category="multi_chunk",
                               question="What annual leave allocation and approval are required?",
                               required_chunk_ids=["synthetic-leave-0001", "synthetic-leave-0002"]))
    # Arabic has substantive text at EOF; its footer is deliberately not at EOF.
    arabic = ["\u0633\u0631\u064a", "\u064a\u062c\u0628 \u0627\u0631\u062a\u062f\u0627\u0621 \u0646\u0638\u0627\u0631\u0627\u062a \u0627\u0644\u0633\u0644\u0627\u0645\u0629.", "\u064a\u062c\u0628 \u0627\u0644\u062d\u0635\u0648\u0644 \u0639\u0644\u0649 \u0645\u0648\u0627\u0641\u0642\u0629 \u0627\u0644\u0645\u062f\u064a\u0631."]
    for index, text in enumerate(arabic, 1):
        chunks.append(DocumentChunk(chunk_id=f"synthetic-ar-{index:04d}", text=text,
                                    source_filename="synthetic-ar.pdf", source_path="synthetic://ar.pdf",
                                    page_numbers=[1], metadata={"chunk_index": index, "language": "ar"}))
    noise.add("synthetic-ar-0001")
    cases.append(BenchmarkCase(id="synthetic-ar", category="factual", question="\u0645\u0627 \u0645\u062a\u0637\u0644\u0628\u0627\u062a \u0627\u0644\u0633\u0644\u0627\u0645\u0629\u061f", required_chunk_ids=["synthetic-ar-0002"]))
    return chunks, cases, noise
