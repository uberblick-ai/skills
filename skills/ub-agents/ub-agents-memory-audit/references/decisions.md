# Maintainer decisions

Before an approved write, confirm the workspace with `get_memories({})`.
Re-read each target with `get_doc({uuid: UUID})` immediately before its own
write, not once for the whole proposal. Ensure each target is still a
listed, live memory. Compare title, description, scope and body with the
reviewed evidence. Check the relevant destination too. If material facts
changed, show the change and get a fresh decision.

Pass a revision guard wherever the tool takes one, such as `edit_block`'s
`rev`. `archive_doc` and `set_metadata` take none, so a peer's edit can still
land between the re-read and the write. When asking for a decision that uses
one of them, say it applies by UUID on a best-effort basis. Afterwards, check
that the memory still matches what was approved and report any change.

- **Archive.** If the live server offers `archive_memory`, use its advertised
  schema. Otherwise use `archive_doc({uuid: UUID})` and note the fallback in
  the report. Discover availability without making a trial write. A refusal
  from an available `archive_memory` does not authorize falling back.
- **Narrow or merge.** Show the exact proposed text and scope, and name the
  survivor and any UUIDs the maintainer would retire. If the live server
  offers a versioned `save_memory` for replacement, use its advertised
  schema and the version supplied by its read contract. On the current
  server use `set_metadata({uuid: UUID, ...changes})` with only changed
  `title`, `description`, `agent` or `repository`. Scope uses an agent name
  in lowercase and a repository in `owner/name` form. Pass null to clear
  either scope. For an existing text block, use
  `edit_block({uuid: UUID, block_id: ID, old_text: OLD, new_text: NEW, rev: BLOCK_REV})`
  with the entire old text and the block's own revision from `get_doc`.
  If the approved edit adds a paragraph, use
  `insert_block({uuid: UUID, after_block_id: ID, blocks: [{type: "paragraph", text: NEW}]})`.
  Omit the anchor for the first block. Preserve unrelated blocks and marks.
  Verify the survivor's approved text and scope before archiving any
  duplicates explicitly approved for retirement. In a shared workspace, the
  survivor's update must also have reached the hub first: the write result
  reports it synced, or `sync_status({})` reports the survivor's rooms synced
  and caught up. Otherwise other agents could lose the duplicate before they
  receive the merged fact. If that confirmation is unavailable, leave the
  retirements pending and say why. Stop and re-read on a
  refusal or partial write. Record what actually applied before deciding
  whether another step is needed.
- **Move a fact.** Draft the smallest instruction change, a GitHub issue,
  or a patch for the owning corpus page. Show the exact text and destination
  for approval before applying or publishing it. Use the repository's normal
  change process for instructions and the live MCP block tools for the
  corpus. For an explicitly approved new issue, pass the reviewed draft with
  `gh issue create --repo "$repo" --title "$title" --body-file "$draft"`.
  Record the path, issue URL or page UUID. Keep the memory live while a
  draft or unmerged instruction change is its only replacement. Archive it
  only after verifying the durable destination and receiving approval to
  archive that UUID.
- **Keep or defer.** Record the choice locally. For human review, tell the
  maintainer where to find the memory in the web app. Review and agent
  confirmation state are outside the audit's write scope.

After a write, re-read with `get_doc` for edits and confirm that archives
are absent from a complete `get_memories({})` result. Inspect the write
result for durability and report local-only or pending sync when indicated.
If a proposal affects another pending proposal, refresh its evidence before
asking. Record each outcome against the original proposal number.
