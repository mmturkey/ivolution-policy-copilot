"""Question responsiveness of selected evidence, separate from factual grounding."""
from __future__ import annotations

import math
import re
from collections import defaultdict
from collections.abc import Sequence

from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS

from app.generation.evidence import EvidenceUnit
from app.generation.intent import FOCUS_STOPWORDS, evidence_facets
from app.generation.ollama import GenerationError
from app.generation.relevance import _topic_words, question_components, topic_alignment
from app.retrieval.rerank import PairScoringModel


CONTENT_FREE_RESPONSES = (
    "The requested information is not provided in this document.",
    "No relevant information is available.",
    "No answer is available.",
)
_FUNCTION_WORDS = ENGLISH_STOP_WORDS | FOCUS_STOPWORDS


def support_requirements(question: str) -> tuple[str, ...]:
    """Keep each full component and isolate explicit quantified action clauses.

    A quantity's noun phrase can dominate relevance even when its requested
    action is absent. An auxiliary-led clause tests that action independently.
    This is a grammatical projection, not a vocabulary or missing-word veto:
    paraphrases use the same semantic scorer and content-free controls.
    Ambiguous syntax is left to the full-question check.
    """
    requirements = []
    for component in question_components(question):
        requirements.append(component)
        match = re.match(
            r"^how\s+(?:many|much)\s+.+?\s+((?:can|could|may|must|should|do|does|did)\s+.+)$",
            component, re.I,
        )
        if match:
            requirements.append(match[1])
        # A simple subject question can be dominated by its object too (the
        # existence of a process does not identify who performs its action).
        actor = re.match(r"^who\s+([a-z]+s)\s+\S", component, re.I)
        if actor and actor[1].casefold() not in {"is", "was", "does", "has"}:
            requirements.append(f"who {actor[1]}")
    return tuple(dict.fromkeys(requirements))


def _context(units: Sequence[EvidenceUnit]) -> str:
    # Only selected text; titles/sections provide topic context, never extra facts.
    headings = []
    for unit in units:
        chunk = unit.chunk
        headings.extend([chunk.source_filename, *chunk.section_path])
        for metadata in (chunk.metadata, chunk.metadata.get("document_metadata", {})):
            if isinstance(metadata, dict):
                headings.extend(value for key in ("document_name", "document_title", "source_title", "title")
                                if isinstance(value := metadata.get(key), str))
    return "\n".join([*dict.fromkeys(headings), *(unit.text for unit in units)])


def _without_absent_subject(question: str, units: Sequence[EvidenceUnit], context: str) -> str | None:
    """Counterfactual for an unrepresented compound subject, not a synonym veto.

    Single missing words may be predicates, inflections or structural shorthand.
    Only adjacent runs of at least two novel content words form this control.
    Semantic paraphrases can still beat their control without any lexical match.
    """
    if topic_alignment(question, units) is True:
        return None
    vocabulary = set(_topic_words(context))

    def novel_subject_word(word: str) -> bool:
        # Existing generic request facets describe what is being asked, rather
        # than an absent subject. Preserve them in the counterfactual too.
        return (word.casefold() not in _FUNCTION_WORDS and not evidence_facets(word)
                and not set(_topic_words(word)) <= vocabulary)

    spans, run = [], []
    for match in re.finditer(r"[^\W\d_]+", question):
        novel = novel_subject_word(match[0])
        if novel and (not run or question[run[-1].end():match.start()].isspace()):
            run.append(match)
        else:
            if len(run) >= 2:
                spans.append((run[0].start(), run[-1].end()))
            run = [match] if novel else []
    if len(run) >= 2:
        spans.append((run[0].start(), run[-1].end()))
    if not spans:
        return None
    # Once a compound subject is absent, remove the whole unmatched wording.
    # Leaving its unmatched verb/actor behind would create a different topic.
    question = re.sub(r"[^\W\d_]+", lambda match: match[0]
        if not novel_subject_word(match[0]) else "", question)
    return " ".join(question.split())


def selection_answers_question(question: str, selected: Sequence[EvidenceUnit],
                               scoring_model: PairScoringModel) -> bool:
    """Require each question component to have responsive selected context.

    No rank-one rule, per-unit acceptance, absolute score cutoff or extra model.
    Individual and joint selected-document contexts preserve complementary facts;
    unselected candidates cannot rescue a bad selection. One encoder batch only.
    """
    if not selected:
        return False
    groups = defaultdict(list)
    for unit in selected:
        groups[(unit.chunk.source_path or unit.chunk.source_filename,
                unit.chunk.metadata.get("comparison_scope"))].append(unit)
    windows = [(unit,) for unit in selected]
    windows.extend(tuple(group) for group in groups.values() if len(group) > 1)
    encoder = getattr(scoring_model, "_model", None)

    def fits(pair):
        if encoder is None:
            return True
        encoded = encoder.tokenizer([pair[0]], [pair[1]], padding=False, truncation=False, verbose=False)
        return len(encoded["input_ids"][0]) <= (encoder.max_length or encoder.tokenizer.model_max_length)

    pairs, requirements = [], []
    components = question_components(question)
    probes = [(index, probe) for index, component in enumerate(components)
              for probe in support_requirements(component)]
    try:
        for component_index, component in probes:
            if not all(fits((component, text)) for text in CONTENT_FREE_RESPONSES):
                return False
            candidates = []
            for window_index, units in enumerate(windows):
                context = _context(units)
                if not fits((component, context)):
                    continue  # Use smaller selected windows; never truncate evidence.
                positive = len(pairs)
                pairs.append((component, context))
                text_only = len(pairs)
                pairs.append((component, "\n".join(unit.text for unit in units)))
                masked = _without_absent_subject(component, units, context)
                counterfactual = None
                if masked is not None:
                    counterfactual = len(pairs)
                    pairs.append((masked, context))
                candidates.append((window_index, positive, text_only, counterfactual))
            if not candidates:
                return False
            references = []
            for text in CONTENT_FREE_RESPONSES:
                references.append(len(pairs))
                pairs.append((component, text))
            requirements.append((component_index, references, candidates))
        scores = [float(value) for value in scoring_model.predict(pairs)]
        if len(scores) != len(pairs) or not all(math.isfinite(value) for value in scores):
            raise ValueError("Invalid question-support scores.")
    except Exception as error:
        # A failed model operation must not acquire semantic refusal credit.
        raise GenerationError("generation_failed") from error
    def supported(references, candidates):
        baseline = [scores[index] for index in references]
        accepted = set()
        for window_index, contextual, textual, counterfactual in candidates:
            # Metadata can dilute a valid paraphrase; text and structural context
            # are alternative views of the same selected facts, not extra evidence.
            if max(scores[contextual], scores[textual]) <= max(baseline):
                continue
            # Shortening any question can improve a relevance score. Veto only
            # when removing its absent subject helps more than the full context
            # improves over even the least competitive content-free response.
            if counterfactual is None or (
                scores[counterfactual] - scores[contextual]
                <= scores[contextual] - min(baseline)
            ):
                accepted.add(window_index)
        return accepted

    # Topic and action must be supported by the same selected evidence window.
    # Different question components can still use complementary documents.
    support = [set(range(len(windows))) for _ in components]
    for component_index, references, candidates in requirements:
        support[component_index].intersection_update(supported(references, candidates))
    return all(support)
