"""Close-up: the man studies the blank bill held beside his face; camera eases back ('hard to recreate')."""
import _set


def build(S):
    st = _set.build_set(S, ink=1.0)
    bill = st["bill"]
    S.keys(bill, "location", [(0, (-0.17, 0.12, 1.70)), (S.dur, (-0.18, 0.11, 1.71))])
    _set.arm_ik(S, st["man"], "r", _set.HAND, parent=bill)
    arm = S.rig(st["man"])
    S.pose(arm, 0, {"head_07": (0, 0, 0)})
    S.pose(arm, S.dur * 0.6, {"head_07": (8, -14, 4)})
    cam, tgt = S.camera(lens=42, fstop=1.8)
    S.keys(cam, "location", [(0, (-0.02, -0.26, 1.63)), (S.dur, (-0.03, -0.36, 1.62))])
    S.keys(tgt, "location", [(0, (-0.08, 0.20, 1.62)), (S.dur, (-0.08, 0.20, 1.61))])
