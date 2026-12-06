from __future__ import annotations

import argparse
import hmac
import json
import os
import secrets
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from http.cookies import SimpleCookie
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from .store import Store

ROOT=Path(__file__).resolve().parents[2]
WEB=ROOT/"web"
LIMIT=65536
TTL=3600

class Application:
    def __init__(self,db,operator_password=None,reviewer_password=None):
        self.store=Store(db)
        self.passwords={"operator":operator_password or secrets.token_urlsafe(14),"reviewer":reviewer_password or secrets.token_urlsafe(14)}
        self.sessions={}
        self.lock=threading.Lock()
    def login(self,user,password):
        if user not in ("operator","reviewer") or not hmac.compare_digest(password.encode(),self.passwords[user].encode()):return None
        token=secrets.token_urlsafe(32); csrf=secrets.token_urlsafe(24)
        with self.lock:
            now=time.time()
            self.sessions={k:v for k,v in self.sessions.items() if v["expires"]>now}
            if len(self.sessions)>=100:self.sessions.pop(next(iter(self.sessions)))
            self.sessions[token]={"user":user,"csrf":csrf,"expires":now+TTL}
        return token
    def session(self,token):
        with self.lock:
            s=self.sessions.get(token)
            return s if s and s["expires"]>time.time() else None
    def logout(self,token):
        with self.lock:self.sessions.pop(token,None)

def require_text(data,key,maxlen):
    v=data.get(key)
    if not isinstance(v,str) or not v.strip() or len(v)>maxlen:raise ValueError(f"{key}: required, maximum {maxlen} characters")
    return v.strip()

