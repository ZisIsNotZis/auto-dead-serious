"""Synthetic, standard-library tests for the dashboard backend."""
import http.client
import hashlib
import json
import os
import socket
import tempfile
import threading
import unittest
from unittest import mock
from pathlib import Path

import server


class ParserTests(unittest.TestCase):
    def test_tables_links_aliases_and_excluded_project(self):
        md = """# Active
| Repo | Pin | Result | Gap |
|---|---|---|---|
| [demo_repo](https://example.test/demo_repo) (`demoAlias`) | [abc](https://example.test/abc) | **works** [proof](https://example.test/proof) | `next step` |
| [CompSecret](https://example.test/private) | x | must not appear | private |
## Archive
| Repo | Version | Result | Gap |
|---|---|---|---|
| [old](https://example.test/old) | — | kept | — |
"""
        items = server.parse_projects(md)
        self.assertEqual([x["name"] for x in items], ["demo_repo", "old"])
        self.assertEqual(items[0]["aliases"], ["demoAlias"])
        self.assertEqual(items[0]["result"], "works proof")
        self.assertIn({"title": "proof", "url": "https://example.test/proof"}, items[0]["links"])
        self.assertEqual(items[1]["section"], "Archive")

    def test_overlay_url_running_and_nested_cwd(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "PROJECTS.md").write_text(
                "# Active\n| Repo | Pin | Result | Gap |\n|---|---|---|---|\n| [demo](https://example.test/demo) | x | old | old gap |\n",
                encoding="utf-8",
            )
            local = root / "_local"
            local.mkdir()
            (local / "map.json").write_text(json.dumps({
                "demo": {"goal": "goal", "result": "new", "path": str(root / "demo"), "state": "active"},
                "new-work": {"url": "https://example.test/new", "category": "personal", "gap": "todo"},
                "bad-url": {"url": "http://example.test/not-allowed"},
                "CompPrivate": {"goal": "ignore"},
            }), encoding="utf-8")
            payload = server.build_payload(root, running_cwds=[str(root / "demo" / ".tmp" / "current")])
            self.assertEqual([p["name"] for p in payload["projects"]], ["demo", "new-work", "bad-url"])
            self.assertTrue(payload["projects"][0]["running"])
            self.assertEqual(payload["projects"][0]["result"], "new")
            self.assertEqual(payload["projects"][1]["url"], "https://example.test/new")
            self.assertFalse(payload["projects"][1]["running"])
            self.assertEqual(payload["projects"][2]["url"], "")

    def test_entry_metadata_is_validated_and_history_does_not_mark_running(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "PROJECTS.md").write_text(
                "# Active\n| Repo | Pin | Result | Gap |\n|---|---|---|---|\n| [demo](https://example.test/demo) | x | done | — |\n",
                encoding="utf-8",
            )
            local = root / "_local"
            local.mkdir()
            (local / "map.json").write_text(json.dumps({
                "demo": {
                    "entryUrl": "https://example.test/start", "entryLabel": "Try the demo",
                    "reviewedAt": "2026-12-29", "state": "active",
                    "dispatch": "historical-running", "review": "approved",
                },
                "bad-credentials": {"entryUrl": "https://user:pass@example.test/"},
                "bad-http": {"entryUrl": "http://example.test/"},
                "bad-port": {"entryUrl": "https://example.test:invalid/"},
                "bad-ipv6": {"entryUrl": "https://[broken/"},
                "bad-date": {"reviewedAt": "2026-02-30"},
                "long-label": {"entryLabel": "x" * 121},
            }), encoding="utf-8")
            payload = server.build_payload(root, running_cwds=[])
            projects = {item["name"]: item for item in payload["projects"]}
            self.assertEqual(projects["demo"]["entryUrl"], "https://example.test/start")
            self.assertEqual(projects["demo"]["entryLabel"], "Try the demo")
            self.assertEqual(projects["demo"]["reviewedAt"], "2026-12-29")
            self.assertFalse(projects["demo"]["running"])
            self.assertNotIn("dispatch", projects["demo"])
            self.assertNotIn("review", projects["demo"])
            self.assertNotIn("entryUrl", projects["bad-credentials"])
            self.assertNotIn("entryUrl", projects["bad-http"])
            self.assertNotIn("entryUrl", projects["bad-port"])
            self.assertNotIn("entryUrl", projects["bad-ipv6"])
            self.assertNotIn("reviewedAt", projects["bad-date"])
            self.assertNotIn("entryLabel", projects["long-label"])

    def test_wave_is_whitelisted_filtered_and_independent_of_running(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "PROJECTS.md").write_text(
                "# Active\n| Repo | Pin | Result | Gap |\n|---|---|---|---|\n| [demo](https://example.test/demo) | x | done | — |\n",
                encoding="utf-8",
            )
            local = root / "_local"
            local.mkdir()
            (local / "wave.json").write_text(json.dumps({
                "updated": "2026-12-29T10:00:00Z",
                "private": "discard this",
                "projects": {
                    "demo": {"owner": "Ada", "task": "review", "status": "active", "secret": "drop"},
                    "CompSecret": {"owner": "hidden"},
                    "ignored": "not a record",
                },
            }), encoding="utf-8")
            payload = server.build_payload(root, running_cwds=[])
            self.assertEqual(payload["wave"], {"updated":"","projects":{}})
            self.assertFalse(payload["projects"][0]["running"])
            (local / "wave.json").write_text("{broken", encoding="utf-8")
            self.assertEqual(server.build_payload(root, running_cwds=[])["wave"], {"updated": "", "projects": {}})
            (local / "wave.json").unlink()
            self.assertEqual(server.build_payload(root, running_cwds=[])["wave"], {"updated": "", "projects": {}})


class HTTPTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        (self.root / "PROJECTS.md").write_text(
            "# Active\n| Repo | Pin | Result | Gap |\n|---|---|---|---|\n| [demo](https://example.test/demo) | x | works | next |\n",
            encoding="utf-8",
        )
        (self.root / "_dashboard").mkdir()
        (self.root / "_dashboard" / "index.html").write_text("<h1>fixture</h1>", encoding="utf-8")
        (self.root / "_docs" / "media").mkdir(parents=True)
        (self.root / "_docs" / "media" / "showcase.jpg").write_bytes(b"synthetic-jpeg")
        (self.root / "agentic-animation-evidence" / "6a4bcab414665b72").mkdir(parents=True)
        (self.root / "agentic-animation-evidence" / "6a4bcab414665b72" / "quota.mp4").write_bytes(b"quota-video-bytes")
        (self.root / "agentic-animation-evidence" / "da016906e997678f").mkdir(parents=True)
        (self.root / "agentic-animation-evidence" / "da016906e997678f" / "fare.mp4").write_bytes(b"fare-video-data")
        (self.root / "agentic-animation-evidence" / "6a4bcab414665b72" / "private.mp4").write_bytes(b"secret")
        self.httpd = server.DashboardHTTPServer(("127.0.0.1", 0), self.root, home=self.root)
        self.thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)
        self.thread.start()
        self.port = self.httpd.server_address[1]
        self.host = f"127.0.0.1:{self.port}"
        self.origin = f"http://127.0.0.1:{self.port}"

    def tearDown(self):
        self.httpd.shutdown()
        self.httpd.server_close()
        self.thread.join(timeout=2)
        self.temp.cleanup()

    def request(self, method, path, body=None, headers=None):
        status, _, result = self.request_full(method, path, body, headers)
        return status, result

    def request_full(self, method, path, body=None, headers=None):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=2)
        conn.request(method, path, body=body, headers=headers or {})
        response = conn.getresponse()
        result = response.status, dict(response.getheaders()), response.read()
        conn.close()
        return result

    def test_arcade_download_exact_path_integrity_and_headers(self):
        content = b"synthetic arcade archive"
        target = self.root / "shadiaogame" / "arcade" / "default" / "arcade.zip"
        target.parent.mkdir(parents=True)
        target.write_bytes(content)
        with mock.patch.object(server, "ARCADE_SHA256", hashlib.sha256(content).hexdigest()):
            status, headers, body = self.request_full("GET", "/downloads/arcade.zip", headers={"Host": self.host})
        self.assertEqual((status, body), (200, content))
        self.assertEqual(headers["Content-Type"], "application/zip")
        self.assertEqual(headers["Content-Disposition"], 'attachment; filename="arcade.zip"')
        self.assertEqual(headers["X-Content-Type-Options"], "nosniff")
        self.assertEqual(self.request("GET", "/downloads/other.zip", headers={"Host": self.host})[0], 404)

    def test_arcade_download_rejects_symlink_bad_hash_and_oversize(self):
        target = self.root / "shadiaogame" / "arcade" / "default" / "arcade.zip"
        target.parent.mkdir(parents=True)
        target.write_bytes(b"wrong digest")
        self.assertEqual(self.request("GET", "/downloads/arcade.zip", headers={"Host": self.host})[0], 404)
        target.unlink()
        target.symlink_to(self.root / "_docs" / "media" / "showcase.jpg")
        self.assertEqual(self.request("GET", "/downloads/arcade.zip", headers={"Host": self.host})[0], 404)
        target.unlink()
        target.write_bytes(b"x" * (server.ARCADE_MAX_BYTES + 1))
        self.assertEqual(self.request("GET", "/downloads/arcade.zip", headers={"Host": self.host})[0], 404)

    def test_retained_attachment_after_worktree_removal(self):
        body=b'<html>local study</html>'
        d=self.root/"_local/studio/downloads"
        d.mkdir(parents=True)
        file=d/"study.html"
        file.write_bytes(body)
        route="/downloads/study.html"
        pin=(Path("withdrawn/project/file.html"),hashlib.sha256(body).hexdigest())
        with mock.patch.dict(server.TRIAL_FILES,{route:pin}):
            code,headers,data=self.request_full("GET",route)
            self.assertEqual((code,data),(200,body))
            self.assertEqual(headers["Content-Type"],"application/octet-stream")
            self.assertIn("sandbox",headers["Content-Security-Policy"])
            self.assertIn("attachment",headers["Content-Disposition"])
            file.write_bytes(body+b"unexpected")
            self.assertEqual(self.request("GET",route)[0],404)

    def test_trial_downloads_are_pinned_and_isolated(self):
        headers = {"Host": self.host}
        for route, (relative, digest) in server.TRIAL_FILES.items():
            with self.subTest(route=route):
                target = self.root / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                content = route.encode()
                target.write_bytes(content)
                self.assertEqual(self.request("GET", route, headers=headers)[0], 404)
                pin = hashlib.sha256(content).hexdigest()
                with mock.patch.dict(server.TRIAL_FILES, {route: (relative, pin)}):
                    status, response, body = self.request_full("GET", route, headers=headers)
                    self.assertEqual((status, body), (200, content))
                    self.assertEqual(response["Content-Disposition"], f'attachment; filename="{"exhibits-exact.zip" if route == "/downloads/exhibits-exact.zip" else "monopoly12.html" if route == "/downloads/monopoly12.html" else target.name}"')
                    self.assertEqual(response["Content-Type"], "application/zip" if target.suffix == ".zip" else "application/octet-stream")
                    self.assertEqual(response["Cache-Control"], "no-store")
                    other = self.root / ("redirect-" + target.name)
                    target.rename(other)
                    target.symlink_to(other)
                    self.assertEqual(self.request("GET", route, headers=headers)[0], 404)
        for route in ["/downloads/../_local/map.json", "/downloads/%2fdelay-review-kit.zip",
                      "/_local/ergon-evidence/delay-review-kit.zip", "/downloads/SHA256SUMS"]:
            self.assertEqual(self.request("GET", route, headers=headers)[0], 404)

    def test_d71_games_are_pinned_zip_attachments(self):
        headers = {"Host": self.host}
        fixtures = {
            "/downloads/play-d114-d112.zip": ("shadiaogame/arcade/play-d114-d112.zip", b"representative pair"),
            "/downloads/play-d88-d94.zip": ("shadiaogame/arcade/play-d88-d94.zip", b"representative pair"),
            "/downloads/d71-library.zip": ("shadiaogame/arcade/d71/library.zip", b"library fixture"),
            "/downloads/d71-abyss.zip": ("shadiaogame/arcade/d71/abyss.zip", b"abyss fixture"),
        }
        for route, (relative, content) in fixtures.items():
            with self.subTest(route=route):
                target = self.root / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(content)
                pin = hashlib.sha256(content).hexdigest()
                with mock.patch.dict(server.TRIAL_FILES, {route: (Path(relative), pin)}):
                    status, response, body = self.request_full("GET", route, headers=headers)
                self.assertEqual((status, body), (200, content))
                self.assertEqual(response["Content-Type"], "application/zip")
                self.assertEqual(response["Content-Disposition"], f'attachment; filename="{target.name}"')
                self.assertEqual(response["X-Content-Type-Options"], "nosniff")
                target.write_bytes(content + b" changed")
                self.assertEqual(self.request("GET", route, headers=headers)[0], 404)
    def test_candidate_patch_downloads_are_fixed_and_pinned(self):
        expected = {
            "/downloads/pelicanLab-second.zip": ("pelicanLab/second.zip", "6c8f3158f5aade670f3257123fc52e21953c68dd9a447c451e37b47a69abc12f"),
            "/downloads/praxis2-continuity.zip": ("_local/praxis-restore/acceptance/continuity-kit/continuity-kit.zip", "4b2af8846441ed6e27b7f62933ff18c4c3920e99524e4416cecfa7c19856ba3c"),
            "/downloads/autofe-trial.zip": ("autofe/benchmarks/independent-import/authors/trial.zip", "132e1e7887822135c25bd5a40dfa61275651ed9d9237e5ee84339206d593fad1"),
            "/downloads/praxis2-v5.zip": ("_local/praxis-restore/longtrial/autonomous/praxis2-native-workbench-candidate-local-v5.zip", "f5526b044fb983a7b698839023ee213ccbade7374ad30d81548fc569c99f61d3"),
            "/downloads/lmchk.zip": ("_local/lmchk-location/reason/lmchk.zip", "60467fc2fcd8ac69e3ed95bda1c0e5cd9304559ba5efe5303c8c1a5e8619b7ee"),
            "/downloads/hypermaker-four-takes.zip": ("_local/canvas-restore/reader/hypermaker-four-takes.zip", "cf68be182f085a08128822ea9f58b63cc625d1b4e1bdc431ba835e5fb8f83d95"),
            "/downloads/cross-atlas-symmetry.zip": ("cross-atlas-symmetry-checks.zip", "e545e63fe23c02065559055530f72e4180ac92e523d2b4f35dc098f074fb6cf8"),
            "/downloads/hypermaker-warnings.zip": ("_local/canvas-restore/hypermaker-warnings.zip", "9172f9f258073c5273e2463f943dc1c08a333aea2e583b01bf5b77e149875ae1"),
            "/downloads/monoploy11.zip": ("_local/ledger-read/monoploy11.zip", "5091a9df17f2b8503938b2e3f254aaf82aeb5c0378c01ddd47c651b8c4a0a449"),
            "/downloads/crossing-offline.zip": ("_local/sys-gal-work/crossing-offline.zip", "e84b70a2d755c885fc13f02d02f82a8a53690c9f9b64d5c427eda3760d32faa3"),
            "/downloads/iba-check.zip": ("_local/iba-analyzer-kit/iba-check.zip", "5fc2bfa9f6d05e6489aa9fd8fa8158d8294212c18d42cf385d2777d349ffc2af"),
            "/downloads/iba_py-0.2.0.dev0-py3-none-any.whl": ("_local/iba-delivery/wheelhouse/iba_py-0.2.0.dev0-py3-none-any.whl", "b9cad2171e65932fc64d87f0e446f39611846bfcc22cbaed7508bd1d1c194d65"),
            "/downloads/cross-atlas.zip": ("cross-atlas-46de8e2.zip", "e56956a6a5240fc7dfb72df2bb67e7efe16f4cb942d50556e0bda11947aa460d"),
            "/downloads/backseat-r10-light.zip": ("backseat/dist/2026-12-30-r10-light/backseat-windows-preview.zip", "10a84eaa0515a46d5bb7054092710501f87e282b26f61057cf13614e71dd83a8"),
            "/downloads/atlas.html": ("_local/atlas-mobile/atlas.html", "035a10ef523270a0c7809d38bb4cab0c35c1c626754525554872e4a074867c21"),
            "/downloads/monopoly12.html": ("_local/settlement-read/merged/game/viewport.html", "bad98a0b6d41481dff439ebb3c1b81d8b29e50e7d629b51b5c9ef98eeec59b29"),
            "/downloads/cross-atlas-0cd7db2.zip": ("cross-atlas-0cd7db2.zip", "65eeffe38770e58d7924fc994b50a78ac7b402c779d02770092405c56d2dafc7"),
            "/downloads/vibeos-tea-desktop.zip": ("_local/vibeos-tea-desktop.zip", "3b1a9e179b598e131ee4b4713ee4aee14c2aa90bac4512cee308e344ec0cfff7"),
            "/downloads/exhibits-exact.zip": ("autofe/benchmarks/effort/reference-pair/exact/exhibits.zip", "0d22c3e431543a44ba2d746d5b4327f5b8a1945baaec02be27448969910db83e"),
            "/downloads/exhibits.zip": ("autofe/benchmarks/effort/reference-pair/fresh/exhibits.zip", "305fa52af92f1bdf1df8a2becb28b16ee05e28b73e01da0eb781a5a990707fa8"),
            "/downloads/delay-review-correction.zip": ("_local/ergon-use/delay-review-correction.zip", "d8ecfed1aae0e8b7d8af0e8d613ba1fd657837054ba09f71e8d76d1cfd2651f9"),
            "/downloads/guard.patch": ("_local/iba/guard.patch", "c5bd136d8971a012349b8f4c8500bce43dd1a2171927d7bc37641411246054a9"),
            "/downloads/iba-stream-guard.patch": ("_local/iba-stream/guard.patch", "65fa9a810a2aa7abb6adbaea64d8b686556b3cf56ba7fc5ff75f25422620741f"),
            "/downloads/review.patch": ("_local/lmchk-audit/review.patch", "bf2f535cb00b08ec1bd6c497a2f8ff3df0fedb33d9255334a2461211c9481233"),
            "/downloads/delivery.patch": ("_local/lmchk-location/v3/delivery.patch", "087ef02ba5bbc2b67480b8808084ae2b64db820acc6e696bcb130fee919c9958"),
            "/downloads/review-complete.patch": ("_local/lmchk-location/combined/review-complete.patch", "d5b7ea06c3a9545b34ae7cd7711c2fa44d8a1971ddc6b48eda5bed4aa50b9893"),
            "/downloads/main.patch": ("_local/lmchk-audit/main.patch", "ddad6133b9d1ce18411c5f1459725692ec7510ca4f747143483f7ed710e0f7e1"),
            "/downloads/fix.patch": ("_local/semanticZoom-position/fix.patch", "c105d9f308c1ef5fe93360511f5dddd5e60ee9089b60d696d8dd3df9a79e438d"),
            "/downloads/usvg-repair.patch": ("_local/usvg-check/repair.patch", "f9c42af0b670e496dba2cfe39225c613562693e1869ccf4f6c0be1aa2cd50705"),
            "/downloads/atlas-candidate.patch": ("_local/atlas-proof/candidate/CANDIDATE.patch", "a3c35fa5b5bb7801c69b273f1fb09bb810db9e275e249dd077d1dfcd67ac5762"),
            "/downloads/crossing.html": ("_local/sys-gal-work/source/docs/crossing.html", "b10eaa2d8fbe0c141f7882f8c4612b6f5cb8263c67dba0de3b9d34e3087585a1"),
            "/downloads/fusion.html": ("_local/type-read/fusion.html", "ee76504a0a4b501c014183bb7f34c4dfa8614105a5e4ebdf0a216a0ef657bb76"),
            "/downloads/typography-preview.html": ("_local/type-read/preview/typography.html", "12f1cbab64a2abcc1cf022c7e8c7a28c43ef91416892df8983bd0619475e1790"),
        }
        for route, (relative, digest) in expected.items():
            with self.subTest(route=route):
                self.assertEqual(server.TRIAL_FILES[route][0].as_posix(), relative)
                self.assertEqual(server.TRIAL_FILES[route][1], digest)
                target = self.root / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                body = bytes(5275604) if route == "/downloads/pelicanLab-second.zip" else bytes(9451591) if route == "/downloads/hypermaker-four-takes.zip" else b"synthetic pinned patch"
                target.write_bytes(body)
                temp_map = {route: (Path(relative), hashlib.sha256(body).hexdigest())}
                with mock.patch.object(server, "TRIAL_FILES", temp_map):
                    status, headers, response_body = self.request_full("GET", route, headers={"Host": self.host})
                    self.assertEqual(status, 200)
                    self.assertEqual(response_body, body)
                    if route == "/downloads/monopoly12.html":
                        self.assertEqual(headers["X-Content-Type-Options"], "nosniff")
                        self.assertIn("sandbox",headers["Content-Security-Policy"])
                    self.assertEqual(headers["Content-Type"], "application/zip" if route.endswith(".zip") else "application/octet-stream")
                    self.assertEqual(headers["Content-Disposition"], f'attachment; filename="{"exhibits-exact.zip" if route == "/downloads/exhibits-exact.zip" else "monopoly12.html" if route == "/downloads/monopoly12.html" else Path(relative).name}"')
                    self.assertEqual(self.request("GET", "/" + relative, headers={"Host": self.host})[0], 404)

    def test_dashboard_javascript_assets_parse(self):
        import re
        import shutil
        import subprocess
        node = shutil.which("node")
        if not node:
            self.skipTest("Node unavailable")
        html = (server.ROOT / "_dashboard/index.html").read_text(encoding="utf-8")
        assets = re.findall(r'<script\s+src="/([A-Za-z0-9_.-]+\.js)"', html)
        self.assertTrue(assets, "dashboard should declare external JavaScript assets")
        allowed = {"review.js", "matrix.js", "studio.js", "home.js", "detail.js", "research.js", "feedback.js"}
        self.assertTrue(set(assets) <= allowed)
        for asset in assets:
            subprocess.run([node, "--check", str(server.ROOT / "_dashboard" / asset)], check=True)

    def test_ergon_correction_bundle_is_safe_allowlisted_zip(self):
        import io
        import zipfile
        from pathlib import Path
        route = "/downloads/delay-review-correction.zip"
        target = self.root / "_local/ergon-use/delay-review-correction.zip"
        target.parent.mkdir(parents=True, exist_ok=True)
        relative, digest = server.TRIAL_FILES[route]
        source = server.ROOT / relative
        if source.is_file():
            target.write_bytes(source.read_bytes())
        else:
            with zipfile.ZipFile(target, "w") as fixture:
                for name in ("delay-review-correction.ergon", "到料变更.csv", "README.md"):
                    fixture.writestr(zipfile.ZipInfo(name), b"fixture")
            digest = hashlib.sha256(target.read_bytes()).hexdigest()
        patch = mock.patch.dict(server.TRIAL_FILES, {route: (relative, digest)})
        patch.start()
        self.addCleanup(patch.stop)
        status, headers, body = self.request_full("GET", route, headers={"Host": self.host})
        self.assertEqual(status, 200)
        self.assertEqual(headers["Content-Type"], "application/zip")
        self.assertIn('attachment; filename="delay-review-correction.zip"', headers["Content-Disposition"])
        with zipfile.ZipFile(io.BytesIO(body)) as archive:
            self.assertEqual(archive.namelist(), ["delay-review-correction.ergon", "到料变更.csv", "README.md"])
            for item in archive.infolist():
                self.assertEqual(item.date_time, (1980, 1, 1, 0, 0, 0))
                self.assertFalse(item.is_dir())
                self.assertEqual(item.filename, item.filename.rsplit("/", 1)[-1])

    def test_api_fixed_static_files_and_no_traversal(self):
        status, body = self.request("GET", "/api", headers={"Host": self.host})
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)["projects"][0]["name"], "demo")
        self.assertEqual(self.request("GET", "/", headers={"Host": self.host})[0], 200)
        status, body = self.request("GET", "/showcase.jpg", headers={"Host": self.host})
        self.assertEqual((status, body), (200, b"synthetic-jpeg"))
        for path in ("/other", "/../PROJECTS.md", "/%2e%2e/PROJECTS.md"):
            self.assertEqual(self.request("GET", path, headers={"Host": self.host})[0], 404)
        self.assertEqual(self.request("GET", "/api", headers={"Host": "localhost:" + str(self.port)})[0], 400)

    def test_idle_connection_does_not_block_api(self):
        idle = socket.create_connection(("127.0.0.1", self.port), timeout=1)
        try:
            status, body = self.request("GET", "/api", headers={"Host": self.host})
            self.assertEqual(status, 200)
            self.assertEqual(json.loads(body)["wave"], {"updated": "", "projects": {}})
        finally:
            idle.close()

    def test_media_exact_whitelist_and_range_support(self):
        status, body = self.request("GET", "/media/quota.mp4", headers={"Host": self.host, "Range": "bytes=2-7"})
        self.assertEqual((status, body), (206, b"ota-vi"))
        status, body = self.request("GET", "/media/quota.mp4", headers={"Host": self.host, "Range": "bytes=9-"})
        self.assertEqual((status, body), (206, b"eo-bytes"))
        self.assertEqual(self.request("GET", "/media/fare.mp4", headers={"Host": self.host})[1], b"fare-video-data")
        self.assertEqual(self.request("GET", "/media/private.mp4", headers={"Host": self.host})[0], 404)
        self.assertEqual(self.request("GET", "/media/%2e%2e/PROJECTS.md", headers={"Host": self.host})[0], 404)
        self.assertEqual(self.request("GET", "/media/quota.mp4", headers={"Host": self.host, "Range": "bytes=1000-"})[0], 416)
        self.assertEqual(self.request("GET", "/media/quota.mp4", headers={"Host": self.host, "Range": "bytes=" + "9" * 5000 + "-"})[0], 416)
        status, body = self.request("GET", "/media/quota.mp4", headers={"Host": self.host, "Range": "bytes=0-" + "9" * 5000})
        self.assertEqual((status, body), (206, b"quota-video-bytes"))

    def test_media_symlink_is_rejected(self):
        media = self.root / "agentic-animation-evidence" / "6a4bcab414665b72" / "quota.mp4"
        media.unlink()
        media.symlink_to(self.root / "_docs" / "media" / "showcase.jpg")
        self.assertEqual(self.request("GET", "/media/quota.mp4", headers={"Host": self.host})[0], 404)

    def test_feedback_validation_and_inbox_only(self):
        body = json.dumps({"project": "demo", "message": "synthetic note"}).encode()
        headers = {"Host": self.host, "Origin": self.origin, "Content-Type": "application/json", "Content-Length": str(len(body))}
        status, reply = self.request("POST", "/feedback", body, headers)
        self.assertEqual(status, 201)
        receipt = json.loads(reply)["id"]
        project = json.loads(self.request("GET", "/api", headers={"Host": self.host})[1])["projects"][0]
        self.assertIn(project["activity"]["status"], {"running", "waiting", "unknown", "stopped"})
        comment = project["comments"][0]
        self.assertEqual((comment["id"], comment["message"], comment["replies"]), (receipt, "synthetic note", []))
        import report
        import contextlib
        import io
        with mock.patch.object(server, "ROOT", self.root), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(report.main(["--project", "demo", "--owner", "lead", "--reply-to", receipt, "--message", "checked"]), 0)
        updated = json.loads(self.request("GET", "/api", headers={"Host": self.host})[1])["projects"][0]
        self.assertEqual(updated["comments"][0]["replies"][0]["message"], "checked")
        inbox = self.root / "_local" / "inbox.jsonl"
        self.assertEqual(len(inbox.read_text(encoding="utf-8").splitlines()), 1)
        for bad in (
            {**headers, "Host": "localhost:" + str(self.port)},
            {**headers, "Origin": "http://localhost:" + str(self.port)},
            {**headers, "Content-Type": "text/plain"},
        ):
            self.assertEqual(self.request("POST", "/feedback", body, bad)[0], 400)
        for value in (
            {"project": "demo", "message": ""},
            {"project": "demo", "message": "Authorization: Bearer fakefakefake"},
            {"project": "absent", "message": "note"},
            {"project": "CompSecret", "message": "x"},
            {"project": "demo", "message": "x", "extra": True},
        ):
            invalid = json.dumps(value).encode()
            self.assertEqual(self.request("POST", "/feedback", invalid, {
                **headers, "Content-Length": str(len(invalid)),
            })[0], 400)
        oversized = b"x" * (server.MAX_BODY + 1)
        self.assertEqual(self.request("POST", "/feedback", oversized, {
            **headers, "Content-Length": str(len(oversized)),
        })[0], 413)
        self.assertEqual(len(inbox.read_text(encoding="utf-8").splitlines()), 1)


if __name__ == "__main__":
    unittest.main()
