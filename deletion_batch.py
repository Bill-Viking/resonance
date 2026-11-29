"""Keep an exact local deletion approval and tie it to existing request attempts."""
import samples
import server
import workflow
from image_post import atomic_write, private_folder, read_file


ITEM_LIMIT = 20
BATCH_LIMIT = 512 * 1024
PREVIEW_FIELDS = {'id', 'text', 'effect'}
TARGET_FIELDS = ('id', 'account_id', 'source_url', 'source_key', 'evidence_fingerprint')
RECEIPT_FIELDS = {'outcome', 'reason', 'receipt_url', 'receipt_note', 'next_move'}
RESULT_STATES = {'verified': 'verified', 'reopened': 'reopened',
                 'blocked': 'blocked', 'unknown': 'needs_verification'}
NAMED_FIELDS = {'op', 'batch'}
APPROVAL_FIELDS = NAMED_FIELDS | {'digest'}
OP_FIELDS = {'candidates': ({'op'}, {'after'}), 'prepare': (NAMED_FIELDS | {'items'}, ()),
             'confirm': (APPROVAL_FIELDS, ()), 'cancel': (APPROVAL_FIELDS, ()), 'status': (NAMED_FIELDS, ()),
             'save-summary': (APPROVAL_FIELDS, ()),
             'start': (APPROVAL_FIELDS | PREVIEW_FIELDS | {'observation'}, ()),
             'receipt': (APPROVAL_FIELDS | RECEIPT_FIELDS | {'id', 'attempt_id'}, {'reconcile'})}


def require_fields(value, required, optional=()):
    server.fields(value, set(required) | set(optional), required)


def require_queued(snapshot):
    request = snapshot['action_request']
    if (request['action'] != 'delete' or request['status'] != 'pending' or
            request['execution_state'] != 'queued' or request['attempt_id'] is not None or
            request['can_prepare'] is not True or request['confirmation_required'] is not False or
            snapshot.get('evidence_current') is not True or snapshot.get('user_completed') is not False):
        raise server.Invalid('This is no longer a safe locally queued deletion. Review the current request.')
    return request


def same_target(request, item):
    return request['action'] == 'delete' and all(request[key] == item[key] for key in TARGET_FIELDS)


def same_binding(request, item):
    return same_target(request, item) and request['identity_preflight']['expected'] == item['expected']


def require_binding(request, item):
    if not same_binding(request, item):
        raise server.Invalid('The approved account, boundary or source evidence changed. Review a new batch.')


def validate_preview(item):
    require_fields(item, PREVIEW_FIELDS)
    server.identifier(item['id'])
    server.string(item['text'], 'Exact live text', 20000, required=True)
    server.string(item['effect'], 'Exact deletion consequence', 1000, required=True)


def save_record(path, record):
    encoded = server.canonical_json(record).encode('utf-8')
    if len(encoded) > BATCH_LIMIT:
        raise server.Invalid('The saved deletion batch exceeds its 512 KiB limit.')
    atomic_write(path, encoded)


def read_record(path, batch):
    try:
        record = server.strict_json(read_file(path, BATCH_LIMIT))
    except FileNotFoundError:
        raise LookupError('Deletion batch not found. Prepare it before asking for approval.') from None
    require_fields(record, {'manifest', 'digest', 'state', 'checks'})
    manifest = record['manifest']
    require_fields(manifest, {'batch', 'items'})
    server.choice(record['state'], ('prepared', 'confirmed', 'cancelled'), 'deletion batch state')
    if type(manifest['items']) is not list or not 1 <= len(manifest['items']) <= ITEM_LIMIT:
        raise server.Invalid('The saved batch does not contain a bounded item list.')
    members = set()
    for item in manifest['items']:
        require_fields(item, PREVIEW_FIELDS | set(TARGET_FIELDS) | {'expected'})
        item_id = server.identifier(item['id'])
        if item_id in members:
            raise server.Invalid('The saved batch contains a repeated request.')
        members.add(item_id)
    checks = record['checks']
    if type(checks) is not dict or checks.keys() - members or (record['state'] == 'prepared' and checks):
        raise server.Invalid('The saved batch attempt history is invalid.')
    for check_id in checks.values():
        server.identifier(check_id)
    try:
        digest = workflow.digest(manifest, 64)
    except (UnicodeError, RecursionError):
        raise server.Invalid('The saved batch review is unreadable.') from None
    if batch != manifest['batch'] or record['digest'] != digest:
        raise server.Invalid('The saved deletion batch does not match its reviewed scope.')
    return record


