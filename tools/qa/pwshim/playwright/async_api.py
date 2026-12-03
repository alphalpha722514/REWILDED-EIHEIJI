"""確認用：playwright.async_api の一部を Node の Playwright（bridge.cjs）で動かす中継（V3.0 の検証の道具。tools/qa/README.md）。
テストが使う範囲だけ：launch・new_context・new_page・route/fulfill/abort・goto・evaluate・wait_for_function・click・
keyboard・touchscreen・mouse・screenshot・set_viewport_size・locator().bounding_box・new_cdp_session・on('pageerror'|'console')。
"""
import asyncio
import base64
import inspect
import json
import os

BRIDGE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'bridge.cjs')


class Error(Exception):
    pass


class TimeoutError(Error):
    pass


class _Conn:
    def __init__(self):
        self.proc = None
        self.fut = {}
        self.seq = 0
        self.handlers = {}
        self.pages = {}

    async def start(self):
        self.proc = await asyncio.create_subprocess_exec('node', BRIDGE, stdin=asyncio.subprocess.PIPE, stdout=asyncio.subprocess.PIPE, limit=256 * 1024 * 1024)
        self.reader = asyncio.ensure_future(self._read())

    async def _read(self):
        while True:
            line = await self.proc.stdout.readline()
            if not line:
                break
            m = json.loads(line)
            if 'id' in m:
                f = self.fut.pop(m['id'], None)
                if f and not f.done():
                    if m['ok']:
                        f.set_result(m['v'])
                    else:
                        f.set_exception((TimeoutError if m.get('name') == 'TimeoutError' else Error)(m['err']))
            elif m.get('ev') == 'route':
                h = self.handlers.get(m['h'])
                asyncio.ensure_future(self._route(h, m))
            elif m.get('ev') in ('pageerror', 'console'):
                pg = self.pages.get(m['page'])
                if pg:
                    pg._emit(m)
        for f in self.fut.values():
            if not f.done():
                f.set_exception(Error('bridge closed'))

    async def _route(self, h, m):
        r = Route(self, m)
        try:
            n = len(inspect.signature(h).parameters)
            res = h(r, r.request) if n >= 2 else h(r)
            if inspect.isawaitable(res):
                await res
        except Exception as e:  # 失敗したら止めないで、中止にする
            print('route handler error', e, flush=True)
        if not r._done:
            await r.continue_()

    async def call(self, op, **kw):
        self.seq += 1
        i = self.seq
        f = asyncio.get_event_loop().create_future()
        self.fut[i] = f
        kw.update(op=op, id=i)
        self.proc.stdin.write((json.dumps(kw) + '\n').encode())
        await self.proc.stdin.drain()
        return await f

    async def stop(self):
        try:
            self.proc.stdin.close()
        except Exception:
            pass
        try:
            await asyncio.wait_for(self.proc.wait(), 20)
        except Exception:
            self.proc.kill()


class Request:
    def __init__(self, m):
        self.url = m['url']
        self.method = m['method']
        self.resource_type = m['rtype']


class Route:
    def __init__(self, c, m):
        self._c, self._id, self._done = c, m['r'], False
        self.request = Request(m)

    async def fulfill(self, status=200, body=None, content_type=None, headers=None, path=None, **_):
        if path is not None:
            body = open(path, 'rb').read()
        if isinstance(body, str):
            body = body.encode('utf8')
        self._done = True
        await self._c.call('fulfill', r=self._id, status=status, body=None if body is None else base64.b64encode(body).decode(), contentType=content_type, headers=headers)

    async def abort(self, *_a, **_k):
        self._done = True
        await self._c.call('abort', r=self._id)

    async def continue_(self, **_):
        self._done = True
        await self._c.call('continue', r=self._id)


class ConsoleMessage:
    def __init__(self, m):
        self.text, self.type = m['text'], m['type']

    def __str__(self):
        return self.text


class PageError(Error):
    def __init__(self, m):
        super().__init__(m['msg'])
        self.message, self.stack = m['msg'], m['stack']


class _Keyboard:
    def __init__(self, p):
        self._p = p

    async def press(self, key, **o):
        await self._p._c.call('key', p=self._p._id, fn='press', key=key, opts=o)

    async def down(self, key):
        await self._p._c.call('key', p=self._p._id, fn='down', key=key)

    async def up(self, key):
        await self._p._c.call('key', p=self._p._id, fn='up', key=key)


