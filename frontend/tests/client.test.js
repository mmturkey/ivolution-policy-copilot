import test from 'node:test';
import assert from 'node:assert/strict';
import { consumeQueryStream, createClient } from '../src/api/client.js';

const frame = (event, data) => `event: ${event}\ndata: ${JSON.stringify(data)}\n\n`;
const status = (value = 'answered') => frame('status', { status: value });
const delta = (text) => frame('answer_delta', { text });
const complete = frame('complete', { reason: 'supported' });
const citation = { chunk_id: 'sample-unit', source_filename: 'example.pdf', page_numbers: [2], section_path: ['Example section'] };
const stream = (body) => new Response(body, { headers: { 'Content-Type': 'text/event-stream' } });
const errorCode = (code) => (error) => error.code === code;

test('SSE handles byte-split UTF-8, CRLF and comments', async () => {
  const input = `: keepalive\n\n${status()}${delta('Synthetic caf\u00e9 response.')}${frame('citation', citation)}${complete}`.replaceAll('\n', '\r\n');
  const bytes = new TextEncoder().encode(input);
  const events = [];
  await consumeQueryStream(stream(new ReadableStream({
    start(controller) { for (const byte of bytes) controller.enqueue(Uint8Array.of(byte)); controller.close(); },
  })), (event) => events.push(event));
  assert.deepEqual(events.map((event) => event.event), ['status', 'answer_delta', 'citation', 'complete']);
  assert.equal(events[1].data.text, 'Synthetic caf\u00e9 response.');
  assert.deepEqual(events[2].data, citation);
});

test('answer deltas are dispatched before completion arrives', async () => {
  let controller;
  const events = [];
  const encoder = new TextEncoder();
  const response = stream(new ReadableStream({ start(value) { controller = value; } }));
  const pending = consumeQueryStream(response, (event) => events.push(event));
  controller.enqueue(encoder.encode(status() + delta('First part.')));
  await new Promise((resolve) => setTimeout(resolve, 0));
  assert.equal(events.at(-1).event, 'answer_delta');
  controller.enqueue(encoder.encode(delta(' Second part.') + complete));
  await pending;
  assert.equal(events.at(-1).event, 'complete');
});

for (const value of ['refused', 'conflict']) {
  test(`${value} can complete without an answer`, async () => {
    const events = [];
    await consumeQueryStream(stream(status(value) + complete), (event) => events.push(event));
    assert.equal(events[0].data.status, value);
  });
}

for (const [name, body, code] of [
  ['truncated stream', status() + delta('Partial'), 'interrupted'],
  ['malformed JSON', status() + 'event: answer_delta\ndata: {broken}\n\n', 'malformed'],
  ['missing initial status', delta('Text') + complete, 'malformed'],
  ['empty answered result', status() + complete, 'malformed'],
  ['invalid citation', status() + frame('citation', { ...citation, page_numbers: [-1] }), 'malformed'],
  ['unknown event', status() + frame('unknown', {}), 'malformed'],
]) {
  test(name, async () => assert.rejects(consumeQueryStream(stream(body), () => {}), errorCode(code)));
}

test('rejects JSON instead of SSE', async () => {
  await assert.rejects(consumeQueryStream(Response.json({ answer: 'not SSE' }), () => {}), errorCode('malformed'));
});

test('query sends actual request shape and key; health is unauthenticated', async () => {
  const calls = [];
  const client = createClient({ baseUrl: '/api/', apiKey: 'synthetic-key', fetchImpl: async (url, options) => {
    calls.push({ url, options });
    return url.endsWith('/health')
      ? Response.json({ status: 'ok', api: 'ok', ollama: 'ok', model: 'available', retrieval_ready: true })
      : stream(status() + delta('Example response.') + complete);
  } });
  await client.query('  Example question?  ', () => {});
  await client.health();
  assert.equal(calls[0].url, '/api/query');
  assert.equal(calls[0].options.headers['X-API-Key'], 'synthetic-key');
  assert.deepEqual(JSON.parse(calls[0].options.body), { question: 'Example question?' });
  assert.deepEqual(calls[1].options.headers, {});
});

test('invalid questions and missing key fail before network access', async () => {
  const client = createClient({ apiKey: '', fetchImpl: () => assert.fail('Unexpected network request') });
  await assert.rejects(client.query('  ', () => {}), errorCode('validation'));
  await assert.rejects(client.query('x'.repeat(2001), () => {}), errorCode('validation'));
  await assert.rejects(client.query('Example?', () => {}), errorCode('configuration'));
});

for (const [httpStatus, code] of [[401, 'authentication'], [403, 'authentication'], [422, 'validation'], [503, 'unavailable'], [500, 'service']]) {
  test(`sanitizes HTTP ${httpStatus}`, async () => {
    const client = createClient({ apiKey: 'synthetic-key', fetchImpl: async () => new Response('DO NOT ECHO SERVER DETAILS', { status: httpStatus }) });
    await assert.rejects(client.query('Example?', () => {}), (error) => error.code === code && !error.message.includes('SERVER DETAILS'));
  });
}

test('network failure is reported without raw error text', async () => {
  const client = createClient({ fetchImpl: async () => { throw new Error('private internal detail'); } });
  await assert.rejects(client.health(), errorCode('offline'));
});

test('ingestion uses server-relative paths and validates summary', async () => {
  const summary = { status: 'completed', documents_processed: 1, chunks_created: 3, warnings: [] };
  const client = createClient({ apiKey: 'synthetic-key', fetchImpl: async (_url, options) => {
    assert.deepEqual(JSON.parse(options.body), { files: ['example.pdf'] });
    return Response.json(summary);
  } });
  assert.deepEqual(await client.ingest(['example.pdf']), summary);
  await assert.rejects(client.ingest([]), errorCode('validation'));
});

test('malformed health is not shown as online', async () => {
  const client = createClient({ fetchImpl: async () => Response.json({ status: 'ok' }) });
  await assert.rejects(client.health(), errorCode('malformed'));
});
