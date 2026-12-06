import json
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path
from http.server import ThreadingHTTPServer

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"src"))
from pixieworks.server import Application,handler
from pixieworks.store import Store

class PrototypeTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.app=Application(Path(self.tmp.name)/"test.db","operator-test","reviewer-test")
        self.server=ThreadingHTTPServer(("127.0.0.1",0),handler(self.app))
        self.thread=threading.Thread(target=self.server.serve_forever,daemon=True);self.thread.start()
        self.base=f"http://127.0.0.1:{self.server.server_port}"
    def tearDown(self):
        self.server.shutdown();self.server.server_close();self.thread.join();self.tmp.cleanup()
    def request(self,path,data=None,session=None,csrf=True):
        headers={}
        if session:
            headers["Cookie"]=session[0]
            if csrf:headers["X-CSRF-Token"]=session[1]
        if data is not None:headers["Content-Type"]="application/json"
        req=urllib.request.Request(self.base+path,data=json.dumps(data).encode() if data is not None else None,headers=headers)
        try:r=urllib.request.urlopen(req,timeout=5)
        except urllib.error.HTTPError as e:r=e
        with r:
            raw=r.read();return r.status,json.loads(raw) if r.headers.get("Content-Type","").startswith("application/json") else raw,r.headers
    def login(self,role):
        code,d,h=self.request("/api/login",{"user":role,"password":role+"-test"});self.assertEqual(code,200)
        return h["Set-Cookie"].split(";")[0],d["csrf"]
    def test_health(self):self.assertEqual(self.request("/health")[1]["status"],"ok")
    def test_html_and_security_headers(self):
        code,data,h=self.request("/");self.assertEqual(code,200);self.assertIn(b"PIXIE",data);self.assertIn("default-src",h["Content-Security-Policy"])
    def test_requires_auth(self):self.assertEqual(self.request("/api/dashboard")[0],401)
    def test_wrong_role_password(self):self.assertEqual(self.request("/api/login",{"user":"reviewer","password":"operator-test"})[0],401)
    def test_synthetic_seed_and_search(self):
        s=self.login("operator");self.assertEqual(self.request("/api/dashboard",session=s)[1]["metrics"]["documents"],4)
        self.assertEqual(len(self.request("/api/search?q=inventory",session=s)[1]["documents"]),1)
    def test_ingestion_and_validation(self):
        s=self.login("operator");self.assertEqual(self.request("/api/documents",{"title":"Synthetic report","body":"Example only.","category":"Test"},s)[0],201)
        self.assertEqual(self.request("/api/documents",{"title":"","body":"x","category":"x"},s)[0],400)
        self.assertEqual(self.request("/api/dashboard",session=s)[1]["metrics"]["documents"],5)
    def test_csrf_rejected(self):
        s=self.login("operator");self.assertEqual(self.request("/api/tasks",{"title":"test","owner":"operator"},s,False)[0],403)
    def test_draft_review_access_and_export(self):
        s=self.login("operator");r=self.login("reviewer")
        id=self.request("/api/drafts",{"document_id":1},s)[1]["id"]
        d=self.request("/api/dashboard",session=s)[1];self.assertEqual(d["metrics"]["pending"],1);self.assertNotIn("audit",d)
        self.assertEqual(self.request("/api/review",{"id":id,"status":"approved"},s)[0],403)
        self.assertEqual(self.request("/api/export",session=s)[0],403)
        self.assertEqual(self.request("/api/export",session=r)[1]["drafts"],[])
        self.assertEqual(self.request("/api/review",{"id":id,"status":"approved"},r)[0],200)
        export=self.request("/api/export",session=r)[1];self.assertEqual(export["drafts"][0]["status"],"approved");self.assertTrue(export["audit_chain_valid"])
        self.assertEqual(self.request("/api/review",{"id":id,"status":"rejected"},r)[0],404)
    def test_task_workflow_and_persistence(self):
        s=self.login("operator");id=self.request("/api/tasks",{"title":"Synthetic task","owner":"operator"},s)[1]["id"]
        self.assertEqual(self.request("/api/tasks/complete",{"id":id},s)[0],200)
        self.assertEqual(Store(self.app.store.path).snapshot()["tasks"][0]["status"],"done")
    def test_audit_tamper_detection(self):
        self.assertTrue(self.app.store.verify_audit())
        with self.app.store.connect() as c:c.execute("UPDATE audit SET action='modified' WHERE id=1")
        self.assertFalse(self.app.store.verify_audit())
    def test_logout(self):
        s=self.login("operator");self.assertEqual(self.request("/api/logout",{},s)[0],200);self.assertEqual(self.request("/api/dashboard",session=s)[0],401)

if __name__=="__main__":unittest.main()
