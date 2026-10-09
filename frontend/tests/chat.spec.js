import { createServer } from 'node:http';
import { test, expect } from '@playwright/test';

const healthy = { status: 'ok', api: 'ok', ollama: 'ok', model: 'available', retrieval_ready: true };
const frame = (event, data) => `event: ${event}\ndata: ${JSON.stringify(data)}\n\n`;
let server;
let requests = [];

// This synthetic server exercises the real Vite proxy and browser stream reader.
// It never forwards requests to FastAPI, an index, or a model service.
test.beforeAll(async () => {
  server = createServer(async (request, response) => {
    let body = '';
    for await (const part of request) body += part;
    requests.push({ url: request.url, key: request.headers['x-api-key'], body });
    if (request.url === '/health') {
      response.setHeader('Content-Type', 'application/json');
      response.end(JSON.stringify(healthy));
      return;
    }
    if (request.headers['x-api-key'] !== 'synthetic-browser-test-key') { response.writeHead(401).end(); return; }
    if (request.url === '/ingest') {
      response.setHeader('Content-Type', 'application/json');
      response.end(JSON.stringify({ status: 'completed', documents_processed: 1, chunks_created: 3, warnings: [] }));
      return;
    }
    if (request.url !== '/query') { response.writeHead(404).end(); return; }
    const { question } = JSON.parse(body);
    if (question === 'Authentication test') { response.writeHead(401).end(); return; }
    response.writeHead(200, { 'Content-Type': 'text/event-stream', 'Cache-Control': 'no-cache' });
    if (question === 'Malformed test') { response.end('event: status\ndata: not-json\n\n'); return; }
    const status = question === 'Refusal test' ? 'refused' : question === 'Conflict test' ? 'conflict' : 'answered';
    response.write(frame('status', { status }));
    if (status !== 'answered') { response.end(frame('complete', { reason: 'synthetic_test_reason' })); return; }
    response.write(frame('answer_delta', { text: 'First synthetic statement.' }));
    if (question === 'Interruption test') { response.end(); return; }
    const timer = setTimeout(() => {
      response.write(frame('answer_delta', { text: ' Second synthetic statement.' }));
      response.write(frame('citation', { chunk_id: 'sample-unit', source_filename: 'example.pdf', page_numbers: [2], section_path: ['Example section'] }));
      response.end(frame('complete', { reason: 'supported' }));
    }, 600);
    response.on('close', () => clearTimeout(timer));
  });
  await new Promise((resolve, reject) => { server.once('error', reject); server.listen(18888, '127.0.0.1', resolve); });
});
test.afterAll(async () => { server.closeAllConnections(); await new Promise((resolve) => server.close(resolve)); });
test.beforeEach(async ({ page }) => { requests = []; await page.goto('/'); });

test('proxy, incremental stream, citations, keyboard controls and layout', async ({ page }, testInfo) => {
  const errors = [];
  page.on('pageerror', (error) => errors.push(error.message));
  await expect(page.getByRole('status')).toHaveText('Online');
  await expect(page.getByRole('button', { name: 'Send', exact: true })).toBeDisabled();
  const question = page.getByRole('textbox', { name: 'Your question', exact: true });
  await question.fill('Synthetic query');
  await question.press('Shift+Enter');
  await expect(question).toHaveValue('Synthetic query\n');
  await question.press('Enter');
  await expect(page.getByText('First synthetic statement.', { exact: true })).toBeVisible();
  await expect(page.getByRole('button', { name: 'Sending', exact: true })).toBeDisabled();
  await expect(page.getByText('First synthetic statement. Second synthetic statement.', { exact: true })).toBeVisible();
  await expect(page.getByText('example.pdf', { exact: true })).toBeVisible();
  await expect(page.getByText('Page 2', { exact: true })).toBeVisible();
  await expect(page.getByText('Example section', { exact: true })).toBeVisible();
  await expect(page.getByText('Receiving', { exact: true })).toHaveCount(0);
  expect(requests.find((item) => item.url === '/query')).toEqual({ url: '/query', key: 'synthetic-browser-test-key', body: JSON.stringify({ question: 'Synthetic query' }) });
  expect(requests.find((item) => item.url === '/health').key).toBeUndefined();
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
  await page.screenshot({ path: testInfo.outputPath('chat.png'), fullPage: true });
  expect(errors).toEqual([]);
});

for (const [question, expected] of [
  ['Refusal test', 'Unable to provide a supported answer'],
  ['Conflict test', 'Conflicting evidence'],
  ['Authentication test', 'Authentication failed. Check the configured API key.'],
  ['Malformed test', 'The service returned an invalid response. Please try again.'],
  ['Interruption test', 'The response was interrupted. Any text shown is incomplete. Please retry.'],
]) {
  test(question, async ({ page }) => {
    await page.getByRole('textbox', { name: 'Your question', exact: true }).fill(question);
    await page.getByRole('button', { name: 'Send', exact: true }).click();
    await expect(page.getByText(expected, { exact: true })).toBeVisible();
    await expect(page.getByRole('region', { name: 'Sources' })).toHaveCount(0);
  });
}

test('health checking, degraded, malformed and offline states', async ({ page }) => {
  await page.route('**/api/health', async (route) => {
    await new Promise((resolve) => setTimeout(resolve, 400));
    await route.fulfill({ json: { ...healthy, status: 'degraded', model: 'missing', retrieval_ready: false } });
  });
  await page.reload();
  await expect(page.getByText('Checking', { exact: true })).toBeVisible();
  await expect(page.getByText('Unavailable', { exact: true })).toBeVisible();
  await expect(page.getByText('No document index is ready.')).toBeVisible();
  await page.route('**/api/health', (route) => route.fulfill({ json: {} }));
  await page.getByRole('button', { name: 'Refresh service health' }).click();
  await expect(page.getByText('Unavailable', { exact: true })).toBeVisible();
  await page.route('**/api/health', (route) => route.abort());
  await page.getByRole('button', { name: 'Refresh service health' }).click();
  await expect(page.getByText('Unavailable', { exact: true })).toBeVisible();
});

test('ingestion sends relative server paths without uploading a file', async ({ page }) => {
  await page.getByText('Server documents', { exact: true }).click();
  await page.getByRole('textbox', { name: 'Existing server PDF paths, one per line' }).fill('example.pdf');
  await page.getByRole('button', { name: 'Build document index' }).click();
  await expect(page.getByText('1 documents processed. 3 chunks indexed.')).toBeVisible();
  expect(requests.find((item) => item.url === '/ingest')).toEqual({ url: '/ingest', key: 'synthetic-browser-test-key', body: JSON.stringify({ files: ['example.pdf'] }) });
});
