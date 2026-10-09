import { RefreshCw } from 'lucide-react';

export default function HealthIndicator({ health, onRefresh }) {
  const labels = { checking: 'Checking', online: 'Online', unavailable: 'Unavailable' };
  const description = health.data
    ? `API: ${health.data.api}; local model: ${health.data.model}; document index: ${health.data.retrieval_ready ? 'ready' : 'not ready'}`
    : 'Service connection';
  return (
    <div className="health" title={description}>
      <span className={`health-dot ${health.state}`} aria-hidden="true" />
      <span role="status">{labels[health.state]}</span>
      <button className="icon-button" type="button" onClick={onRefresh} disabled={health.state === 'checking'}
        aria-label="Refresh service health" title="Refresh service health"><RefreshCw size={15} aria-hidden="true" /></button>
    </div>
  );
}
