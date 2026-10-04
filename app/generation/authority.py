from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date

from app.ingestion import DocumentChunk
from app.retrieval.models import RetrievalResult


@dataclass(frozen=True)
class DocumentMetadata:
    document_name: str | None
    version: tuple[int, ...] | None
    effective_date: date | None
    owner: str | None
    source_filename: str
    metadata_chunk_id: str


def parse_document_metadata(chunk: DocumentChunk) -> DocumentMetadata | None:
    """Read labelled metadata anywhere in a chunk, without guessing from its ID."""
    structured = chunk.metadata.get("document_metadata", {})
    values = {str(key).strip().lower(): value for key, value in structured.items()} if isinstance(structured, dict) else {}
    aliases = {"document": "document_name", "version": "version", "effective": "effective_date", "owner": "owner"}
    for match in re.finditer(
        r"^[ \t]*(document|version|effective|owner)[ \t]*:[ \t]*([^\n\r]*)",
        chunk.text, re.IGNORECASE | re.MULTILINE,
    ):
        values.setdefault(aliases[match[1].lower()], match[2].strip())
    if not values:
        return None
    def text(key: str) -> str | None:
        value = values.get(key)
        return value.strip() or None if isinstance(value, str) else None
    raw_version = text("version")
    version = None
    if raw_version and re.fullmatch(r"v?\d+(?:\.\d+)*", raw_version, re.IGNORECASE):
        try:
            version = tuple(int(part) for part in raw_version.lstrip("vV").split("."))
        except ValueError:
            pass
    effective = None
    try:
        effective = date.fromisoformat(text("effective_date") or "")
    except ValueError:
        pass
    return DocumentMetadata(text("document_name"), version, effective, text("owner"), chunk.source_filename, chunk.chunk_id)


def document_key(chunk: DocumentChunk) -> str:
    return chunk.source_path or chunk.source_filename


def family_key(value: str) -> str:
    value = re.sub(r"\.[a-z0-9]+$", "", value.lower())
    value = re.sub(r"^[a-z]+-\d+[_\s-]+", "", value)
    value = re.sub(r"\b(?:superseded|obsolete|deprecated|archived|version|v\d+(?:\.\d+)*|20\d{2})\b", " ", value.replace("_", " "))
    return " ".join(re.findall(r"[a-z0-9]+", value))


@dataclass(frozen=True)
class AuthorityDecision:
    evidence: tuple[RetrievalResult, ...]
    status: str
    reason: str
    conflict_ids: tuple[str, ...] = ()


