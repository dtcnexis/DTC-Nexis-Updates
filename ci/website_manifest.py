"""Lossless transport for P6-approved canonical website snapshots."""
import re
from hashlib import sha256
from website_library import encode, parse, require, sha

PART = 2 ** 21
TOTAL = 128 * 2 ** 20
INDEX = 512 * 1024


def publication_limit():
    # Only a reviewed source change can adjust admission. Restore keeps the protocol ceiling.
    from pathlib import Path
    config = parse(Path(__file__).with_name('website_capacity.json').read_text(encoding='utf8'))
    require(set(config) == {'publication_bytes'}, 'capacity keys')
    n = config['publication_bytes']
    require(type(n) is int and 0 < n <= 134214319 and n <= TOTAL, 'unverified capacity')
    return n


def digest(b):
    return sha256(b).hexdigest()


def filename(h):
    require(re.fullmatch('[a-f0-9]{64}', h), 'object hash')
    return 'parts/' + h + '.json'


def split(snapshot, put):
    """Stable boundaries keyed by record ID. A hard cut also bounds skewed keys."""
    head = {k: v for k, v in snapshot.items() if k != 'sections'}
    sections = []
    total = 0

    def emit(obj):
        nonlocal total
        b = encode(obj).encode()
        total += len(b)
        require(len(b) <= PART and total <= TOTAL, 'object or release budget')
        h = digest(b)
        put(filename(h), b)
        return dict(hash=h, size=len(b), count=len(obj))

    metadata = emit(head)
    for name, rows in sorted(snapshot['sections'].items()):
        parts, batch, size = [], {}, 2
        for key, row in sorted(rows.items()):
            require(row['id'] == key, 'wrong id')
            length = len(encode({key: row}).encode()) - 2
            if batch and (size + length + 1 > PART or
                          (size >= PART // 4 and int(sha(key)[:4], 16) % 512 == 0)):
                parts.append(emit(batch))
                batch, size = {}, 2
            size += length + bool(batch)
            batch[key] = row
        if batch:
            parts.append(emit(batch))
        sections.append(dict(name=name, count=len(rows), parts=parts))
    payload = encode(snapshot)
    require(sum(len(s["parts"]) for s in sections) < 2048 and
            sum(s["count"] for s in sections) <= 250000, 'receiver capacity')
    manifest = dict(format=2, revision=snapshot['revision'], metadata=metadata,
                    count=sum(s['count'] for s in sections), sections=sections,
                    sha256=sha(payload), size=len(payload.encode()))
    require(manifest['size'] <= TOTAL and len(encode(manifest).encode()) <= INDEX, 'manifest budget')
    return manifest


def restore(index, read):
    """P6 always compares the complete original payload, even for large releases."""
    if index.get('format') != 2:
        return index
    require(len(encode(index).encode()) <= INDEX, 'manifest budget')
    require(type(index['count']) is int and 0 <= index['count'] <= 250000 and
            type(index['size']) is int and 0 < index['size'] <= TOTAL, 'release limits')
    remaining = TOTAL
    seen = set()

    def load(ref):
        nonlocal remaining
        require(ref['hash'] not in seen and len(seen) < 2048 and
                type(ref['count']) is int and type(ref['size']) is int, 'reference')
        seen.add(ref['hash'])
        require(0 < ref['size'] <= min(PART, remaining), 'part budget')
        remaining -= ref['size']
        raw = read(filename(ref['hash']))
        require(len(raw) == ref['size'] and digest(raw) == ref['hash'], 'part digest')
        obj = parse(raw.decode())
        require(isinstance(obj, dict) and len(obj) == ref['count'], 'part count')
        return obj

    data = load(index['metadata'])
    require('sections' not in data and data['revision'] == index['revision'], 'metadata')
    data['sections'] = {}
    count = 0
    last = ''
    for s in index['sections']:
        require(re.fullmatch('[a-z][a-z0-9-]{0,63}', s['name']) and s['name'] > last
                and type(s['count']) is int, 'section order')
        last = s['name']
        require(s['name'] not in data['sections'], 'duplicate section')
        rows = {}
        for ref in s['parts']:
            group = load(ref)
            require(group and rows.keys().isdisjoint(group), 'duplicate row')
            require(all(row['id'] == key for key, row in group.items()), 'wrong record id')
            rows.update(group)
        require(len(rows) == s['count'], 'section count')
        data['sections'][s['name']] = rows
        count += len(rows)
    text = encode(data)
    require(count == index['count'] and len(text.encode()) == index['size']
            and sha(text) == index['sha256'], 'root digest')
    return dict(payload=text, sha256=index['sha256'])


def materialize(root, raw):
    def local(name):
        p = root / name
        require(not (root / 'parts').is_symlink() and not p.is_symlink() and
                p.is_file() and p.stat().st_size <= PART, 'invalid object')
        return p.read_bytes()
    return encode(restore(parse(raw.decode()), local)).encode()


def distribute(root, raw):
    envelope = parse(raw.decode())
    require(sha(envelope['payload']) == envelope['sha256'], 'unverified envelope')
    require(not (root / 'parts').is_symlink(), 'linked object directory')
    (root / 'parts').mkdir(exist_ok=True)
    paths = []

    def store(name, b):
        path = root / name
        require(not path.is_symlink(), 'linked object')
        if not path.exists():
            path.write_bytes(b)
            paths.append(name)
        require(path.read_bytes() == b, 'object collision')

    index = encode(split(parse(envelope['payload']), store)).encode()
    require(materialize(root, index) == raw, 'P6 payload changed during packaging')
    return index, paths