def prepare(store, path, batch, previews):
    if type(previews) is not list or not 1 <= len(previews) <= ITEM_LIMIT:
        raise server.Invalid('Choose between 1 and 20 exact queued deletion requests.')
    for item in previews:
        validate_preview(item)
    if len({item['id'] for item in previews}) != len(previews):
        raise server.Invalid('A deletion request may appear only once in a batch.')
    if path.exists() or path.is_symlink():
        record = read_record(path, batch)
        saved = [{key: item[key] for key in PREVIEW_FIELDS} for item in record['manifest']['items']]
        if previews != saved:
            raise server.Invalid('This batch name already identifies a different scope. Prepare a new batch.')
        return record

    items = []
    for preview in previews:
        request = require_queued(store.request_snapshot(preview['id']))
        excerpt = request['original_excerpt']
        if not excerpt.strip() or excerpt not in preview['text']:
            raise server.Invalid('The complete live text must contain the exact words saved with the request.')
        items.append({**preview, **{key: request[key] for key in TARGET_FIELDS},
                      'expected': request['identity_preflight']['expected']})
    manifest = {'batch': batch, 'items': items}
    record = {'manifest': manifest, 'digest': workflow.digest(manifest, 64), 'state': 'prepared', 'checks': {}}
    # Reserve space for one maximum-length guard ID per row and the longest state.
    largest = dict(record, state='cancelled', checks={item['id']: 'x' * 100 for item in items})
    if len(server.canonical_json(largest).encode('utf-8')) > BATCH_LIMIT:
        raise server.Invalid('The complete deletion review exceeds 512 KiB. Review a smaller batch.')
    private_folder(path.parent, create=True)
    save_record(path, record)
    return record


def owned_attempt(record, item, request):
    check = request.get('identity_check')
    return (same_target(request, item) and request['attempt_id'] is not None and
            check is not None and check['id'] == record['checks'].get(item['id']) and
            check['expected'] == item['expected'])


def item_status(store, record, item):
    try:
        snapshot = store.request_snapshot(item['id'])
    except LookupError:
        return dict(item, execution_state='missing', disposition='missing', attempt_id=None,
                    started_at=None, completed_at=None,
                    receipt_url='', receipt_note='', blocker_reason='The saved request could not be found.',
                    next_move='none', eligible=False, uncertain=item['id'] in record['checks'])
    request = snapshot['action_request']
    own = owned_attempt(record, item, request)
    state = request['execution_state']
    pending = (request['can_prepare'] is True and snapshot.get('evidence_current') is True and
               snapshot.get('user_completed') is False and same_binding(request, item) and
               request['attempt_id'] is None)
    reason = request['blocker_reason']
    if own:
        disposition = state if state in ('verified', 'reopened') else 'uncertain'
        if disposition == 'uncertain' and not reason:
            reason = 'A durable attempt has no recorded result. Verify the exact source.'
    elif request['attempt_id'] is not None:
        disposition = 'outside_batch'
        reason = 'An attempt was started outside this batch. Check the existing request.'
    else:
        disposition = 'unsent'
        if record['state'] == 'cancelled':
            reason = 'The batch was cancelled before this request started.'
        elif not pending and not reason:
            reason = 'The request no longer matches a safe queued deletion in this batch.'
        elif request['identity_preflight']['status'] in ('mismatch', 'signed_out', 'unavailable', 'changed'):
            reason = request['identity_preflight']['reason']
    return dict(item, execution_state=state, disposition=disposition, attempt_id=request['attempt_id'] if own else None,
                started_at=request['started_at'] if own else None, completed_at=request['completed_at'] if own else None,
                receipt_url=request['receipt_url'] if own else '', receipt_note=request['receipt_note'] if own else '',
                blocker_reason=reason, next_move=request['next_move'],
                eligible=pending and record['state'] != 'cancelled', uncertain=disposition == 'uncertain')


