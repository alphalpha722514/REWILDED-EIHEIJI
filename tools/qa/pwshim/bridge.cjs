// Claude Code の確認用：Python の playwright.async_api の一部を、Node の Playwright で動かす中継（リポジトリには入れない）
// 1行1つの JSON を標準入力で受け、結果と出来事を標準出力へ返す。
const { chromium, devices } = require('playwright');
const readline = require('readline');
const objs = new Map(); let seq = 0;
const put = o => { const id = 'o' + (++seq); objs.set(id, o); return id; };
const out = m => process.stdout.write(JSON.stringify(m, (k, v) => v === undefined ? null : v) + '\n'); // Python 版と同じく undefined は None（キーを残す）
const routeWait = new Map();
const camel = o => { if (!o || typeof o !== 'object' || Array.isArray(o)) return o; const r = {}; for (const [k, v] of Object.entries(o)) r[k.replace(/_([a-z])/g, (_, c) => c.toUpperCase())] = camel(v); return r; };
const snake = o => { if (!o || typeof o !== 'object' || Array.isArray(o)) return o; const r = {}; for (const [k, v] of Object.entries(o)) r[k.replace(/[A-Z]/g, c => '_' + c.toLowerCase())] = snake(v); return r; };
// Python の evaluate と同じく、文字列が関数なら arg を渡して呼ぶ。式ならその値
const EVAL = ([s, a]) => { let v; try { v = (0, eval)('(' + s + ')'); } catch (e) { if (e instanceof SyntaxError) v = (0, eval)(s); else throw e; } return typeof v === 'function' ? v(a) : v; };
async function handle(m) {
  const g = id => objs.get(id);
  switch (m.op) {
    case 'devices': return snake(devices[m.name]);
    case 'launch': return put(await chromium.launch(camel(m.opts || {})));
    case 'newContext': return put(await g(m.b).newContext(camel(m.opts || {})));
    case 'newPage': { const pg = await g(m.c).newPage(); const id = put(pg);
      pg.on('pageerror', e => out({ ev: 'pageerror', page: id, msg: String(e && e.message || e), stack: String(e && e.stack || '') }));
      pg.on('console', c => out({ ev: 'console', page: id, text: c.text(), type: c.type() })); return id; }
    case 'route': { const t = g(m.t);
      await t.route(m.pattern, async r => { const rid = put(r); const req = r.request(); const p = new Promise(res => routeWait.set(rid, res));
        out({ ev: 'route', h: m.h, r: rid, url: req.url(), method: req.method(), rtype: req.resourceType() }); await p; objs.delete(rid); });
      return null; }
    case 'fulfill': { const r = g(m.r); const o = { status: m.status || 200 }; if (m.body != null) o.body = Buffer.from(m.body, 'base64'); if (m.contentType) o.contentType = m.contentType; if (m.headers) o.headers = m.headers;
      try { await r.fulfill(o); } finally { routeWait.get(m.r)?.(); routeWait.delete(m.r); } return null; }
    case 'abort': { const r = g(m.r); try { await r.abort(); } finally { routeWait.get(m.r)?.(); routeWait.delete(m.r); } return null; }
    case 'continue': { const r = g(m.r); try { await r.continue(); } finally { routeWait.get(m.r)?.(); routeWait.delete(m.r); } return null; }
    case 'goto': { await g(m.p).goto(m.url, camel(m.opts || {})); return null; }
    case 'reload': { await g(m.p).reload(camel(m.opts || {})); return null; }
    case 'evaluate': return await g(m.p).evaluate(EVAL, [m.expr, m.arg]);
    case 'waitForFunction': { await g(m.p).waitForFunction(EVAL, [m.expr, m.arg], camel(m.opts || {})); return true; }
    case 'click': { await g(m.p).click(m.sel, camel(m.opts || {})); return null; }
    case 'tapSel': { await g(m.p).tap(m.sel, camel(m.opts || {})); return null; }
    case 'screenshot': { await g(m.p).screenshot(camel(m.opts || {})); return null; }
    case 'addInit': { await g(m.p).addInitScript(m.script); return null; }
    case 'setViewport': { await g(m.p).setViewportSize(m.size); return null; }
    case 'bbox': return await g(m.p).locator(m.sel).boundingBox();
    case 'clock': { const ck = g(m.p).clock; return await ck[m.fn](...(m.args || [])); }
    case 'setDefTimeout': { g(m.p).setDefaultTimeout(m.ms); return null; }
    case 'locOp': { let l = g(m.p).locator(m.sel); if (m.first) l = l.first(); if ((m.fn === 'evaluateAll' || m.fn === 'evaluate') && typeof (m.args||[])[0] === 'string') { const f = eval('(' + m.args[0] + ')'); return await l[m.fn](f, m.args[1]); } return await l[m.fn](...(m.args || []).map(x => (x && typeof x === 'object' && !Array.isArray(x)) ? camel(x) : x)); }
    case 'key': { const k = g(m.p).keyboard; await k[m.fn](m.key, camel(m.opts || {})); return null; }
    case 'touchTap': { await g(m.p).touchscreen.tap(m.x, m.y); return null; }
    case 'mouse': { const ms = g(m.p).mouse; await ms[m.fn](...(m.args || [])); return null; }
    case 'cdp': return put(await g(m.c).newCDPSession(g(m.p)));
    case 'cdpSend': return await g(m.s).send(m.method, m.params || {});
    case 'close': { const o = g(m.o); if (o) await o.close(); return null; }
    default: throw new Error('unknown op ' + m.op);
  }
}
readline.createInterface({ input: process.stdin }).on('line', async line => {
  let m; try { m = JSON.parse(line); } catch { return; }
  try { const v = await handle(m); out({ id: m.id, ok: true, v: v === undefined ? null : v }); }
  catch (e) { out({ id: m.id, ok: false, err: String(e && e.message || e), name: e && e.name }); }
}).on('close', () => process.exit(0));
