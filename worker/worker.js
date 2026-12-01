// Cloudflare Worker: proxy Gemini giữ API key phía server.
// Trình duyệt chỉ biết URL worker, không bao giờ thấy key.
// Deploy: xem worker/README.md

const ALLOW_ORIGINS = [
  'https://tnpthinh.github.io',
  'http://localhost:8080',
  'http://127.0.0.1:8080',
];

// Chỉ cho phép model đã biết: tránh bị dùng endpoint của bạn gọi model đắt tiền.
const ALLOW_MODELS = new Set([
  'gemini-2.0-flash',
  'gemini-2.0-flash-lite',
  'gemini-2.5-flash',
]);
const DEFAULT_MODEL = 'gemini-2.0-flash';

const MAX_PROMPT_CHARS = 30000;
const RATE_WINDOW_MS = 60 * 1000;
const RATE_LIMIT = 20;

// ponytail: rate limit nằm trong bộ nhớ isolate (mỗi isolate một Map, reset khi cold start).
// Đủ chặn một client spam liên tục. Khi cần chính xác toàn cục -> Workers KV hoặc Durable Object.
const _hits = new Map();
function rateLimited(ip) {
  const now = Date.now();
  const rec = _hits.get(ip);
  if (!rec || now - rec.start > RATE_WINDOW_MS) {
    if (_hits.size > 5000) _hits.clear();
    _hits.set(ip, { start: now, n: 1 });
    return false;
  }
  rec.n += 1;
  return rec.n > RATE_LIMIT;
}

function corsHeaders(origin) {
  return {
    'Access-Control-Allow-Origin': origin,
    'Access-Control-Allow-Methods': 'POST, OPTIONS',
    'Access-Control-Allow-Headers': 'content-type, x-app-token',
    'Access-Control-Max-Age': '86400',
    Vary: 'Origin',
  };
}

function json(body, status, origin) {
  return new Response(JSON.stringify(body), {
    status,
    headers: {
      'content-type': 'application/json; charset=utf-8',
      ...corsHeaders(origin),
    },
  });
}

export default {
  async fetch(req, env) {
    const origin = req.headers.get('Origin') || '';
    const allowed = ALLOW_ORIGINS.includes(origin);

    if (req.method === 'OPTIONS') {
      return new Response(null, {
        status: allowed ? 204 : 403,
        headers: corsHeaders(allowed ? origin : ALLOW_ORIGINS[0]),
      });
    }
    if (req.method !== 'POST') {
      return json({ success: false, error: 'Chỉ nhận POST', error_code: 'METHOD' }, 405, origin);
    }
    if (!allowed) {
      return json(
        { success: false, error: `Origin không được phép: ${origin || '(trống)'}`, error_code: 'ORIGIN' },
        403,
        origin
      );
    }
    if (!env.GEMINI_API_KEY) {
      return json(
        { success: false, error: 'Worker chưa có secret GEMINI_API_KEY (chạy: wrangler secret put GEMINI_API_KEY)', error_code: 'NO_KEY' },
        500,
        origin
      );
    }
    if (env.APP_TOKEN && req.headers.get('x-app-token') !== env.APP_TOKEN) {
      return json({ success: false, error: 'Thiếu hoặc sai x-app-token', error_code: '403' }, 403, origin);
    }

    const ip = req.headers.get('CF-Connecting-IP') || 'unknown';
    if (rateLimited(ip)) {
      return json({ success: false, error: `Quá ${RATE_LIMIT} request/phút`, error_code: '429' }, 429, origin);
    }

    let body;
    try {
      body = await req.json();
    } catch {
      return json({ success: false, error: 'Body không phải JSON hợp lệ', error_code: '400' }, 400, origin);
    }

    const prompt = String(body?.prompt || '').trim();
    if (!prompt) {
      return json({ success: false, error: 'Thiếu trường prompt', error_code: '400' }, 400, origin);
    }
    if (prompt.length > MAX_PROMPT_CHARS) {
      return json(
        { success: false, error: `Prompt quá dài: ${prompt.length} > ${MAX_PROMPT_CHARS} ký tự`, error_code: '400' },
        400,
        origin
      );
    }

    const model = ALLOW_MODELS.has(body?.model) ? body.model : DEFAULT_MODEL;

    const parts = [{ text: prompt }];
    if (body?.image) {
      const raw = String(body.image);
      const data = raw.includes(',') ? raw.split(',')[1] : raw;
      parts.push({ inline_data: { mime_type: String(body.mime || 'image/jpeg'), data } });
    }

    const url =
      `https://generativelanguage.googleapis.com/v1beta/models/${model}:generateContent` +
      `?key=${encodeURIComponent(env.GEMINI_API_KEY)}`;

    let upstream;
    try {
      upstream = await fetch(url, {
        method: 'POST',
        headers: { 'content-type': 'application/json' },
        body: JSON.stringify({
          contents: [{ role: 'user', parts }],
          generationConfig: { temperature: 0.35, maxOutputTokens: 4096 },
        }),
      });
    } catch (e) {
      return json(
        { success: false, error: `Không gọi được Gemini: ${e?.message || e}`, error_code: 'NETWORK' },
        502,
        origin
      );
    }

    const raw = await upstream.text();
    if (!upstream.ok) {
      let msg = raw.slice(0, 400);
      let code = String(upstream.status);
      try {
        const j = JSON.parse(raw);
        msg = j?.error?.message || msg;
        code = String(j?.error?.code || upstream.status);
      } catch {}
      return json({ success: false, error: msg, error_code: code }, upstream.status, origin);
    }

    let parsed;
    try {
      parsed = JSON.parse(raw);
    } catch {
      return json({ success: false, error: 'Gemini trả về không phải JSON', error_code: 'EMPTY' }, 502, origin);
    }

    const text = (parsed?.candidates?.[0]?.content?.parts || [])
      .map((p) => p.text || '')
      .join('')
      .trim();

    if (!text) {
      const block = parsed?.promptFeedback?.blockReason || '';
      return json(
        {
          success: false,
          error: block ? `Nội dung bị chặn bởi bộ lọc an toàn (${block})` : 'Gemini trả về nội dung rỗng',
          error_code: block ? 'SAFETY' : 'EMPTY',
        },
        502,
        origin
      );
    }

    return json({ success: true, text, model }, 200, origin);
  },
};
