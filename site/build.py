"""site/page.html + results/summary.json + media -> site/index.html, one file with everything inside, so it also works when opened on its own.  python site/build.py"""
import base64, json, re
from pathlib import Path
R = Path(__file__).parent.parent; W = R / "site"; S = json.loads((R / "results/summary.json").read_text()); K = ("episodes", "solved", "cells", "reps", "pass_at_1", "pass_at_1_ci", "pass^3", "pass^3_ci", "cost_per_solved", "false_done", "claimed")
out = {m: dict(arms={h: {k: a[k] for k in K if k in a} for h, a in d["arms"].items()}) for m, d in S.items()}
s = (W / "page.html").read_text(); s = re.sub(r"<!--DATA-->.*?<!--/DATA-->", lambda _: f"<!--DATA--><script>window.RESULTS={json.dumps(out)}</script><!--/DATA-->", s, flags=re.S); (W / "page.html").write_text(s)
b64 = lambda p: base64.b64encode((W / p).read_bytes()).decode()  # noqa: E731
def swap(a, b):
    global s; assert s.count(a) == 1, (a, s.count(a)); s = s.replace(a, b)
swap('poster="media/poster.jpg"', f'poster="data:image/jpeg;base64,{b64("media/poster.jpg")}"')
swap('<script src="media/replay.js" defer></script>', ""); vids = re.findall(r'<video src="(media/[\w.]+)"', s)
for v in vids: swap(f'<video src="{v}"', f'<video data-src="{v}"')
# Videos become Blob URLs, not data: URLs, because Safari needs byte ranges to play and seek.
tail = "".join(f'<script type="text/plain" data-video="{v}">{b64(v)}</script>\n' for v in vids) + '''<script>
document.querySelectorAll("video[data-src]").forEach(v=>{const e=document.querySelector(`script[data-video="${v.dataset.src}"]`),b=atob(e.textContent),a=new Uint8Array(b.length);for(let i=0;i<b.length;i++)a[i]=b.charCodeAt(i);v.src=URL.createObjectURL(new Blob([a],{type:"video/mp4"}));e.remove()});
</script>
<script>''' + (W / "media/replay.js").read_text().replace("</script", "<\\/script") + "</script>\n"
i = s.rindex("</body>") if "</body>" in s else len(s); s = s[:i] + tail + s[i:]
assert not re.search(r'(?<!-)(src|href)="(media/|https?:)[^"]*\.(js|css|mp4|jpg)', s); (W / "index.html").write_text(s); print(list(out), vids, f"{len(s) / 1e6:.1f} MB")
