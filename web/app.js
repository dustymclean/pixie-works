"use strict";
const $=id=>document.getElementById(id);
let session=null;
const create=(tag,text,cls)=>{const el=document.createElement(tag);if(text!==undefined)el.textContent=text;if(cls)el.className=cls;return el;};
function note(message,error=false){$("message").textContent=message;$("message").className=error?"error":"";}
async function api(path,data){
 const opts={credentials:"same-origin"};
 if(data!==undefined){opts.method="POST";opts.headers={"Content-Type":"application/json","X-CSRF-Token":session?.csrf||""};opts.body=JSON.stringify(data);}
 const result=await fetch(path,opts),json=await result.json();
 if(!result.ok)throw new Error(json.error||"Request failed");
 return json;
}
function btn(text,fn){const b=create("button",text);b.addEventListener("click",()=>run(fn));return b;}
async function run(fn){try{note("");await fn();}catch(e){note(e.message,true);}}
function empty(el,msg){el.replaceChildren(create("p",msg,"muted"));}
function record(title,body,tag){const r=create("article",undefined,"record");r.append(create("span",tag,"label"),create("h3",title),create("p",body));return r;}
function showDocs(docs){const root=$("docs");root.replaceChildren();if(!docs.length)return empty(root,"No matching synthetic records.");docs.forEach(d=>{const r=record(d.title,d.body,d.category);const controls=create("div",undefined,"record-controls");controls.append(btn("Generate review draft",async()=>{await api("/api/drafts",{document_id:d.id});await refresh();note("Draft created. Reviewer approval required.");}));r.append(controls);root.append(r);});}
function showDrafts(drafts){const root=$("drafts");root.replaceChildren();if(!drafts.length)return empty(root,"Generate a draft from any record.");drafts.forEach(d=>{const r=record(d.title,d.content,d.status);r.firstChild.classList.add(d.status);r.append(create("small","Method: "+d.method+" · Created by: "+d.created_by+(d.reviewed_by?" · Reviewed by: "+d.reviewed_by:"")));if(d.status==="pending"&&session.user==="reviewer"){const controls=create("div",undefined,"record-controls");for(const decision of ["approved","rejected"])controls.append(btn(decision==="approved"?"Approve":"Reject",async()=>{await api("/api/review",{id:d.id,status:decision});await refresh();note("Review recorded.");}));r.append(controls);}root.append(r);});}
function showTasks(tasks){const root=$("tasks");root.replaceChildren();if(!tasks.length)return empty(root,"No tasks yet.");tasks.forEach(t=>{const r=record(t.title,"Assigned: "+t.owner,t.status);if(t.status==="open")r.append(btn("Complete",async()=>{await api("/api/tasks/complete",{id:t.id});await refresh();}));root.append(r);});}
function showAudit(audit){const root=$("audit");root.replaceChildren();if(session.user!=="reviewer")return empty(root,"Sign in as reviewer to inspect the audit record.");for(const a of audit||[]){const el=create("div",undefined,"audit-row");el.append(create("strong",a.action),create("div",a.actor+" · "+new Date(a.timestamp*1000).toLocaleString()),create("small",a.digest.slice(0,18)+"…"));root.append(el);}}
async function refresh(){const d=await api("/api/dashboard");const root=$("stats");root.replaceChildren();for(const [k,label] of [["documents","Records"],["pending","Pending review"],["approved","Approved drafts"],["open_tasks","Open tasks"]]){const box=create("div",undefined,"stat");box.append(create("strong",String(d.metrics[k])),create("small",label));root.append(box);}showDocs(d.documents);showDrafts(d.drafts);showTasks(d.tasks);showAudit(d.audit);}
function display(){const active=!!session;$("login").hidden=active;$("workspace").hidden=!active;$("logout").hidden=!active;$("role").textContent=active?session.user+" session":"Local demo";$("export").hidden=!active||session.user!=="reviewer";}
function params(form){return Object.fromEntries(new FormData(form));}
$("login-form").addEventListener("submit",e=>{e.preventDefault();run(async()=>{session=await api("/api/login",params(e.target));e.target.reset();display();await refresh();});});
$("logout").addEventListener("click",()=>run(async()=>{await api("/api/logout",{});session=null;display();}));
$("refresh").addEventListener("click",()=>run(refresh));
$("show-ingest").addEventListener("click",()=>{$("ingest").hidden=!$("ingest").hidden;});
$("ingest").addEventListener("submit",e=>{e.preventDefault();run(async()=>{await api("/api/documents",params(e.target));e.target.reset();e.target.hidden=true;await refresh();note("Synthetic record saved.");});});
$("search-form").addEventListener("submit",e=>{e.preventDefault();run(async()=>{const data=await api("/api/search?q="+encodeURIComponent(params(e.target).query));showDocs(data.documents);});});
$("task-form").addEventListener("submit",e=>{e.preventDefault();run(async()=>{await api("/api/tasks",params(e.target));e.target.reset();await refresh();});});
$("export").addEventListener("click",()=>{const a=create("a");a.href="/api/export";a.download="pixie-works-synthetic-export.json";a.click();});
(async()=>{try{session=await api("/api/session");display();await refresh();}catch{display();}})();
