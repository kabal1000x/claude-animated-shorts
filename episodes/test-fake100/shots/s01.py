"""Wide: man behind the tub, bill over the liquid; accelerating push-in to the bill touching the surface."""
import _set


def build(S):
    st = _set.build_set(S)
    bill, d = st["bill"], S.dur
    S.keys(bill, "location", [(0, (0.0, -0.02, _set.LIQ_TOP + 0.20)), (d, (0.0, -0.02, _set.LIQ_TOP + 0.05))])
    _set.arm_ik(S, st["man"], "r", _set.HAND, parent=bill)
    _set.arm_ik(S, st["man"], "l", (0.24, 0.10, _set.LIQ_TOP + 0.02))
    cam, tgt = S.camera(lens=33, fstop=2.8)
    S.keys(cam, "location", [(0, (-0.10, -1.10, 1.02)), (d, (-0.01, -0.24, _set.LIQ_TOP + 0.075))], interp="BEZIER")
    S.keys(tgt, "location", [(0, (0, 0.15, 1.08)), (d, (0, -0.02, _set.LIQ_TOP + 0.03))])
