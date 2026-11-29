# Changes

## 0.1.1

- A Facebook delivery that never appears can be closed as unresolved. The original image, attempt and any Instagram receipt stay in the same job for later reconciliation.
- Direct and linked Facebook submissions check the displayed account and audience against the approved preview. The receipt distinguishes delivery from the audience the published post actually shows.
- For Substack notices, the writing assistant hands the verified article permalink to RES. The social draft uses the author's chosen caption credit and artwork for that notice.
- One confirmation covers the exact items in a named deletion batch. The bundled assistant helper checks each item and saves a combined receipt. After an interruption, the original attempt is available for verification.

## 0.1.0

- Open the RES project in Codex or Claude Code to draft a post or revise a caption in chat. The signed Windows x64 download includes the optional local dashboard.
- When Instagram sharing to Facebook is on, the assistant shows the linked Facebook profile and audience before you approve. One approval can cover both destinations. Asking for Instagram only turns off sharing for that post.
- After an interrupted image post, the assistant keeps the selected image and checks each destination separately before retrying.

## 0.1.0-rc.1 Windows package revision 2

The bundled README now identifies the signed Windows download. The in-app guide and illustrated manual show that notification triage is available in this build.

## 0.1.0-rc.1 — source and Windows release candidate

- The illustrated user manual starts with opening RES as a project in Codex
  or Claude Code and drafting directly in chat. The dashboard and notification
  examples follow. The guide also opens from the workspace footer.
- An interrupted single-image post can resume with the last image the user
  picked. The assistant kit records separate receipts for Instagram, X and
  Facebook and requires a destination check before retrying.
- Social inbox assistance prepares a one-time request to triage notifications
  or draft a reply for one conversation. The local workspace keeps summaries
  and editable reply drafts in the current tab.
- The Facebook authoring and edit instructions distinguish a linked @mention
  in the caption from an “is with” header or a tag on a photo.

- Public RES branding is opt-in. Preferences saves an optional text signature
  and approved-banner request, both off by default. The assistant reads these
  choices through the profile command; nothing is added automatically.
- Existing brand profiles and older backups without these fields read as off.
  Import previews show changes to public credit before confirmation.
- Database schema 7 protects the new preferences with a version barrier and a
  pre-upgrade snapshot. Older editions refuse upgraded workspaces with a newer-
  version message. Backups use format 4; formats 1–3 remain importable. Older
  editions reject format 4, so restore new backups with this edition or newer.
- Welcome has one main paste action; Today, Posts and Compose form the primary
  navigation. Secondary features remain visible. Today gives attention and the
  next action priority over reports and empty panels. Paste routes preserve the
  text-first account walk; unsaved Preferences edits survive unrelated refreshes.
- Dialog dismissal asks before discarding unsaved writing and ignores drags that
  end outside the dialog. Request details escape imported blocker text.
- A fresh Check click can reconnect an idle reader. Long YouTube comment lists
  have bounded, consistent coverage; imported receipts are labelled and sorted
  by completion time. Reader scope and possible provider side effects are stated.
- A secondary Choose a review control offers Work Safe, Privacy Check, Voice &
  Tone and Before You Post without replacing the main paste action. Assistant
  reviews require a social account and scope; preparing a request starts nothing.
- Facebook assistant checks enumerate own Activity Log comments and replies,
  including those on other people's posts, and reconcile each discovered item
  against its exact review. Loading, unsupported rows and unfinished review stay
  visible as coverage gaps. The production reader still has no Facebook support.
- Coverage ledgers bind each account and review run to its discovery inventory.
  Facebook comment/reply checks require that inventory; an empty inventory cannot
  count as complete. Older ledgers need explicit binding metadata, preserving
  their saved targets and outcomes. App database and backup formats are unaffected.
- Exact Facebook comment identity checks distinguish the comment's author from
  the owner of the parent post, while retaining fresh identity and action guards.
- Desktop assistant kits include the verified Work Safe procedure and discovery
  helpers. These tools do not read credentials, run background checks or change
  a platform.
