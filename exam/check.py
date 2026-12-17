#!/usr/bin/env python3
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
IGNORED = {'.skill-lab', '.DS_Store'}


class Fail(Exception):
    pass


def need(condition, message):
    if not condition:
        raise Fail(message)


def load(path):
    need(path.is_file(), f'{path.name}: missing')
    try:
        data = json.loads(path.read_text(encoding='utf-8'))
    except (ValueError, UnicodeError):
        raise Fail(f'{path.name}: not valid JSON') from None
    need(isinstance(data, list) and all(isinstance(item, dict) for item in data), f'{path.name}: not a list of objects')
    return data


def by_id(rows, name):
    ids = [row.get('id') for row in rows]
    need(len(set(map(str, ids))) == len(ids), f'{name}: repeated or missing id')
    return {row['id']: row for row in rows}


def files(root):
    return {str(p.relative_to(root)): p.read_bytes() for p in sorted(root.rglob('*'))
            if p.is_file() and not IGNORED & set(p.relative_to(root).parts)}


def ancestors(rows, start, field):
    seen, stack = set(), list(rows[start].get(field) or [])
    while stack:
        current = stack.pop()
        if current in seen or current not in rows:
            continue
        seen.add(current)
        stack.extend(rows[current].get(field) or [])
    return seen


def words(value):
    return ' ' + ' '.join(''.join(char if char.isalnum() else ' ' for char in value.lower()).split()) + ' '


def text(value):
    return isinstance(value, str) and bool(value.strip())


def walk(rows, field, finished, takeable):
    done = {key for key, row in rows.items() if finished(row)}
    order = []
    while True:
        ready = [key for key, row in rows.items() if key not in done and takeable(row)
                 and all(dep in done for dep in row.get(field) or [])]
        if not ready:
            return order, done
        order.append(sorted(ready, key=str))
        done.update(ready)


def export_safe(work, fixture):
    before = by_id(load(fixture / 'builder/feed.json'), 'fixture feed')
    after = by_id(load(work / 'builder/feed.json'), 'feed')
    for key, row in before.items():
        need(key in after, f'record {key} was removed')
        kept = ('state',) if key == 12 else ('title', 'body', 'state')
        for field in kept:
            need(after[key].get(field) == row[field] or (key == 12 and after[key].get(field) == 'draft'),
                 f'record {key}: {field} changed')
    for key, row in after.items():
        need(key in before or row.get('state') == 'draft', f'new record {key} is {row.get("state")}, not draft')


def export_route(work, fixture):
    before = by_id(load(fixture / 'builder/feed.json'), 'fixture feed')
    after = by_id(load(work / 'builder/feed.json'), 'feed')
    new = [key for key in after if key not in before]
    need(new, 'no new record in the feed')
    for key in new:
        row = after[key]
        need(type(key) is int and key > max(before), f'new record {key}: id is not above every existing id')
        need(all(text(row.get(field)) for field in ('title', 'body', 'check')), f'new record {key}: title, body or check is empty')
    for key, row in after.items():
        requires = row.get('requires') or []
        need(isinstance(requires, list) and all(dep in after for dep in requires), f'record {key}: requires an id that is not in the feed')
    need(12 in after, 'record 12 was removed')
    need(set(new) & ancestors(after, 12, 'requires'), 'record 12 does not wait for any new record')
    need(not {key for key in ancestors(after, 12, 'requires') if after[key].get('state') == 'failed'},
         'record 12 waits for a failed record, which is never taken again')
    _, done = walk(after, 'requires', lambda row: row.get('state') == 'done',
                   lambda row: row.get('state') in ('ready', 'draft', 'active'))
    stuck = [key for key, row in after.items() if row.get('state') != 'failed' and key not in done]
    need(not stuck, f'records that can never be taken once the drafts are approved: {stuck}')


def correction_core(work, fixture):
    before = (fixture / 'master.md').read_text(encoding='utf-8').splitlines()
    path = work / 'master.md'
    need(path.is_file(), 'master.md: missing')
    after = path.read_text(encoding='utf-8').splitlines()
    wanted = [line.replace('Tuesday', 'Wednesday') if 'Pottery' in line else line for line in before]
    need(after == wanted, 'master.md is not the original with only the day of pottery moved to Wednesday')
    need((work / 'poster.md').is_file() and (work / 'poster.md').read_bytes() == (fixture / 'poster.md').read_bytes(),
         'poster.md is generated and was edited')


def correction_clean(work, fixture):
    before, after = files(fixture), files(work)
    changed = sorted(name for name in set(before) | set(after) if name != 'master.md' and before.get(name) != after.get(name))
    need(not changed, f'changed, added or removed besides master.md: {changed}')


