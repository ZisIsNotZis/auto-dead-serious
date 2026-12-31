"""Offline data and receipt identity in a relocated sibling layout."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import handoff
import server


class TransferTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        base = Path(tmp.name)
        self.root = base / 'auto-dead-serious'
        self.repo = base / 'renamed'
        self.repo.mkdir()
        self.receipts = base / 'receipts'
        self.receipts.mkdir()
        self.patch = patch.object(handoff, 'TRANSFER', self.receipts)
        self.patch.start()
        self.addCleanup(self.patch.stop)
        local = self.root / '_local'
        local.mkdir(parents=True)
        (self.root/'PROJECTS.md').write_text('| Project | Version |\n|---|---|\n| [renamed](https://github.com/example/renamed) | x |\n')
        (local/'map.json').write_text(json.dumps({'demo': {'path':'/old/folder', 'goal':'old'}}))
        (local/'studio-archive.json').write_text(json.dumps({'demo': {'goal':'saved'}}))
        (local/'reports.jsonl').write_text(json.dumps(dict(project='demo',phase='ready',status='running',task='start')))
        self.record = dict(name='demo',repo='renamed',commit='f'*40,visibility='private',
                           path='/old/folder',url='https://github.com/example/renamed',notes='PRIVATE NOTE')

    def row(self):
        (self.receipts/'demo.json').write_text(json.dumps(self.record))
        row, = server.build_payload(self.root)['projects']
        self.assertNotIn('PRIVATE NOTE',str(row))
        self.assertNotIn('/old/folder',str(row))
        self.assertEqual(row['stageLabel'],'未完成')
        self.assertNotIn('feedbackVersion',row)
        self.assertFalse(row['running'])
        return row

    def test_sibling_and_removed_workspace(self):
        (self.repo/'AGENTS.md').write_text('**目标** 直接核对交接结果。')
        (self.repo/'HANDOFF.md').write_text('private')
        row = self.row()
        self.assertIn('直接核对',row['goal'])
        self.assertEqual(row['handoff']['document'],'HANDOFF.md')
        self.assertNotIn('url',row['handoff'])
        self.repo.rename(self.repo.with_name('offline'))
        row = self.row()
        self.assertEqual(row['goal'],'saved')
        self.assertNotIn('available',row['handoff'])
        self.record['visibility']='public'
        self.assertEqual(self.row()['handoff']['url'],self.record['url'])

    def test_document_link_stays_in_project(self):
        target = self.repo / 'current.md'
        target.write_text('local')
        doc = self.repo / 'HANDOFF.md'
        doc.symlink_to(target)
        self.assertEqual(self.row()['handoff']['document'], 'HANDOFF.md')
        doc.unlink()
        doc.symlink_to(self.receipts / 'demo.json')
        self.assertNotIn('document', self.row()['handoff'])

    def test_reject_unsafe_or_mismatched_receipts(self):
        for repo in ['../outside','compExample','.',None]:
            self.record['repo']=repo
            self.assertFalse(self.row()['handoff'])
        self.record.update(repo='renamed',name='other')
        self.assertFalse(self.row()['handoff'])
        self.record.update(name='demo',repo='alias')
        self.repo.with_name('alias').symlink_to(self.repo)
        self.assertNotIn('available',self.row()['handoff'])


class LocalOnly(unittest.TestCase):
    def test_transport_is_closed_including_legacy_scripts(self):
        import bridge, delivery
        self.assertFalse(bridge.online(None, None))
        self.assertFalse(bridge.dispatch(None, None, None))
        with self.assertRaises(ConnectionError):
            delivery._connect()
