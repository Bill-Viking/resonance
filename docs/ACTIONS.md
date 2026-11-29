# Posts, decisions and verified outcomes

An assistant follows [ASSISTANT.md](../ASSISTANT.md), which is the whole contract. This page is the reference behind it; where the two differ, ASSISTANT.md is what an assistant does.

One source item is the unit of review. Posts and Today use the same grouped items, counts and status. Each item retains every saved observation, rule and report finding, with its source and provenance. Grouping never deletes the original records.

Each card shows the saved text in full in a scrolling box, with any quoted words from a finding marked. A mark opens that finding. Findings without quotes mark nothing. The saved text is still labelled as possibly partial.

The card offers **Keep**, **Modify**, **Delete** and **Snooze**. Modify and Delete need a precise saved source, exactly as the earlier pair did; without one the buttons stay disabled and the card says why. Both open a choice of the same underlying flows, which are unchanged.

- **Keep** closes the local review for the current evidence and withdraws eligible queued changes. It makes no provider change.
- **Modify** offers editing it yourself, asking the assistant for an edit, or retracting it. **Retract** asks who posts the withdrawal notice and then opens the matching edit flow with suggested wording already in the proposed-text box; a further choice offers another notice, and wording the user typed is never replaced.
- **Delete** offers deleting it yourself or asking the assistant to delete it. The page never contacts the platform; an assistant deletion is queued for the next check and still needs the user's confirmation at the time it happens.
- **Fix now**, the self-service route, opens the exact original and helps the user prepare wording. The saved text may be only an excerpt. Editing availability depends on the source; the app does not assert a provider capability. Copy happens only after a click. If copying or opening fails, the source link and selectable text remain available.
- **I changed it / I deleted it** saves a separate, note-required user attestation. It closes local attention and leaves **Done by you · verification pending**. It is not an assistant receipt. Eligible queued changes are withdrawn atomically; a running or uncertain attempt remains visible for reconciliation.
- **Ask assistant**, the queued route, saves the specific edit/delete for separate execution under current authorization and tool requirements. A source with active work, an unresolved attestation or an imprecise source opens its current state instead of a second request. **Next scheduled check** is an expected check time, not a promise that the action will finish then.
- **Snooze** postpones local attention for 24 hours. It does not stop an already-started action. Waiting work and verification-only work remain visible.

Keep and verification apply only to the evidence they cover. Changed wording, account identity, boundaries or a new concern require another assessment. Repeated identical findings do not reopen a decision just because another report recorded them.

## Identity

A shared backend helper governs display grouping and mutations. Account identity is always part of the key. Only known tracking parameters are stripped. Meaningful query parameters and fragments, including distinct comment identifiers, remain intact. Profiles, broad history links, aggregate samples, missing links and unrecognized item routes remain separate evidence and cannot authorize a mutation. A precise saved link still needs live authorship and source verification before provider action.

**Add the exact link** repairs one item with a missing or imprecise link. It preserves the original observation and report, records the supplied link separately, and reopens the card under its corrected source. The app checks the supported platform and item type, and refuses a conflicting author when the URL names one; it cannot establish authorship from a URL without an author. It refuses aggregate samples, a stale card, an existing exact source, a collision with another card, and pending or uncertain action or attestation work. No prior action permission moves to the corrected source.

`GET /api/state` includes authoritative `source_items`, original `reviews`, `policy_flags`, `action_requests` and separate `attestations`. Each source item contains its supporting IDs, findings, shared status and evidence fingerprint. This fingerprint binds a decision or outcome to the actual evidence, not just a display card. Report-only social findings retain report provenance; incoming mailbox findings are not authored-post reviews.

## Local APIs