class _Touch:
    def __init__(self, p):
        self._p = p

    async def tap(self, x, y):
        await self._p._c.call('touchTap', p=self._p._id, x=x, y=y)


class _Mouse:
    def __init__(self, p):
        self._p = p

    def __getattr__(self, fn):
        async def f(*args, **_):
            await self._p._c.call('mouse', p=self._p._id, fn=fn, args=list(args))
        return f


class _Clock:
    def __init__(self, p):
        self._p = p

    async def _c(self, fn, *args):
        return await self._p._c.call('clock', p=self._p._id, fn=fn, args=list(args))

    async def install(self, **o): return await self._c('install', o) if o else await self._c('install')
    async def pause_at(self, t): return await self._c('pauseAt', t)
    async def fast_forward(self, t): return await self._c('fastForward', t)
    async def run_for(self, t): return await self._c('runFor', t)
    async def resume(self): return await self._c('resume')
    async def set_fixed_time(self, t): return await self._c('setFixedTime', t)


class Locator:
    def __init__(self, p, sel, first=False):
        self._p, self._sel, self._first = p, sel, first

    @property
    def first(self):
        return Locator(self._p, self._sel, True)

    async def _op(self, fn, *args):
        return await self._p._c.call('locOp', p=self._p._id, sel=self._sel, first=self._first, fn=fn, args=list(args))

    def get_by_text(self, text, exact=False):
        import json as _j
        return Locator(self._p, self._sel + ' >> internal:text=' + _j.dumps(text, ensure_ascii=False) + ('s' if exact else 'i'))

    def locator(self, sel):
        return Locator(self._p, self._sel + ' >> ' + sel)

    def filter(self, has_text=None, **_):
        import json as _j
        if has_text is None:
            return self
        return Locator(self._p, self._sel + ' >> internal:has-text=' + _j.dumps(has_text, ensure_ascii=False) + 'i')

    def get_by_role(self, role, name=None, exact=False):
        import json as _j
        q = 'internal:role=' + role + ('' if name is None else '[name=' + _j.dumps(name, ensure_ascii=False) + ('s' if exact else 'i') + ']')
        return Locator(self._p, self._sel + ' >> ' + q)

    async def is_visible(self): return await self._op('isVisible')
    async def is_hidden(self): return await self._op('isHidden')
    async def inner_text(self): return await self._op('innerText')
    async def all_text_contents(self): return await self._op('allTextContents')
    async def evaluate(self, expr, arg=None): return await (self._op('evaluate', expr) if arg is None else self._op('evaluate', expr, arg))
    async def evaluate_all(self, expr, arg=None): return await (self._op('evaluateAll', expr) if arg is None else self._op('evaluateAll', expr, arg))
    async def input_value(self): return await self._op('inputValue')
    async def select_option(self, value=None, **o): return await self._op('selectOption', value)
    async def count(self): return await self._op('count')
    async def wait_for(self, **o): return await self._op('waitFor', o)

    async def bounding_box(self):
        return await self._p._c.call('bbox', p=self._p._id, sel=self._sel)

    async def click(self, **o):
        await self._p._c.call('click', p=self._p._id, sel=self._sel, opts=o)

    async def tap(self, **o):
        await self._p._c.call('tapSel', p=self._p._id, sel=self._sel, opts=o)


class _TextLocator:
    # get_by_text(...).count() だけ（Claude Code の確認用。葉の要素の文字で数える）
    def __init__(self, p, text, exact):
        self._p, self._t, self._x = p, text, exact

    async def count(self):
        js = ("([t,x])=>Array.from(document.querySelectorAll('body *')).filter(e=>e.childElementCount===0"
              "&&(x?e.textContent.trim()===t:e.textContent.includes(t))).length")
        return await self._p.evaluate(js, [self._t, bool(self._x)])


