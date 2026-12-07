"""Tests for safe proposal workspace persistence."""
import json, os, tempfile, unittest, zipfile
from unittest.mock import patch
from swarm.workspace import persist_approved_proposal, get_workspace_archive

class WorkspaceTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(); self.env=patch.dict(os.environ,{"SWARM_WORKSPACE_DIR":self.temp.name}); self.env.start()
        self.run_id="12345678-1234-5678-1234-567812345678"
    def tearDown(self): self.env.stop(); self.temp.cleanup()
    def test_persists_approved_files_and_zip(self):
        saved=persist_approved_proposal(self.run_id,{"files":[{"path":"src/app.py","content":"print('hello')\n"}]},{"approved":True,"status":"review_passed"})
        self.assertEqual(saved["file_count"],1); self.assertEqual(saved["storage"],"local_ephemeral")
        with zipfile.ZipFile(get_workspace_archive(self.run_id)) as bundle:
            self.assertEqual(bundle.read("src/app.py").decode(),"print('hello')\n")
            manifest=json.loads(bundle.read("manifest.json"))
        self.assertEqual(manifest["execution"],"not_executed")
    def test_rejects_unapproved_proposal(self):
        with self.assertRaisesRegex(ValueError,"Critic-approved"):
            persist_approved_proposal(self.run_id,{"files":[{"path":"a.py","content":"x"}]},{"approved":False})
    def test_rejects_path_traversal(self):
        with self.assertRaisesRegex(ValueError,"Unsafe"):
            persist_approved_proposal(self.run_id,{"files":[{"path":"../escape.py","content":"x"}]},{"approved":True})
    def test_rejects_secret_files(self):
        with self.assertRaisesRegex(ValueError,"protected"):
            persist_approved_proposal(self.run_id,{"files":[{"path":".env","content":"SECRET=x"}]},{"approved":True})
    def test_rejects_invalid_run_id(self):
        with self.assertRaisesRegex(ValueError,"run ID"): get_workspace_archive("../../escape")

if __name__=="__main__": unittest.main()
