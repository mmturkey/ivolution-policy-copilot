"""Bounded context expansion after authority resolution, never retrieval/acceptance."""

from collections import defaultdict
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
import re
import time

from app.ingestion.documents import DocumentChunk
from app.retrieval.models import RetrievalResult


@dataclass(frozen=True)
class NeighborExpansionConfig:
    enabled: bool = False
    chunks_before: int = 1
    chunks_after: int = 1
    max_search_distance: int = 2
    max_expanded_chunks_total: int = 24
    neighbor_seed_count: int = 4
    neighbor_non_seed_count: int = 8

    def __post_init__(self):
        if (min(self.chunks_before, self.chunks_after) < 0
                or self.chunks_before + self.chunks_after > 2
                or not 1 <= self.max_search_distance <= 4
                or not 1 <= self.max_expanded_chunks_total <= 64
                or not 1 <= self.neighbor_seed_count <= 64
                or not 0 <= self.neighbor_non_seed_count <= 64):
            raise ValueError("Invalid bounded neighbor expansion limits.")


@dataclass(frozen=True)
class NeighborExpansionDiagnostics:
    seed_chunk_ids: tuple[str, ...] = ()
    expanded_chunk_ids: tuple[str, ...] = ()
    neighbor_added_count: int = 0
    neighbor_skipped_boilerplate_count: int = 0
    neighbor_skipped_boundary_count: int = 0
    neighbor_skipped_metadata_count: int = 0
    deduplicated_count: int = 0
    proposed_chunk_count: int = 0
    budget_dropped_count: int = 0
    expansion_seconds: float = 0.0
    authoritative_candidate_count: int = 0
    non_seed_retained_count: int = 0
    non_seed_omitted_count: int = 0
    merged_candidate_count: int = 0
    neighbor_rediscovered_count: int = 0


@dataclass(frozen=True)
class NeighborExpansionResult:
    evidence: tuple[RetrievalResult, ...]
    diagnostics: NeighborExpansionDiagnostics


def _document(chunk):
    return (chunk.source_path or chunk.source_filename, chunk.source_filename)


def _header_only(chunk):
    headings = {heading.lstrip("#").strip().casefold() for heading in chunk.section_path}
    lines = [line.strip() for line in chunk.text.splitlines() if line.strip()]
    return chunk.metadata.get("header_only") is True or bool(lines) and all(
        line.lstrip("#").strip().casefold() in headings or re.match(r"^#{1,6}\s", line)
        for line in lines
    )


def _same_section_or_table(left, right):
    def tables(chunk):
        return {str(table["self_ref"]): tuple(table.get("headers", []))
                for table in chunk.metadata.get("tables", []) if isinstance(table, dict) and table.get("self_ref")}
    a, b = tables(left), tables(right)
    both_tables = bool(left.metadata.get("tables")) and bool(right.metadata.get("tables"))
    continuous = any(key in b and a[key] == b[key] and a[key] for key in a)
    if both_tables and not continuous:
        return False
    normalize = lambda chunk: tuple(" ".join(heading.casefold().split()) for heading in chunk.section_path)
    return normalize(left) == normalize(right) or bool(continuous)


