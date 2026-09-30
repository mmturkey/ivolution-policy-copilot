from __future__ import annotations

from app.ingestion.documents import DocumentChunk
from app.retrieval.models import EvaluationQuestion


def build_synthetic_corpus() -> list[DocumentChunk]:
    return [
        _chunk(
            "hr-leave-2024-0001",
            "HR Leave Policy 2024",
            "The 2024 leave policy grants 20 annual leave days. Employees may carry over up to 10 unused leave days into the next year.",
            page=1,
            section=["Human Resources", "Leave Policy", "2024 Version"],
        ),
        _chunk(
            "hr-leave-2025-0001",
            "HR Leave Policy 2025",
            "The 2025 leave policy grants 24 annual leave days. Employees may carry over up to 5 unused leave days into the following calendar year.",
            page=2,
            section=["Human Resources", "Leave Policy", "2025 Version"],
        ),
        _chunk(
            "travel-2024-0001",
            "Travel Reimbursement Policy 2024",
            "For 2024 travel claims, meals are reimbursed up to 45 USD per day and hotel receipts are required.",
            page=3,
            section=["Finance", "Travel", "2024 Version"],
        ),
        _chunk(
            "travel-2025-0001",
            "Travel Reimbursement Policy 2025",
            "For 2025 travel claims, meals are reimbursed up to 60 USD per day and ride-share receipts must include trip dates.",
            page=4,
            section=["Finance", "Travel", "2025 Version"],
        ),
        _chunk(
            "safety-lockout-0001",
            "Synthetic Safety Manual",
            "Maintenance staff must apply lockout tags before opening any energized machine panel. Eye protection is required in the test bay.",
            page=5,
            section=["Safety", "Machine Lockout"],
        ),
        _chunk(
            "tech-motor-xj12-0001",
            "Synthetic Technical Specs",
            "Motor XJ-12 uses a 24 volt control circuit, a 3.2 amp nominal draw, and a maximum housing temperature of 65 C.",
            page=6,
            section=["Technical Specifications", "Motor XJ-12"],
        ),
        _chunk(
            "tech-motor-xj12-install-0001",
            "Synthetic Installation Notes",
            "During installation, Motor XJ-12 must be mounted with four M6 bolts and aligned within 0.5 mm before wiring.",
            page=7,
            section=["Technical Specifications", "Motor XJ-12", "Installation"],
        ),
        _chunk(
            "safety-chemical-spill-0001",
            "Synthetic Safety Manual",
            "For chemical spill response, isolate the area, wear nitrile gloves, and report the spill to the shift supervisor within 15 minutes.",
            page=8,
            section=["Safety", "Chemical Spill Response"],
        ),
        DocumentChunk(
            chunk_id="equipment-table-0001",
            text="Equipment Inspection Table\nTag = PUMP-77, Component = Transfer Pump, Inspection Interval = Monthly, Torque = 12 Nm\nTag = VX-9, Component = Isolation Valve, Inspection Interval = Quarterly, Torque = 18 Nm",
            source_filename="synthetic_equipment_table.pdf",
            source_path="synthetic://synthetic_equipment_table.pdf",
            page_numbers=[9],
            section_path=["Technical Specifications", "Equipment Inspection Table"],
            content_type="table",
            metadata={
                "tables": [
                    {
                        "headers": ["Tag", "Component", "Inspection Interval", "Torque"],
                        "rows": [
                            ["PUMP-77", "Transfer Pump", "Monthly", "12 Nm"],
                            ["VX-9", "Isolation Valve", "Quarterly", "18 Nm"],
                        ],
                        "row_records": [
                            {
                                "Tag": "PUMP-77",
                                "Component": "Transfer Pump",
                                "Inspection Interval": "Monthly",
                                "Torque": "12 Nm",
                            },
                            {
                                "Tag": "VX-9",
                                "Component": "Isolation Valve",
                                "Inspection Interval": "Quarterly",
                                "Torque": "18 Nm",
                            },
                        ],
                    }
                ]
            },
        ),
    ]


def build_synthetic_questions() -> list[EvaluationQuestion]:
    return [
        EvaluationQuestion(
            question_id="q_exact_leave_days",
            question="How many annual leave days are granted by the 2025 leave policy?",
            expected_chunk_ids=["hr-leave-2025-0001"],
            category="exact_keyword",
        ),
        EvaluationQuestion(
            question_id="q_semantic_carryover",
            question="Can workers roll unused vacation into the following year?",
            expected_chunk_ids=["hr-leave-2025-0001"],
            category="semantic_paraphrase",
        ),
        EvaluationQuestion(
            question_id="q_table_vx9",
            question="What inspection interval is listed for valve VX-9?",
            expected_chunk_ids=["equipment-table-0001"],
            category="table_based",
        ),
        EvaluationQuestion(
            question_id="q_policy_version",
            question="What was the meal reimbursement cap in the 2024 travel policy?",
            expected_chunk_ids=["travel-2024-0001"],
            category="policy_version",
        ),
        EvaluationQuestion(
            question_id="q_unavailable_dental",
            question="What is the dental insurance copay?",
            expected_chunk_ids=[],
            answerable=False,
            category="unavailable",
        ),
        EvaluationQuestion(
            question_id="q_exact_motor_voltage",
            question="What voltage does Motor XJ-12 use?",
            expected_chunk_ids=["tech-motor-xj12-0001"],
            category="exact_keyword",
        ),
        EvaluationQuestion(
            question_id="q_semantic_spill_response",
            question="What should a worker do after a liquid chemical accident?",
            expected_chunk_ids=["safety-chemical-spill-0001"],
            category="semantic_paraphrase",
        ),
        EvaluationQuestion(
            question_id="q_table_torque_pump77",
            question="What torque is listed for tag PUMP-77?",
            expected_chunk_ids=["equipment-table-0001"],
            category="table_based",
        ),
        EvaluationQuestion(
            question_id="q_policy_version_2025_travel",
            question="What meal reimbursement limit applies to travel claims in 2025?",
            expected_chunk_ids=["travel-2025-0001"],
            category="policy_version",
        ),
    ]


def _chunk(
    chunk_id: str,
    filename: str,
    text: str,
    *,
    page: int,
    section: list[str],
) -> DocumentChunk:
    return DocumentChunk(
        chunk_id=chunk_id,
        text=text,
        source_filename=f"{filename.lower().replace(' ', '_')}.pdf",
        source_path=f"synthetic://{filename.lower().replace(' ', '_')}.pdf",
        page_numbers=[page],
        section_path=section,
        metadata={"tables": []},
    )
