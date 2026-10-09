import { useEffect, useRef, useState } from 'react';
import { Files, Plus } from 'lucide-react';
import { client } from '../api/client.js';

export default function Ingestion({ busy, setBusy, onComplete }) {
  const [paths, setPaths] = useState('');
  const [result, setResult] = useState(null);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const request = useRef(null);
  useEffect(() => () => request.current?.abort(), []);
  async function ingest(event) {
    event.preventDefault();
    if (busy || request.current) return;
    const files = paths.split(/\r?\n/).map((value) => value.trim()).filter(Boolean);
    if (!files.length) { setError('Enter at least one relative server PDF path.'); return; }
    const controller = new AbortController();
    request.current = controller;
    setLoading(true); setBusy(true); setError(''); setResult(null);
    try { setResult(await client.ingest(files, controller.signal)); onComplete(); }
    catch (failure) { if (failure.name !== 'AbortError') setError(failure.message); }
    finally { setLoading(false); setBusy(false); request.current = null; }
  }
  return (
    <details className="ingestion">
      <summary><Files size={17} aria-hidden="true" />Server documents</summary>
      <form onSubmit={ingest}>
        <label htmlFor="server-files">Existing server PDF paths, one per line</label>
        <textarea id="server-files" rows={3} value={paths} onChange={(event) => setPaths(event.target.value)} disabled={loading} />
        <p className="ingestion-note">Relative to the configured source directory. This replaces the active index; it does not upload files.</p>
        <button className="secondary-button" disabled={busy || !paths.trim()}><Plus size={16} aria-hidden="true" />{loading ? 'Indexing documents...' : 'Build document index'}</button>
        {error && <p className="error-message" role="alert">{error}</p>}
        {result && <div className="ingestion-result" role="status"><p>{result.documents_processed} documents processed. {result.chunks_created} chunks indexed.</p>{result.warnings.map((warning, i) => <p key={i}>{warning}</p>)}</div>}
      </form>
    </details>
  );
}