- macOS signing checkpoints bind file and directory permissions. Bundle contents
  remain readable by another local user; altered modes fail later checks, while
  staging files and signing secrets keep private permissions.
- The source ZIP opens as a project in Codex or Claude Code. The signed Windows x64 ZIP passed a clean Windows Sandbox launch. Apple signing and notarization are pending for the standalone Mac app.

## 0.1.0-preview.8 — source preview

- First paste starts with your writing, then asks which account it belongs to.
  A second step confirms the account boundaries before saving and checking.
  Interrupted saves preserve the submitted text and distinguish a confirmed save
  from an uncertain response; refreshing never repeats an uncertain request.
- Keep appears beside the saved post and opens its saved History result. Today
  shows kept posts even when nothing needs attention. Local rule summaries no
  longer count as extra concerns when their individual findings are displayed.
- Paste text becomes the primary action when account checks are unavailable.
  Samples are also reachable from Settings after you have saved real posts.
- Exact YouTube community comment and reply links retain their source identity.
- Windows sample-workspace tests allow slow local requests to finish and close
  their HTTP connections before temporary-data cleanup.

This remains an early source preview. Desktop candidates are unsigned; physical
first-user acceptance and browser-store distribution are separate release gates.
The app still makes no outgoing connections, holds no credentials and has no
model inside. Database schema 6 and backup format 3 are unchanged.

## 0.1.0-preview.7 — source preview

- A self-contained desktop candidate opens Resonance without a separate Python
  installation, with Open and Quit controls and a plain occupied-address error.
  Builds are native to Mac or Windows. Signing, store distribution and physical
  first-user acceptance remain pending; this source preview is not a finished desktop release.
- The separate Resonance Reader candidate supports explicit own-account
  discovery and bounded Check now reads for X posts and YouTube comments.
  A discovered identity is saved only after confirmation and account boundaries.
  Instagram, Substack and other saved platforms retain manual and assistant routes.
- Check now keeps Reading and Saving separate, records dated coverage receipts,
  exposes exact saved text and revisions, and reconciles a lost save response
  before retrying. Cancellation or disconnection discards unsaved results.
  The reader never changes anything on a platform and has no store listing yet.
- Paste my first post continues through account setup to the resulting review.
- Database schema 6 and portable backup format 3 preserve reader receipts and
  exact-text history. Old backups still import. Restore validates the meaning
  and links of records, not just their hashes. An upgrade retains its original
  pre-upgrade snapshot even when several migration steps run.

- A public comment or reply you leave addressed to RES (`RES: …`, `Hey RES, …`,
  `@RES …`) can be brought in by your assistant as a local review request, with
  an evaluation and an optional proposed reply or edit. Nothing watches your
  accounts and nothing is triggered instantly; assistant checks and imports are
  required. A request is a note: it grants no access, posts nothing, and leaves
  every edit, deletion and reply guard unchanged. Adds database schema 5 and an
  optional `request_inbox` key in backups, retained in format 3.

## 0.1.0-preview.6

This preview brings together the tested account-review improvements and the
RES text-branding workflow:

- Focused assistant reviews can read one account's saved coverage, exact post
  links, past choices and pending-work summaries in one read-only command.
  The Facebook assistant workflow starts from exact sources and batches its
  first findings. History limits and coverage gaps remain explicit.
- Assistant-led checks require looking for sensitive text in readable media.
  Cards show bounded privacy observations and concrete crop or opaque-redaction
  suggestions. Missing checks stay unknown, and exposed-image previews are
  refused. Res does not analyze pixels or replace media itself.
- After an attempted change is verified as still needed, the retired request
  stays in history and the user can make a fresh choice. Active work still
  blocks duplicate requests; no old attempt or permission is revived.
- Older requests without identity history no longer block the final read-only
  check of a complete modern request. Absent history grants no authority;
  lifecycle, source, identity and edit-availability safeguards remain required.
- Threads joins saved account setup and assistant-supplied coverage reports.
  Copied profile links save without tracking parameters. Saving an account
  connects nothing; there is no Threads reader or assistant edit/delete support.