def handler(app):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args):pass
        def reply(self,status,data,ctype="application/json",headers=None):
            if isinstance(data,dict):data=json.dumps(data,ensure_ascii=False).encode()
            if isinstance(data,str):data=data.encode()
            self.send_response(status); self.send_header("Content-Type",ctype)
            self.send_header("Content-Length",str(len(data)))
            self.send_header("Cache-Control","no-store")
            self.send_header("X-Content-Type-Options","nosniff")
            self.send_header("X-Frame-Options","DENY")
            self.send_header("Referrer-Policy","no-referrer")
            self.send_header("Content-Security-Policy","default-src 'self'; script-src 'self'; style-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'")
            for k,v in (headers or {}).items():self.send_header(k,v)
            self.end_headers();self.wfile.write(data)
        def token(self):
            cookie=SimpleCookie()
            try:cookie.load(self.headers.get("Cookie",""))
            except Exception:return ""
            return cookie["pw_session"].value if "pw_session" in cookie else ""
        def data(self):
            try:n=int(self.headers.get("Content-Length","0"))
            except ValueError:raise ValueError("Invalid request length")
            if not 0<n<=LIMIT:raise ValueError("Invalid request size")
            if self.headers.get("Content-Type","").split(";")[0]!="application/json":raise ValueError("JSON required")
            x=json.loads(self.rfile.read(n))
            if not isinstance(x,dict):raise ValueError("JSON object required")
            return x
        def do_GET(self):
            p=urlparse(self.path); path=p.path
            if path in ("/","/app.js","/style.css"):
                filename={"/":"index.html","/app.js":"app.js","/style.css":"style.css"}[path]
                mime={"index.html":"text/html; charset=utf-8","app.js":"text/javascript; charset=utf-8","style.css":"text/css; charset=utf-8"}[filename]
                return self.reply(200,(WEB/filename).read_bytes(),mime)
            if path=="/health":return self.reply(200,{"status":"ok","mode":"synthetic-demo"})
            s=app.session(self.token())
            if not s:return self.reply(401,{"error":"Login required"})
            if path=="/api/session":return self.reply(200,{"user":s["user"],"csrf":s["csrf"]})
            if path=="/api/dashboard":return self.reply(200,app.store.snapshot(s["user"]=="reviewer"))
            if path=="/api/search":
                q=parse_qs(p.query).get("q",[""])[0][:200]
                return self.reply(200,{"documents":app.store.documents(q)})
            if path=="/api/export":
                if s["user"]!="reviewer":return self.reply(403,{"error":"Reviewer role required"})
                data=app.store.snapshot(True);data["audit_chain_valid"]=app.store.verify_audit()
                # Unreviewed text stays in the local workspace.
                data["drafts"]=[d for d in data["drafts"] if d["status"]=="approved"]
                return self.reply(200,data,headers={"Content-Disposition":'attachment; filename="pixie-works-synthetic-export.json"'})
            self.reply(404,{"error":"Not found"})
        def do_POST(self):
            path=urlparse(self.path).path
            try:
                data=self.data()
                if path=="/api/login":
                    token=app.login(require_text(data,"user",30),require_text(data,"password",200))
                    if not token:return self.reply(401,{"error":"Invalid credentials"})
                    s=app.session(token)
                    return self.reply(200,{"user":s["user"],"csrf":s["csrf"]},headers={"Set-Cookie":f"pw_session={token}; HttpOnly; SameSite=Strict; Path=/; Max-Age={TTL}"})
                token=self.token();s=app.session(token)
                if not s:return self.reply(401,{"error":"Login required"})
                if not hmac.compare_digest(self.headers.get("X-CSRF-Token","").encode(),s["csrf"].encode()):return self.reply(403,{"error":"Invalid CSRF token"})
                user=s["user"]
                if path=="/api/logout":
                    app.logout(token);return self.reply(200,{"ok":True},headers={"Set-Cookie":"pw_session=; HttpOnly; SameSite=Strict; Path=/; Max-Age=0"})
                if path=="/api/documents":
                    id=app.store.add_document(user,require_text(data,"title",150),require_text(data,"body",10000),require_text(data,"category",80))
                    return self.reply(201,{"id":id})
                if path=="/api/drafts":
                    return self.reply(201,{"id":app.store.create_draft(user,int(data.get("document_id",0)))})
                if path=="/api/review":
                    if user!="reviewer":return self.reply(403,{"error":"Reviewer role required"})
                    app.store.review(user,int(data.get("id",0)),require_text(data,"status",20));return self.reply(200,{"ok":True})
                if path=="/api/tasks":
                    return self.reply(201,{"id":app.store.add_task(user,require_text(data,"title",150),require_text(data,"owner",80))})
                if path=="/api/tasks/complete":
                    app.store.complete_task(user,int(data.get("id",0)));return self.reply(200,{"ok":True})
                self.reply(404,{"error":"Not found"})
            except (ValueError,TypeError,KeyError,UnicodeError) as exc:self.reply(400,{"error":str(exc)})
            except LookupError as exc:self.reply(404,{"error":str(exc)})
    return Handler

def main():
    p=argparse.ArgumentParser(description="Pixie WORKS isolated synthetic administrative demo")
    p.add_argument("--port",type=int,default=8765);p.add_argument("--db",default="data/demo.sqlite")
    p.add_argument("--host",default="127.0.0.1",choices=["127.0.0.1","0.0.0.0"])
    a=p.parse_args();app=Application(a.db,os.environ.get("PIXIE_OPERATOR_PASSWORD"),os.environ.get("PIXIE_REVIEWER_PASSWORD"))
    if a.host=="0.0.0.0" and not all(os.environ.get(k) for k in ("PIXIE_OPERATOR_PASSWORD","PIXIE_REVIEWER_PASSWORD")):p.error("Set both role passwords before container binding")
    server=ThreadingHTTPServer((a.host,a.port),handler(app))
    print(f"Pixie WORKS: http://127.0.0.1:{a.port} | synthetic data only",flush=True)
    for role,password in app.passwords.items():
        print(f"{role}: {password}" if not os.environ.get(f"PIXIE_{role.upper()}_PASSWORD") else f"{role}: password supplied by environment",flush=True)
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:server.server_close()

if __name__=="__main__":main()
