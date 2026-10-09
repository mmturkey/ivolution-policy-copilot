import { AlertCircle, BookOpen, ShieldAlert, User } from 'lucide-react';
import CitationList from './CitationList.jsx';

export default function Message({ message }) {
  const assistant = message.role === 'assistant';
  const finished = message.phase === 'complete';
  return (
    <article className={`message ${assistant ? 'assistant' : 'user'}`} aria-label={assistant ? 'Policy Copilot response' : 'Your question'}>
      <div className="avatar" aria-hidden="true">{assistant ? <BookOpen size={17} /> : <User size={17} />}</div>
      <div className="message-content">
        <div className="message-label">{assistant ? 'Policy Copilot' : 'You'}
          {assistant && message.phase === 'pending' && <span className="message-state">Working</span>}
          {assistant && message.phase === 'streaming' && <span className="message-state">Receiving</span>}
        </div>
        {finished && message.status === 'refused' && <div className="response-notice"><ShieldAlert size={18} aria-hidden="true" /><strong>Unable to provide a supported answer</strong></div>}
        {finished && message.status === 'refused' && !message.text && <p>The backend declined to answer from the available evidence.</p>}
        {finished && message.status === 'conflict' && <div className="response-notice"><AlertCircle size={18} aria-hidden="true" /><strong>Conflicting evidence</strong></div>}
        {!!message.text && <p className="answer-text">{message.text}</p>}
        {message.phase === 'pending' && <p className="pending-text">Waiting for a validated response...</p>}
        {message.error && <p className="error-message" role="alert"><AlertCircle size={17} aria-hidden="true" />{message.error}</p>}
        {finished && <CitationList citations={message.citations} />}
        {finished && message.reason && <details className="reason"><summary>Response reason</summary><p>{message.reason}</p></details>}
      </div>
    </article>
  );
}
