"""Transport review exercises with only local fake GitHub events."""
import unittest
from unittest.mock import patch
import test_website_channel as base
import website_channel as channel
import website_manifest as manifest
import website_transition as t
import github_owner_preview as owner
from website_library import encode, parse, sha


class Transport(unittest.TestCase):
    def setUp(self):
        c = self.c = base.ChannelTest()
        self.addCleanup(c.doCleanups)
        c.setUp()
        prior = c.current.read_bytes()
        c.backup.write_bytes(prior)
        c.before = dict(c.before, changedFiles=['old.json'], files={'old.json': 'a'*64},
                        sections={'dtc': {'P0123': {'id': 'P0123', 'en': 'Test'}}})
        c.current.write_bytes(base.envelope(c.before))
        c.git('add', 'current.json', 'previous.json')
        c.git('commit', '-qm', 'second snapshot')
        c.tip = c.git('rev-parse', 'HEAD').decode().strip()
        c.after = dict(c.before, revision=c.head, changedFiles=[])
        c.candidate.write_bytes(base.envelope(dict(c.after, revision=c.revision)))
        c.paths = [dict(filename=p, status='added' if p in t.ADDED else 'modified')
                   for p in sorted(t.MODIFIED | t.ADDED)]
        c.pr['changed_files'] = len(c.paths)
        self.names = ''.join(f['filename'] + chr(0) for f in c.paths)
        owner.git.side_effect = lambda cmd, *args: (self.names.encode() if cmd == 'diff'
                                                   else c.source(cmd, *args))
        c.start(patch.object(channel, 'ACTIVE_POLICY', 'verified-data-auto'))
        c.start(patch.multiple(t, BASE=c.base, CHANNEL=c.tip, LIVE=sha(encode(c.before)),
                               ENVELOPE=manifest.digest(c.current.read_bytes()), BACKUP=manifest.digest(prior),
                               INDEX=sha(encode(manifest.split(c.before, lambda *_: None)))))
        facts = owner.binding(c.pr, c.permission, c.revision, c.tip, c.paths,
                              c.after, c.before, c.check, transition=True)
        c.comment['body'] = '/dtc-publish ' + sha(encode(facts))

    def test_exact_transition_and_historical_rollback(self):
        c = self.c
        original, prior = c.current.read_bytes(), c.backup.read_bytes()
        receipt = c.prepare('segment')
        self.assertEqual(receipt['approval']['comment'], c.comment['id'])
        self.assertEqual(c.current.read_bytes(), original)
        self.assertEqual(c.backup.read_bytes(), prior)
        self.assertEqual(manifest.materialize(c.work, (c.work/'manifest.json').read_bytes()), original)
        c.denied('segment')
        c.rollback_event()
        c.prepare('rollback')
        self.assertEqual((c.current.read_bytes(), c.backup.read_bytes()), (prior, original))
        self.assertEqual(manifest.materialize(c.work, (c.work/'manifest.json').read_bytes()), prior)

    def test_no_standing_or_stale_decision(self):
        c = self.c
        with self.assertRaises(ValueError):
            owner.preview(31, standing=True, transition=True)
        c.comments = []
        c.denied('segment')
        c.comments = [dict(c.comment, body='/dtc-publish ' + '0'*64)]
        c.denied('segment')
        c.comments = [dict(c.comment, updated_at=c.time(-12))]
        c.denied('segment')
        c.comments = [dict(c.comment, created_at=c.time(-900), updated_at=c.time(-900))]
        c.denied('segment')

    def test_review_and_identity(self):
        c = self.c
        c.reviews = [dict(id=1, user=c.user, state='CHANGES_REQUESTED')]
        c.denied('segment')
        c.reviews = []
        c.permission['permission'] = 'write'
        c.denied('segment')
        c.permission['permission'] = 'admin'
        c.check['attempt'] = 2
        c.denied('segment')
        c.check['attempt'] = 1
        c.parents = c.head + ' ' + c.base
        c.denied('segment')

    def test_no_extra_files_or_inventory_edits(self):
        c = self.c
        c.paths[0]['filename'] = 'website-library/sections/dtc/foo.json'
        c.denied('segment')
        c.paths[0]['filename'] = self.names.split(chr(0))[0]
        c.after['sections'] = {'dtc': {}}
        c.candidate.write_bytes(base.envelope(dict(c.after, revision=c.revision)))
        c.denied('segment')

    def test_stale_channel_or_backup(self):
        c = self.c
        with patch.object(t, 'CHANNEL', '7'*40):
            c.denied('segment')
        with patch.object(t, 'BACKUP', '8'*64):
            c.denied('segment')
        with patch.object(t, 'INDEX', '9'*64):
            c.denied('segment')

    def test_reuse_and_collision(self):
        c = self.c
        raw = c.current.read_bytes()
        index, changed = manifest.distribute(c.work, raw)
        self.assertTrue(changed)
        self.assertEqual(manifest.distribute(c.work, raw), (index, []))
        p = c.work / changed[-1]
        p.write_bytes(b'broken')
        with self.assertRaises(ValueError):
            manifest.distribute(c.work, raw)
        with self.assertRaises(ValueError):
            manifest.materialize(c.work, index)

    def test_limits(self):
        self.assertLessEqual(manifest.publication_limit(), manifest.TOTAL)
        for n in (False, 0, 134217729):
            with patch('pathlib.Path.read_text', return_value=encode(dict(publication_bytes=n))):
                with self.assertRaises(ValueError):
                    manifest.publication_limit()