class ContextualNeighborExpander:
    def __init__(self, chunks: Sequence[DocumentChunk], *, config: NeighborExpansionConfig,
                 excluded_chunk_ids: Iterable[str] = ()):
        self.config = config
        self.excluded = frozenset(excluded_chunk_ids) | {
            chunk.chunk_id for chunk in chunks if chunk.metadata.get("retrieval_excluded") is True
        }
        self.canonical = {chunk.chunk_id: chunk for chunk in chunks}
        self.documents, self.positions = {}, {}
        groups = defaultdict(list)
        for chunk in chunks:
            groups[_document(chunk)].append(chunk)
        for document, records in groups.items():
            indexed = {}
            for chunk in records:
                index = chunk.metadata.get("chunk_index")
                if type(index) is not int or index <= 0:
                    match = re.search(r"-(\d+)$", chunk.chunk_id)
                    index = int(match[1]) if match else None
                if index is None or index <= 0 or index in indexed:
                    indexed = {}
                    break
                indexed[index] = chunk
            self.documents[document] = indexed
            self.positions.update({chunk.chunk_id: index for index, chunk in indexed.items()})

    def expand(self, question: str, seeds: Sequence[RetrievalResult], catalog) -> NeighborExpansionResult:
        """Choose ranked seeds from the supplied pool, expand, then merge other candidates.

        The caller's broad authoritative pool is never mutated. A bounded prefix
        of non-seeds is reserved before adding neighbors to protect other documents.
        Added-neighbor counts mean novel IDs absent from the entire original pool.
        """
        if not self.config.enabled:
            return NeighborExpansionResult(tuple(seeds), NeighborExpansionDiagnostics())
        from app.generation.repair import select_repair_evidence

        started = time.perf_counter()
        proof = catalog.resolve(question, seeds)
        authorized = select_repair_evidence(question, proof.evidence, catalog) if proof.status != "conflict" else []
        unique = {}
        skipped_boilerplate = 0
        for seed in authorized:
            if seed.chunk_id in self.excluded:
                skipped_boilerplate += 1
            else:
                unique.setdefault(seed.chunk_id, seed)
        ranked = sorted(unique.values(), key=lambda item: (item.rank, item.chunk_id))
        retained_seeds = ranked[:min(self.config.neighbor_seed_count, self.config.max_expanded_chunks_total)]
        non_seeds = ranked[len(retained_seeds):]
        remaining = self.config.max_expanded_chunks_total - len(retained_seeds)
        # Under a tight cap share spare slots between novel context and fallback
        # candidates; disabling neighbors gives all spare slots to non-seeds.
        has_neighbors = self.config.chunks_before + self.config.chunks_after > 0
        merge_limit = min(self.config.neighbor_non_seed_count, len(non_seeds),
                          remaining // 2 if has_neighbors else remaining)
        retained_non_seeds = non_seeds[:merge_limit]
        excluded_seed_count = skipped_boilerplate
        proposed = []
        neighbor_ids = set()
        skipped_boundary = skipped_metadata = 0
        for seed in retained_seeds:
            canonical = self.canonical.get(seed.chunk_id)
            index = self.positions.get(seed.chunk_id)
            if canonical is None or index is None or _document(canonical) != _document(seed.chunk):
                proposed.append(seed)
                skipped_boundary += 1
                continue
            document = self.documents[_document(canonical)]
            blocked, checked = set(), {}

            def check(direction, distance):
                nonlocal skipped_boilerplate, skipped_boundary, skipped_metadata
                key = (direction, distance)
                if key in checked or direction in blocked:
                    return checked.get(key)
                checked[key] = None
                neighbor = document.get(index + direction * distance)
                if neighbor is None:
                    return None
                if neighbor.chunk_id in self.excluded:
                    skipped_boilerplate += 1
                    return None
                candidate = RetrievalResult(rank=seed.rank, chunk_id=neighbor.chunk_id, score=0.0, chunk=neighbor)
                decision = catalog.resolve(question, [candidate])
                evidence = select_repair_evidence(question, decision.evidence, catalog)
                if decision.status == "conflict":
                    skipped_boundary += 1
                    blocked.add(direction)
                    return None
                if not evidence:
                    # Metadata-only content disappears through the existing authority parser.
                    from app.generation.authority import parse_document_metadata
                    if parse_document_metadata(neighbor):
                        skipped_metadata += 1
                    else:
                        skipped_boundary += 1
                        blocked.add(direction)
                    return None
                cleaned = evidence[0]
                if cleaned.chunk.metadata.get("metadata_only") is True or _header_only(cleaned.chunk):
                    skipped_metadata += 1
                    if _header_only(cleaned.chunk) and not _same_section_or_table(seed.chunk, cleaned.chunk):
                        skipped_boundary += 1
                        blocked.add(direction)
                    return None
                if not _same_section_or_table(seed.chunk, cleaned.chunk):
                    skipped_boundary += 1
                    blocked.add(direction)
                    return None
                checked[key] = cleaned
                return cleaned

            before, after = self.config.chunks_before, self.config.chunks_after
            neighbors = []
            for direction, wanted in ((-1, before), (1, after)):
                if wanted:
                    candidate = check(direction, 1)
                    if candidate:
                        neighbors.append(candidate)
            budget = before + after
            # Prefer the second chunk on the available side before searching the missing side.
            available = [direction for direction in (-1, 1) if checked.get((direction, 1))]
            directions = available + [direction for direction in (1, -1) if direction not in available]
            for direction in directions:
                if not (before if direction == -1 else after):
                    continue
                for distance in range(2, self.config.max_search_distance + 1):
                    if len(neighbors) >= budget:
                        break
                    candidate = check(direction, distance)
                    if candidate:
                        neighbors.append(candidate)
            neighbor_ids.update(item.chunk_id for item in neighbors)
            proposed.extend(sorted([seed, *neighbors], key=lambda item: self.positions.get(item.chunk_id, index)))
        proposed.extend(retained_non_seeds)
        deduplicated = {item.chunk_id: item for item in proposed}
        # Keep a ranked non-seed prefix as well as seeds before filling with context.
        selected = {item.chunk_id: item for item in [*retained_seeds, *retained_non_seeds]}
        for candidate in proposed:
            if len(selected) >= self.config.max_expanded_chunks_total:
                break
            selected.setdefault(candidate.chunk_id, candidate)
        doc_order = {}
        for position, seed in enumerate([*retained_seeds, *retained_non_seeds]):
            doc_order.setdefault(_document(seed.chunk), position)
        ordered = sorted(selected.values(), key=lambda item: (
            doc_order.get(_document(item.chunk), 0), self.positions.get(item.chunk_id, 0), item.chunk_id
        ))
        final = tuple(item.model_copy(update={"rank": rank}) for rank, item in enumerate(ordered, 1))
        diagnostics = NeighborExpansionDiagnostics(
            seed_chunk_ids=tuple(seed.chunk_id for seed in retained_seeds),
            expanded_chunk_ids=tuple(item.chunk_id for item in final),
            neighbor_added_count=len(set(selected) - set(unique)),
            neighbor_skipped_boilerplate_count=skipped_boilerplate,
            neighbor_skipped_boundary_count=skipped_boundary,
            neighbor_skipped_metadata_count=skipped_metadata,
            deduplicated_count=len(proposed) - len(deduplicated) + len(authorized) - len(unique) - excluded_seed_count,
            proposed_chunk_count=len(proposed),
            budget_dropped_count=len((set(unique) | set(deduplicated)) - set(selected)),
            expansion_seconds=time.perf_counter() - started,
            authoritative_candidate_count=len(ranked),
            non_seed_retained_count=sum(item.chunk_id in selected for item in non_seeds),
            non_seed_omitted_count=sum(item.chunk_id not in selected for item in non_seeds),
            merged_candidate_count=len(final),
            neighbor_rediscovered_count=len(neighbor_ids & set(unique)),
        )
        return NeighborExpansionResult(final, diagnostics)


def add_neighbor_arguments(parser):
    parser.add_argument("--neighbor-expansion", dest="neighbor_expansion_enabled", action="store_true",
                        help="Opt-in authority-safe bounded context before statement selection.")
    parser.add_argument("--neighbor-chunks-before", type=int, default=1)
    parser.add_argument("--neighbor-chunks-after", type=int, default=1)
    parser.add_argument("--max-neighbor-search-distance", type=int, default=2)
    parser.add_argument("--max-expanded-chunks-total", type=int, default=24)
    parser.add_argument("--neighbor-seed-count", type=int, default=4)
    parser.add_argument("--neighbor-non-seed-count", type=int, default=8,
                        help="Bounded high-ranked non-seed prefix merged before statement ranking.")


def neighbor_expander_from_args(chunks, args, *, excluded_chunk_ids=()):
    config = NeighborExpansionConfig(
        enabled=getattr(args, "neighbor_expansion_enabled", False),
        chunks_before=getattr(args, "neighbor_chunks_before", 1),
        chunks_after=getattr(args, "neighbor_chunks_after", 1),
        max_search_distance=getattr(args, "max_neighbor_search_distance", 2),
        max_expanded_chunks_total=getattr(args, "max_expanded_chunks_total", 24),
        neighbor_seed_count=getattr(args, "neighbor_seed_count", 4),
        neighbor_non_seed_count=getattr(args, "neighbor_non_seed_count", 8),
    )
    return ContextualNeighborExpander(chunks, config=config, excluded_chunk_ids=excluded_chunk_ids) if config.enabled else None
