"""Back up the local cache (photos and raw crawled pages) to a PRIVATE R2 bucket.

    python3 src/storage/r2_backup.py check     # confirm the bucket is still private
    python3 src/storage/r2_backup.py sync      # upload new or changed files
    python3 src/storage/r2_backup.py sync --limit 5   # try a few first

The bucket is a backup only. It must never be publicly readable: no r2.dev
URL, no custom domain, and no link from the website. Photos belong to their
photographers (docs/sources.md); the public site links to the archives'
own pages instead (docs/hosting.md). `check` fails if public access is on.

Uploads use the AWS CLI with an R2 API token if the profile below is
configured (fast), otherwise `wrangler r2 object put` one file at a time.
"""

import os
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ingest"))
from wayback import CACHE_ROOT  # noqa: E402

ACCOUNT_ID = "dc7adbcbac5a947e1c534001ece62478"   # Cloudflare account "Mowed by Martians"
BUCKET = "crop-circles-private"
AWS_PROFILE = "r2-crop-circles"                   # set up by James with an R2 API token
ENDPOINT = f"https://{ACCOUNT_ID}.r2.cloudflarestorage.com"
STATE = CACHE_ROOT / ".r2_uploaded.txt"
SKIP = {".r2_uploaded.txt", ".DS_Store"}

ENV = {**os.environ, "CLOUDFLARE_ACCOUNT_ID": ACCOUNT_ID, "WRANGLER_HIDE_BANNER": "true"}


def wrangler(*args):
    return subprocess.run(["npx", "--no-install", "wrangler", *args], env=ENV,
                          capture_output=True, text=True)


def check():
    problems = []
    r = wrangler("r2", "bucket", "dev-url", "get", BUCKET)
    out = (r.stdout + r.stderr).lower()
    if r.returncode != 0:
        problems.append(f"could not read r2.dev status: {out.strip()[-300:]}")
    elif "is disabled" not in out:
        problems.append("r2.dev public URL is not reported as disabled:\n" + out.strip())
    r = wrangler("r2", "bucket", "domain", "list", BUCKET)
    out = r.stdout + r.stderr
    if r.returncode != 0:
        problems.append(f"could not list custom domains: {out.strip()[-300:]}")
    elif "there are no custom domains" not in out.lower():
        problems.append("custom domain(s) may be attached:\n" + out.strip())
    if problems:
        print("NOT PRIVATE or not checkable:\n- " + "\n- ".join(problems))
        sys.exit(1)
    print(f"{BUCKET}: private (no r2.dev URL, no custom domain)")


def aws_profile_ready():
    if not shutil.which("aws"):
        return False
    r = subprocess.run(["aws", "configure", "list", "--profile", AWS_PROFILE],
                       capture_output=True, text=True)
    return r.returncode == 0


def files():
    for p in sorted(CACHE_ROOT.rglob("*")):
        if p.is_file() and p.name not in SKIP:
            yield p


def sync(limit=None):
    check()
    if aws_profile_ready():
        print(f"syncing {CACHE_ROOT} with the AWS CLI (profile {AWS_PROFILE})")
        subprocess.run(["aws", "s3", "sync", str(CACHE_ROOT), f"s3://{BUCKET}/cache/",
                        "--endpoint-url", ENDPOINT, "--profile", AWS_PROFILE,
                        "--exclude", ".r2_uploaded.txt", "--exclude", "*.DS_Store",
                        "--only-show-errors"], check=True)
        print("done")
        return
    done = set(STATE.read_text().splitlines()) if STATE.exists() else set()
    todo = []
    for p in files():
        st = p.stat()
        key = f"{p.relative_to(CACHE_ROOT)}\t{st.st_size}\t{int(st.st_mtime)}"
        if key not in done:
            todo.append((p, key))
    todo = todo[:limit] if limit else todo
    print(f"uploading {len(todo)} files with wrangler (slow; set up the {AWS_PROFILE} "
          f"AWS profile for faster syncs)")
    with STATE.open("a") as state:
        for n, (p, key) in enumerate(todo, 1):
            r = wrangler("r2", "object", "put", f"{BUCKET}/cache/{p.relative_to(CACHE_ROOT)}",
                         "--file", str(p), "--remote")
            if r.returncode != 0:
                print(f"failed: {p}: {(r.stdout + r.stderr).strip()[-200:]}")
                continue
            state.write(key + "\n")
            state.flush()
            if n % 50 == 0:
                print(f"{n}/{len(todo)}", flush=True)
    print("done")


if __name__ == "__main__":
    if sys.argv[1] == "sync" and "--limit" in sys.argv:
        sync(int(sys.argv[sys.argv.index("--limit") + 1]))
    else:
        {"check": check, "sync": sync}[sys.argv[1]]()