- `POST /api/action-requests` accepts `{review_id, action: keep|edit|delete, proposed_text?}`. The server derives account, source and original text. Identical pending requests replay safely. Conflicting work must be cancelled or reconciled; it is never replaced silently. All sibling entry points show the same active request.
- `POST /api/attestations` accepts `{review_id, action: edit|delete, note, proposed_text?, result_url?}`. A note and precise source are required. The result identifies cancelled queued requests and any running/uncertain work. Optional result links are user statements, not verified receipts.
- `POST /api/source-items/{id}/link` accepts `{source_url, evidence_fingerprint}` and returns the corrected `source_item`, including its new ID. New requests and attestations use that link.
- `PATCH /api/source-items/{id}` accepts `{status: snoozed|open}`. Legacy review/flag routes use the same source relationship. A legacy resolve request cannot hide a pending mutation.
- `PATCH /api/action-requests/{id}` retains guarded cancellation/completion compatibility. Use report outcomes for the ordinary assistant workflow. A completed provider change requires an observed result URL and verification note. Keep never uses a provider receipt.
- `POST /api/action-requests/{id}/identity-check` accepts the identity observation documented in ASSISTANT.md. It records the intended account, assistant-observed active identity and source author, observation date and comparison result. It accepts only locally confirmed queued work with current exact source evidence. A mismatch or unavailable identity consumes no provider attempt and never changes the saved account or its boundary.
- `POST /api/action-requests/{id}/start` with `{identity_check_id}` durably records the start and a unique attempt ID. It is also exposed by `monitor.py --start-request ID --identity-check-id CHECK_ID`. The ID must name this request's current local matching comparison, at most five minutes old. Start also refuses held, stale, blocked, cancelled or already-started work. Neither operation contacts the provider or waives current tool requirements.

Request presentation includes `execution_state`, `can_prepare`, `can_execute`, `can_cancel`, `confirmation_required`, `source_key`, `evidence_fingerprint`, `scheduled_for`, `identity_preflight`, attempt facts and blocker details. `can_prepare` identifies queued work eligible for an identity observation. `can_execute` additionally requires a fresh local matching check. Neither establishes current human/provider authorization. `--work` lists preparable requests under `queued`, including those whose identity is not yet checked. Held and verification-only work remain separate.

`identity_preflight` distinguishes the current saved account and boundary from the dated assistant observation. It reports required, matched, mismatch, signed-out, unavailable, expired, changed or historical status. A match compares the active handle/profile and source-author handle/profile against the saved platform and identity; an explicit conflicting author in the source URL also refuses it. Display names and avatars do not establish identity. Unknown profile forms or differing identifiers are held for explicit repair, not silently equated. Only documented, conservative URL normalization is used. No alias is merged and no SFW boundary is relaxed.

## Assistant execution and recovery

Read `monitor.py --work` from the project folder before the run. It distinguishes eligible changes from verification-only work.

1. Read current evidence, requested wording, earlier receipts and explicit Keeps. Check the exact account and source.
2. Verify current sign-in, authorship and full live text through supported controls. Record the exact observation with `--check-identity ID --observation FILE`; use only the returned fresh local match. A saved excerpt is not necessarily a complete post. Ambiguous wording, inaccessible content, unknown identity or unsupported edits block the action.
3. Obtain current human/tool-required confirmation and re-read eligibility. Record the durable start with this check's ID. Re-read `--request ID` after the start: `evidence_current` and `identity_current` must both be exactly true and `user_completed` exactly false. Inspect the browser's active account again immediately before the provider click. Account switching is external to Resonance and cannot be detected automatically. A failed last look stops the attempt; do not refresh a running attempt into another mutation.
4. Perform only the separately authorized change. Verify the actual platform result; a click, missing generic page, hidden comment or failed request does not prove deletion.
5. Save an exact-target report outcome through `monitor.py --report`. Verify its report ID and the resulting source/request status in the GUI before claiming delivery.

**Never automatically retry running or uncertain work.** A process interruption after a possible provider change leaves verification-only work. Reconcile the live source before any further mutation. A failed verification can reopen local attention, but cannot grant new mutation authority. A fresh user choice is required to try another change.

Keep and user attestation withdraw not-yet-started work. They cannot promise that an action already in progress stopped. Preserve the attempt and any observations. If evidence changes or a target becomes stale before intake, retain the rejected report privately; investigate the current target and report the discrepancy without rewriting snapshots or reviving cancelled work.

## Named deletion batches

