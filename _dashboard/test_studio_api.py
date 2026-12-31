"""Synthetic coverage for the Studio portfolio and revision API."""
import http.client, json, tempfile, threading, unittest, time
from unittest.mock import patch
from pathlib import Path
import server
import studio_api

class StudioApiTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.root=Path(self.tmp.name)
        (self.root/'PROJECTS.md').write_text('# Active\n| Repo | Version | Result | Gap |\n|---|---|---|---|\n| [demo](https://example.test/demo) | v1 | useful | next |\n')
        (self.root/'_local').mkdir(); self.http=server.DashboardHTTPServer(('127.0.0.1',0),self.root,Path(self.tmp.name))
        self.thread=threading.Thread(target=self.http.serve_forever,daemon=True); self.thread.start(); self.port=self.http.server_address[1]
    def tearDown(self):
        self.http.shutdown(); self.http.server_close(); self.thread.join(2); self.tmp.cleanup()
    def get(self,path):
        c=http.client.HTTPConnection('127.0.0.1',self.port,timeout=5); c.request('GET',path,headers={'Host':f'127.0.0.1:{self.port}'})
        r=c.getresponse(); data=r.read(); c.close(); return r.status,data
    def test_portfolio_is_light_and_project_is_full(self):
        status,body=self.get('/portfolio'); self.assertEqual(status,200); result=json.loads(body)
        self.assertIn('revision',result); self.assertEqual(result['projects'][0]['name'],'demo')
        self.assertEqual(result['projects'][0]['activity'],{'status':'unknown'})
        self.assertNotIn('comments',result['projects'][0]); self.assertNotIn('tree',result['projects'][0].get('activity',{}))
        status,body=self.get('/project?name=demo'); self.assertEqual(status,200); project=json.loads(body)['project']
        self.assertEqual(project['name'],'demo'); self.assertIn('activity',project); self.assertIn('comments',project)
        self.assertEqual(self.get('/project?name=CompPrivate')[0],400)

    def test_portfolio_keeps_origin_and_disposition_fields(self):
        result=studio_api.portfolio([{"name":"demo","stageLabel":"待调查","originLabel":"上游派生",
            "upstream":"base","successor":"next","dispositionReason":"check","dispositionSource":"evidence"}],"rev")
        row=result["projects"][0]
        self.assertEqual((row["stageLabel"],row["originLabel"],row["upstream"]),("待调查","上游派生","base"))
        self.assertEqual((row["successor"],row["dispositionReason"],row["dispositionSource"]),("next","check","evidence"))
    def test_feedback_context_is_saved_and_secret_rejected(self):
        body=json.dumps({"project":"demo","message":"目标请改为先完成首个结果","context":"artifact: demo-output, node: finding-1"}).encode()
        headers={"Host":f"127.0.0.1:{self.port}","Origin":f"http://127.0.0.1:{self.port}","Content-Type":"application/json","Content-Length":str(len(body))}
        c=http.client.HTTPConnection('127.0.0.1',self.port,timeout=5); c.request('POST','/feedback',body,headers); r=c.getresponse(); self.assertEqual(r.status,201); r.read(); c.close()
        row=json.loads((self.root/'_local'/'inbox.jsonl').read_text().splitlines()[0])
        self.assertEqual(row['context'],'artifact: demo-output, node: finding-1')
        comment=json.loads(self.get('/project?name=demo')[1])['project']['comments'][0]
        self.assertEqual(comment['context'],row['context'])
        secret=json.dumps({"project":"demo","message":"please","context":"Authorization: Bearer abcdefghijklmnopqrstuvwxyz"}).encode()
        headers['Content-Length']=str(len(secret)); c=http.client.HTTPConnection('127.0.0.1',self.port,timeout=5); c.request('POST','/feedback',secret,headers); r=c.getresponse(); self.assertEqual(r.status,400); r.read(); c.close()
    def test_busy_turn_does_not_starve_monitored_snapshot(self):
        cache = studio_api.SnapshotCache()
        cache.monitoring = True
        def load():
            (self.root / "PROJECTS.md").write_text("changed during load")
            return {"projects": [{"name": "demo"}]}
        payload, stamp = cache.get(self.root, load)
        self.assertEqual(payload["projects"][0]["name"], "demo")
        self.assertNotEqual(stamp, studio_api.revision(self.root))

    def test_snapshot_cache_and_revision_change(self):
        cache=studio_api.SnapshotCache(); calls=[]
        def load(): calls.append(1); return {'projects':[]}
        cache.get(self.root,load,fresh=True); cache.get(self.root,load,fresh=True); self.assertEqual(len(calls),1)
        p=self.root/'_local'/'map.json'; p.write_text('{}')
        cache.get(self.root,load,fresh=True); self.assertEqual(len(calls),2)
    def test_project_agent_changes_invalidate_revision_and_comparison_is_portfolio_field(self):
        (self.root/'_local'/'projects').mkdir()
        agent=self.root/'_local'/'projects'/'demo'/'AGENTS.md'; agent.parent.mkdir(); agent.write_text('目标：first')
        first=studio_api.revision(self.root)
        agent.write_text('目标：second, changed')
        studio_api._PROJECT_CACHE.clear()
        self.assertNotEqual(first,studio_api.revision(self.root))
        result=studio_api.portfolio([{'name':'demo','comparison':'public baseline'}],'rev')
        self.assertEqual(result['projects'][0]['comparison'],'public baseline')
    def test_cache_serves_published_snapshot_while_refresh_runs(self):
        cache=studio_api.SnapshotCache(); ready=threading.Event(); count=[]
        def load():
            count.append(len(count)+1)
            if len(count) > 1: ready.wait(1)
            return {"projects": [{"version": len(count)}]}
        cache.get(self.root,load,fresh=True)
        first,_=cache.get(self.root,load); self.assertEqual(first["projects"][0]["version"],1)
        (self.root/"_local"/"map.json").write_text("{}")
        old,_=cache.get(self.root,load); self.assertEqual(old["projects"][0]["version"],1)
        ready.set()
        for _ in range(100):
            new,_=cache.get(self.root,load)
            if new["projects"][0]["version"] == 2: break
            time.sleep(.01)
        self.assertEqual(new["projects"][0]["version"],2)
    def test_monitor_refreshes_without_blocking_cache_reads(self):
        cache=studio_api.SnapshotCache(); n=[]
        def load():
            n.append(len(n)+1)
            return {"projects": [{"version": len(n)}]}
        cache.warm(self.root,load); cache.start_monitor(self.root,load,interval=.01)
        try:
            cache.get(self.root,load,fresh=True)
            old,_=cache.get(self.root,load)
            (self.root/"_local"/"map.json").write_text("{}")
            t=time.monotonic(); cached,_=cache.get(self.root,load)
            self.assertLess(time.monotonic()-t,.05)
            self.assertEqual(cached,old)
            for _ in range(100):
                new,_=cache.get(self.root,load)
                if new != old: break
                time.sleep(.01)
            self.assertNotEqual(new,old)
        finally:
            cache.stop_monitor()
    def test_monitor_recovers_from_directory_and_refresh_errors_when_reopening(self):
        cache=self.http._snapshot
        path=self.root/'_local'/'reports.jsonl'
        done=dict(project="demo", phase="done", status="stopped", task="finished",
                  outcome="answer", evidence="receipt", limits="scope")
        path.write_text(json.dumps(done)+"\n")
        def load(): return server.build_payload(self.root)
        self.assertEqual(cache.get(self.root, load)[0]["projects"][0]["lifecycle"], "done")
        real=studio_api.revision
        calls=[]
        def interrupted(root):
            calls.append(None)
            if len(calls) in (1,3,4,5): raise OSError(12, "Cannot allocate memory")
            return real(root)
        with path.open("a") as out:
            out.write(json.dumps(dict(project="demo",phase="ready",status="running",task="reopened"))+"\n")
        with patch.object(studio_api,"revision",interrupted), self.assertLogs(level="WARNING"):
            cache.start_monitor(self.root,load,interval=.01)
            try:
                for _ in range(150):
                    row=json.loads(self.get('/portfolio')[1])["projects"][0]
                    if row["lifecycle"]!="done": break
                    time.sleep(.01)
                self.assertEqual(row["lifecycle"], "unfinished")
                self.assertNotEqual(row.get("resultSource"), "outcome")
                self.assertGreater(len(calls),5)
            finally: cache.stop_monitor()
    def test_event_stream_sends_current_revision_after_stale_resume(self):
        class Output:
            def __init__(self): self.chunks=[]
            def write(self,data):
                if self.chunks: raise BrokenPipeError()
                self.chunks.append(data)
            def flush(self): pass
        class Handler:
            def __init__(self): self.wfile=Output(); self.headers_out=[]; self.status=None
            def send_response(self,status): self.status=status
            def send_header(self,key,value): self.headers_out.append((key,value))
            def end_headers(self): pass
        handler=Handler()
        with patch.object(studio_api.time,"sleep",lambda _seconds: None):
            cache=studio_api.SnapshotCache()
            studio_api.stream_events(handler,self.root,"obsolete-revision",cache,lambda:{"projects":[]})
        self.assertEqual(handler.status,200)
        event=handler.wfile.chunks[0].decode()
        self.assertIn("event: revision",event); self.assertIn(studio_api.revision(self.root),event)
        self.assertIn(("Content-Type","text/event-stream; charset=utf-8"),handler.headers_out)
    def test_static_allowlist_serves_studio_assets_and_rejects_rail(self):
        folder=self.root/'_dashboard'; folder.mkdir()
        names=("studio.js","studio.css","home.js","home.css","detail.js","detail.css","research.js","research.css","feedback.js","feedback.css","review.js","matrix.js")
        for name in names: (folder/name).write_text("/* synthetic */")
        for name in names:
            status,body=self.get('/'+name); self.assertEqual(status,200,name); self.assertEqual(body,b"/* synthetic */")
        self.assertEqual(self.get('/rail.js')[0],404)
        self.assertEqual(self.get('/activity.py')[0],404)
    def test_art_route_rejects_traversal_and_active_formats(self):
        self.assertEqual(self.get('/art/../PROJECTS.md')[0],404)
        self.assertEqual(self.get('/art/a.svg')[0],404)
        self.assertEqual(self.get('/studio-art/a.svg')[0],404)
        self.assertEqual(self.get('/art/nope.png')[0],404)
        art=self.root/'_local'/'studio'/'art'; art.mkdir(parents=True); (art/'ok.png').write_bytes(b'png-synthetic')
        status,data=self.get('/studio-art/ok.png'); self.assertEqual((status,data),(200,b'png-synthetic'))
