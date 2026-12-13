"""Underwater in the tub: bill hangs from the tweezers, bubbles rise, slow push-in; ink dissolves on 'ink dissolves'."""
import _set


def build(S, ink_from=1.2, ink_to=2.7, ink0=0.0):
    st = _set.build_set(S, man=False, ink=ink0, wet=False)   # under the surface: no droplets
    st["bill"].location = (0.0, -0.02, _set.LIQ_TOP + 0.035)
    if ink_to:
        S.node_key(st["ink"], [(S.h_in + ink_from, 0.0), (S.h_in + ink_to, 1.0)], st["ink"].node.id_data)
    _set.bubbles(S, n=18, dur=S.dur, rise=0.17)
    cam, tgt = S.camera(lens=30, fstop=2.2)
    z = _set.LIQ_TOP - 0.06
    S.keys(cam, "location", [(0, (0.03, -0.19, z - 0.01)), (S.dur, (0.015, -0.135, z))])
    S.keys(tgt, "location", [(0, (0, -0.02, z + 0.005)), (S.dur, (0, -0.02, z))])
    S.shake(cam, 0.0015)