def start(store, path, record, item, packet):
    if record['state'] != 'confirmed':
        raise server.Invalid('This batch has no active approval. The deletion was not started.')
    if any(packet[key] != item[key] for key in ('text', 'effect')):
        raise server.Invalid('The live text or deletion consequence changed. Review a new batch.')
    request = require_queued(store.request_snapshot(item['id']))
    require_binding(request, item)
    endpoint = '/api/action-requests/' + item['id']
    _, result = store.mutate('POST', endpoint + '/identity-check', packet['observation'])
    checked = result['action_request']
    require_binding(checked, item)
    if (checked['can_execute'] is not True or checked['confirmation_required'] is not False or
            checked['identity_preflight']['status'] != 'matched'):
        raise server.Invalid(checked['identity_preflight']['reason'])
    check_id = checked['identity_check']['id']

    # Record ownership before the SQLite start so a lost reply is recoverable.
    record['checks'][item['id']] = check_id
    save_record(path, record)
    _, started = store.mutate('POST', endpoint + '/start', {'identity_check_id': check_id})
    attempt_id = started['action_request']['attempt_id']
    fresh = store.request_snapshot(item['id'])
    last = fresh['action_request']
    guards = {key: fresh.get(key) for key in ('evidence_current', 'identity_current', 'edit_current', 'user_completed')}
    may_click = (attempt_id is not None and last['attempt_id'] == attempt_id and
                 last['status'] == 'pending' and last['execution_state'] == 'running' and
                 last['confirmation_required'] is False and same_binding(last, item) and
                 owned_attempt(record, item, last) and guards['evidence_current'] is True and
                 guards['identity_current'] is True and guards['edit_current'] is True and
                 guards['user_completed'] is False)
    return dict(id=item['id'], attempt_id=attempt_id, may_click=may_click, **guards)


def same_outcome(request, outcome):
    if request['execution_state'] != RESULT_STATES[outcome['outcome']]:
        return False
    keys = ['receipt_url', 'receipt_note'] if outcome['outcome'] in ('verified', 'reopened') else []
    if outcome['outcome'] != 'verified':
        keys.append('next_move')
        if request['blocker_reason'] != outcome['reason']:
            return False
    return all(request[key] == outcome[key] for key in keys)


def save_receipt(store, record, item, packet):
    attempt_id = server.identifier(packet['attempt_id'])
    outcome = {key: packet[key] for key in RECEIPT_FIELDS}
    outcome.update(id=item['id'], target_type='request', account_id=item['account_id'],
                   source_key=item['source_key'], evidence_fingerprint=item['evidence_fingerprint'],
                   reconcile=packet.get('reconcile', False))
    outcomes = server.validate_request_outcomes([outcome])
    if outcome['outcome'] in ('blocked', 'unknown') and (outcome['receipt_url'] or outcome['receipt_note']):
        raise server.Invalid('Use the reason field for a blocked or uncertain attempt.')
    with store.connect() as db:
        db.execute('BEGIN IMMEDIATE')
        target = server.action_request_record(store.get(db, 'action_requests', item['id']))
        if not owned_attempt(record, item, target) or target['attempt_id'] != attempt_id:
            raise server.Invalid('That attempt does not belong to this approved deletion batch.')
        if not same_outcome(target, outcome):
            if store.identity_preflight(db, target)['expected'] != item['expected'] and not outcome['reconcile']:
                raise server.Invalid('The saved account or boundary changed. Verify the result and use explicit reconciliation.')
            validated = store.validate_outcomes(db, outcomes)
            store.apply_outcomes(db, validated, server.now())
            store.log(db, 'Recorded a deletion batch outcome for an existing provider-action attempt.')
    return item_status(store, record, item)


