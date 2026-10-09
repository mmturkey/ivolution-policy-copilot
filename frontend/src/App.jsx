import { useCallback, useEffect, useRef, useState } from 'react';
import { BookOpen } from 'lucide-react';
import { client } from './api/client.js';
import Chat from './components/Chat.jsx';
import HealthIndicator from './components/HealthIndicator.jsx';
import Ingestion from './components/Ingestion.jsx';

export default function App() {
  const [health, setHealth] = useState({ state: 'checking', data: null });
  const [busy, setBusy] = useState(false);
  const healthRequest = useRef(null);
  const refreshHealth = useCallback(async () => {
    healthRequest.current?.abort();
    const controller = new AbortController();
    healthRequest.current = controller;
    setHealth((previous) => ({ ...previous, state: 'checking' }));
    const timeout = setTimeout(() => controller.abort(), 10000);
    try {
      const data = await client.health(controller.signal);
      if (healthRequest.current === controller) setHealth({ state: data.status === 'ok' ? 'online' : 'unavailable', data });
    } catch {
      if (healthRequest.current === controller) setHealth({ state: 'unavailable', data: null });
    } finally {
      clearTimeout(timeout);
    }
  }, []);
  useEffect(() => {
    refreshHealth();
    const interval = setInterval(refreshHealth, 30000);
    return () => {
      clearInterval(interval);
      const controller = healthRequest.current;
      healthRequest.current = null;
      controller?.abort();
    };
  }, [refreshHealth]);

  return (
    <div className="app-shell">
      <header className="topbar">
        <a className="brand" href="#main"><BookOpen aria-hidden="true" size={22} />Policy Copilot</a>
        <HealthIndicator health={health} onRefresh={refreshHealth} />
      </header>
      <main id="main" className="workspace">
        <section className="page-heading" aria-labelledby="page-title">
          <span className="eyebrow">DOCUMENT WORKSPACE</span>
          <h1 id="page-title">Policy Copilot</h1>
          <p>Answers grounded in your company documents.</p>
          {health.data && !health.data.retrieval_ready && <p className="index-notice" role="status">No document index is ready.</p>}
        </section>
        <Chat busy={busy} setBusy={setBusy} />
        <Ingestion busy={busy} setBusy={setBusy} onComplete={refreshHealth} />
      </main>
      <footer>Policy Copilot <span aria-hidden="true">/</span> Company knowledge</footer>
    </div>
  );
}
