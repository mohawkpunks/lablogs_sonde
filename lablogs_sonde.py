#!/usr/bin/env python3
"""lablogs_sonde - upload Meisei iMS-100 telemetry decoded by rs1729/RS meisei100mod to SondeHub.

Input: JSON lines from `meisei100mod --ims100 --json ...` on stdin (live) or a file (convert).

Usage:
  lablogs_sonde.py convert --callsign NAME <decoder_json.txt> <out.json>   # write SondeHub-format JSON, no network
  meisei100mod ... --json | lablogs_sonde.py live --callsign NAME [--send] [--dev]
      --callsign NAME     : your station name shown on SondeHub (required)
      live without --send : print what would be uploaded, no network
      --send              : actually PUT to SondeHub
      --dev               : mark uploads as dev (SondeHub does not store them)

This script only uploads telemetry (PUT /sondes/telemetry). It never queries SondeHub
and never uploads the station position.
"""
import datetime as dt
import gzip
import json
import sys
import time
import urllib.error
import urllib.request
from email.utils import formatdate

SOFTWARE_NAME = "lablogs_sonde"
SOFTWARE_VERSION = "0.1.0"
UPLOADER_CALLSIGN = None  # set by --callsign
URL = "https://api.v2.sondehub.org/sondes/telemetry"
BATCH_SECONDS = 15


def now_iso():
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def to_sondehub(d, time_received=None, dev=False):
    """Convert one meisei100mod JSON object. Returns None for frames that should not be sent."""
    sid = d.get("id", "")
    if not sid.startswith("IMS100-") or "x" in sid:
        return None  # serial not yet known
    if not d.get("lat") or not d.get("lon") or not d.get("alt") or "datetime" not in d:
        return None  # no valid position/time
    if time_received is None:  # re-decoded from a recording: use the sonde time
        time_received = d["datetime"]
    t = {
        "software_name": SOFTWARE_NAME,
        "software_version": SOFTWARE_VERSION,
        "uploader_callsign": UPLOADER_CALLSIGN,
        "time_received": time_received,
        "manufacturer": "Meisei",
        "type": "iMS-100",
        "serial": sid.split("-", 1)[1],
        "frame": int(d["frame"]),
        "datetime": d["datetime"],  # sonde time as decoded, not system time
        "lat": round(d["lat"], 5),
        "lon": round(d["lon"], 5),
        "alt": round(d["alt"], 1),
        "ref_datetime": d.get("ref_datetime", "UTC"),
        "ref_position": d.get("ref_position", "MSL"),
    }
    for k, r in (("vel_h", 2), ("vel_v", 2), ("heading", 1), ("temp", 1), ("humidity", 1)):
        if k in d:
            t[k] = round(d[k], r)
    if "tx_frequency" in d:
        t["frequency"] = round(d["tx_frequency"] / 1000.0, 3)  # kHz -> MHz
    if dev:
        t["dev"] = "true"
    return t


def upload(batch):
    body = gzip.compress(json.dumps(batch).encode())
    req = urllib.request.Request(URL, data=body, method="PUT", headers={
        "Content-Type": "application/json",
        "Content-Encoding": "gzip",
        "User-Agent": f"{SOFTWARE_NAME}-{SOFTWARE_VERSION}",
        "Date": formatdate(usegmt=True),
    })
    for attempt in range(5):
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                log(f"uploaded {len(batch)} frames: HTTP {r.status} {r.read(200).decode(errors='replace')}")
                return
        except urllib.error.HTTPError as e:
            msg = e.read(300).decode(errors="replace")
            if 400 <= e.code < 500:  # client error: do not retry
                log(f"rejected {len(batch)} frames: HTTP {e.code} {msg}")
                return
            log(f"server error HTTP {e.code}, retry {attempt + 1}/5")
        except Exception as e:
            log(f"network error {e}, retry {attempt + 1}/5")
        time.sleep(5 * (attempt + 1))
    log(f"giving up on {len(batch)} frames")


def log(msg):
    print(f"{now_iso()} {msg}", file=sys.stderr, flush=True)


def cmd_convert(src, dst):
    out = []
    for line in open(src, encoding="utf-8"):
        if line.lstrip().startswith("{"):
            t = to_sondehub(json.loads(line))
            if t:
                out.append(t)
    with open(dst, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1)
    log(f"{len(out)} frames -> {dst}")


def cmd_live(send, dev):
    batch, last = [], time.monotonic()
    seen = set()
    for line in sys.stdin:
        if line.lstrip().startswith("{"):
            try:
                t = to_sondehub(json.loads(line), time_received=now_iso(), dev=dev)
            except (ValueError, KeyError):
                t = None
            if t and (t["serial"], t["frame"]) not in seen:
                seen.add((t["serial"], t["frame"]))
                batch.append(t)
        if batch and time.monotonic() - last >= BATCH_SECONDS:
            if send:
                upload(batch)
            else:
                log(f"(dry run) would upload {len(batch)} frames, last: {json.dumps(batch[-1])}")
            batch, last = [], time.monotonic()
    if batch:
        if send:
            upload(batch)
        else:
            log(f"(dry run) would upload {len(batch)} frames at end of input")


if __name__ == "__main__":
    a = sys.argv[1:]
    if "--callsign" in a:
        i = a.index("--callsign")
        UPLOADER_CALLSIGN = a[i + 1].strip() if i + 1 < len(a) else ""
        del a[i:i + 2]
    if a[:1] in (["convert"], ["live"]) and not UPLOADER_CALLSIGN:
        print("error: --callsign NAME is required (your station name on SondeHub)", file=sys.stderr)
        sys.exit(2)
    if a[:1] == ["convert"] and len(a) == 3:
        cmd_convert(a[1], a[2])
    elif a[:1] == ["live"]:
        cmd_live("--send" in a, "--dev" in a)
    else:
        print(__doc__)
        sys.exit(1)
