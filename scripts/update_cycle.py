"""Check the FAA for the current CIFP cycle and rebuild the app's nav data if it changed.

Run by .github/workflows/update.yml every day. Writes, at the repo root:
  cifp_navdata.json  - trimmed nav data the app downloads (build_navdata.py)
  manifest.json      - {cycle, effective, expires, bytes, sha256, built}

Exit code 0 either way; prints "UPDATED <cycle>" when files changed.
"""
import datetime as dt
import hashlib
import io
import json
import os
import re
import sys
import urllib.request
import zipfile

sys.path.insert(0, os.path.dirname(__file__))
import build_navdata  # noqa: E402

FAA_PAGE = "https://www.faa.gov/air_traffic/flight_info/aeronav/digital_products/cifp/download/"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UA = {"User-Agent": "propilot-navdata/1.0 (+https://github.com/md80av8r/propilot-navdata)"}


def fetch(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120) as r:
        return r.read()


def current_zip_url(today):
    """Newest CIFP zip whose effective date (CIFP_YYMMDD.zip) is on or before today (UTC)."""
    html = fetch(FAA_PAGE).decode("utf-8", "replace")
    links = sorted(set(re.findall(r'https?://[^"\']*CIFP_(\d{6})\.zip', html)))
    urls = {m.group(1): m.group(0) for m in re.finditer(r'https?://[^"\']*CIFP_(\d{6})\.zip', html)}
    best = None
    for d in links:
        eff = dt.datetime.strptime(d, "%y%m%d").date()
        if eff <= today and (best is None or eff > best[0]):
            best = (eff, urls[d])
    if not best:
        raise SystemExit(f"No current CIFP zip found on {FAA_PAGE} (saw {links})")
    return best


def main():
    today = dt.datetime.now(dt.timezone.utc).date()
    effective, url = current_zip_url(today)

    manifest_path = os.path.join(ROOT, "manifest.json")
    if os.path.exists(manifest_path):
        old = json.load(open(manifest_path))
        if old.get("effective") == effective.isoformat():
            print(f"Up to date: cycle {old.get('cycle')} effective {effective}")
            return

    print(f"Downloading {url}")
    z = zipfile.ZipFile(io.BytesIO(fetch(url)))
    names = z.namelist()
    readme = next((n for n in names if re.search(r"Readme (\d{4})", n)), "")
    m = re.search(r"Readme (\d{4})", readme)
    cycle = m.group(1) if m else effective.strftime("%y%m")
    data_name = next(n for n in names if n.endswith("FAACIFP18"))
    tmp = os.path.join(ROOT, "FAACIFP18.tmp")
    with open(tmp, "wb") as f:
        f.write(z.read(data_name))

    out = os.path.join(ROOT, "cifp_navdata.json")
    build_navdata.main(tmp, cycle, out)
    os.remove(tmp)

    # Stamp the dates into the data file too, so the app can warn when it expires.
    data = json.load(open(out))
    data["effective"] = effective.isoformat()
    data["expires"] = (effective + dt.timedelta(days=28)).isoformat()
    raw = json.dumps(data, separators=(",", ":")).encode()
    open(out, "wb").write(raw)

    manifest = {
        "cycle": cycle,
        "effective": data["effective"],
        "expires": data["expires"],
        "bytes": len(raw),
        "sha256": hashlib.sha256(raw).hexdigest(),
        "source": url,
        "built": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
    }
    json.dump(manifest, open(manifest_path, "w"), indent=2)
    print(f"UPDATED {cycle} effective {effective}, {len(raw)} bytes")


if __name__ == "__main__":
    main()
