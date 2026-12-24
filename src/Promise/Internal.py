# pypurs: raw
import asyncio


class _PyPromise:
    __slots__ = ("_state", "_value", "_callbacks")

    def __init__(self, executor=None):
        self._state = 0  # 0=pending, 1=fulfilled, 2=rejected
        self._value = None
        self._callbacks = []
        if executor is not None:
            try:
                executor(self._resolve, self._reject)
            except Exception as exc:
                self._reject(exc)

    def _schedule(self, fn):
        try:
            loop = asyncio.get_running_loop()
            loop.call_soon(fn)
        except RuntimeError:
            fn()

    def _resolve(self, val):
        if self._state != 0:
            return
        if isinstance(val, _PyPromise):
            val.then_or_catch(self._resolve, self._reject)
            return
        self._state = 1
        self._value = val
        cbs = self._callbacks
        self._callbacks = []
        for cb in cbs:
            self._schedule(cb)

    def _reject(self, err):
        if self._state != 0:
            return
        self._state = 2
        self._value = err
        cbs = self._callbacks
        self._callbacks = []
        for cb in cbs:
            self._schedule(cb)

    def then_or_catch(self, on_ok, on_err):
        nxt = _PyPromise()

        def _run():
            try:
                if self._state == 1:
                    res = on_ok(self._value) if on_ok is not None else self._value
                    nxt._resolve(res)
                else:
                    if on_err is not None:
                        nxt._resolve(on_err(self._value))
                    else:
                        nxt._reject(self._value)
            except Exception as exc:
                nxt._reject(exc)

        if self._state == 0:
            self._callbacks.append(_run)
        else:
            self._schedule(_run)
        return nxt


def new(k):
    return _PyPromise(k)


def then_(k, p):
    return p.then_or_catch(k, None)


def thenOrCatch(k, c, p):
    return p.then_or_catch(k, c)


def _catch(k, p):
    return p.then_or_catch(None, k)


def _finally(k, p):
    def _ok(v):
        res = k()
        if isinstance(res, _PyPromise):
            return res.then_or_catch(lambda _x: v, None)
        return v

    def _err(e):
        res = k()
        if isinstance(res, _PyPromise):
            return res.then_or_catch(lambda _x: reject(e), None)
        return reject(e)

    return p.then_or_catch(_ok, _err)


globals()["catch"] = _catch
globals()["finally"] = _finally


def resolve(a):
    if isinstance(a, _PyPromise):
        return a
    p = _PyPromise()
    p._resolve(a)
    return p


def reject(a):
    p = _PyPromise()
    p._reject(a)
    return p


def all(ps):
    if not ps:
        return resolve([])
    out = _PyPromise()
    results = [None] * len(ps)
    remaining = [len(ps)]

    def _attach(idx, pr):
        def _ok(v):
            results[idx] = v
            remaining[0] -= 1
            if remaining[0] == 0:
                out._resolve(results)

        pr.then_or_catch(_ok, out._reject)

    for i, item in enumerate(ps):
        _attach(i, resolve(item))
    return out


def race(ps):
    out = _PyPromise()
    for item in ps:
        resolve(item).then_or_catch(out._resolve, out._reject)
    return out
