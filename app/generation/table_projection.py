"""Conservative, question-aware cell views; never modify indexed full rows."""
from dataclasses import replace
import re
import unicodedata

from app.generation.intent import detect_query_intent


def normalized_words(text):
    return " ".join(re.findall(r"[^\W_]+", unicodedata.normalize("NFKC", str(text)).casefold()))


def column_semantics(header):
    """Recognize generic column purposes, not any one table schema."""
    text = normalized_words(header)
    patterns = {
        "definition": r"\b(?:definition|meaning|description|criteria|criterion|impact|determines?)\b",
        "classification": r"\b(?:severity|priority|category|classification|class|tier|grade|level|band|rating)\b",
        "response": r"\b(?:acknowledg\w*|response|respond\w*|reaction)\b",
        "update": r"\b(?:update\w*|cadence|frequency|refresh\w*)\b",
        "escalation": r"\b(?:escalat\w*)\b",
        "amount": r"\b(?:amount|price|cost|fee|rate|payment|payout|value)\b",
        "timing": r"\b(?:time|timing|duration|deadline|target|schedule|due|date|days?|hours?)\b",
        "ancillary": r"\b(?:weight|colou?r|stock|lead time|delivery time)\b",
        "condition": r"\b(?:condition|scope|exception|requirement|eligibility|qualification)\b",
    }
    return frozenset(name for name, pattern in patterns.items() if re.search(pattern, text))


def requested_columns(question):
    intent = detect_query_intent(question)
    purposes = set(column_semantics(question)) - {"ancillary", "condition"}
    if "classification" in intent.facets or re.search(r"\b(?:define|definition|meaning|criteria|determines?)\b", question, re.I):
        purposes.update({"classification", "definition"})
    # A response deadline is not a request for every operational timing field.
    if purposes & {"response", "update", "escalation"}:
        purposes.discard("timing")
    return purposes


def requests_row_requirements(question):
    """An open set of requirements for every class is not a single-cell lookup."""
    return (detect_query_intent(question).table
            and bool(re.search(r"\b(?:each|every|all)\b", question, re.I))
            and bool(re.search(r"\b(?:requirements?|rules?|obligations?)\b", question, re.I)))


def project_table_units(question, units):
    """Return row-key + requested fields, preserving constraints and unknown context."""
    intent = detect_query_intent(question)
    purposes = requested_columns(question)
    if not purposes and not intent.table:
        return list(units)
    focused = []
    for unit in units:
        table = unit.table
        if not table or not table.get("headers") or not table.get("row_records"):
            focused.append(unit)
            continue
        record = table["row_records"][0]
        headers = list(dict.fromkeys([*table["headers"], *record]))
        meanings = {header: column_semantics(header) for header in headers}
        relevant = {header for header in headers if meanings[header] & purposes
                    or intent.anchors.intersection(normalized_words(header).split())}
        # A key alone does not justify dropping unrecognized data columns.
        if not relevant - {headers[0]}:
            focused.append(unit)
            continue
        keep = [header for header in headers if requests_row_requirements(question)
                or header == headers[0] or header in relevant
                or not meanings[header] or "condition" in meanings[header]
                or re.search(r"\b(?:if|unless|except|only|must|requires|at least|no more than)\b|[<>]",
                             str(record.get(header, "")), re.I)]
        projected = {header: record.get(header, "") for header in keep}
        view = {**table, "headers": keep, "rows": [[projected[key] for key in keep]],
                "row_records": [projected], "num_cols": len(keep),
                "row_key": {headers[0]: record.get(headers[0], "")},
                "projected_fields": keep[1:], "original_row_record": dict(record)}
        focused.append(replace(unit, text="Table row: " + "; ".join(f"{key} = {value}" for key, value in projected.items()),
                               table=view))
    return focused