The assistant can show one named preview with the account, exact source, full
live text and deletion consequence for each queued item. The batch helper
records the user's decision against the digest of that ordered list. New or
changed items need a fresh decision. Cancellation withdraws permission for
remaining starts. Already-started items keep their attempt IDs for verification.

The helper uses the existing identity check and durable start. The last look
reads the current flags from the outer request snapshot, and the attempt ID
and state from the nested request. Only the immediate response to a successful
new start can permit one provider click. Reading batch status after a lost
reply never reissues permission. Receipts update the original requests using
the same outcome validation as monitoring reports. A combined receipt includes
unfinished and uncertain items. [Assistant batch procedure](../ASSISTANT.md#several-deletions-reviewed-together)

## Reports and backups

[The monitoring contract](MONITORING.md) defines optional exact-target outcomes for requests and attestations: verified, blocked, reopened or unknown. All outcomes and the complete report validate before one transaction commits. Exact replay is harmless after the first intake changes the target's state. Unknown targets, contradictory outcomes, cross-account mismatches and stale/cancelled execution targets fail without partial intake.

Version-1 backups remain supported. Original observations, Keeps, completed/cancelled requests, attempt facts, attestations, communication and drafts remain durable. Identity observations travel as request history; their local start guards are excluded from portable backups and revoked for imported requests, including same-store imports. Restored pending requests require fresh local confirmation and a fresh identity check. Imported running/unknown records remain verification-only. Importing a report stores history; it does not apply outcomes or execute actions. Backups never transfer execution authority. Optional paired `source_url_correction` and `source_url_corrected_at` review fields preserve exact-link corrections while `source_url` retains the original observation. Restoring an older snapshot does not erase a saved correction, and a conflicting correction under the same review ID is refused.

The server performs no provider calls. Opening the dashboard neither scans accounts nor wakes an assistant. Private requests, receipts, reports and exported backups stay outside source, Git and cloud-synced folders.

## Migration and retained evidence

Old pending requests without a source-evidence fingerprint are held for fresh dashboard review. Imported or legacy authority never becomes executable merely because an old record says pending. Historical completed choices remain visible; an old Keep cannot dismiss a newer concern. Current and future policy flags retain durable `flag_evidence` snapshots. Orphan decision IDs from earlier versions are preserved, but missing details that the old version never stored cannot be reconstructed. Import rejects conflicting original reviews and mismatched request/attestation/flag snapshots.

## Per-post edit availability

`--check-identity ID --observation FILE` accepts an optional nested
`edit_availability` with `status` (available/unavailable/unknown), `checked_at`,
`source_url`, `reason` and nullable `available_until`. Its source and timestamp
must match the outer observation. Edits require it; delete and Keep do not.
The same current identity-check ID binds both observations to the request,
account/boundary, action/proposal and exact source evidence. It can be replaced
only while confirmed and queued, never to authorize a running/uncertain retry.

Presentation adds `edit_preflight`; `can_execute` requires available status for
edits. Fresh unavailable work is held and cannot be newly queued as an edit.
Unknown/expired work can be prepared for inspection, but cannot start. Checks
expire at five minutes or an observed deadline. A newer conflicting source
observation blocks the start and last look. `--request ID` adds read-only
`edit_current` (true for non-edit actions); require it alongside evidence_current,
identity_current and the existing attempt/attestation checks before clicking.
Inspect the provider controls again: Res cannot detect their external changes.

A finding’s optional dated capability history is displayed on its source card.
Changing availability alone changes neither authored evidence nor a Keep’s
fingerprint. History and imports never confer execution authority. Schema 4
adds a format barrier without changing existing tables/rows, with the normal
migration backup; this migration retained portable format 2. Current exports use format 4.

Unavailable/unknown previews offer Keep and local follow-up reply/separate-post
drafts. Drafts preserve account, exact original and content snapshot within the
tab. Copy refuses a changed target. They neither cancel the old request nor
publish anything. A follow-up is a separately reviewed action; this edition
adds no reply/publication executor or deletion/repost substitution.

A newer conflicting report revokes the old combined start check. A later report
that says editing is available cannot revive it; inspect again and save a new
request-bound observation while the request is still queued. Attempted work stays
verification-only. The report retains its dated history without execution authority.
