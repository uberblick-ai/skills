"""Render a local memory audit record. No network access or corpus writes."""

import argparse
import json
import os
from collections import Counter
from html import escape
from pathlib import Path


CHECKS = {
    "belongs_elsewhere": "Belongs elsewhere",
    "gap_closed": "Gap closed",
    "no_longer_true": "No longer true",
    "duplicates_contradictions": "Duplicates and contradictions",
    "weak_scope": "Weak scope",
    "review_state": "Review state",
    "not_confirmed": "Not confirmed",
}

DECISION_STATUSES = {"drafted", "applied", "kept", "deferred", "partial", "failed"}

STYLE = """
body { font: 16px/1.5 system-ui, sans-serif; max-width: 62rem; margin: 2rem auto;
       padding: 0 1rem; color: CanvasText; background: Canvas; color-scheme: light dark; }
table { border-collapse: collapse; width: 100%; }
th, td { text-align: left; padding: .5rem .75rem; border-bottom: 1px solid GrayText; }
article { margin-top: 1rem; padding: 0 1rem; border: 1px solid GrayText; border-radius: .5rem; }
pre { padding: .75rem; border: 1px solid GrayText; overflow: auto; }
p, li, td { overflow-wrap: anywhere; }
"""


def require(condition, message):
    if not condition:
        raise ValueError(message)


def has_text(value):
    return isinstance(value, str) and bool(value.strip())


def validate(record):
    require(isinstance(record, dict), "expected a JSON object")
    for field in ("workspace", "audited_at"):
        require(has_text(record.get(field)), f"{field} must be a nonempty string")

    listed, read = record.get("listed"), record.get("read")
    require(type(listed) is int and type(read) is int and 0 <= read <= listed,
            "listed and read must be counts with 0 <= read <= listed")
    require(type(record.get("directory_complete")) is bool, "directory_complete must be true or false")

    notes = record.get("notes", [])
    require(isinstance(notes, list) and all(has_text(note) for note in notes),
            "notes must be an array of nonempty strings")

    checks = record.get("checks")
    require(isinstance(checks, dict) and checks.keys() == CHECKS.keys(),
            "checks must contain each of " + ", ".join(CHECKS))
    for name, check in checks.items():
        require(isinstance(check, dict) and check.get("status") in ("checked", "partial", "skipped"),
                f"{name} needs a checked, partial or skipped status")
        if check["status"] != "checked" or "note" in check:
            require(has_text(check.get("note")), f"{name} needs a nonempty note")

    proposals = record.get("proposals")
    require(isinstance(proposals, list), "proposals must be an array")
    for number, proposal in enumerate(proposals, 1):
        label = f"proposal {number}"
        require(isinstance(proposal, dict) and type(proposal.get("number")) is int
                and proposal["number"] == number, f"{label} must have number {number}")
        for field in ("title", "recommendation"):
            require(has_text(proposal.get(field)), f"{label} needs a {field}")
        ids = proposal.get("memory_ids")
        require(isinstance(ids, list) and ids and all(has_text(uuid) for uuid in ids),
                f"{label} needs at least one memory UUID")
        findings = proposal.get("findings")
        require(isinstance(findings, list) and findings, f"{label} needs at least one finding")
        for finding in findings:
            name = finding.get("check") if isinstance(finding, dict) else None
            require(has_text(name) and name in checks, f"{label} has an unknown finding check")
            require(checks[name]["status"] != "skipped", f"{label} has a finding for skipped check {name}")
            require(has_text(finding.get("evidence")), f"{label} needs evidence for {name}")
            if "diff" in finding:
                require(has_text(finding["diff"]), f"{label} needs a nonempty diff")
        if "decision" in proposal:
            decision = proposal["decision"]
            require(isinstance(decision, dict) and has_text(decision.get("status"))
                    and decision["status"] in DECISION_STATUSES
                    and has_text(decision.get("action")) and has_text(decision.get("result")),
                    f"{label} needs a decision action, status and result")


def render_proposal(proposal):
    number = proposal["number"]
    title = escape(proposal["title"])
    ids = escape(", ".join(proposal["memory_ids"]))
    parts = [f'<article id="proposal-{number}"><h3>{number}. {title}</h3>',
             f"<p>Memories <code>{ids}</code></p><ul>"]
    for finding in proposal["findings"]:
        label = CHECKS[finding["check"]]
        evidence = escape(finding["evidence"])
        parts.append(f"<li><strong>{label}</strong><br>{evidence}")
        if "diff" in finding:
            parts.append(f'<pre aria-label="Changes since review">{escape(finding["diff"])}</pre>')
        parts.append("</li>")
    parts.append(f'</ul><p><strong>Recommendation</strong><br>{escape(proposal["recommendation"])}</p>')
    decision = proposal.get("decision")
    if decision is None:
        parts.append("<p>Decision pending.</p>")
    else:
        action, status, result = (escape(decision[field]) for field in ("action", "status", "result"))
        parts.append(f"<p><strong>Decision</strong><br>{action} ({status}). {result}</p>")
    parts.append("</article>")
    return "\n".join(parts)


def render(record):
    validate(record)
    proposals = record["proposals"]
    counts = Counter(finding["check"] for proposal in proposals for finding in proposal["findings"])
    parts = [
        '<!doctype html><html lang="en"><head><meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1">',
        f"<title>Shared memory audit</title><style>{STYLE}</style></head><body><main>",
        "<h1>Shared memory audit</h1>",
        f'<p>{escape(record["workspace"])} · {escape(record["audited_at"])}</p>',
        f'<p>Read {record["read"]} of {record["listed"]} listed live memories. '
        f'{len(proposals)} proposals.</p>',
    ]
    inventory_incomplete = not record["directory_complete"] or record["read"] < record["listed"]
    if inventory_incomplete:
        parts.append("<p><strong>Incomplete inventory.</strong> Some live memories may be missing.</p>")
    if record.get("notes"):
        parts.append("<ul>" + "".join(f"<li>{escape(note)}</li>" for note in record["notes"]) + "</ul>")
    parts.extend([
        "<h2>Checks</h2><table><thead><tr><th>Check</th><th>Findings</th>",
        "<th>Status</th><th>Notes</th></tr></thead><tbody>",
    ])
    for name, title in CHECKS.items():
        check = record["checks"][name]
        status = check["status"]
        count = "n/a" if status == "skipped" else counts[name]
        note = escape(check.get("note", ""))
        if status == "checked" and inventory_incomplete:
            # A check can't cover memories the audit never read.
            status = "partial"
            note = " ".join(filter(None, [note, "Covers only the memories read."]))
        parts.append(f'<tr><th scope="row">{title}</th><td>{count}</td><td>{status}</td><td>{note}</td></tr>')
    parts.append("</tbody></table><h2>Proposals</h2>")
    for proposal in proposals:
        parts.append(render_proposal(proposal))
    if not proposals:
        parts.append("<p>No proposals from the checks performed.</p>")
    parts.append("</main></body></html>")
    return "\n".join(parts) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("record", type=Path, help="audit.json to render as an adjoining .html file")
    args = parser.parse_args()
    if args.record.suffix != ".json":
        parser.error("record must be a .json file")
    output = args.record.with_suffix(".html")
    try:
        # Encode before touching the output, then replace it atomically, so a
        # failed render keeps the previous report.
        data = render(json.loads(args.record.read_text(encoding="utf-8"))).encode("utf-8")
        temporary = output.with_name(f".{output.name}.tmp")
        temporary.write_bytes(data)
        os.replace(temporary, output)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print(output)


if __name__ == "__main__":
    main()
