# SPDX-License-Identifier: Apache-2.0
"""Maintainer-only local ledger builder. Never run on untrusted branches."""
import argparse
import json
import re
import subprocess
from pathlib import Path

from .review import canonical, digest, line, replay, require

REPO = "xli431/egooddball-benchmark"
WEB = "https://github.com/" + REPO
LEDGER = Path(__file__).resolve().parents[1] / "docs" / "verified.json"


def api(path):
    return json.loads(subprocess.check_output(["gh", "api", "--hostname", "github.com", path]))


def fingerprint(issue):
    return digest(canonical([issue["number"], issue["user"]["id"], issue["title"], issue["body"]]))


def admit(report, issue, comment, owner):
    require(not report["demo"], "Demo cannot be admitted")
    require(owner["login"] == "xli431", "Owner must perform final review")
    n = issue["number"]
    url = f"{WEB}/issues/{n}"
    require(issue["html_url"] == url and "pull_request" not in issue and issue["state"] == "open",
            "Expected an open submission")
    require(comment["html_url"] == url + "#issuecomment-" + str(comment["id"]),
            "Review belongs to a different submission")
    actors = [issue["user"], comment["user"], owner]
    require(all(u["type"] == "User" for u in actors) and len({u["id"] for u in actors}) == 3,
            "Require distinct contributor, reviewer and owner")
    method = issue["title"].removeprefix("[Monitor] ").strip()
    require(issue["title"].startswith("[Monitor] ") and 1 <= len(method) <= 100 and method.isprintable(),
            "Invalid submission title")
    body = issue["body"].replace("\r\n", "\n")
    require([s for s in body.splitlines() if s.startswith("EO1 ")] == [line(report)],
            "Submission does not match replay")
    for label in ("Method and version", "Data and protocol", "Public immutable artifact record"):
        require(re.search(r"^### "+label+r"\n+[^#\s]", body, re.M), "Missing submission field")
    require("### Public immutable artifact record\n\nhttps://" in body and
            "[x] I can share these artifacts publicly" in body, "Missing public evidence or disclosure")
    attestation = comment["body"].strip().splitlines()
    require(len(attestation) == 3 and attestation[0] == "REPLAY " + line(report)
            and attestation[1] == "PROTOCOL PASS " + fingerprint(issue)
            and re.fullmatch(r"EVIDENCE https://github\.com/[\w.-]+/[\w.-]+/blob/[a-f0-9]{40}/[\w./-]+",
                             attestation[2]), "Review must bind replay, issue snapshot and pinned evidence")
    r = report["result"]
    metrics = r["full"]["metrics"]
    return dict(issue=n, method=method, task=report["task"], protocol=report["protocol"],
                group=report["group"], inputs=report["inputs"], scorer=report["scorer"],
                replay=line(report), snapshot=fingerprint(issue), review=comment["id"],
                reviewed=comment["created_at"], evidence=attestation[2][9:],
                actors=[u["login"] for u in actors], success=r["full"]["success"],
                failure=r["full"]["failure"], cal=r["n_cal_success"],
                bacc=metrics["score_candidate"]["bacc"], clock=metrics["clock"]["bacc"],
                margin=metrics["score_candidate"]["delta_bacc"], ci=metrics["score_candidate"]["ci95"],
                landmarks={k: [v["success"], v["failure"], v["metrics"].get("score_candidate", {}).get("bacc")]
                           for k, v in r["landmarks"].items()})


def verify_evidence(url, report):
    m = re.fullmatch(r"https://github[.]com/([a-zA-Z0-9_.-]+/[a-zA-Z0-9_.-]+)/blob/([a-f0-9]{40})/report[.]json", url)
    require(m and not any(v in (".","..") for v in m[1].split("/")), "Expected pinned report.json at repository root")
    repo, commit = m.groups()
    require(api("repos/" + repo)["visibility"] == "public", "Evidence must be public")
    path = f"repos/{repo}/contents/report.json?ref={commit}"
    raw = subprocess.check_output(["gh", "api", "--hostname", "github.com",
                                   "-H", "Accept: application/vnd.github.raw+json", path])
    require(raw == canonical(report) + b"\n", "Independent report bytes differ")


def append(entries, new):
    require(all(e["issue"] != new["issue"] and e["replay"] != new["replay"] for e in entries),
            "Duplicate issue or result")
    return entries + [new]


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("issue", type=int)
    parser.add_argument("--review", type=int)
    parser.add_argument("--directory", type=Path)
    parser.add_argument("--checked-provenance-and-independence", action="store_true")
    args = parser.parse_args()
    base = f"repos/{REPO}/issues/"
    issue = api(base + str(args.issue))
    print("Issue snapshot:", fingerprint(issue))
    if args.review is not None:
        require(args.directory and args.checked_provenance_and_independence, "Manual review required")
        report = replay(args.directory)
        entry = admit(report, issue, api(base + "comments/" + str(args.review)), api("user"))
        verify_evidence(entry["evidence"], report)
        require(fingerprint(api(base + str(args.issue))) == entry["snapshot"], "Issue changed")
        data = append(json.loads(LEDGER.read_text()), entry)
        LEDGER.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print("Local change only. Review the ledger diff before publication.")