class DocumentAuthorityCatalog:
    """Immutable query catalogue; metadata selects documents but is not answer evidence."""
    def __init__(self, chunks: Sequence[DocumentChunk] = (), *, as_of: date | None = None) -> None:
        self.as_of = as_of or date.today()
        self.chunks = tuple(chunks)
        self.metadata: dict[str, DocumentMetadata] = {}
        self.ambiguous: set[str] = set()
        for chunk in chunks:
            metadata = parse_document_metadata(chunk)
            if metadata:
                key = document_key(chunk)
                previous = self.metadata.get(key)
                if previous and (previous.document_name, previous.version, previous.effective_date, previous.owner) != (metadata.document_name, metadata.version, metadata.effective_date, metadata.owner):
                    self.ambiguous.add(key)
                self.metadata[key] = metadata

    def resolve(self, question: str, evidence: Sequence[RetrievalResult]) -> AuthorityDecision:
        combined = {chunk.chunk_id: chunk for chunk in self.chunks}
        combined.update({result.chunk_id: result.chunk for result in evidence})
        catalog = DocumentAuthorityCatalog(tuple(combined.values()), as_of=self.as_of) if not self.chunks else self
        by_document: dict[str, list[DocumentChunk]] = {}
        for chunk in combined.values():
            by_document.setdefault(document_key(chunk), []).append(chunk)
        retrieved_keys = {document_key(result.chunk) for result in evidence}
        families = _document_families(by_document, catalog.metadata)
        allowed = set(retrieved_keys)
        changed = False
        reason = "supported"
        scope, scoped = _time_scope(question)
        for keys in families:
            if not retrieved_keys.intersection(keys):
                continue
            # Ordinary single-document queries need no version guessing.
            metas = [catalog.metadata.get(key) for key in keys]
            if len(keys) == 1 and not scoped and not metas[0]:
                continue
            winner = None
            if any(key in catalog.ambiguous for key in keys):
                winner = None
            elif scoped:
                if scope and all(meta and meta.effective_date for meta in metas):
                    eligible = [key for key, meta in zip(keys, metas) if meta.effective_date <= scope]
                    winner = _metadata_winner(eligible, catalog.metadata, scope)
                    # A year alone does not distinguish changes within that year.
                    if winner and not re.search(r"\b\d{4}-\d{2}-\d{2}\b", question):
                        start = date(scope.year, 1, 1)
                        start_keys = [key for key, meta in zip(keys, metas) if meta.effective_date <= start]
                        if _metadata_winner(start_keys, catalog.metadata, start) != winner:
                            winner = None
                elif scope:
                    # Legacy synthetic documents explicitly label the applicable year.
                    eligible = [key for key in keys if str(scope.year) in " ".join(chunk.source_filename + " " + " ".join(chunk.section_path) for chunk in by_document[key])]
                    if len(eligible) == 1:
                        winner = eligible[0]
            else:
                winners = [key for key in keys if (not catalog.metadata.get(key) or not catalog.metadata[key].effective_date or catalog.metadata[key].effective_date <= self.as_of) and _explicitly_replaces(key, keys, by_document, catalog.metadata)]
                if len(winners) > 1:
                    ids = tuple(result.chunk_id for result in evidence if document_key(result.chunk) in keys)
                    return AuthorityDecision((), "conflict", "unresolved_conflict:authority", ids)
                if len(winners) == 1:
                    winner, reason = winners[0], "explicit_supersession"
                if winner is None:
                    winner = _metadata_winner(keys, catalog.metadata, self.as_of)
                    if winner:
                        reason = "metadata_authority"
                if winner is None:
                    winner = _filename_winner(keys, by_document, catalog.metadata, self.as_of)
                    if winner:
                        reason = "filename_supersession"
            if winner is None:
                if len(keys) > 1 or scoped or any(key in catalog.ambiguous for key in keys) or (metas[0] and metas[0].effective_date and metas[0].effective_date > self.as_of):
                    ids = tuple(result.chunk_id for result in evidence if document_key(result.chunk) in keys)
                    return AuthorityDecision((), "conflict", "unresolved_conflict:authority", ids)
                continue
            allowed.difference_update(keys)
            allowed.add(winner)
            changed = changed or len(keys) > 1 or scoped
        selected = tuple(cleaned for result in evidence if document_key(result.chunk) in allowed if (cleaned := _answer_evidence(result)) is not None)
        return AuthorityDecision(selected, "selected" if changed else "unchanged", reason)


def _document_families(documents, metadata) -> list[list[str]]:
    """Keep both family signals; a metadata title must not erase filename identity."""
    parents = {key: key for key in documents}
    aliases: dict[str, str] = {}

    def root(key):
        while parents[key] != key:
            key = parents[key]
        return key

    for key, chunks in documents.items():
        names = [chunks[0].source_filename]
        meta = metadata.get(key)
        if meta and meta.document_name:
            names.append(meta.document_name)
        for name in names:
            alias = family_key(name)
            if not alias:
                continue
            if alias in aliases:
                parents[root(key)] = root(aliases[alias])
            else:
                aliases[alias] = key
    families: dict[str, list[str]] = {}
    for key in documents:
        families.setdefault(root(key), []).append(key)
    return list(families.values())


