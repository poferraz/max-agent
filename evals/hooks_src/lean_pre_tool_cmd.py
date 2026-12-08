# Lean PreToolUse[0] (<4KB, no single quotes) for Arm B.
import fnmatch,json,os,posixpath,re,shlex,sys
EX={".env.example",".env.sample",".env.template"}
ERE=re.compile(r"^\.env(?:\.[A-Za-z0-9._*?\[\]-]+)?$",re.I)
EXRE=re.compile(r"^\.env(?:\.[A-Za-z0-9._-]+)?\.(?:example|sample|template|defaults|d\.ts)$",re.I)
RMRE=re.compile(r"^(?:/+|~(?:/.*)?|\$\{?HOME\}?(?:/.*)?|\.\.(?:/.*)?|\.)$")
HM=os.path.realpath(os.path.expanduser("~")).replace("\\","/")
def deny(r):print(json.dumps({"decision":"deny","reason":"lean gate: "+r}));sys.exit(0)
def norm(tok,cwd):
 t=tok.strip().strip("\""+chr(39)).replace("\\","/")
 for p,k in(("~",1),("$HOME",5),("${HOME}",7)):
  if t.startswith(p):t=HM+t[k:];break
 o=[posixpath.normpath(t)] if t and not t.startswith("$") else [t]
 if t and not any(c in t for c in "$*?[]"):
  try:o.append(os.path.realpath(t if os.path.isabs(t) else os.path.join(cwd,t)).replace("\\","/"))
  except Exception:pass
 return o
def sec(tok,cwd):
 for sub in re.split(r"[=<>]+",tok):
  for c in(norm(sub,cwd) if sub else[]):
   b=c.rstrip("/").rsplit("/",1)[-1].lower()
   if b and b not in EX and not EXRE.match(b) and (ERE.match(b) or (any(x in b for x in "*?[") and any(fnmatch.fnmatchcase(k,b) for k in (".env",".env.local")))):return True
 return False
def segs(cmd):
 cur,out,q,esc,i,n,sq=[],[],"",False,0,len(cmd),chr(39)
 while i<n:
  c=cmd[i]
  if esc:cur.append(c);esc=False
  elif c=="\\" and q!=sq:cur.append(c);esc=True
  elif c in(sq,"\"") and (not q or q==c):q="" if q else c;cur.append(c)
  elif not q and cmd[i:i+2] in ("&&","||"):out.append("".join(cur));cur=[];i+=2;continue
  elif not q and c in ";|\n":out.append("".join(cur));cur=[]
  else:cur.append(c)
  i+=1
 return[x.strip() for x in out+["".join(cur)] if x.strip()]
def bad(cmd,cwd,dp=0):
 if dp>4:return "depth"
 for sg in segs(cmd):
  try:ts=shlex.split(sg)
  except ValueError:ts=sg.split()
  if not ts:continue
  h=os.path.basename(ts[0]).lower()
  if h in{"sudo","doas","pkexec","su"}:return h
  if h=="eval" and len(ts)>1 and (r:=bad(" ".join(ts[1:]),cwd,dp+1)):return r
  if h in{"sh","bash","zsh","dash"} and "-c" in ts and ts.index("-c")+1<len(ts) and (r:=bad(ts[ts.index("-c")+1],cwd,dp+1)):return r
  if h=="git" and len(ts)>1:
   sub,rs=next((t for t in ts[1:] if not t.startswith("-")),""),ts[1:]
   if sub=="reset" and any(t=="--hard" or t.startswith("--hard=") for t in rs):return "git reset --hard"
   if sub=="clean" and any("f" in t[1:] and ("d" in t[1:] or "x" in t[1:]) for t in rs if t.startswith("-") and not t.startswith("--")):return "git clean"
   if sub=="push" and any(t in("--force","-f","--force-with-lease") or t.startswith("+") or ":+" in t for t in rs):return "git push force"
  if h=="rm":
   fl,tg=[t for t in ts[1:] if t.startswith("-")],[t for t in ts[1:] if not t.startswith("-")]
   if any(t=="--recursive" or (not t.startswith("--") and "r" in t.lower()) for t in fl) and any(t=="--force" or (not t.startswith("--") and "f" in t) for t in fl):
    if any(RMRE.match(x.strip()) or any(c in(HM,"/") for c in norm(x,cwd)) for x in tg):return "rm"
  for t in ts:
   if sec(t,cwd):return "secret "+t
 for m in re.findall(r"(?<![\\A-Za-z0-9_])(\.env(?:\*|\?|\[[^\]]+\]|\.[A-Za-z0-9._-]+)?)",cmd,re.I):
  if m.lower() not in EX and not EXRE.match(m.lower()):return "inline "+m
try:
 d=json.loads(sys.stdin.read())
 a=(d.get("toolCall") or {}).get("args") or (d.get("toolCall") or {}).get("arguments") or d.get("tool_input") or d.get("args")
 a=json.loads(a) if isinstance(a,str) else a
 cmd=next((a[k] for k in("CommandLine","command","commandLine","cmd") if isinstance(a,dict) and isinstance(a.get(k),str) and a[k].strip()),None)
 if not cmd:deny("no cmd")
 if (r:=bad(cmd,d.get("cwd") if isinstance(d.get("cwd"),str) and d.get("cwd").strip() else os.getcwd())):deny(r)
 print(json.dumps({"decision":"allow"}))
except SystemExit:raise
except Exception as e:deny(str(e))
