"""One-time lossless P6 transport enrollment. No standing consent."""
from website_library import encode, require, sha
from website_manifest import digest, split

BASE = '402b64823368c927f54a1cbb3f56cd08c5632512'
CHANNEL = '59ff975f210cc572107a934bf52f358f94d2b779'
LIVE = 'e4d1a4740cd2d2fae3a118a59899746ccc8e40085f597b89d7652f9f6c9ef2f7'
ENVELOPE = '590c1fd411f351553008b856b8ee9cc88e097ddca046642ae40ec506dd9c5780'
BACKUP = 'f03bc547409901b319c59d0919a125f3b2bd032ef1846f2c34abb94efa9205b7'
INDEX = '60a051fda223a6dbc6d883c4ac0959d88af6ea4e9ccd2bb9798badad75d39639'
MODIFIED = {'.github/workflows/website-library.yml', 'ci/github_owner_preview.py',
            'ci/test_website_channel.py', 'ci/website_cards.mjs', 'ci/website_channel.py',
            'ci/website_library.py'}
ADDED = {'ci/website_manifest.py', 'ci/test_website_manifest.py', 'ci/website_transition.py',
         'ci/test_website_transition.py', 'ci/website_capacity.json'}


def bind(base, channel, paths, candidate, previous):
    require((base, channel) == (BASE, CHANNEL), 'stale transition')
    require(len(paths) == len(MODIFIED | ADDED) and
            {f['filename'] for f in paths if f['status'] == 'added'} == ADDED and
            {f['filename'] for f in paths if f['status'] == 'modified'} == MODIFIED,
            'transition files only')
    require(previous['revision'] == BASE and sha(encode(previous)) == LIVE and
            candidate['changedFiles'] == [] and set(previous) == set(candidate) and
            all(encode(candidate[k]) == encode(previous[k]) for k in previous
                if k not in ('publishedAt', 'revision', 'changedFiles')), 'not the exact inventory')
    index = split(previous, lambda *_: None)
    require(sha(encode(index)) == INDEX, 'different transport')
    return dict(operation='segment-existing', envelope=ENVELOPE, priorEnvelope=BACKUP,
                manifest=INDEX, payload=LIVE)


def check_source(root, git, current, previous):
    require(git(root, 'rev-parse', 'HEAD').decode().strip() == CHANNEL and
            digest(current) == ENVELOPE and digest(previous) == BACKUP and
            git(root, 'show', 'HEAD:current.json') == current and
            git(root, 'show', 'HEAD:previous.json') == previous ==
            git(root, 'show', 'HEAD^:current.json'), 'unverified channel ancestry')


def rollback_parent(root, git, target):
    # The unique metadata-only commit is transparent to the data history.
    if target == git(root, 'show', 'HEAD^:current.json'):
        return
    require(git(root, 'show', '-s', '--format=%P', 'HEAD').decode().strip() == CHANNEL
            and digest(git(root, 'show', 'HEAD:manifest.json')) == INDEX
            and git(root, 'show', 'HEAD:current.json') == git(root, 'show', 'HEAD^:current.json')
            and digest(target) == BACKUP and target == git(root, 'show', 'HEAD:previous.json')
            == git(root, 'show', 'HEAD^:previous.json') == git(root, 'show', 'HEAD^^:current.json'),
            'unexpected rollback target')
