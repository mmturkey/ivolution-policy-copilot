const env = import.meta.env || {};
const configuredBase = (env.VITE_API_BASE_URL || '/api').replace(/\/$/, '');
const defaultBase = env.DEV ? '/api' : configuredBase;

export class ApiError extends Error {
  constructor(code, message) {
    super(message);
    this.name = 'ApiError';
    this.code = code;
  }
}

const malformed = () => new ApiError('malformed', 'The service returned an invalid response. Please try again.');
const isObject = (value) => value !== null && typeof value === 'object' && !Array.isArray(value);
const stringList = (value) => Array.isArray(value) && value.every((item) => typeof item === 'string');

function validateCitation(data) {
  return isObject(data) && typeof data.chunk_id === 'string' && !!data.chunk_id
    && typeof data.source_filename === 'string' && !!data.source_filename
    && Array.isArray(data.page_numbers) && data.page_numbers.every((page) => Number.isInteger(page) && page > 0)
    && stringList(data.section_path);
}

// Buffer complete SSE frames, not network chunks: UTF-8 and event boundaries
// can be split across arbitrary reads. EOF is not a successful completion event.
export async function consumeQueryStream(response, onEvent) {
  if (!response.headers.get('content-type')?.toLowerCase().startsWith('text/event-stream') || !response.body) {
    throw malformed();
  }
  const reader = response.body.getReader();
  const decoder = new TextDecoder('utf-8', { fatal: true });
  let buffer = '';
  let status = null;
  let answer = '';
  let complete = false;

  function dispatch(frame) {
    let event = '';
    const dataLines = [];
    for (const line of frame.split(/\r?\n/)) {
      if (line.startsWith(':')) continue;
      const separator = line.indexOf(':');
      const field = separator < 0 ? line : line.slice(0, separator);
      const value = separator < 0 ? '' : line.slice(separator + 1).replace(/^ /, '');
      if (field === 'event') event = value;
      if (field === 'data') dataLines.push(value);
    }
    if (!event && !dataLines.length) return;
    let data;
    try { data = JSON.parse(dataLines.join('\n')); } catch { throw malformed(); }
    if (!isObject(data) || complete) throw malformed();
    if (event === 'status') {
      if (status || !['answered', 'refused', 'conflict'].includes(data.status)) throw malformed();
      status = data.status;
    } else {
      if (!status) throw malformed();
      if (event === 'answer_delta') {
        if (typeof data.text !== 'string') throw malformed();
        answer += data.text;
      } else if (event === 'citation') {
        if (!validateCitation(data)) throw malformed();
      } else if (event === 'complete') {
        if (typeof data.reason !== 'string' || !data.reason || (status === 'answered' && !answer.trim())) throw malformed();
        complete = true;
      } else {
        throw malformed();
      }
    }
    onEvent({ event, data });
  }

  try {
    while (!complete) {
      const { value, done } = await reader.read();
      try { buffer += decoder.decode(value, { stream: !done }); } catch { throw malformed(); }
      if (buffer.length > 1_048_576) throw malformed();
      let boundary;
      while ((boundary = /\r?\n\r?\n/.exec(buffer))) {
        const frame = buffer.slice(0, boundary.index);
        buffer = buffer.slice(boundary.index + boundary[0].length);
        dispatch(frame);
      }
      if (done) {
        if (!complete) throw new ApiError('interrupted', 'The response was interrupted. Any text shown is incomplete. Please retry.');
        break;
      }
    }
  } catch (error) {
    if (error instanceof ApiError || error.name === 'AbortError') throw error;
    throw new ApiError('interrupted', 'The response was interrupted. Any text shown is incomplete. Please retry.');
  } finally {
    await reader.cancel().catch(() => {});
    reader.releaseLock();
  }
}

export function createClient({ baseUrl = defaultBase, apiKey = env.VITE_RAG_API_KEY || '', fetchImpl = globalThis.fetch } = {}) {
  async function request(path, { payload, signal } = {}) {
    if (payload && !apiKey) throw new ApiError('configuration', 'Configure the local API key before sending a request.');
    let response;
    try {
      response = await fetchImpl(`${baseUrl.replace(/\/$/, '')}${path}`, {
        method: payload ? 'POST' : 'GET',
        headers: payload ? { 'Content-Type': 'application/json', 'X-API-Key': apiKey } : {},
        ...(payload ? { body: JSON.stringify(payload) } : {}),
        signal,
        cache: 'no-store',
        redirect: 'error',
      });
    } catch (error) {
      if (error.name === 'AbortError') throw error;
      throw new ApiError('offline', 'The service could not be reached. Check that the backend is running.');
    }
    if (!response.ok) {
      if ([401, 403].includes(response.status)) throw new ApiError('authentication', 'Authentication failed. Check the configured API key.');
      if (response.status === 422) throw new ApiError('validation', 'The service rejected the request. Check your question or server PDF paths.');
      if (response.status === 503) throw new ApiError('unavailable', 'The service is not ready. Check authentication, the local model, and the document index.');
      throw new ApiError('service', 'The service could not complete the request. Please try again.');
    }
    return response;
  }
  async function json(response) {
    try { return await response.json(); } catch { throw malformed(); }
  }
  return {
    async health(signal) {
      const data = await json(await request('/health', { signal }));
      if (!isObject(data) || !['ok', 'degraded'].includes(data.status) || data.api !== 'ok'
          || !['ok', 'unavailable'].includes(data.ollama)
          || !['available', 'missing', 'unavailable'].includes(data.model)
          || typeof data.retrieval_ready !== 'boolean') throw malformed();
      return data;
    },
    async query(question, onEvent, signal) {
      if (!question.trim()) throw new ApiError('validation', 'Enter a question first.');
      if (question.length > 2000) throw new ApiError('validation', 'Keep your question within 2,000 characters.');
      return consumeQueryStream(await request('/query', { payload: { question: question.trim() }, signal }), onEvent);
    },
    async ingest(files, signal) {
      if (!files.length || files.length > 100 || files.some((file) => typeof file !== 'string' || !file.trim())) {
        throw new ApiError('validation', 'Enter between 1 and 100 relative server PDF paths.');
      }
      const data = await json(await request('/ingest', { payload: { files }, signal }));
      if (!isObject(data) || data.status !== 'completed' || !Number.isInteger(data.documents_processed)
          || data.documents_processed < 0 || !Number.isInteger(data.chunks_created)
          || data.chunks_created < 0 || !stringList(data.warnings)) throw malformed();
      return data;
    },
  };
}

export const client = createClient();