class Page:
    def __init__(self, c, i, ctx):
        self._c, self._id, self.context = c, i, ctx
        self._on = {}
        self.keyboard, self.touchscreen, self.mouse = _Keyboard(self), _Touch(self), _Mouse(self)
        self.clock = _Clock(self)
        c.pages[i] = self

    def _emit(self, m):
        ev = m['ev']
        obj = PageError(m) if ev == 'pageerror' else ConsoleMessage(m)
        for cb in list(self._on.get(ev, [])):
            res = cb(obj)
            if inspect.isawaitable(res):
                asyncio.ensure_future(res)

    def on(self, ev, cb):
        self._on.setdefault(ev, []).append(cb)

    async def route(self, pattern, handler):
        self._c.seq += 1
        h = 'h' + str(self._c.seq)
        self._c.handlers[h] = handler
        await self._c.call('route', t=self._id, pattern=pattern, h=h)

    async def goto(self, url, **o):
        await self._c.call('goto', p=self._id, url=url, opts=o)

    async def reload(self, **o):
        await self._c.call('reload', p=self._id, opts=o)

    async def evaluate(self, expr, arg=None):
        return await self._c.call('evaluate', p=self._id, expr=expr, arg=arg)

    async def wait_for_function(self, expr, arg=None, **o):
        await self._c.call('waitForFunction', p=self._id, expr=expr, arg=arg, opts=o)

    def set_default_timeout(self, ms):
        asyncio.ensure_future(self._c.call('setDefTimeout', p=self._id, ms=ms))

    def get_by_role(self, role, name=None, exact=False):
        import json as _j
        q = 'internal:role=' + role + ('' if name is None else '[name=' + _j.dumps(name, ensure_ascii=False) + ('s' if exact else 'i') + ']')
        return Locator(self, q)

    async def wait_for_timeout(self, ms):
        await asyncio.sleep(ms / 1000)

    async def click(self, sel, **o):
        await self._c.call('click', p=self._id, sel=sel, opts=o)

    async def tap(self, sel, **o):
        await self._c.call('tapSel', p=self._id, sel=sel, opts=o)

    async def screenshot(self, **o):
        await self._c.call('screenshot', p=self._id, opts=o)

    async def add_init_script(self, script=None, path=None):
        if script is None and path is not None:
            script = open(path, encoding='utf-8').read()
        await self._c.call('addInit', p=self._id, script=script)

    async def set_viewport_size(self, size):
        await self._c.call('setViewport', p=self._id, size=size)

    def locator(self, sel):
        return Locator(self, sel)

    def get_by_text(self, text, exact=False):
        return _TextLocator(self, text, exact)

    async def close(self):
        await self._c.call('close', o=self._id)


class CDPSession:
    def __init__(self, c, i):
        self._c, self._id = c, i

    async def send(self, method, params=None):
        return await self._c.call('cdpSend', s=self._id, method=method, params=params or {})


class BrowserContext:
    def __init__(self, c, i):
        self._c, self._id = c, i

    async def new_page(self):
        return Page(self._c, await self._c.call('newPage', c=self._id), self)

    async def add_init_script(self, script=None, path=None):
        if script is None and path is not None:
            script = open(path, encoding='utf-8').read()
        await self._c.call('addInit', p=self._id, script=script)

    async def route(self, pattern, handler):
        self._c.seq += 1
        h = 'h' + str(self._c.seq)
        self._c.handlers[h] = handler
        await self._c.call('route', t=self._id, pattern=pattern, h=h)

    async def new_cdp_session(self, page):
        return CDPSession(self._c, await self._c.call('cdp', c=self._id, p=page._id))

    async def close(self):
        await self._c.call('close', o=self._id)


class Browser:
    def __init__(self, c, i):
        self._c, self._id = c, i

    async def new_context(self, **o):
        return BrowserContext(self._c, await self._c.call('newContext', b=self._id, opts=o))

    async def new_page(self, **o):
        ctx = await self.new_context(**o)
        return await ctx.new_page()

    async def close(self):
        await self._c.call('close', o=self._id)


class _Chromium:
    def __init__(self, c):
        self._c = c

    async def launch(self, **o):
        return Browser(self._c, await self._c.call('launch', opts=o))


class _Devices:
    def __init__(self, c):
        self._c, self._cache = c, {}

    def __getitem__(self, name):
        if name not in self._cache:
            raise KeyError(name)
        return self._cache[name]


class Playwright:
    def __init__(self, c):
        self._c = c
        self.chromium = _Chromium(c)
        self.devices = _Devices(c)


class _Manager:
    async def __aenter__(self):
        self._c = _Conn()
        await self._c.start()
        p = Playwright(self._c)
        for name in ('iPhone 13', 'iPhone 13 landscape', 'iPhone 12', 'iPhone SE', 'iPad (gen 7)', 'iPad Mini', 'Pixel 5'):
            d = await self._c.call('devices', name=name)
            if d:
                d.pop('default_browser_type', None)
                p.devices._cache[name] = d
        return p

    async def __aexit__(self, *a):
        await self._c.stop()


def async_playwright():
    return _Manager()
