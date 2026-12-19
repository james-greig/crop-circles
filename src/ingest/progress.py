"""Live progress of the collectors, read from their cache manifests.

    python3 src/ingest/progress.py          # refresh every 10 s (Ctrl-C to stop)
    python3 src/ingest/progress.py --once
"""

import json
import sys
import time
from datetime import datetime, timedelta

sys.path.insert(0, __import__("os").path.dirname(__file__))
from wayback import CACHE_ROOT  # noqa: E402


def read_manifest(source):
    path = CACHE_ROOT / source / "manifest.jsonl"
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def totals():
    out = {}
    inv = CACHE_ROOT / "vigay_iccdb" / "inventory.json"
    if inv.exists():
        d = json.loads(inv.read_text())
        out["vigay_iccdb"] = (len(d["records"]) + len(d["lists"]),
                              "Vigay database (Internet Archive)")
    idx = CACHE_ROOT / "crop_decoder" / "index.json"
    if idx.exists():
        out["crop_decoder"] = (len(json.loads(idx.read_text())) + 2, "Crop Decoder")
    det = CACHE_ROOT / "cropcirclesonline" / "details.txt"
    if det.exists():
        out["cropcirclesonline"] = (len(det.read_text().split()) + 20, "cropcirclesonline.com")
    if (CACHE_ROOT / "connector" / "manifest.jsonl").exists():
        out["connector"] = (430, "Crop Circle Connector (listing pages; total is a guess)")
    rep = CACHE_ROOT / "iccra" / "reports.txt"
    if rep.exists():
        out["iccra"] = (len(rep.read_text().splitlines()) + 45, "ICCRA (USA)")
    return out


def bar(frac, width=34):
    full = int(frac * width)
    return "#" * full + "-" * (width - full)


def report():
    lines = [f"Crawl progress  {datetime.now():%H:%M:%S}", ""]
    for source, (total, label) in totals().items():
        recs = read_manifest(source)
        done = len(recs)
        ok = sum(1 for r in recs if r["status"] == 200)
        failed = done - ok
        frac = min(1.0, done / total) if total else 0
        times = [datetime.fromisoformat(r["fetched_at"]) for r in recs[-60:]]
        rate = ((times[-1] - times[0]).total_seconds() / (len(times) - 1)) if len(times) > 1 else None
        idle = (datetime.now(times[-1].tzinfo) - times[-1]).total_seconds() if times else None
        lines.append(label)
        lines.append(f"  [{bar(frac)}] {done:>5} / {total:<5} {frac:6.1%}")
        extra = f"  ok {ok}, failed {failed}"
        if rate:
            left = max(0, total - done) * rate
            eta = datetime.now() + timedelta(seconds=left)
            extra += f", {rate:.1f} s/page, about {left / 3600:.1f} h left (done ~{eta:%H:%M})"
        if idle is not None and idle > 120 and done < total:
            extra += f"  -- no fetch for {idle / 60:.0f} min: stalled or stopped?"
        if done >= total:
            extra += "  -- finished"
        lines.append(extra)
        lines.append("")
    lines.append("Totals are estimates: Vigay may fetch a few fallback pages.")
    return "\n".join(lines)


if __name__ == "__main__":
    if "--once" in sys.argv:
        print(report())
    else:
        try:
            while True:
                print("\033[2J\033[H" + report(), flush=True)
                time.sleep(10)
        except KeyboardInterrupt:
            pass
