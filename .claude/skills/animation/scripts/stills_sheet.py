"""One review sheet of all look-dev stills, in shot order, labelled: the owner's stills review and our own look check.

  python .claude/skills/animation/scripts/stills_sheet.py episodes/<slug>   -> episodes/<slug>/out/stills.jpg
"""
import sys
from pathlib import Path

import cv2
import numpy as np

ep = Path(sys.argv[1]); files = sorted((ep / "renders" / "stills").glob("*.png"))
tiles = []
for p in files:
    t = cv2.resize(cv2.imread(str(p)), (360, 640), interpolation=cv2.INTER_AREA)
    cv2.putText(t, p.stem, (8, 24), cv2.FONT_HERSHEY_SIMPLEX, .7, (0, 0, 0), 4)
    cv2.putText(t, p.stem, (8, 24), cv2.FONT_HERSHEY_SIMPLEX, .7, (255, 255, 255), 2)
    tiles.append(t)
cols = min(5, len(tiles)); tiles += [np.zeros_like(tiles[0])] * (-len(tiles) % cols)
sheet = np.vstack([np.hstack(tiles[i:i + cols]) for i in range(0, len(tiles), cols)])
(ep / "out").mkdir(exist_ok=True); cv2.imwrite(str(ep / "out" / "stills.jpg"), sheet, [cv2.IMWRITE_JPEG_QUALITY, 88])
print(ep / "out" / "stills.jpg")
