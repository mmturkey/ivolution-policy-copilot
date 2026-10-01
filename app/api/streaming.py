from __future__ import annotations

import json
from collections.abc import Iterator

from app.generation.models import GroundedAnswer


def stream_grounded_answer(answer: GroundedAnswer, *, delta_size: int = 64) -> Iterator[str]:
    """Stream only a finalized and validated application result as SSE events."""
    yield _sse("status", {"status": answer.status})

    if answer.answer:
        for start in range(0, len(answer.answer), delta_size):
            yield _sse("answer_delta", {"text": answer.answer[start : start + delta_size]})

    for citation in answer.citations:
        yield _sse("citation", citation.model_dump())

    yield _sse("complete", {"reason": answer.reason})


def _sse(event: str, payload: dict) -> str:
    data = json.dumps(payload, ensure_ascii=True, separators=(",", ":"))
    return f"event: {event}\ndata: {data}\n\n"
