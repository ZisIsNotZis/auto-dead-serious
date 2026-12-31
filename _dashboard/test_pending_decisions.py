import json
from pathlib import Path
import tempfile
import unittest
if __package__:
    from .pending_decisions import pending, PREFIX
else:
    from pending_decisions import pending, PREFIX

class BatchTest(unittest.TestCase):
    def test_batch(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            local = root / "_local"
            local.mkdir()
            def put(name,rows):
                (local/(name+'.jsonl')).write_text(''.join(json.dumps(r)+'\n' for r in rows))
            put('reports',[dict(project=p,phase='decision',task='确认范围？',status='stopped') for p in ['A','B','C']])
            def row(p,i,**kw):
                return dict(dict(project=p,id=str(i),context=PREFIX+'确认范围？',message='仅本机',status='local'),**kw)
            put('inbox',[row('A',1),row('A',1),row('A',2),row('B',3),row('C',4),
                         row('A',5,context=PREFIX+'旧问题'),row('B',6,status='unknown'),row('B',7,target='/root/owner')])
            (local/'leisure.json').write_text('["C"]')
            self.assertEqual([[r['id'] for r in p['answers']] for p in pending(root)],[['1','2'],['3']])
            put('replies',[dict(project='A',owner='root',reply_to='2',message='已转交')])
            self.assertEqual([p['project'] for p in pending(root)],['B'])
            put('reports',[dict(project='B',phase='ready',task='已接手')])
            self.assertFalse(pending(root))