- The app wordmark and header spacing are smaller; icon artwork is unchanged.
- The new AUTHORING.md workflow uses the RES text signature and actual repository
  URL for standalone creations, a compact signature for short replies, and no
  added branding when requested. Graphic banners require an explicit request.
  This is assistant guidance, not automatic formatting or permission to publish.

The experimental browser extensions, unfinished Facebook reader and automatic
Check now workflow are not included. Account checks still need an external
assistant. The app makes no outgoing connections and holds no credentials or
AI model. Schema 4 and portable backup format 2 are unchanged.

## 0.1.0-preview.5

Per-post edit availability shows dated assistant observations, concrete reasons
and explicitly observed deadlines. Unknown stays unknown. Assistant edit starts
and the read-only last look require fresh available controls as well as the
account match; no platform time rule is guessed. Reports and imports retain
history without granting execution authority.

When editing is unavailable, Keep and separate follow-up reply/post drafts are
offered. Drafting/copying preserves the original and existing request; publishing
is a separate reviewed workflow. No reply/post executor or automatic substitution
is added. Schema 4 protects the optional record format without changing old rows.
The Res logo and existing style remain unchanged.

Account checks still require an external assistant; the automatic browser reader
is unfinished. Assistants must supply edit availability with their fresh account
observation and require `edit_current` in the final read-only check before editing.

## 0.1.0-preview.4

Assistant edit/removal attempts require a fresh local comparison of the intended
account, observed active identity and exact source author. The preview shows both
identities, the selected boundary and check date. Missing, mismatched, expired,
changed or imported-only checks hold the action. Checks expire after five minutes;
the assistant still rechecks its browser immediately before acting. No browser
sign-in access, credentials, provider calls or automatic account switching added.

Database upgrades preserve existing records and add a local identity guard table.
Portable backups retain observation history, but never permission to start an
action; imported requests need a fresh check. Assistants must use the updated
`--check-identity` and `--start-request --identity-check-id` contract.

The Res logo is unchanged. Reading accounts and carrying out approved changes
still require an external assistant; the automatic browser reader is unfinished.

## 0.1.0-preview.3

Welcome has tighter panel padding and spacing between its heading and three
choices, including at narrow widths. Text sizes, wording, keyboard focus,
entry paths and the existing style remain the same. The Res logo is unchanged.
The app shell refreshes its cached stylesheet.

This is a presentation update. Account checks still require an external
assistant; the automatic browser reader remains unfinished.

## 0.1.0-preview.2

Finding cards have clearer borders and raised backgrounds in every palette.
Finding text is easier to read, and wording, source and context links stay
underlined with stronger keyboard-focus and hover emphasis. Selected findings
retain their existing highlight. The app shell refreshes its cached stylesheet.

The Res logo is unchanged. This is a presentation update: review behavior,
context evidence and the source preview's external-assistant requirement remain
the same.

## 0.1.0-preview.1

First source preview. Runs locally with synthetic practice posts, text checks,
saved account boundaries and assistant-supplied reports. Keep, edit and deletion
requests retain their exact source, evidence and verified outcome. The app makes
no outgoing connections and holds no credentials or AI model.

This preview adds:

- A read-only `monitor.py --profile` command, optionally scoped with `--account`,
  for saved settings and historical verified social decisions. It does not load
  mailbox content or authorize a platform change.
- Context cards for parent text, conversations and attachments. A saved local
  image, inspection state and observation date stay separate from authored text.
  Changed context reopens stale decisions; a new check date alone does not.
- Exact X reply links recognized as individual sources, with existing author
  and execution checks retained.
- Local server startup without an unnecessary reverse DNS lookup that could
  delay launch when the resolver is unavailable.

Account collection and approved platform changes still require an external
assistant with its own browser tools. The browser reader, automatic “Check now”
control, archive importer and accepted-learning storage are not included.

The automated suites and a synthetic browser walkthrough were run on macOS.
Windows and Linux checks are included in CI; a successful run is separate from
a human first-run walkthrough on those systems.
