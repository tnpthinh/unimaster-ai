# Proxy AI bằng Cloudflare Worker

Key Gemini nằm ở secret của Worker. Trình duyệt chỉ biết URL Worker → mở `Ctrl+U` hay
DevTools cũng không thấy key.

## Cài đặt (1 lần, ~5 phút)

```bash
cd worker
npm install -g wrangler      # nếu chưa có
wrangler login
wrangler deploy              # in ra https://unimaster-ai-proxy.<subdomain>.workers.dev
wrangler secret put GEMINI_API_KEY
```

Dán key khi được hỏi. Key không ghi ra file, không vào git.

Tuỳ chọn — chặn người lạ dùng endpoint của bạn:

```bash
wrangler secret put APP_TOKEN     # nhập 1 chuỗi bí mật bất kỳ
```

Rồi trong app: **Cài đặt → 🛡️ Proxy AI Bảo Mật**, dán URL + token → **Lưu Proxy** → **Kiểm tra**.

## Nhúng sẵn cho bản GitHub Pages

Build standalone với biến môi trường (chỉ là URL, không phải key):

```bash
set AI_PROXY_URL=https://unimaster-ai-proxy.abc.workers.dev
python generate_standalone.py
```

`index.html` sinh ra sẽ có `window.__UNIMASTER_AI_PROXY__ = "..."`. Người dùng mở web là
AI chạy ngay, không phải nhập gì.

## Đổi origin được phép

Sửa `ALLOW_ORIGINS` trong `worker.js` rồi `wrangler deploy` lại. Mặc định đã có
`https://tnpthinh.github.io` và `http://localhost:8080`.

## Giới hạn

- Rate limit 20 request/phút/IP, đếm trong bộ nhớ isolate. Đủ chặn spam một client;
  cần chính xác toàn cục thì chuyển sang Workers KV hoặc Durable Object.
- Chỉ nhận 3 model trong `ALLOW_MODELS`, prompt ≤ 30000 ký tự.
- Timeout phía app 45 giây.

## Kiểm tra

```bash
curl -X POST https://unimaster-ai-proxy.abc.workers.dev ^
  -H "Origin: https://tnpthinh.github.io" ^
  -H "Content-Type: application/json" ^
  -d "{\"prompt\":\"Tra loi dung mot chu: OK\"}"
```

Mong đợi: `{"success":true,"text":"OK","model":"gemini-2.0-flash"}`.
Nếu trả `403` + `Origin không được phép` → thêm domain vào `ALLOW_ORIGINS`.
Nếu trả `NO_KEY` → chưa chạy `wrangler secret put GEMINI_API_KEY`.
