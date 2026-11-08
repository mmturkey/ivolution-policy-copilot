"""Conservative subject/relation binding for one reservation class only.

This is an allocation hint, never an answerability or grounding decision.
Uncertain binding leaves the unit in normal ranking rather than reserving it.
"""
import math
import re

from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS

from app.generation.intent import FOCUS_STOPWORDS
from app.generation.relevance import _topic_words, question_components, explicit_mismatch


_SPAN = r'\b\d+(?:\s*(?:to|[-–])\s*\d+)?\s+(?:seconds?|minutes?|hours?|days?|weeks?|months?|quarters?|years?)\b'
_DEADLINE = r'\b(?:deadline|due|within|before|no later than|by)\b'
_DURATION = r'\b(?:lasts?|duration|valid for|period of|for\s+\d+)\b'
_FREQUENCY = r'\b(?:every|daily|weekly|monthly|quarterly|annually|frequency|cadence)\b'
_RELATION_WORDS = frozenset('time timing date deadline due delay duration long soon often frequency cadence '
    'schedule period amount value rate sum payment pay paid payable payout disbursed disbursement '
    'installment instalment submit submitted submission file filed receive received request requested '
    'valid last lasts happen happens occur occurs second minute hour day week month quarter year'.split())
_STOP = ENGLISH_STOP_WORDS | FOCUS_STOPWORDS | _RELATION_WORDS
_CONTROLS = ('The requested information is not provided.', 'No relevant information is available.')


def _words(text):
    return set(_topic_words(text))


def _subject(text):
    return _words(text) - _STOP


def _relation(question):
    text = question.casefold()
    if re.search(r'\b(?:how often|frequency|cadence)\b', text):
        return 'frequency'
    if re.search(r'\b(?:deadline|by when|how long\s+(?:do|does).+?have to)\b', text) or re.search(r'\bwhen\b.*\b(?:must|should)\b', text):
        return 'deadline'
    if re.search(r'\b(?:how long|duration|length|lasts?)\b', text):
        return 'duration'
    if re.search(r'\b(?:when|what date|which date|how soon|schedule|instalments?|installments?)\b', text):
        return 'timing'
    if re.search(r'\b(?:how much|amount|value|rate|sum)\b', text):
        return 'amount'
    return None


def timing_components(question):
    """Existing clause decomposition plus explicit comma-led interrogatives.

    A pronoun-only temporal clause inherits the preceding explicit subject.
    This does not split conjunctions inside lists or rewrite the actual query.
    """
    parts = [part.strip() for clause in question_components(question)
             for part in re.split(r',\s*(?=(?:when|how long|how soon|how often)\b)', clause, flags=re.I)
             if part.strip()]
    inherited = set()
    components = []
    for part in parts:
        subject = _subject(part)
        relation = _relation(part)
        if subject:
            inherited = subject
        elif relation:
            subject = inherited
        if relation and subject:
            components.append((part, relation, frozenset(subject)))
    return tuple(components)


def _relation_supported(relation, text):
    if relation == 'deadline':
        return bool(re.search(_DEADLINE, text, re.I))
    if relation == 'duration':
        return bool(re.search(_DURATION, text, re.I) and re.search(_SPAN, text, re.I))
    if relation == 'frequency':
        return bool(re.search(_FREQUENCY, text, re.I))
    if relation == 'amount':
        return bool(re.search(r'\b(?:amount|value|rate|sum)\b|[$€£]|\b(?:is|of|=)\s*\d', text, re.I)
                    and not re.search(_SPAN, text, re.I))
    return bool(re.search(_SPAN+'|'+_FREQUENCY+'|'+_DEADLINE+r'|\b(?:after|until|on|at)\b', text, re.I))


def timing_payment_bound(question, unit, scoring_model=None):
    """Require both a requested relation and subject support, else abstain.

    Literal complete subject representation needs no new scoring call. Semantic
    paraphrases use the already-owned encoder with relative, content-free and
    subject-masked controls; no new model or global threshold is introduced.
    """
    context = ' '.join([unit.chunk.source_filename.replace('_', ' '), *unit.chunk.section_path, unit.text])
    for component, relation, subject in timing_components(question):
        if explicit_mismatch(component, unit) or not _relation_supported(relation, unit.text):
            continue
        if subject <= _words(context):
            return True
        if scoring_model is None:
            continue
        masked = re.sub(r'[^\W\d_]+', lambda m: '' if _words(m[0]) & subject else m[0], component)
        masked = ' '.join(masked.split())
        if not masked or masked == component:
            continue
        probe = ' '.join(sorted(subject))
        pairs = [(component, context), (masked, context), (probe, unit.text)]
        pairs += [(component, text) for text in _CONTROLS]
        pairs += [(probe, text) for text in _CONTROLS]
        try:
            scores = [float(v) for v in scoring_model.predict(pairs)]
        except Exception:
            continue  # No reservation on unreliable scoring; ranking is intact.
        if len(scores) != len(pairs) or not all(math.isfinite(v) for v in scores):
            continue
        if scores[0] > max(scores[1], *scores[3:5]) and scores[2] > max(scores[5:7]):
            return True
    return False