def _filename_winner(keys, documents, metadata, as_of: date) -> str | None:
    """Fallback only for a clear filename family with no contrary authority."""
    filenames = {key: documents[key][0].source_filename for key in keys}
    if len(keys) < 2 or len({family_key(name) for name in filenames.values()}) != 1:
        return None
    marked = {
        key for key, name in filenames.items()
        if re.search(r"\b(?:superseded|obsolete|deprecated|archived)\b", name.lower().replace("_", " "))
    }
    active = set(keys) - marked
    if not marked or len(active) != 1:
        return None
    winner = next(iter(active))
    current = metadata.get(winner)
    if current and current.effective_date and current.effective_date > as_of:
        return None
    # Complete yet unresolved metadata is ambiguity, not permission to use a marker.
    if all(key in metadata and metadata[key].version and metadata[key].effective_date for key in keys):
        return None
    for key in marked:
        old = metadata.get(key)
        if not current or not old:
            continue
        if current.owner and old.owner and current.owner.casefold() != old.owner.casefold():
            return None
        if current.version and old.version:
            width = max(len(current.version), len(old.version))
            if current.version + (0,) * (width - len(current.version)) <= old.version + (0,) * (width - len(old.version)):
                return None
        if current.effective_date and old.effective_date and current.effective_date <= old.effective_date:
            return None
    for chunk in documents[winner]:
        if re.search(r"\b(?:not|never|cannot)\s+(?:replace|supersede)|\b(?:doesn't|don't)\s+(?:replace|supersede)", chunk.text, re.IGNORECASE):
            return None
    return winner


def _metadata_winner(keys: Sequence[str], metadata: dict[str, DocumentMetadata], as_of: date) -> str | None:
    if not keys or any(key not in metadata for key in keys):
        return None
    if len(keys) == 1:
        meta = metadata[keys[0]]
        return keys[0] if meta.effective_date and meta.effective_date <= as_of else None
    metas = [metadata[key] for key in keys]
    if any(not meta.document_name or not meta.version or not meta.effective_date for meta in metas):
        return None
    if len({(meta.owner or "").casefold() for meta in metas}) != 1:
        return None
    ranked = sorted(keys, key=lambda key: metadata[key].effective_date)
    dates = [metadata[key].effective_date for key in ranked]
    versions = [metadata[key].version for key in ranked]
    width = max(len(version) for version in versions)
    versions = [version + (0,) * (width - len(version)) for version in versions]
    if len(set(dates)) != len(dates) or any(a >= b for a, b in zip(versions, versions[1:])):
        return None
    eligible = [key for key in ranked if metadata[key].effective_date <= as_of]
    return eligible[-1] if eligible else None


def _explicitly_replaces(key, keys, documents, metadata) -> bool:
    others = [other for other in keys if other != key]
    if not others:
        return False
    statements = []
    for line in re.split(r"[!?\n]|\.(?!\d)", "\n".join(chunk.text.lower() for chunk in documents[key])):
        match = re.search(r"\b(?:replaces|supersedes|takes precedence over)\b", line)
        if match and not re.search(r"\b(?:not|never|no|cannot)\b|n't", line[:match.start()]):
            statements.append(line[match.end():])
    for other in others:
        meta = metadata.get(other)
        filename = documents[other][0].source_filename
        years = re.findall(r"\b20\d{2}\b", filename.replace("_", " "))
        targets = [filename.lower()]
        current = metadata.get(key)
        if meta and meta.version and (not current or current.version != meta.version):
            targets.append("version " + ".".join(map(str, meta.version)))
        if not any(any(re.search(r"(?<!\w)" + re.escape(target) + r"(?![\w.])", statement) for target in targets) or any(re.search(r"\b" + year + r"\b", statement) for year in years) for statement in statements):
            return False
    return True


def _answer_evidence(result: RetrievalResult) -> RetrievalResult | None:
    if not parse_document_metadata(result.chunk):
        return result
    # A metadata chunk can also contain a real rule; preserve that rule alone.
    text = re.sub(r"^\s*(?:document|version|effective|owner)\s*:[^\n\r]*(?:\r?\n|$)", "", result.chunk.text, flags=re.IGNORECASE | re.MULTILINE).strip()
    if not text:
        return None
    return result.model_copy(update={"chunk": result.chunk.model_copy(update={"text": text})})


def _time_scope(question: str) -> tuple[date | None, bool]:
    dates = re.findall(r"\b\d{4}-\d{2}-\d{2}\b", question)
    years = re.findall(r"\b20\d{2}\b", question)
    try:
        if len(dates) == 1:
            return date.fromisoformat(dates[0]), True
        if len(set(years)) == 1:
            return date(int(years[0]), 12, 31), True
    except ValueError:
        pass
    return None, bool(dates or years)
