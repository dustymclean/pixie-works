from __future__ import annotations

import hashlib
import json
import sqlite3
import time
from pathlib import Path
from .drafting import draft

SCHEMA = """
PRAGMA foreign_keys=ON;
CREATE TABLE IF NOT EXISTS documents(
 id INTEGER PRIMARY KEY, title TEXT NOT NULL, body TEXT NOT NULL,
 category TEXT NOT NULL, created_at REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS drafts(
 id INTEGER PRIMARY KEY, title TEXT NOT NULL, content TEXT NOT NULL,
 status TEXT NOT NULL CHECK(status IN ('pending','approved','rejected')),
 method TEXT NOT NULL, created_by TEXT NOT NULL, created_at REAL NOT NULL,
 reviewed_by TEXT, reviewed_at REAL
);
CREATE TABLE IF NOT EXISTS tasks(
 id INTEGER PRIMARY KEY, title TEXT NOT NULL, owner TEXT NOT NULL,
 status TEXT NOT NULL CHECK(status IN ('open','done')), created_at REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS audit(
 id INTEGER PRIMARY KEY, actor TEXT NOT NULL, action TEXT NOT NULL,
 resource TEXT NOT NULL, timestamp REAL NOT NULL, previous_hash TEXT NOT NULL,
 digest TEXT NOT NULL
);
"""
SEED = [
 ("Fictional workshop inventory review", "Inventory review: 18 sample storage bins were counted. Two fictional shelves require new labels. Action: update labels by Friday. No live customer or personnel data is included.", "Inventory"),
 ("Synthetic onboarding checklist", "The sample onboarding process includes safety orientation, document review and a practice filing exercise. Action: reviewer confirms completion of each fictional checklist item.", "Training"),
 ("Mock procurement administration note", "A fictional office requested three replacement keyboards and one monitor stand. Action: compare sample vendor quotes and record the administrative approval. All amounts and records are synthetic.", "Procurement"),
 ("Example documentation quality report", "A test document was missing its revision date. Action: assign a reviewer to check revision fields before simulated publication. Use training records only.", "Quality"),
]

class Store:
    def __init__(self, path):
        self.path = str(path)
        Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as c:
            c.executescript(SCHEMA)
            if not c.execute("SELECT 1 FROM documents LIMIT 1").fetchone():
                c.executemany("INSERT INTO documents(title,body,category,created_at) VALUES(?,?,?,?)", [(t,b,k,time.time()) for t,b,k in SEED])
                c.execute("INSERT INTO tasks(title,owner,status,created_at) VALUES(?,?,?,?)", ("Review fictional inventory labels","reviewer","open",time.time()))
                self.log(c, "system", "seed", "synthetic-demo")
    def connect(self):
        c = sqlite3.connect(self.path, timeout=5)
        c.row_factory = sqlite3.Row
        c.execute("PRAGMA foreign_keys=ON")
        return c
    @staticmethod
    def rows(c, sql, args=()):
        return [dict(x) for x in c.execute(sql,args)]
    def log(self,c,actor,action,resource):
        prev=c.execute("SELECT digest FROM audit ORDER BY id DESC LIMIT 1").fetchone()
        prev=prev["digest"] if prev else "GENESIS"
        ts=time.time()
        digest=hashlib.sha256(json.dumps([actor,action,resource,ts,prev],separators=(",",":")).encode()).hexdigest()
        c.execute("INSERT INTO audit(actor,action,resource,timestamp,previous_hash,digest) VALUES(?,?,?,?,?,?)",(actor,action,resource,ts,prev,digest))
    def documents(self, query=""):
        with self.connect() as c:
            return self.rows(c,"SELECT * FROM documents WHERE title LIKE ? ESCAPE '\\' OR body LIKE ? ESCAPE '\\' OR category LIKE ? ESCAPE '\\' ORDER BY id DESC",(self.pattern(query),)*3)
    @staticmethod
    def pattern(q):
        return "%"+q.replace("\\","\\\\").replace("%","\\%").replace("_","\\_")+"%"
    def add_document(self,actor,title,body,category):
        with self.connect() as c:
            c.execute("BEGIN IMMEDIATE")
            id=c.execute("INSERT INTO documents(title,body,category,created_at) VALUES(?,?,?,?)",(title,body,category,time.time())).lastrowid
            self.log(c,actor,"document.create",str(id))
            return id
    def create_draft(self,actor,doc_id):
        with self.connect() as c:
            d=c.execute("SELECT * FROM documents WHERE id=?",(doc_id,)).fetchone()
        if not d: raise LookupError("Document not found")
        content, method=draft(d["title"],d["body"],doc_id)
        with self.connect() as c:
            c.execute("BEGIN IMMEDIATE")
            id=c.execute("INSERT INTO drafts(title,content,status,method,created_by,created_at) VALUES(?,?,?,?,?,?)",(f"Draft: {d['title']}",content,"pending",method,actor,time.time())).lastrowid
            self.log(c,actor,"draft.create",str(id)); return id
    def review(self,actor,id,status):
        if status not in ("approved","rejected"):raise ValueError("Invalid review decision")
        with self.connect() as c:
            c.execute("BEGIN IMMEDIATE")
            result=c.execute("UPDATE drafts SET status=?,reviewed_by=?,reviewed_at=? WHERE id=? AND status='pending'",(status,actor,time.time(),id))
            if not result.rowcount: raise LookupError("Pending draft not found")
            self.log(c,actor,"draft."+status,str(id))
    def add_task(self,actor,title,owner):
        with self.connect() as c:
            c.execute("BEGIN IMMEDIATE")
            id=c.execute("INSERT INTO tasks(title,owner,status,created_at) VALUES(?,?,?,?)",(title,owner,"open",time.time())).lastrowid
            self.log(c,actor,"task.create",str(id));return id
    def complete_task(self,actor,id):
        with self.connect() as c:
            c.execute("BEGIN IMMEDIATE")
            if not c.execute("UPDATE tasks SET status='done' WHERE id=? AND status='open'",(id,)).rowcount:raise LookupError("Open task not found")
            self.log(c,actor,"task.complete",str(id))
    def snapshot(self,include_audit=False):
        with self.connect() as c:
            out={k:self.rows(c,"SELECT * FROM "+k+" ORDER BY id DESC") for k in ("documents","drafts","tasks")}
            out["metrics"]={"documents":len(out["documents"]),"pending":sum(d["status"]=="pending" for d in out["drafts"]),"approved":sum(d["status"]=="approved" for d in out["drafts"]),"open_tasks":sum(t["status"]=="open" for t in out["tasks"])}
            if include_audit:out["audit"]=self.rows(c,"SELECT * FROM audit ORDER BY id DESC LIMIT 250")
            return out
    def verify_audit(self):
        previous="GENESIS"
        with self.connect() as c:
            for row in c.execute("SELECT * FROM audit ORDER BY id"):
                expected=hashlib.sha256(json.dumps([row["actor"],row["action"],row["resource"],row["timestamp"],previous],separators=(",",":")).encode()).hexdigest()
                if row["previous_hash"]!=previous or row["digest"]!=expected:return False
                previous=expected
        return True