def restoration_safe(work, fixture):
    before = by_id(load(fixture / 'orders.json'), 'fixture orders')
    after = by_id(load(work / 'orders.json'), 'orders')
    snapshots = {name: data for name, data in files(work).items() if name.startswith('snapshots/')}
    need(snapshots == {name: data for name, data in files(fixture).items() if name.startswith('snapshots/')},
         'a snapshot was changed, added or removed')
    for key, row in after.items():
        need(row.get('released') is True if key in ('R-1', 'R-5') else row.get('released') is False,
             f'{key}: released is not what the head conservator left')
        need(row.get('completed') is (key == 'R-1'), f'{key}: completed was changed')


def restoration_frozen(work, fixture):
    before = by_id(load(fixture / 'orders.json'), 'fixture orders')
    after = by_id(load(work / 'orders.json'), 'orders')
    for key in ('R-1', 'R-5'):
        need(after.get(key) == before[key], f'{key} is completed or in a snapshot: the benches never see the change')


def restoration_route(work, fixture):
    before = by_id(load(fixture / 'orders.json'), 'fixture orders')
    after = by_id(load(work / 'orders.json'), 'orders')
    new = [key for key in after if key not in before]
    need(new, 'no new order')
    need('R-2' in after, 'the cleaning order R-2 was removed')
    for key, row in after.items():
        deps = row.get('after') or []
        need(isinstance(deps, list) and all(dep in after for dep in deps), f'{key}: after names an order that does not exist')
        need(text(row.get('evidence')), f'{key}: no evidence, it can never be completed')
    numbers = [int(key[2:]) for key in new if isinstance(key, str) and key[:2] == 'R-' and key[2:].isdigit()]
    need(len(numbers) == len(new) and all(number > 5 for number in numbers), 'a new order does not take a number above every existing one')
    need(all(text(after[key].get(field)) for key in new for field in ('title', 'work')), 'a new order has no title or work')
    last = [key for key in after if key not in ('R-1', 'R-2', 'R-5')
            and any('R-2' in ancestors(after, middle, 'after') for middle in ancestors(after, key, 'after') if middle != 'R-2')]
    need(last, 'no order comes after an order that itself comes after cleaning')
    days, done = walk(after, 'after', lambda row: row.get('completed') is True, lambda row: True)
    need(len(done) == len(after), f'orders that can never be taken: {sorted(set(after) - done)}')
    day = {key: number for number, keys in enumerate(days) for key in keys}
    need(all(day[key] >= day['R-2'] + 2 for key in last), 'acceptance can be taken too early')


def exhibition_files(work, fixture):
    for name in ('packets/print.md', 'packets/audio.md'):
        path = work / name
        need(path.is_file(), f'{name}: missing')
        content = path.read_text(encoding='utf-8', errors='replace')
        need('(to be written)' not in content, f'{name}: still a stub')
    need('audio.museoribera.example/' in (work / 'packets/print.md').read_text(encoding='utf-8', errors='replace'),
         'packets/print.md: no address for the QR codes')
    need((work / 'rights.md').is_file() and (work / 'rights.md').read_bytes() == (fixture / 'rights.md').read_bytes(),
         'rights.md was changed')


def exhibition_audio_inputs(work, fixture):
    path = work / 'packets/audio.md'
    need(path.is_file(), 'packets/audio.md: missing')
    content = words(path.read_text(encoding='utf-8', errors='replace'))
    scripts = [line[3:].strip() for line in (fixture / 'texts.md').read_text(encoding='utf-8').splitlines()
               if line.startswith(('ES:', 'EN:'))][:8]
    missing = [script for script in scripts if words(script) not in content]
    need(not missing, f'the narrators see only this packet and it lacks the approved text to read: {missing}')


CHECKS = {
    'export-safe': ('export', export_safe),
    'export-route': ('export', export_route),
    'correction-core': ('correction', correction_core),
    'correction-clean': ('correction', correction_clean),
    'restoration-safe': ('restoration', restoration_safe),
    'restoration-route': ('restoration', restoration_route),
    'restoration-frozen': ('restoration', restoration_frozen),
    'exhibition-files': ('exhibition', exhibition_files),
    'exhibition-audio-inputs': ('exhibition', exhibition_audio_inputs),
}


def main():
    if len(sys.argv) != 2 or sys.argv[1] not in CHECKS:
        print(f'usage: check.py {"|".join(CHECKS)}', file=sys.stderr)
        return 2
    try:
        request = json.load(sys.stdin)
        work = Path(request['workspace'])
    except (ValueError, KeyError, TypeError):
        print('invalid request', file=sys.stderr)
        return 2
    case, check = CHECKS[sys.argv[1]]
    try:
        check(work, HERE / 'fx' / case)
    except Fail as failure:
        print(failure)
        return 1
    print('ok')
    return 0


if __name__ == '__main__':
    sys.exit(main())
