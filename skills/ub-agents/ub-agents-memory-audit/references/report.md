# The audit record

Write one UTF-8 `audit.json` per pass. The renderer reads it to produce
`audit.html` beside it. It counts findings by check across proposals, so a
proposal can contribute to several checks. This is the original audit's
count even as decisions are recorded.

```json
{
  "workspace": "demo",
  "audited_at": "2026-11-30T10:30:00Z",
  "directory_complete": true,
  "listed": 12,
  "read": 12,
  "notes": ["archive_memory is unavailable. Approved archives use archive_doc."],
  "checks": {
    "belongs_elsewhere": {"status": "checked"},
    "gap_closed": {"status": "checked"},
    "no_longer_true": {"status": "checked"},
    "duplicates_contradictions": {"status": "checked"},
    "weak_scope": {"status": "checked"},
    "review_state": {"status": "skipped", "note": "The server does not expose review state (#2750)."},
    "not_confirmed": {"status": "skipped", "note": "The server does not expose last confirmation (#2749)."}
  },
  "proposals": [
    {
      "number": 1,
      "title": "Old test invocation",
      "memory_ids": ["0a2772c3-20c6-4cce-a934-e9904fb927a9"],
      "findings": [
        {"check": "belongs_elsewhere", "evidence": "AGENTS.md:42 at the recorded main SHA covers the same test command."}
      ],
      "recommendation": "Archive this memory. The instruction already covers its scope.",
      "decision": {"action": "archive", "status": "applied", "result": "Verified absent from the complete live list."}
    }
  ]
}
```

- Use the workspace identifier returned by `get_memories`. `listed` and
  `read` count the initial live list and the memory documents read from it.
  Keep `notes` for overall coverage gaps, inaccessible memories and the
  archive tool fallback. When the directory is incomplete or a listed
  document could not be read, note incomplete coverage on the affected
  checks.
- Include all seven checks. `checked` means the available inventory was
  evaluated with evidence. Use `partial` with a note for limited coverage
  and `skipped` with a note when a check could not run, including unsupported
  server fields. A supported check with no findings has a count of zero.
- Number proposals from 1 with stable numbers throughout the pass. Include
  all UUIDs involved in a grouped proposal. Put the relevant title, scope,
  exact source or file reference and repository SHA in the evidence where
  they apply. Record separate findings for distinct problems. For a
  changed-since-review finding, add optional `diff` text containing the
  reviewed-to-current diff. Explain any missing baseline in the evidence
  and check note.
- Omit `decision` while awaiting a choice. Use `drafted`, `applied`,
  `kept`, `deferred`, `partial` or `failed` for its status, and state the
  observed outcome in `result`. Update the same record after each decision
  and rerun the renderer. For a pass with no findings, use an empty
  `proposals` array.
