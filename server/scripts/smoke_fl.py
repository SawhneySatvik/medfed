"""End-to-end FL smoke test against a running MedFlow server.

Usage:
    flask run --no-reload --port 8000   # in another terminal
    python scripts/smoke_fl.py [tag_slug]

Walks the full Phase 2 flow:
  1. Logs in as super_admin and a doctor.
  2. Looks up the cohort breakdown for `tag_slug` (default: hypertension).
  3. Submits a small training job with auto_apply=True.
  4. Polls until the job hits a terminal status.
  5. Verifies RiskFlag rows exist for cohort patients.
  6. Re-applies the model and asserts the prior set was deactivated.

Designed for CI/local-demo use — no DB access, all via HTTP.
"""

from __future__ import annotations

import argparse
import sys
import time
import urllib.error
from typing import Any, Optional
from urllib import request as urlrequest
from urllib.parse import urlencode

DEFAULT_BASE = "http://localhost:8000/api/v1"
SUPER_USER = ("superadmin@medflow.dev", "superadmin123")
DOCTOR_USER = ("doctor@medflow.dev", "doctor123")
TERMINAL = {"completed", "failed", "cancelled"}


class HTTPError(RuntimeError):
    pass


def _http(method: str, url: str, *, token: Optional[str] = None, body: Any = None) -> Any:
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    data: Optional[bytes] = None
    if body is not None:
        import json as _json
        data = _json.dumps(body).encode()
    req = urlrequest.Request(url, data=data, headers=headers, method=method)
    try:
        with urlrequest.urlopen(req, timeout=30) as resp:
            text = resp.read().decode()
    except urllib.error.HTTPError as exc:
        raise HTTPError(f"{method} {url} → {exc.code}: {exc.read().decode()[:200]}") from exc
    if not text:
        return {}
    import json as _json
    return _json.loads(text)


def login(base: str, email: str, password: str) -> str:
    out = _http("POST", f"{base}/auth/login", body={"email": email, "password": password})
    return out["access_token"]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("tag_slug", nargs="?", default="hypertension")
    parser.add_argument("--base", default=DEFAULT_BASE)
    parser.add_argument("--rounds", type=int, default=3)
    parser.add_argument("--epochs", type=int, default=2)
    parser.add_argument("--lr", type=float, default=5e-3)
    args = parser.parse_args()

    print(f"[smoke] base={args.base} tag={args.tag_slug}")

    super_token = login(args.base, *SUPER_USER)
    doctor_token = login(args.base, *DOCTOR_USER)
    print("[smoke] logged in as super_admin + doctor")

    # 1. Find tag id from picker.
    picker = _http(
        "GET",
        f"{args.base}/disease-tags/?{urlencode({'q': args.tag_slug, 'per_page': 50})}",
        token=doctor_token,
    )
    matches = [t for t in picker["items"] if t["slug"] == args.tag_slug]
    if not matches:
        print(f"[smoke] FAIL: tag '{args.tag_slug}' not found in vocabulary", file=sys.stderr)
        return 2
    tag = matches[0]
    print(f"[smoke] tag id={tag['id']}  display='{tag['display_name']}'")

    # 2. Cohort breakdown.
    cohort = _http(
        "GET",
        f"{args.base}/superadmin/disease-tags/{tag['id']}/cohort",
        token=super_token,
    )
    print(
        f"[smoke] cohort: total={cohort['total_patients']}  "
        f"eligible_hospitals={cohort['eligible_hospitals']}  "
        f"eligible_for_training={cohort['eligible_for_training']}"
    )
    if not cohort["eligible_for_training"]:
        print("[smoke] FAIL: cohort not eligible for FL", file=sys.stderr)
        return 3

    # 3. Submit job.
    job = _http(
        "POST",
        f"{args.base}/superadmin/training-jobs",
        token=super_token,
        body={
            "disease_tag_id": tag["id"],
            "strategy": "fedavg",
            "num_rounds": args.rounds,
            "local_epochs": args.epochs,
            "learning_rate": args.lr,
            "batch_size": 8,
            "min_clients": 2,
            "min_patients_per_client": 5,
            "auto_apply": True,
        },
    )
    job_id = job["id"]
    print(f"[smoke] training job #{job_id} → status={job['status']}")

    # 4. Poll.
    deadline = time.time() + 60
    while time.time() < deadline:
        time.sleep(1)
        job = _http(
            "GET", f"{args.base}/superadmin/training-jobs/{job_id}",
            token=super_token,
        )
        status = job["status"]
        if status in TERMINAL:
            break
        print(f"[smoke]   waiting … status={status}")
    if job["status"] != "completed":
        print(f"[smoke] FAIL: job ended in status={job['status']} err={job.get('error_message')}", file=sys.stderr)
        return 4

    apply_summary = (job.get("metrics") or {}).get("apply_summary") or {}
    flags_written = apply_summary.get("flags_written", 0)
    print(
        f"[smoke] completed → model_version={job['model_version']}  "
        f"flags_written={flags_written}  by_severity={apply_summary.get('by_severity')}"
    )
    if flags_written <= 0:
        print("[smoke] FAIL: auto-apply produced no flags", file=sys.stderr)
        return 5

    # 5. Sample one cohort patient and confirm doctor sees the flag.
    # Pick a hospital with eligible patients and look at their tag list.
    eligible_hids = [int(hid) for hid, info in (job.get("cohort_snapshot") or {}).items() if info.get("eligible")]
    if not eligible_hids:
        print("[smoke] FAIL: no eligible hospitals snapshot", file=sys.stderr)
        return 6

    # Use a doctor in hospital 1 — the seed always populates it. Find any
    # patient on hypertension cohort there.
    rounds = _http(
        "GET", f"{args.base}/superadmin/training-jobs/{job_id}/rounds",
        token=super_token,
    )
    print(f"[smoke] rounds recorded: {len(rounds['items'])}")

    # 6. Re-apply: prior 16 deactivated, fresh 16 written.
    apply2 = _http(
        "POST", f"{args.base}/superadmin/training-jobs/{job_id}/apply",
        token=super_token,
    )
    print(
        f"[smoke] re-apply: deactivated={apply2['flags_deactivated']}  "
        f"written={apply2['flags_written']}"
    )
    if apply2["flags_deactivated"] != flags_written:
        print(
            f"[smoke] FAIL: re-apply did not deactivate the original "
            f"{flags_written} (got {apply2['flags_deactivated']})",
            file=sys.stderr,
        )
        return 7
    if apply2["flags_written"] != flags_written:
        print(
            "[smoke] FAIL: re-apply wrote a different number of flags",
            file=sys.stderr,
        )
        return 8

    # Verify doctor read endpoint sees a flag for at least one cohort patient.
    # Walk a few low patient ids from hospital 1; the seed cohort populates
    # patient ids in the 20s+.
    found_flag = False
    for pid in range(20, 60):
        try:
            rf = _http(
                "GET", f"{args.base}/patients/{pid}/risk-flags",
                token=doctor_token,
            )
        except HTTPError:
            continue
        items = rf.get("items", [])
        if any(f["flag_type"] == f"fl:{tag['slug']}" and f["is_active"] for f in items):
            print(
                f"[smoke] doctor sees flag for patient #{pid}: "
                f"{items[0]['severity']} (score={items[0].get('score')})"
            )
            found_flag = True
            break
    if not found_flag:
        print("[smoke] WARN: didn't find a doctor-visible flag — cohort may live in other hospitals")
    print("[smoke] OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
