"""Macro of the blank paper: fibres and faint ghost print, slow diagonal drift ('special paper')."""
import _set


def build(S):
    st = _set.build_set(S, man=False, ink=1.0)
    st["bill"].location = (0.0, -0.05, 1.34)
    import bpy
    bpy.context.scene.view_settings.exposure = -0.8   # paper fills the frame; keep fibres off the white clip
    cam, tgt = S.camera(lens=85, fstop=5.6)
    c = (0.0, -0.05, 1.27)
    S.keys(cam, "location", [(0, (c[0] - 0.006, -0.105, c[2] + 0.004)), (S.dur, (c[0] + 0.008, -0.098, c[2] - 0.006))])
    S.keys(tgt, "location", [(0, (c[0] - 0.004, -0.05, c[2])), (S.dur, (c[0] + 0.006, -0.05, c[2] - 0.004))])
    S.shake(cam, 0.0006)
