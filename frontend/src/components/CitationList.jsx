import { FileText } from 'lucide-react';

export default function CitationList({ citations }) {
  if (!citations.length) return null;
  return (
    <section className="citations" aria-label="Sources">
      <h3>Sources</h3>
      <ul>
        {citations.map((citation) => (
          <li key={citation.chunk_id}>
            <FileText size={16} aria-hidden="true" />
            <div>
              <span className="source-name">{citation.source_filename}</span>
              {!!citation.page_numbers.length && <span className="source-detail">{citation.page_numbers.length === 1 ? 'Page' : 'Pages'} {citation.page_numbers.join(', ')}</span>}
              {!!citation.section_path.length && <span className="source-detail">{citation.section_path.join(' / ')}</span>}
            </div>
          </li>
        ))}
      </ul>
    </section>
  );
}
