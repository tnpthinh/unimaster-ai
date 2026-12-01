// Self-check cho worker/worker.js (proxy Cloudflare). Chạy: node test_worker_proxy.mjs
// Không gọi mạng: stub globalThis.fetch để giả lập Gemini.
import worker from './worker/worker.js';

const ORIGIN_OK = 'https://tnpthinh.github.io';
const ORIGIN_BAD = 'https://evil.example';
const ENV = { GEMINI_API_KEY: 'fake-key-abc' };

let fail = 0;
const check = (name, cond, extra = '') => {
  if (!cond) { console.log('FAIL ' + name + (extra ? ' -> ' + extra : '')); fail++; }
};

// --- stub Gemini ---
let capturedUrl = '';
globalThis.fetch = async (url, init) => {
  capturedUrl = String(url);
  return new Response(
    JSON.stringify({ candidates: [{ content: { parts: [{ text: 'OK' }] } }] }),
    { status: 200, headers: { 'content-type': 'application/json' } }
  );
};

const post = (body, { origin = ORIGIN_OK, headers = {}, method = 'POST' } = {}) =>
  new Request('https://worker.test/', {
    method,
    headers: { 'content-type': 'application/json', Origin: origin, ...headers },
    body: method === 'OPTIONS' ? undefined : JSON.stringify(body),
  });

// 1. Preflight origin hợp lệ -> 204
{
  const r = await worker.fetch(post(null, { method: 'OPTIONS' }), ENV);
  check('preflight origin hop le', r.status === 204, 'status=' + r.status);
  check('preflight tra CORS', r.headers.get('Access-Control-Allow-Origin') === ORIGIN_OK, r.headers.get('Access-Control-Allow-Origin'));
}

// 2. Origin lạ -> 403 ORIGIN
{
  const r = await worker.fetch(post({ prompt: 'hi' }, { origin: ORIGIN_BAD }), ENV);
  const j = await r.json();
  check('chan origin la', r.status === 403 && j.error_code === 'ORIGIN', r.status + ' ' + j.error_code);
}

// 3. Thiếu secret -> NO_KEY
{
  const r = await worker.fetch(post({ prompt: 'hi' }), {});
  const j = await r.json();
  check('thieu secret -> NO_KEY', j.error_code === 'NO_KEY', j.error_code);
}

// 4. Prompt rỗng -> 400
{
  const r = await worker.fetch(post({ prompt: '   ' }), ENV);
  const j = await r.json();
  check('prompt rong -> 400', r.status === 400 && j.error_code === '400', r.status + ' ' + j.error_code);
}

// 5. Prompt quá dài -> 400
{
  const r = await worker.fetch(post({ prompt: 'x'.repeat(30001) }), ENV);
  const j = await r.json();
  check('prompt qua dai -> 400', r.status === 400 && j.error_code === '400', r.status + ' ' + j.error_code);
}

// 6. Gọi thành công: trả text, model mặc định, key CHỈ nằm ở URL phía server
{
  capturedUrl = '';
  const r = await worker.fetch(post({ prompt: 'Tra loi: OK' }), ENV);
  const j = await r.json();
  check('goi thanh cong', r.status === 200 && j.success === true && j.text === 'OK', JSON.stringify(j));
  check('model mac dinh', j.model === 'gemini-2.0-flash', j.model);
  check('key chi o phia server', capturedUrl.includes('key=fake-key-abc'), capturedUrl);
  const bodyText = JSON.stringify(j);
  check('response KHONG chua key', !bodyText.includes('fake-key-abc'), bodyText);
}

// 7. Model lạ -> rơi về model mặc định, không cho chọn tuỳ ý
{
  capturedUrl = '';
  const r = await worker.fetch(post({ prompt: 'x', model: 'gemini-ultra-expensive' }), ENV);
  const j = await r.json();
  check('model la -> mac dinh', j.model === 'gemini-2.0-flash', j.model);
  check('url dung model mac dinh', capturedUrl.includes('/models/gemini-2.0-flash:'), capturedUrl);
}

// 8. APP_TOKEN đặt mà thiếu header -> 403
{
  const env = { ...ENV, APP_TOKEN: 'sesame' };
  const r1 = await worker.fetch(post({ prompt: 'x' }), env);
  const j1 = await r1.json();
  check('thieu app token -> 403', r1.status === 403 && j1.error_code === '403', r1.status + ' ' + j1.error_code);
  const r2 = await worker.fetch(post({ prompt: 'x' }, { headers: { 'x-app-token': 'sesame' } }), env);
  check('dung app token -> 200', r2.status === 200, 'status=' + r2.status);
}

// 9. Gemini lỗi 429 -> chuyển nguyên mã lỗi về client
{
  globalThis.fetch = async () => new Response(
    JSON.stringify({ error: { code: 429, message: 'Quota exceeded' } }),
    { status: 429, headers: { 'content-type': 'application/json' } }
  );
  const r = await worker.fetch(post({ prompt: 'x' }), ENV);
  const j = await r.json();
  check('429 chuyen tiep', j.error_code === '429' && /Quota/.test(j.error), JSON.stringify(j));
}

// 10. Gemini trả rỗng -> EMPTY
{
  globalThis.fetch = async () => new Response(JSON.stringify({ candidates: [] }), { status: 200 });
  const r = await worker.fetch(post({ prompt: 'x' }), ENV);
  const j = await r.json();
  check('rong -> EMPTY', j.error_code === 'EMPTY', JSON.stringify(j));
}

// 11. Bị chặn an toàn -> SAFETY
{
  globalThis.fetch = async () => new Response(
    JSON.stringify({ candidates: [], promptFeedback: { blockReason: 'SAFETY' } }), { status: 200 });
  const r = await worker.fetch(post({ prompt: 'x' }), ENV);
  const j = await r.json();
  check('bi chan -> SAFETY', j.error_code === 'SAFETY', JSON.stringify(j));
}

// 12. Rate limit: 21 request cùng IP -> 429
{
  globalThis.fetch = async () => new Response(
    JSON.stringify({ candidates: [{ content: { parts: [{ text: 'OK' }] } }] }), { status: 200 });
  let last = 0;
  for (let i = 0; i < 21; i++) {
    const r = await worker.fetch(
      post({ prompt: 'x' }, { headers: { 'CF-Connecting-IP': '9.9.9.9' } }), ENV);
    last = r.status;
  }
  check('rate limit 21 request -> 429', last === 429, 'status=' + last);
}

if (fail === 0) console.log('WORKER SELF-CHECK OK (12 nhom kiem tra)');
process.exit(fail === 0 ? 0 : 1);
