"""Self-check cho tầng báo lỗi AI (hướng A). Chạy: python test_ai_error_layer.py

Trích các hàm thuần từ static/app.js rồi chạy bằng Node để kiểm tra
phân loại lỗi và chính sách cache, không cần browser.
"""
import io
import json
import os
import re
import subprocess
import sys
import tempfile

APP = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'static', 'app.js')

src = io.open(APP, encoding='utf-8').read()

# 1. Trích aiErrorHumanMessage
m = re.search(r'function aiErrorHumanMessage\(code, raw\) \{.*?\n\}', src, re.S)
assert m, 'aiErrorHumanMessage không tìm thấy trong static/app.js'
fn_err = m.group(0)

# 2. Trích _browserAiCacheSet + biến cache
m2 = re.search(r'const _BROWSER_AI_RESPONSE_CACHE = new Map\(\);.*?\nfunction _browserAiCacheSet\(key, val\) \{.*?\n\}', src, re.S)
assert m2, '_browserAiCacheSet không tìm thấy trong static/app.js'
fn_cache = m2.group(0)

harness = """
%s
%s

const cases = [
  ['NO_KEY', '', 'Chưa có Gemini API Key'],
  ['', '', 'Chưa có Gemini API Key'],
  ['429', 'Quota exceeded', 'Key đã hết hạn mức'],
  ['403', 'API key not valid', 'Key không hợp lệ'],
  ['400', 'Bad Request', 'Yêu cầu không hợp lệ'],
  ['503', 'The model is overloaded', 'Gemini đang quá tải'],
  ['TIMEOUT', 'Gemini phản hồi quá chậm (quá 45 giây)', 'Gemini phản hồi quá chậm'],
  ['NETWORK', 'Failed to fetch', 'Không kết nối được Gemini'],
  ['SAFETY', 'blocked', 'AI không phản hồi'],
];

let fail = 0;
for (const [code, raw, expect] of cases) {
  const got = aiErrorHumanMessage(code, raw).title;
  if (!got.includes(expect)) {
    console.log('FAIL phan loai: code=' + code + ' raw=' + raw + ' -> "' + got + '" (mong doi chua "' + expect + '")');
    fail++;
  }
}

// Moi ket qua phai co title VA hint, khong duoc rong
for (const [code, raw] of cases) {
  const h = aiErrorHumanMessage(code, raw);
  if (!h.title || !h.hint) { console.log('FAIL thieu title/hint cho ' + code); fail++; }
}

// Cache: ket qua suy giam KHONG duoc luu
_browserAiCacheSet('k1', { success: true, ai_degraded: true, reply: 'loi giai goc' });
if (_BROWSER_AI_RESPONSE_CACHE.has('k1')) { console.log('FAIL cache luu ket qua ai_degraded'); fail++; }

_browserAiCacheSet('k2', { success: false });
if (_BROWSER_AI_RESPONSE_CACHE.has('k2')) { console.log('FAIL cache luu ket qua that bai'); fail++; }

_browserAiCacheSet('k3', { success: true, reply: 'AI tra loi that' });
if (!_BROWSER_AI_RESPONSE_CACHE.has('k3')) { console.log('FAIL cache khong luu ket qua thanh cong'); fail++; }
if (_BROWSER_AI_RESPONSE_CACHE.get('k3').val.reply !== 'AI tra loi that') { console.log('FAIL cache sai du lieu'); fail++; }

// Gioi han kich thuoc cache
for (let i = 0; i < 200; i++) _browserAiCacheSet('x' + i, { success: true, reply: 'r' + i });
if (_BROWSER_AI_RESPONSE_CACHE.size > _BROWSER_AI_CACHE_MAX) {
  console.log('FAIL cache vuot gioi han: ' + _BROWSER_AI_RESPONSE_CACHE.size + ' > ' + _BROWSER_AI_CACHE_MAX);
  fail++;
}

if (fail === 0) console.log('SELF-CHECK OK (' + cases.length + ' phan loai + 5 kiem tra cache)');
process.exit(fail === 0 ? 0 : 1);
""" % (fn_err, fn_cache)

with tempfile.NamedTemporaryFile('w', suffix='.js', delete=False, encoding='utf-8') as f:
    f.write(harness)
    tmp = f.name

node = 'node'
try:
    r = subprocess.run([node, tmp], capture_output=True, text=True, encoding='utf-8', timeout=120)
except FileNotFoundError:
    print('SKIP: không tìm thấy node trong PATH')
    sys.exit(0)
finally:
    try:
        os.unlink(tmp)
    except OSError:
        pass

print((r.stdout or '').strip())
if r.returncode != 0:
    print((r.stderr or '').strip())
sys.exit(r.returncode)
