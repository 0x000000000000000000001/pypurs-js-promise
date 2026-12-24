# pypurs: raw
def fromError(a):
    return a


def _toError(just, nothing, ref):
    if isinstance(ref, Exception):
        return just(ref)
    return nothing