def candidates(store, packet):
    after = server.identifier(packet['after']) if 'after' in packet else None
    with store.connect() as db:
        requests = store.readonly_records(db, 'action_requests', server.action_request_record, 'rowid DESC')
    queued = [request['id'] for request in requests if request['action'] == 'delete' and request['_confirmed'] and
              request['status'] == 'pending' and request['execution_state'] == 'queued' and request['attempt_id'] is None]
    if after is not None:
        if after not in queued:
            raise server.Invalid('The deletion candidate list changed. List it again from the beginning.')
        queued = queued[queued.index(after) + 1:]
    items = []
    for request_id in queued[:ITEM_LIMIT]:
        snapshot = store.request_snapshot(request_id)
        request = snapshot['action_request']
        account = request['identity_preflight']['expected']
        items.append({**{key: request[key] for key in (*TARGET_FIELDS, 'original_excerpt', 'blocker_reason')},
                      'platform': account['platform'], 'handle': account['handle'],
                      'eligible': (request['can_prepare'] is True and bool(request['original_excerpt'].strip()) and
                                   snapshot.get('evidence_current') is True and snapshot.get('user_completed') is False)})
    truncated = len(queued) > ITEM_LIMIT
    return {'items': items, 'truncated': truncated, 'next_after': queued[ITEM_LIMIT - 1] if truncated else None}


def dispatch(directory, packet):
    if type(packet) is not dict:
        raise server.Invalid('Expected one deletion batch operation as a JSON object.')
    op = server.choice(packet.get('op'), OP_FIELDS, 'deletion batch operation')
    require_fields(packet, *OP_FIELDS[op])
    if samples.has_sample_data(packet):
        raise server.Invalid('Sample records cannot be used in a deletion batch.')
    batch = server.identifier(packet['batch']) if 'batch' in packet else None
    # Refuse missing and incompatible stores in read-only mode. This helper is
    # for existing work in the matching app, so it never creates or upgrades a DB.
    store = server.Store(directory, read_only=True)
    with samples.real_workspace(directory):
        with store.connect() as db:
            if db.execute('PRAGMA user_version').fetchone()[0] != len(server.MIGRATIONS):
                raise server.Invalid('Open this database in the matching Resonance app before using deletion batches.')
        if op == 'candidates':
            return candidates(store, packet)
        path = private_folder(store.directory / 'deletion-batches') / ('batch-' + batch + '.json')
        if op == 'prepare':
            record = prepare(store, path, batch, packet['items'])
        else:
            record = read_record(path, batch)
            if op != 'status' and packet['digest'] != record['digest']:
                raise server.Invalid('Use the digest of this exact reviewed deletion batch.')
        result = {'batch': batch, 'digest': record['digest']}
        if op in ('start', 'receipt'):
            item_id = server.identifier(packet['id'])
            item = next((value for value in record['manifest']['items'] if value['id'] == item_id), None)
            if item is None:
                raise server.Invalid('This request was not reviewed in this batch. Review a new batch.')
            store = server.Store(store.directory)
            if op == 'start':
                result.update(start(store, path, record, item, packet))
            else:
                result['item'] = save_receipt(store, record, item, packet)
        else:
            if op == 'confirm':
                if record['state'] == 'cancelled':
                    raise server.Invalid('This approval was cancelled. Review a new batch.')
                if record['state'] == 'prepared':
                    for item in record['manifest']['items']:
                        require_binding(require_queued(store.request_snapshot(item['id'])), item)
                    record['state'] = 'confirmed'
                    save_record(path, record)
            elif op == 'cancel' and record['state'] != 'cancelled':
                record['state'] = 'cancelled'
                save_record(path, record)
            result['items'] = [item_status(store, record, item) for item in record['manifest']['items']]
        result['state'] = record['state']
        if op == 'save-summary':
            summary = path.with_suffix('.receipt.json')
            result['as_of'] = server.now()
            atomic_write(summary, server.canonical_json(result).encode('utf-8'))
            result['receipt_path'] = str(summary)
        return result
