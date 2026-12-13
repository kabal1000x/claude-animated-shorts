"""The blank wet bill is lifted out in front of the man; camera rises with it, then rushes in to the paper."""
import _set


def build(S):
    st = _set.build_set(S, ink=1.0)
    bill, d, h = st["bill"], S.dur, S.h_in
    top = 1.32
    S.keys(bill, "location", [(0, (0.0, -0.02, _set.LIQ_TOP + 0.05)), (h + 0.45, (0.0, -0.04, top)),
                              (d, (0.01, -0.05, top + 0.02))])
    _set.arm_ik(S, st["man"], "r", _set.HAND, parent=bill)
    _set.arm_ik(S, st["man"], "l", (0.24, 0.10, _set.LIQ_TOP + 0.02))
    cam, tgt = S.camera(lens=38, fstop=2.0)
    S.keys(cam, "location", [(0, (0.02, -0.40, 0.98)), (h + 0.5, (0.04, -0.42, top - 0.03)),
                             (d - 0.38, (0.03, -0.38, top - 0.02)), (d, (0.0, -0.10, top - 0.07))])
    S.keys(tgt, "location", [(0, (0, -0.02, _set.LIQ_TOP + 0.02)), (h + 0.5, (0, -0.04, top - 0.07)),
                             (d, (0.0, -0.05, top - 0.07))])
