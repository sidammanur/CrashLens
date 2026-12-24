"""Make the pack for placing calibration corners by hand on KITTI tracking sequences (MANUAL calibration).

UNUSED: the owner chose not to click corners (2026-12-11); Argoverse 2 ideal clicks from the HD map replace it.
Kept for anyone who wants to try it.

  python scripts/manual_corners_pack.py 0007 0012 ...

Writes backend/data/manual_corners/ (gitignored: the frames are KITTI data and never committed):
  <seq>.png      one frame per sequence (the one with the longest visible lane lines)
  index.html     open it in a browser: click 4 corners per frame, then "Copy JSON" and paste the result into
                 validation/kitti_clicks.json; then run make eval-kitti ARGS="--split all --calibration manual"
  README.txt     where the corners go
"""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))
import crashlens  # noqa: E402, F401  (sets the x86 CPU settings in crashlens/cpu.py before numpy or cv2 loads)
import cv2  # noqa: E402

from crashlens.evaluation import kitti_tracking as kt  # noqa: E402
from crashlens.evaluation import lanefind  # noqa: E402

OUT = BACKEND / "data" / "manual_corners"
README = """Placing the calibration corners by hand (KITTI tracking, German streets)

For each picture, click 4 points on the lines of the camera car's own lane, in this order:
  1 near-left, 2 near-right   on the left and right lines of your lane, as close to the camera as the paint is clear
  3 far-right, 4 far-left     on the same two lines, further ahead
Where a line is dashed, put a corner at the START of a dash (the end of the dash nearest the camera): 1/2 at the
start of one dash, 3/4 at the start of a later dash. On a solid line, any point on the line's centre works.
Click the centre of the paint stripe, not its edge. If one side of your lane has no paint (a curb or the road edge),
click where the lane really ends and write "curb" in the note field; that sequence is then reported as low confidence.
If a frame shows no usable lane at all, leave it out.
The lane width and lens are the same as the automatic calibration uses (3.66 m, the 'other' camera prior), so the
manual results isolate where the corners are placed. They are reported separately, labelled "manual calibration".
"""

PAGE = """<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Place corners</title>
<style>body{font:14px system-ui;margin:16px;background:#f6f4ee;color:#111}figure{margin:0 0 28px}
canvas{max-width:100%;cursor:crosshair;border:1px solid #999}textarea{width:100%;height:160px;font:12px monospace}
button{margin:4px 6px 4px 0}</style></head><body>
<h1>Place the calibration corners</h1>
<p>Click 1 near-left, 2 near-right, 3 far-right, 4 far-left on your lane's lines (dash starts on dashed lines; the
centre of the stripe). Undo removes the last point. See README.txt.</p>
<div id="frames"></div>
<button id="copy">Copy JSON</button><textarea id="out" readonly></textarea>
<script>
const items = __ITEMS__; const clicks = {}; const notes = {};
const root = document.getElementById('frames');
function render() {
  const seqs = {};
  for (const it of items) if ((clicks[it.seq] || []).length === 4)
    seqs[it.seq] = { frame: it.frame, points: clicks[it.seq], note: notes[it.seq] || '' };
  document.getElementById('out').value =
    JSON.stringify({ _note: 'Hand-placed corners (MANUAL calibration)', sequences: seqs }, null, 1);
}
for (const it of items) {
  const fig = document.createElement('figure');
  fig.innerHTML = `<h2>Sequence ${it.seq} (frame ${it.frame})</h2>`;
  const c = document.createElement('canvas'); c.width = it.size[0]; c.height = it.size[1];
  const ctx = c.getContext('2d'); const img = new Image(); img.src = it.file;
  clicks[it.seq] = [];
  const draw = () => {
    ctx.drawImage(img, 0, 0); const p = clicks[it.seq];
    ctx.strokeStyle = '#ff0'; ctx.fillStyle = '#ff0'; ctx.lineWidth = 2; ctx.font = 'bold 18px system-ui';
    p.forEach(([x, y], i) => {
      ctx.beginPath(); ctx.arc(x, y, 5, 0, 7); ctx.fill(); ctx.fillText(String(i + 1), x + 8, y - 8);
    });
    if (p.length === 4) {
      ctx.beginPath(); p.forEach(([x, y], i) => i ? ctx.lineTo(x, y) : ctx.moveTo(x, y)); ctx.closePath(); ctx.stroke();
    }
  };
  img.onload = draw;
  c.onclick = (e) => {
    const r = c.getBoundingClientRect(); const p = clicks[it.seq]; if (p.length >= 4) return;
    p.push([Math.round((e.clientX - r.left) * c.width / r.width * 10) / 10,
            Math.round((e.clientY - r.top) * c.height / r.height * 10) / 10]);
    draw(); render();
  };
  const undo = document.createElement('button'); undo.textContent = 'Undo';
  undo.onclick = () => { clicks[it.seq].pop(); draw(); render(); };
  const note = document.createElement('input'); note.placeholder = 'note (e.g. curb on the right)';
  note.oninput = () => { notes[it.seq] = note.value; render(); };
  fig.append(c, document.createElement('br'), undo, note); root.append(fig);
}
document.getElementById('copy').onclick = () => navigator.clipboard.writeText(document.getElementById('out').value);
render();
</script></body></html>
"""


def best_frame(seq: kt.Sequence) -> int:
    best, k_best = -1.0, 0
    for k in range(0, len(seq.frames), 10):
        g = cv2.imread(str(seq.frames[k]), cv2.IMREAD_GRAYSCALE)
        f = lanefind.propose(g)
        score = min(f.support_px) if f.points else 0.0
        if score > best:
            best, k_best = score, k
    return k_best


def main() -> None:
    seqs = sys.argv[1:]
    if not seqs:
        sys.exit("usage: manual_corners_pack.py SEQ [SEQ ...]")
    root = BACKEND / "data" / "kitti_tracking"
    OUT.mkdir(parents=True, exist_ok=True)
    items = []
    for s in seqs:
        seq = kt.load_sequence(root, s)
        k = best_frame(seq)
        shutil.copyfile(seq.frames[k], OUT / f"{s}.png")
        items.append({"seq": s, "frame": k, "file": f"{s}.png", "size": list(seq.size)})
        print(f"{s}: frame {k}")
    (OUT / "README.txt").write_text(README)
    (OUT / "index.html").write_text(PAGE.replace("__ITEMS__", json.dumps(items)))
    print(f"open {OUT / 'index.html'}")


if __name__ == "__main__":
    main()
