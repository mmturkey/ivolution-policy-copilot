import { useEffect, useRef, useState } from 'react';
import { ArrowUp, BookOpen, Square } from 'lucide-react';
import { client } from '../api/client.js';
import Message from './Message.jsx';

export default function Chat({ busy, setBusy }) {
  const [question, setQuestion] = useState('');
  const [messages, setMessages] = useState([]);
  const [error, setError] = useState('');
  const request = useRef(null);
  const end = useRef(null);
  const input = useRef(null);
  const stickToEnd = useRef(true);

  useEffect(() => () => request.current?.abort(), []);
  useEffect(() => { if (stickToEnd.current) end.current?.scrollIntoView({ block: 'nearest' }); }, [messages]);

  async function send(event) {
    event.preventDefault();
    if (busy || request.current) return;
    if (!question.trim()) { setError('Enter a question first.'); input.current?.focus(); return; }
    const text = question.trim();
    const id = crypto.randomUUID();
    const controller = new AbortController();
    request.current = controller;
    setBusy(true);
    setError('');
    setQuestion('');
    stickToEnd.current = true;
    setMessages((previous) => [...previous,
      { id: crypto.randomUUID(), role: 'user', text },
      { id, role: 'assistant', text: '', citations: [], phase: 'pending', status: null, reason: '' },
    ]);
    const update = (updater) => setMessages((previous) => previous.map((item) => item.id === id ? updater(item) : item));
    try {
      await client.query(text, ({ event: name, data }) => {
        update((message) => {
          if (name === 'status') return { ...message, status: data.status, phase: 'streaming' };
          if (name === 'answer_delta') return { ...message, text: message.text + data.text };
          if (name === 'citation') return { ...message, citations: [...message.citations.filter((citation) => citation.chunk_id !== data.chunk_id), data] };
          return { ...message, phase: 'complete', reason: data.reason };
        });
      }, controller.signal);
    } catch (failure) {
      update((message) => ({ ...message, phase: 'error', error: failure.name === 'AbortError'
        ? 'Request stopped. Any text shown is incomplete.' : failure.message }));
      setQuestion((current) => current || text);
    } finally {
      request.current = null;
      setBusy(false);
      input.current?.focus();
    }
  }

  return (
    <section className="chat" aria-label="Chat">
      <div className="conversation" role="log" aria-label="Conversation" aria-live="polite" aria-relevant="additions text"
        onScroll={(event) => {
          const element = event.currentTarget;
          stickToEnd.current = element.scrollHeight - element.scrollTop - element.clientHeight < 80;
        }}>
        {!messages.length && <div className="empty-state"><BookOpen size={32} strokeWidth={1.4} aria-hidden="true" /><h2>A place for your questions</h2><p>No messages yet.</p></div>}
        {messages.map((message) => <Message key={message.id} message={message} />)}
        <div ref={end} />
      </div>
      <form className="composer" onSubmit={send}>
        <label htmlFor="question">Your question</label>
        <div className="composer-input">
          <textarea id="question" ref={input} value={question} maxLength={2000} rows={3}
            placeholder="Ask about your company documents" aria-describedby={error ? 'question-error' : undefined}
            aria-invalid={!!error} onChange={(event) => { setQuestion(event.target.value); setError(''); }}
            onKeyDown={(event) => {
              if (event.key === 'Enter' && !event.shiftKey && !event.nativeEvent.isComposing) {
                event.preventDefault();
                if (!busy) event.currentTarget.form.requestSubmit();
              }
            }} />
          <div className="composer-actions">
            <span className="character-count">{question.length.toLocaleString()} / 2,000</span>
            {request.current && <button type="button" className="icon-button stop-button" aria-label="Stop response" title="Stop response" onClick={() => request.current?.abort()}><Square size={16} aria-hidden="true" /></button>}
            <button className="primary-button" type="submit" disabled={busy || !question.trim()}><ArrowUp size={17} aria-hidden="true" />{request.current ? 'Sending' : 'Send'}</button>
          </div>
        </div>
        {error && <p className="error-message" id="question-error" role="alert">{error}</p>}
      </form>
    </section>
  );
}
