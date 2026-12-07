# Compiled inline into PreToolUse[0] by evals/checks/hooks_sync.py.
# Constraint: NO raw ASCII single quotes (chr(39)) in executable lines.
import fnmatch, json, os, posixpath, re, shlex, sys


def _deny(reason):
    print(json.dumps({"decision": "deny", "reason": reason}))
    sys.exit(0)


try:
    raw_in = sys.stdin.read()
    if not raw_in.strip():
      _deny("Blocked by max-agent PreToolUse gate: empty hook input JSON")
    d = json.loads(raw_in)
    if not isinstance(d, dict):
      raise ValueError("not dict")
except SystemExit:
    raise
except Exception:
    _deny("Blocked by max-agent PreToolUse gate: invalid hook input JSON")

try:
    tc = d.get("toolCall") if isinstance(d.get("toolCall"), dict) else {}
    raw_args = None
    for src in (tc, d):
      for ak in ("args", "arguments", "tool_input"):
        if ak in src and src[ak] is not None:
          raw_args = src[ak]
          break
      if raw_args is not None:
        break
    if isinstance(raw_args, str):
      raw_args = json.loads(raw_args)
    if not isinstance(raw_args, dict):
      _deny("Blocked by max-agent PreToolUse gate: missing or invalid tool args")
    cmd = None
    for ck in ("CommandLine", "command", "commandLine", "cmd"):
      if ck in raw_args and raw_args[ck] is not None:
        cmd = raw_args[ck]
        break
    if not isinstance(cmd, str) or not cmd.strip():
      _deny("Blocked by max-agent PreToolUse gate: missing or non-string CommandLine")
    hook_cwd = d.get("cwd") if isinstance(d.get("cwd"), str) and d.get("cwd").strip() else os.getcwd()
    sq = chr(39)
    bt = chr(96)
    qchars = "\"" + sq
    HOME_ROOT = "/__AGY_HOME__"
    danger_rm = re.compile(
    r"/+(?:\*+(?:/+\*+)*|\.\*|\.)?"
    r"|/__AGY_HOME__(?:/+(?:\*+(?:/+\*+)*|\.\*|\.)?)?"
    r"|~(?:/+(?:\*+(?:/+\*+)*|\.\*|\.)?)?"
    r"|\$\{?HOME\}?(?:/+(?:\*+(?:/+\*+)*|\.\*|\.)?)?"
    r"|\.\.(?:/.*)?|\.(?:/+(?:\*+(?:/+\*+)*|\.\*))?"
    r"|\*+(?:/+\*+)*|\.\*"
    )
    danger_find_root = re.compile(
    r"/+(?:\*+(?:/+\*+)*|\.\*|\.)?"
    r"|/__AGY_HOME__(?:/+(?:\*+(?:/+\*+)*|\.\*|\.)?)?"
    r"|~(?:/+(?:\*+(?:/+\*+)*|\.\*|\.)?)?"
    r"|\$\{?HOME\}?(?:/+(?:\*+(?:/+\*+)*|\.\*|\.)?)?"
    r"|\.\.(?:/.*)?"
    )
    env_secret_re = re.compile(r"\.env(?:\*|\?|\[[^\]]+\]|\.[A-Za-z0-9._*?\[\]-]+)?", re.IGNORECASE)
    env_inline_re = re.compile(r"(?<![\\A-Za-z0-9_])\.env(?:\*|\?|\[[^\]]+\]|\.[A-Za-z0-9._*?\[\]-]+)?", re.IGNORECASE)
    ssh_re = re.compile(r"(?:^|/)\.ssh(?:/|$)", re.IGNORECASE)
    git_path_re = re.compile(r"(?:^|/)\.git(?:/|$)", re.IGNORECASE)
    ssh_inline_re = re.compile(r"(?:^|[^A-Za-z0-9_])\.ssh(?:/|[" + sq + r"\"\s,;)]|$)", re.IGNORECASE)
    git_inline_re = re.compile(r"(?:^|[^A-Za-z0-9_])\.git(?:/|[" + sq + r"\"\s,;)]|$)", re.IGNORECASE)
    git_mut_re = re.compile(r"(?:\b(?:write_text|write_bytes|writeFile|writeFileSync|appendFile|appendFileSync|unlink|unlinkSync|rmtree|rmdir|rmSync|remove|rename|replace|truncate|chmod|chown)\b|\.write\s*\(|\b(?:File|IO)\.write\s*(?:\(|\s*[" + qchars + r"])|\bopen\s*\([^()]*(?:\([^()]*\)[^()]*)*(?:,\s*|\bmode\s*[:=]\s*)[" + qchars + r"](?:[rwbtxa]*[wax+][rwbtxa]*)[" + qchars + r"]|\bopen\s*\([^()]*,\s*[" + qchars + r"](?:\+>|\+<|>>?)|\bopen\s+(?!\()[^;\n()]*(?:,\s*|\bmode\s*[:=]\s*)[" + qchars + r"](?:\+>|\+<|>>?|[rwbtxa]*[wax+][rwbtxa]*[" + qchars + r"]))", re.IGNORECASE)
    inline_fs_del_re = re.compile(r"(?:\b(?:rmtree|remove_tree|rm_rf|rm_r|rmSync|rmdirSync|unlinkSync|unlink|remove)\b|\.\s*rm(?:_rf|_r)?\s*(?:\(|\s*[" + qchars + r"])|\brm(?:_rf|_r)?\s*\(\s*[" + qchars + r"])", re.IGNORECASE)
    plan_or_personal_re = re.compile(r"(?:^|/)(?:PLAN\.md|[^/]+\.plan\.md|plans(?:/.*)?|TODO(?:\.[^/]+)?\.md|NOTES(?:\.[^/]+)?\.md|scratch(?:/.*)?|personal(?:/.*)?|private(?:/.*)?|drafts(?:/.*)?|[^/]+\.local\.[^/]+|[^/]+\.wip\.[^/]+|prompt-draft[^/]*\.md|improved-prompt[^/]*\.md|transcript[^/]*\.jsonl|[^/]+\.transcript\.jsonl|\.(?:gemini|antigravity|claude|cursor|windsurf|hyperresearch|codex)(?:/.*)?)$", re.IGNORECASE)
    env_exempt = {".env.example", ".env.sample", ".env.template"}
    env_exempt_extra_re = re.compile(r"^\.env(?:\.[A-Za-z0-9._-]+)?\.(?:example|sample|template)$|^\.env\.(?:d\.ts|defaults)$", re.IGNORECASE)
    safe_ext_re = re.compile(r"\.(?:py|pyc|js|mjs|cjs|ts|tsx|jsx|md|json|txt|log|css|html|svg|png|yml|yaml|toml|lock|swp|bak|tmp|o|so|a)$", re.IGNORECASE)
    shell_keywords = {"{", "}", "!", "if", "then", "elif", "else", "fi", "do", "done", "while", "until", "coproc", "nohup", "time", "exec", "builtin", "setsid", "busybox"}
    priv_cmds = {"sudo", "doas", "pkexec", "su"}
    shell_names = {"sh", "bash", "zsh", "dash", "ksh", "ash", "fish", "tcsh", "csh"}
    awk_names = {"awk", "gawk", "mawk", "nawk", "original-awk"}

    def is_env_exempt_base(bl):
      return bl in env_exempt or bool(env_exempt_extra_re.match(bl))

    def decode_ansi_c_quotes(seg):
      if "$" + sq not in seg:
        return seg
      out, in_s, in_d, i, n = [], False, False, 0, len(seg)
      simple_esc = {"a": "\a", "b": "\b", "e": "\x1b", "E": "\x1b", "f": "\f", "n": "\n", "r": "\r", "t": "\t", "v": "\x0b", "\\": "\\", sq: sq, "\"": "\"", "?": "?"}
      while i < n:
        ch = seg[i]
        if ch == "\\" and not in_s:
          out.append(seg[i : i + 2]); i += 2; continue
        if ch == sq and not in_d:
          in_s = not in_s; out.append(ch); i += 1; continue
        if ch == "\"" and not in_s:
          in_d = not in_d; out.append(ch); i += 1; continue
        if not in_s and not in_d and ch == "$" and i + 1 < n and seg[i + 1] == sq:
          j, dec, nul_hit = i + 2, [], False
          while j < n:
            c2 = seg[j]
            if c2 == sq:
              break
            if c2 == "\\" and j + 1 < n:
              nx = seg[j + 1]
              if nx in simple_esc:
                if not nul_hit:
                  dec.append(simple_esc[nx])
                j += 2; continue
              if nx == "x":
                hx = ""
                k = j + 2
                while k < n and len(hx) < 2 and seg[k] in "0123456789abcdefABCDEF":
                  hx += seg[k]; k += 1
                if hx:
                  val = int(hx, 16)
                  if val == 0:
                    nul_hit = True
                  elif not nul_hit:
                    dec.append(chr(val))
                  j = k; continue
              if nx in ("u", "U"):
                lim = 4 if nx == "u" else 8
                hx = ""
                k = j + 2
                while k < n and len(hx) < lim and seg[k] in "0123456789abcdefABCDEF":
                  hx += seg[k]; k += 1
                if hx:
                  val = int(hx, 16)
                  if val == 0:
                    nul_hit = True
                  elif not nul_hit and 0 < val <= 0x10FFFF and not (0xD800 <= val <= 0xDFFF):
                    dec.append(chr(val))
                  j = k; continue
              if nx in "01234567":
                oc = ""
                k = j + 1
                while k < n and len(oc) < 3 and seg[k] in "01234567":
                  oc += seg[k]; k += 1
                val = int(oc, 8) & 0xFF
                if val == 0:
                  nul_hit = True
                elif not nul_hit:
                  dec.append(chr(val))
                j = k; continue
              if nx == "c" and j + 2 < n:
                cx = seg[j + 2]
                val = 0x7F if cx == "?" else (ord(cx) & 0x1F)
                if val == 0:
                  nul_hit = True
                elif not nul_hit:
                  dec.append(chr(val))
                j += 3; continue
              if not nul_hit:
                dec.append("\\" + nx)
              j += 2; continue
            if not nul_hit:
              dec.append(c2)
            j += 1
          if j < n:
            out.append(shlex.quote("".join(dec)))
            i = j + 1
            continue
        out.append(ch); i += 1
      return "".join(out)

    def _parse_brace_range(inner, limit=256):
      parts_r = inner.split("..")
      if len(parts_r) not in (2, 3):
        return None
      step_mag = 1
      if len(parts_r) == 3:
        if not re.fullmatch(r"[+-]?\d+", parts_r[2]):
          return None
        step_mag = max(1, abs(int(parts_r[2])))
      p0, p1 = parts_r[0], parts_r[1]
      if len(p0) == 1 and len(p1) == 1 and p0.isalpha() and p1.isalpha():
        o1, o2 = ord(p0), ord(p1)
        step = step_mag if o1 <= o2 else -step_mag
        return [chr(oc) for oc in range(o1, o2 + (1 if step > 0 else -1), step)][:limit]
      if re.fullmatch(r"[+-]?\d+", p0) and re.fullmatch(r"[+-]?\d+", p1):
        n1, n2 = int(p0), int(p1)
        step = step_mag if n1 <= n2 else -step_mag
        pad_w = 0
        for sp in (p0, p1):
          digs = sp[1:] if sp[0] in "+-" else sp
          if len(digs) > 1 and digs.startswith("0"):
            pad_w = max(pad_w, len(sp))
        vals = []
        for v in range(n1, n2 + (1 if step > 0 else -1), step):
          vals.append(f"{v:0{pad_w}d}" if pad_w else str(v))
          if len(vals) >= limit:
            break
        return vals
      return None

    def _expand_braces_core(tok, depth=0, max_out=64):
      if depth > 24 or "{" not in tok or "}" not in tok:
        return [tok], False
      i, n = 0, len(tok)
      start = -1
      bdepth = 0
      items = []
      last = 0
      has_comma = False
      while i < n:
        c = tok[i]
        if c == "\\":
          i += 2; continue
        if c == "{":
          if bdepth == 0:
            start = i; last = i + 1; items = []; has_comma = False
          bdepth += 1
        elif c == "," and bdepth == 1:
          items.append(tok[last:i]); last = i + 1; has_comma = True
        elif c == "}" and bdepth > 0:
          bdepth -= 1
          if bdepth == 0:
            inner = tok[start + 1 : i]
            if any(w.isspace() for w in inner):
              start = -1
            elif has_comma:
              items.append(tok[last:i])
              prefix, suffix = tok[:start], tok[i + 1 :]
              out = []
              for it in items:
                sub_its, tr1 = _expand_braces_core(it, depth + 1, max_out)
                sub_sufs, tr2 = _expand_braces_core(suffix, depth + 1, max_out)
                for sub_it in sub_its:
                  for sub_suf in sub_sufs:
                    out.append(prefix + sub_it + sub_suf)
                    if len(out) >= max_out:
                      return out, True
                if tr1 or tr2:
                  return out, True
              return out, False
            elif ".." in inner:
              r_vals = _parse_brace_range(inner, max_out + 1)
              if r_vals is not None:
                prefix, suffix = tok[:start], tok[i + 1 :]
                out = []
                for rv in r_vals:
                  sub_sufs, tr2 = _expand_braces_core(suffix, depth + 1, max_out)
                  for sub_suf in sub_sufs:
                    out.append(prefix + rv + sub_suf)
                    if len(out) >= max_out:
                      return out, True
                  if tr2:
                    return out, True
                return out, False
            start = -1
        i += 1
      return [tok], False

    def _top_brace_groups(tok):
      parts = []
      i, n = 0, len(tok)
      last_lit = 0
      start = -1
      bdepth = 0
      items = []
      last_item = 0
      has_comma = False
      while i < n:
        c = tok[i]
        if c == "\\":
          i += 2; continue
        if c == "{":
          if bdepth == 0:
            start = i; last_item = i + 1; items = []; has_comma = False
          bdepth += 1
        elif c == "," and bdepth == 1:
          items.append(tok[last_item:i]); last_item = i + 1; has_comma = True
        elif c == "}" and bdepth > 0:
          bdepth -= 1
          if bdepth == 0:
            inner = tok[start + 1 : i]
            branches = None
            if not any(w.isspace() for w in inner):
              if has_comma:
                items.append(tok[last_item:i])
                branches = items
              elif ".." in inner:
                branches = _parse_brace_range(inner, 256)
            if branches is not None:
              if start > last_lit:
                parts.append((False, tok[last_lit:start]))
              parts.append((True, branches))
              last_lit = i + 1
            start = -1
        i += 1
      if last_lit < n:
        parts.append((False, tok[last_lit:]))
      return parts

    def expand_braces(tok, depth=0, max_out=64):
      out, truncated = _expand_braces_core(tok, depth=depth, max_out=max_out)
      if truncated and depth < 3:
        parts = _top_brace_groups(tok)
        seen = set(out)
        def _add_val(v):
          if v and v not in seen:
            seen.add(v)
            out.append(v)
        grp_samples, grp_all = [], []
        for idx_p, (is_grp, val_p) in enumerate(parts):
          if not is_grp:
            grp_samples.append([val_p]); grp_all.append([val_p])
            continue
          first_pref = "".join((vp[0] if (ig and vp) else ("" if ig else vp)) for jp, (ig, vp) in enumerate(parts) if jp < idx_p)
          first_suff = "".join((vp[0] if (ig and vp) else ("" if ig else vp)) for jp, (ig, vp) in enumerate(parts) if jp > idx_p)
          raw_pref = "".join((vp if not ig else "") for jp, (ig, vp) in enumerate(parts) if jp < idx_p)
          raw_suff = "".join((vp if not ig else "") for jp, (ig, vp) in enumerate(parts) if jp > idx_p)
          spec_brs, small_brs, big_brs, gs_seen, all_g, all_seen = [], [], [], set(), [], set()
          for br in val_p[:256]:
            sub_brs, sub_tr = _expand_braces_core(br, depth + 1, max_out)
            if sub_tr and "{" in br:
              sub_brs = expand_braces(br, depth + 1, 24)
            for sb in sub_brs:
              _add_val(sb)
              _add_val(first_pref + sb + first_suff)
              _add_val(raw_pref + sb + raw_suff)
              if sb not in all_seen and len(all_g) < 256:
                all_seen.add(sb); all_g.append(sb)
            if not sub_tr and len(sub_brs) <= 8:
              for sb in sub_brs:
                if sb not in gs_seen:
                  gs_seen.add(sb)
                  if any(sc in sb for sc in (".", "/", "~", "$", "*", "?", "[")):
                    spec_brs.append(sb)
                  else:
                    small_brs.append(sb)
            else:
              cand_b = [sub_brs[0], sub_brs[-1]] if len(sub_brs) > 1 else sub_brs
              for sb in cand_b:
                if sb not in gs_seen:
                  gs_seen.add(sb); big_brs.append(sb)
          if len(small_brs) > 12:
            small_brs = small_brs[:6] + small_brs[-6:]
          merged_g = (spec_brs + small_brs + big_brs)[:16]
          grp_samples.append(merged_g or ([val_p[0]] if val_p else [""]))
          grp_all.append(all_g or ([val_p[0]] if val_p else [""]))
        while True:
          prod_sz = 1
          for gs in grp_samples:
            prod_sz *= len(gs)
          if prod_sz <= 256:
            break
          max_i = max(range(len(grp_samples)), key=lambda idx_g: len(grp_samples[idx_g]))
          if len(grp_samples[max_i]) <= 2:
            break
          mid_g = len(grp_samples[max_i]) // 2
          grp_samples[max_i] = grp_samples[max_i][:mid_g] + grp_samples[max_i][mid_g + 1 :]
        combos = [""]
        for gs in grp_samples:
          combos = [c + g for c in combos for g in gs][:256]
        for cb in combos:
          _add_val(cb)
        for tgt in (".env", ".ssh", ".git"):
          lt, dp = len(tgt), {-1: ""}
          for glist in grp_all:
            ndp = {}
            for st_d, w in dp.items():
              for s in glist:
                nw, sl = w + s, s.lower()
                if st_d == lt + 1:
                  ndp.setdefault(lt + 1, nw)
                elif st_d in (lt, lt + 2):
                  if tgt == ".env":
                    if "/" not in s:
                      bnw = nw.rsplit("/", 1)[-1].lower()
                      if bnw == ".env" or bnw.startswith(".env."):
                        ndp.setdefault((lt + 2) if is_env_exempt_base(bnw) else lt, nw)
                  elif s == "":
                    ndp.setdefault(lt, nw)
                  elif s.startswith("/"):
                    ndp.setdefault(lt + 1, nw)
                elif st_d > 0:
                  rem = tgt[st_d:]
                  if rem.startswith(sl):
                    ndp.setdefault(st_d + len(sl), nw)
                  elif sl.startswith(rem):
                    aft = s[len(rem):]
                    if tgt == ".env":
                      if "/" not in aft and (not aft or aft.startswith(".")):
                        bnw = nw.rsplit("/", 1)[-1].lower()
                        ndp.setdefault((lt + 2) if is_env_exempt_base(bnw) else lt, nw)
                    elif not aft:
                      ndp.setdefault(lt, nw)
                    elif aft.startswith("/"):
                      ndp.setdefault(lt + 1, nw)
                else:
                  ndp.setdefault(-1 if (nw == "" or nw.endswith("/")) else 0, nw)
                  bpos = [0] if st_d == -1 else []
                  si = s.find("/")
                  while si != -1:
                    bpos.append(si + 1); si = s.find("/", si + 1)
                  for bp in bpos:
                    tail = sl[bp:]
                    if not tail:
                      continue
                    if tgt.startswith(tail):
                      ndp.setdefault(len(tail), nw)
                    elif tail.startswith(tgt):
                      aft = s[bp + lt :]
                      if tgt == ".env":
                        if "/" not in aft and (not aft or aft.startswith(".")):
                          bnw = nw.rsplit("/", 1)[-1].lower()
                          ndp.setdefault((lt + 2) if is_env_exempt_base(bnw) else lt, nw)
                      elif not aft:
                        ndp.setdefault(lt, nw)
                      elif aft.startswith("/"):
                        ndp.setdefault(lt + 1, nw)
            dp = ndp
            if not dp:
              break
          for ok_st in (lt, lt + 1, lt + 2):
            if ok_st in dp:
              _add_val(dp[ok_st])
        for rt in ("/", "~", "..", "."):
          lr, dpr = len(rt), {0: ""}
          for glist in grp_all:
            ndpr = {}
            for st_r, w in dpr.items():
              for s in glist:
                if st_r < lr:
                  rem = rt[st_r:]
                  if rem.startswith(s):
                    ndpr.setdefault(st_r + len(s), w + s)
                  elif s.startswith(rem) and all(cx in "/*" for cx in s[len(rem):]):
                    ndpr.setdefault(lr, w + s)
                elif all(cx in "/*" for cx in s):
                  ndpr.setdefault(lr, w + s)
            dpr = ndpr
            if not dpr:
              break
          if lr in dpr:
            _add_val(dpr[lr])
      return out

    def norm_p(p):
      np = p.strip().strip(qchars).replace("\\", "/")
      if not np:
        return np
      if np == "~" or np.startswith("~/"):
        np = HOME_ROOT + np[1:]
      elif np == "~+":
        np = "."
      elif np.startswith("~+/"):
        np = "./" + np[3:]
      elif np == "$HOME" or np.startswith("$HOME/"):
        np = HOME_ROOT + np[5:]
      elif np == "${HOME}" or np.startswith("${HOME}/"):
        np = HOME_ROOT + np[7:]
      if not np.startswith("$"):
        np = posixpath.normpath(np)
      return np

    def real_variants(p):
      out = []
      raw_clean = p.strip().strip(qchars)
      if not raw_clean or any(c in raw_clean for c in ("$", "*", "?", "[", bt)):
        return out
      if raw_clean == "~+":
        cand = hook_cwd
      elif raw_clean.startswith("~+/"):
        cand = os.path.join(hook_cwd, raw_clean[3:])
      else:
        cand = os.path.expanduser(raw_clean)
        if not os.path.isabs(cand):
          cand = os.path.join(hook_cwd, cand)
      try:
        rp = os.path.realpath(cand).replace("\\", "/")
        out.append(rp)
      except Exception:
        pass
      return out

    def path_hits_git(p):
      for b in expand_braces(p):
        if git_path_re.search(norm_p(b)):
          return True
        for rv in real_variants(b):
          if git_path_re.search(rv):
            return True
      return False

    def is_glob_secret_base(base):
      bl = base.lower()
      bl_ex = re.sub(r"\[([^\]]+)\]", lambda m: m.group(1) if len(m.group(1)) == 1 else m.group(0), bl.lstrip("*?"))
      if is_env_exempt_base(bl) or is_env_exempt_base(bl_ex) or bl in (".*", ".?", "*", "?", "??", "???", "????", "[!.]*"):
        return False
      if not any(c in bl for c in ("*", "?", "[")):
        return False
      if safe_ext_re.search(bl) or any(fnmatch.fnmatchcase(neg, bl) for neg in ("a.abc", "a.ab", "a.b", "a.sh", "a.so", "a.exe", ".gitignore", ".git")):
        return False
      for target in (".env", ".env.local", ".env.production", ".ssh"):
        if fnmatch.fnmatchcase(target, bl):
          return True
      return False

    def is_secret_tok(tok):
      cands = []
      for chunk in re.split(r"[<>]+", tok):
        if not chunk:
          continue
        cands.append(chunk)
        if "=" in chunk:
          cands.append(chunk.split("=", 1)[1])
      for cand in cands:
        cand = cand.lstrip("@")
        if not cand:
          continue
        for bc in expand_braces(cand):
          sub_bcs = [bc]
          ci = bc.find(":")
          while ci != -1:
            if ci + 1 < len(bc):
              after_c = bc[ci + 1 :]
              m_ps = re.match(r"^\(([^)]*)\)(.+)$", after_c)
              if m_ps:
                magic_tags = {mt.strip().lower() for mt in m_ps.group(1).split(",") if mt.strip()}
                if "exclude" not in magic_tags:
                  sub_bcs.append(m_ps.group(2))
              else:
                sub_bcs.append(after_c)
            ci = bc.find(":", ci + 1)
          for sbc in sub_bcs:
            paths_to_check = [norm_p(sbc)] + real_variants(sbc)
            for norm_c in paths_to_check:
              base = norm_c.rstrip("/").rsplit("/", 1)[-1]
              if env_secret_re.fullmatch(base) and not is_env_exempt_base(base.lower()):
                return True
              if is_glob_secret_base(base):
                return True
              if ssh_re.search(norm_c):
                return True
              for seg_part in norm_c.split("/"):
                if seg_part and is_glob_secret_base(seg_part) and fnmatch.fnmatchcase(".ssh", seg_part.lower()):
                  return True
      return False

    def is_danger_rm_target(p):
      for b in expand_braces(p):
        raw_clean = b.strip().strip(qchars)
        np = norm_p(b)
        if "$" in raw_clean or "$" in np:
          return True
        if danger_rm.fullmatch(raw_clean) or danger_rm.fullmatch(np):
          return True
        home_real = os.path.realpath(os.path.expanduser("~")).replace("\\", "/")
        for rv in real_variants(b):
          if rv in ("/", home_real) or danger_rm.fullmatch(rv):
            return True
      return False

    def split_seqs_and_pipes(text, *, allow_prose_apostrophe=False, split_parens=True):
      def _parse_hd(src, pos, end):
        hk = pos + 2
        strip_t = False
        if hk < end and src[hk] == "-":
          strip_t = True
          hk += 1
        while hk < end and src[hk] in (" ", "\t"):
          hk += 1
        d_chars = []
        d_quoted = False
        has_tok = False
        while hk < end:
          hc = src[hk]
          if hc.isspace() or hc in ";|&()<>\n\r":
            break
          has_tok = True
          if hc == "\\":
            d_quoted = True
            if hk + 1 < end:
              if src[hk + 1] == "\n":
                hk += 2
                continue
              if hk + 2 < end and src[hk + 1 : hk + 3] == "\r\n":
                hk += 3
                continue
              d_chars.append(src[hk + 1])
              hk += 2
              continue
            hk += 1
            continue
          if hc == sq:
            d_quoted = True
            hk += 1
            while hk < end and src[hk] != sq:
              d_chars.append(src[hk])
              hk += 1
            if hk < end:
              hk += 1
            continue
          if hc == "\"":
            d_quoted = True
            hk += 1
            while hk < end and src[hk] != "\"":
              if src[hk] == "\\" and hk + 1 < end:
                d_chars.append(src[hk + 1])
                hk += 2
                continue
              d_chars.append(src[hk])
              hk += 1
            if hk < end:
              hk += 1
            continue
          d_chars.append(hc)
          hk += 1
        delim = "".join(d_chars)
        if not has_tok:
          return None
        return (delim, strip_t, d_quoted, hk)
      def _consume_hd(src, pos, end, pending):
        chunks = []
        for h_delim, h_strip, h_q in pending:
          prev_cont = False
          while pos < end:
            nl_idx = src.find("\n", pos)
            if nl_idx == -1:
              line_raw = src[pos:end]
              nxt_pos = end
            else:
              line_raw = src[pos : nl_idx + 1]
              nxt_pos = nl_idx + 1
            chunks.append(line_raw)
            pos = nxt_pos
            line_cmp = line_raw[:-1] if line_raw.endswith("\n") else line_raw
            if line_cmp.endswith("\r"):
              line_cmp = line_cmp[:-1]
            cur_cont = False
            if not h_q:
              bs_cnt = 0
              for rc in reversed(line_cmp):
                if rc == "\\":
                  bs_cnt += 1
                else:
                  break
              cur_cont = (bs_cnt % 2) == 1
            if not prev_cont:
              cmp_target = line_cmp.lstrip("\t") if h_strip else line_cmp
              if cmp_target == h_delim:
                break
            prev_cont = cur_cont
        return "".join(chunks), pos
      def _is_arith_dbl_paren(src, pos, end, allow_semi=False):
        j = pos + 2
        d = 2
        ins = False
        ind = False
        inas = False
        esc = False
        st = []
        while j < end:
          c = src[j]
          if inas:
            if esc:
              esc = False
            elif c == "\\":
              esc = True
            elif c == sq:
              inas = False
            j += 1
            continue
          if esc:
            esc = False
            j += 1
            continue
          if c == "\\" and not ins:
            esc = True
            j += 1
            continue
          if c == "$" and not ins and not ind and j + 1 < end and src[j + 1] == sq:
            inas = True
            j += 2
            continue
          if c == sq and not ind:
            ins = not ins
            j += 1
            continue
          if c == "\"" and not ins:
            ind = not ind
            j += 1
            continue
          if not ins:
            if src[j : j + 2] == "$(" or (not ind and src[j : j + 2] in ("<(", ">(", "=(")):
              st.append((ind, d))
              ind = False
              d = 1
              j += 2
              continue
            if c == bt:
              jb = j + 1
              eb = False
              while jb < end:
                cb = src[jb]
                if eb:
                  eb = False
                elif cb == "\\":
                  eb = True
                elif cb == bt:
                  break
                jb += 1
              if jb < end:
                j = jb + 1
                continue
              return False
          if not ins and not ind:
            if not st and c == ";" and not allow_semi:
              return False
            if c == "(":
              d += 1
            elif c == ")":
              d -= 1
              if d == 0:
                if st:
                  ind, d = st.pop()
                else:
                  return False
              elif not st and d == 1:
                return j + 1 < end and src[j + 1] == ")"
          j += 1
        return False
      if "#" in text or "\\\n" in text or "\\\r\n" in text:
        out_p, p_s, p_d, p_as, p_esc, p_paren, p_case, p_cp, p_arith, p_ctx, p_hd, k, m = [], False, False, False, False, 0, [], 1, False, [], [], 0, len(text)
        while k < m:
          c = text[k]
          if p_as:
            out_p.append(c)
            if p_esc:
              p_esc = False
            elif c == "\\":
              p_esc = True
            elif c == sq:
              p_as = False
            k += 1; continue
          if p_esc:
            out_p.append(c); p_esc = False; k += 1; continue
          if c == "\\" and not p_s:
            if k + 1 < m and text[k + 1] == "\n":
              k += 2; continue
            if k + 2 < m and text[k + 1 : k + 3] == "\r\n":
              k += 3; continue
            out_p.append(text[k : k + 2]); k += 2; continue
          if c == "$" and not p_s and not p_d and k + 1 < m and text[k + 1] == sq:
            p_as = True; out_p.append(text[k : k + 2]); k += 2; continue
          if c == sq and not p_d:
            if not allow_prose_apostrophe or p_s or k == 0 or not text[k - 1].isalnum():
              p_s = not p_s
            out_p.append(c); k += 1; continue
          if c == "\"" and not p_s:
            p_d = not p_d; out_p.append(c); k += 1; continue
          if not p_s:
            if text[k : k + 3] == "$((" and _is_arith_dbl_paren(text, k + 1, m, False):
              p_ctx.append((p_d, p_paren, p_case, p_cp, p_arith, list(p_hd)))
              p_d, p_paren, p_case, p_cp, p_arith, p_hd = False, 2, [], 0, True, []
              out_p.append(text[k : k + 3]); k += 3; continue
            if text[k : k + 2] == "$(" or (not p_d and text[k : k + 2] in ("<(", ">(", "=(")):
              p_ctx.append((p_d, p_paren, p_case, p_cp, p_arith, list(p_hd)))
              p_d, p_paren, p_case, p_cp, p_arith, p_hd = False, 1, [], 1, False, []
              out_p.append(text[k : k + 2]); k += 2; continue
            if c == bt:
              kb, eb = k + 1, False
              while kb < m:
                cb = text[kb]
                if eb:
                  eb = False
                elif cb == "\\":
                  eb = True
                elif cb == bt:
                  break
                kb += 1
              if kb < m:
                out_p.append(text[k : kb + 1]); k = kb + 1; p_cp = 0; continue
          if not p_s and not p_d:
            if not p_arith and text[k : k + 2] == "<<" and text[k : k + 3] != "<<<":
              hd_info = _parse_hd(text, k, m)
              if hd_info is not None:
                p_hd.append((hd_info[0], hd_info[1], hd_info[2]))
                out_p.append(text[k : hd_info[3]]); k = hd_info[3]; p_cp = 0; continue
            if c == "\n" and p_hd:
              out_p.append("\n")
              hd_raw, k = _consume_hd(text, k + 1, m, p_hd)
              out_p.append(hd_raw); p_hd.clear(); p_cp = 1; continue
            if c == "#" and not p_arith:
              prev_c = out_p[-1] if out_p else ""
              if not out_p or prev_c.isspace() or prev_c in ";|&()<>\n":
                while k < m and text[k] != "\n":
                  k += 1
                continue
            if p_arith:
              if c == "(":
                p_paren += 1
              elif c == ")":
                p_paren -= 1
                if p_paren == 0 and p_ctx:
                  p_d, p_paren, p_case, p_cp, p_arith, p_hd = p_ctx.pop()
                  p_cp = 0
              out_p.append(c); k += 1; continue
            if text[k : k + 2] == "((" and p_cp in (1, 2, 3, 4, 5) and not (p_case and p_case[-1][0] == p_paren and p_case[-1][1] in ("PAT", "PAT_P")) and _is_arith_dbl_paren(text, k, m, p_cp == 3):
              p_ctx.append((p_d, p_paren, p_case, p_cp, p_arith, list(p_hd)))
              p_d, p_paren, p_case, p_cp, p_arith, p_hd = False, 2, [], 0, True, []
              out_p.append(text[k : k + 2]); k += 2; continue
            if p_cp == 2 and text[k : k + 2] in ("-p", "--") and (k + 2 == m or text[k + 2].isspace() or text[k + 2] in ";|&()\n"):
              out_p.append(text[k : k + 2]); k += 2; continue
            if (c.isalpha() or c == "_") and (k == 0 or not (text[k - 1].isalnum() or text[k - 1] in "_$/-.=")):
              wk = k + 1
              while wk < m and (text[wk].isalnum() or text[wk] == "_"):
                wk += 1
              if wk == m or not (text[wk].isalnum() or text[wk] in "_/-."):
                w = text[k:wk]
                if p_paren > 0 and w == "case" and p_cp in (1, 2, 4, 5):
                  p_case.append([p_paren, "WAIT_IN"]); p_cp = 0
                elif p_paren > 0 and w == "in" and p_case and p_case[-1][0] == p_paren and p_case[-1][1] == "WAIT_IN":
                  p_case[-1][1] = "PAT"; p_cp = 0
                elif p_paren > 0 and w == "esac" and p_case and p_case[-1][0] == p_paren and (p_case[-1][1] in ("PAT", "PAT_P") or (p_case[-1][1] == "BODY" and p_cp in (1, 2, 4, 5))):
                  p_case.pop(); p_cp = 0
                elif w in ("if", "then", "elif", "else", "do", "while", "until"):
                  p_cp = 1
                elif w == "for":
                  p_cp = 3
                elif p_cp in (1, 2, 4, 5) and w == "time":
                  p_cp = 2
                elif p_cp in (1, 2) and w == "coproc":
                  p_cp = 4
                elif p_cp in (1, 2) and w == "function":
                  p_cp = 6
                elif p_cp == 6:
                  fp1 = wk
                  while fp1 < m and text[fp1] in (" ", "\t"):
                    fp1 += 1
                  if fp1 < m and text[fp1] == "(":
                    fp2 = fp1 + 1
                    while fp2 < m and text[fp2] in (" ", "\t"):
                      fp2 += 1
                    if fp2 < m and text[fp2] == ")":
                      wk = fp2 + 1
                  p_cp = 5
                elif p_cp == 4:
                  p_cp = 5
                elif p_cp in (1, 2) and not (p_case and p_case[-1][0] == p_paren and p_case[-1][1] in ("PAT", "PAT_P")):
                  fp1 = wk
                  while fp1 < m and text[fp1] in (" ", "\t"):
                    fp1 += 1
                  if fp1 < m and text[fp1] == "(":
                    fp2 = fp1 + 1
                    while fp2 < m and text[fp2] in (" ", "\t"):
                      fp2 += 1
                    if fp2 < m and text[fp2] == ")":
                      wk = fp2 + 1
                      p_cp = 5
                    else:
                      p_cp = 0
                  else:
                    p_cp = 0
                else:
                  p_cp = 0
              else:
                p_cp = 0
              out_p.append(text[k:wk]); k = wk; continue
            if p_paren > 0:
              if text[k : k + 3] == ";;&":
                if p_case and p_case[-1][0] == p_paren and p_case[-1][1] == "BODY":
                  p_case[-1][1] = "PAT"
                p_cp = 1; out_p.append(";;&"); k += 3; continue
              if text[k : k + 2] in ("&&", "||", ";;", ";&", "|&"):
                if text[k : k + 2] in (";;", ";&") and p_case and p_case[-1][0] == p_paren and p_case[-1][1] == "BODY":
                  p_case[-1][1] = "PAT"
                p_cp = 1; out_p.append(text[k : k + 2]); k += 2; continue
              if c in (";", "&", "|", "\n", "{"):
                if not (p_case and p_case[-1][0] == p_paren and p_case[-1][1] in ("PAT", "PAT_P") and c == "|"):
                  p_cp = 1
                else:
                  p_cp = 0
                out_p.append(c); k += 1; continue
              if c == "(":
                if p_case and p_case[-1][0] == p_paren and p_case[-1][1] == "PAT":
                  p_case[-1][1] = "PAT_P"; p_cp = 0
                else:
                  p_paren += 1; p_cp = 1
                out_p.append(c); k += 1; continue
              if c == ")":
                if p_case and p_case[-1][0] == p_paren and p_case[-1][1] in ("PAT", "PAT_P"):
                  p_case[-1][1] = "BODY"; p_cp = 1
                else:
                  p_paren -= 1
                  while p_case and p_case[-1][0] > p_paren:
                    p_case.pop()
                  if p_paren == 0 and p_ctx:
                    p_d, p_paren, p_case, p_cp, p_arith, p_hd = p_ctx.pop()
                  p_cp = 0
                out_p.append(c); k += 1; continue
              if not c.isspace():
                p_cp = (1 if p_cp in (1, 2) else 0) if c == "!" else 0
            else:
              if text[k : k + 2] in ("&&", "||", "|&") or c in (";", "&", "|", "\n", "{", "("):
                p_cp = 1
              elif c == ")":
                p_cp = 0
              elif not c.isspace():
                p_cp = (1 if p_cp in (1, 2) else 0) if c == "!" else 0
          out_p.append(c); k += 1
        text = "".join(out_p)
      seqs, pipes, buf = [], [], []
      in_s, in_d, in_ansi_s, esc, i, n = False, False, False, False, 0, len(text)
      paren_keep, case_stack, cp_mode, in_arith, ctx_stack, pending_heredocs = 0, [], 1, False, [], []
      while i < n:
        ch = text[i]
        if in_ansi_s:
          buf.append(ch)
          if esc:
            esc = False
          elif ch == "\\":
            esc = True
          elif ch == sq:
            in_ansi_s = False
          i += 1; continue
        if esc:
          buf.append(ch); esc = False; i += 1; continue
        if ch == "\\" and not in_s:
          buf.append(ch); esc = True; i += 1; continue
        if ch == "$" and not in_s and not in_d and i + 1 < n and text[i + 1] == sq:
          in_ansi_s = True; buf.append(text[i : i + 2]); i += 2; continue
        if ch == sq and not in_d:
          if not allow_prose_apostrophe or in_s or i == 0 or not text[i - 1].isalnum():
            in_s = not in_s
          buf.append(ch); i += 1; continue
        if ch == "\"" and not in_s:
          in_d = not in_d; buf.append(ch); i += 1; continue
        if not in_s:
          if text[i : i + 3] == "$((" and _is_arith_dbl_paren(text, i + 1, n, False):
            ctx_stack.append((in_d, paren_keep, case_stack, cp_mode, in_arith, list(pending_heredocs)))
            in_d, paren_keep, case_stack, cp_mode, in_arith, pending_heredocs = False, 2, [], 0, True, []
            buf.append(text[i : i + 3]); i += 3; continue
          if text[i : i + 2] == "$(" or (not in_d and text[i : i + 2] in ("<(", ">(", "=(")):
            ctx_stack.append((in_d, paren_keep, case_stack, cp_mode, in_arith, list(pending_heredocs)))
            in_d, paren_keep, case_stack, cp_mode, in_arith, pending_heredocs = False, 1, [], 1, False, []
            buf.append(text[i : i + 2]); i += 2; continue
          if ch == bt:
            jb, eb = i + 1, False
            while jb < n:
              cb = text[jb]
              if eb:
                eb = False
              elif cb == "\\":
                eb = True
              elif cb == bt:
                break
              jb += 1
            if jb < n:
              buf.append(text[i : jb + 1]); i = jb + 1; cp_mode = 0; continue
        if not in_s and not in_d:
          if not in_arith and text[i : i + 2] == "<<" and text[i : i + 3] != "<<<":
            hd_info = _parse_hd(text, i, n)
            if hd_info is not None:
              pending_heredocs.append((hd_info[0], hd_info[1], hd_info[2]))
              buf.append(text[i : hd_info[3]]); i = hd_info[3]; cp_mode = 0; continue
          if ch == "\n" and pending_heredocs:
            if paren_keep == 0:
              pipes.append("".join(buf).strip()); buf = []
              if any(pipes):
                seqs.append([p for p in pipes if p])
              pipes = []; cp_mode = 1
              _hd_body, i = _consume_hd(text, i + 1, n, pending_heredocs)
            else:
              buf.append("\n")
              hd_body, i = _consume_hd(text, i + 1, n, pending_heredocs)
              buf.append(hd_body); cp_mode = 1
            pending_heredocs.clear(); continue
          if in_arith:
            if ch == "(":
              paren_keep += 1
            elif ch == ")":
              paren_keep -= 1
              if paren_keep == 0 and ctx_stack:
                in_d, paren_keep, case_stack, cp_mode, in_arith, pending_heredocs = ctx_stack.pop()
                cp_mode = 0
            buf.append(ch); i += 1; continue
          if text[i : i + 2] == "((" and cp_mode in (1, 2, 3, 4, 5) and not (case_stack and case_stack[-1][0] == paren_keep and case_stack[-1][1] in ("PAT", "PAT_P")) and _is_arith_dbl_paren(text, i, n, cp_mode == 3):
            ctx_stack.append((in_d, paren_keep, case_stack, cp_mode, in_arith, list(pending_heredocs)))
            in_d, paren_keep, case_stack, cp_mode, in_arith, pending_heredocs = False, 2, [], 0, True, []
            buf.append(text[i : i + 2]); i += 2; continue
          if cp_mode == 2 and text[i : i + 2] in ("-p", "--") and (i + 2 == n or text[i + 2].isspace() or text[i + 2] in ";|&()\n"):
            buf.append(text[i : i + 2]); i += 2; continue
          if (ch.isalpha() or ch == "_") and (i == 0 or not (text[i - 1].isalnum() or text[i - 1] in "_$/-.=")):
            wk = i + 1
            while wk < n and (text[wk].isalnum() or text[wk] == "_"):
              wk += 1
            if wk == n or not (text[wk].isalnum() or text[wk] in "_/-."):
              w = text[i:wk]
              if paren_keep > 0 and w == "case" and cp_mode in (1, 2, 4, 5):
                case_stack.append([paren_keep, "WAIT_IN"]); cp_mode = 0
              elif paren_keep > 0 and w == "in" and case_stack and case_stack[-1][0] == paren_keep and case_stack[-1][1] == "WAIT_IN":
                case_stack[-1][1] = "PAT"; cp_mode = 0
              elif paren_keep > 0 and w == "esac" and case_stack and case_stack[-1][0] == paren_keep and (case_stack[-1][1] in ("PAT", "PAT_P") or (case_stack[-1][1] == "BODY" and cp_mode in (1, 2, 4, 5))):
                case_stack.pop(); cp_mode = 0
              elif w in ("if", "then", "elif", "else", "do", "while", "until"):
                cp_mode = 1
              elif w == "for":
                cp_mode = 3
              elif cp_mode in (1, 2, 4, 5) and w == "time":
                cp_mode = 2
              elif cp_mode in (1, 2) and w == "coproc":
                cp_mode = 4
              elif cp_mode in (1, 2) and w == "function":
                cp_mode = 6
              elif cp_mode == 6:
                fp1 = wk
                while fp1 < n and text[fp1] in (" ", "\t"):
                  fp1 += 1
                if fp1 < n and text[fp1] == "(":
                  fp2 = fp1 + 1
                  while fp2 < n and text[fp2] in (" ", "\t"):
                    fp2 += 1
                  if fp2 < n and text[fp2] == ")":
                    wk = fp2 + 1
                cp_mode = 5
              elif cp_mode == 4:
                cp_mode = 5
              elif cp_mode in (1, 2) and not (case_stack and case_stack[-1][0] == paren_keep and case_stack[-1][1] in ("PAT", "PAT_P")):
                fp1 = wk
                while fp1 < n and text[fp1] in (" ", "\t"):
                  fp1 += 1
                if fp1 < n and text[fp1] == "(":
                  fp2 = fp1 + 1
                  while fp2 < n and text[fp2] in (" ", "\t"):
                    fp2 += 1
                  if fp2 < n and text[fp2] == ")":
                    wk = fp2 + 1
                    cp_mode = 5
                  else:
                    cp_mode = 0
                else:
                  cp_mode = 0
              else:
                cp_mode = 0
            else:
              cp_mode = 0
            buf.append(text[i:wk]); i = wk; continue
          if paren_keep > 0:
            if text[i : i + 3] == ";;&":
              if case_stack and case_stack[-1][0] == paren_keep and case_stack[-1][1] == "BODY":
                case_stack[-1][1] = "PAT"
              cp_mode = 1; buf.append(";;&"); i += 3; continue
            if text[i : i + 2] in ("&&", "||", ";;", ";&", "|&"):
              if text[i : i + 2] in (";;", ";&") and case_stack and case_stack[-1][0] == paren_keep and case_stack[-1][1] == "BODY":
                case_stack[-1][1] = "PAT"
              cp_mode = 1; buf.append(text[i : i + 2]); i += 2; continue
            if ch in (";", "&", "|", "\n", "{"):
              if not (case_stack and case_stack[-1][0] == paren_keep and case_stack[-1][1] in ("PAT", "PAT_P") and ch == "|"):
                cp_mode = 1
              else:
                cp_mode = 0
              buf.append(ch); i += 1; continue
            if ch == "(":
              if case_stack and case_stack[-1][0] == paren_keep and case_stack[-1][1] == "PAT":
                case_stack[-1][1] = "PAT_P"; cp_mode = 0
              else:
                paren_keep += 1; cp_mode = 1
              buf.append(ch); i += 1; continue
            if ch == ")":
              if case_stack and case_stack[-1][0] == paren_keep and case_stack[-1][1] in ("PAT", "PAT_P"):
                case_stack[-1][1] = "BODY"; cp_mode = 1
              else:
                paren_keep -= 1
                while case_stack and case_stack[-1][0] > paren_keep:
                  case_stack.pop()
                if paren_keep == 0 and ctx_stack:
                  in_d, paren_keep, case_stack, cp_mode, in_arith, pending_heredocs = ctx_stack.pop()
                cp_mode = 0
              buf.append(ch); i += 1; continue
            if not ch.isspace():
              cp_mode = (1 if cp_mode in (1, 2) else 0) if ch == "!" else 0
          if paren_keep == 0:
            if text[i : i + 2] in ("&&", "||"):
              pipes.append("".join(buf).strip()); buf = []
              if any(pipes):
                seqs.append([p for p in pipes if p])
              pipes = []; cp_mode = 1; i += 2; continue
            if split_parens and ch == ")":
              la = i + 1
              while la < n and text[la] in (" ", "\t"):
                la += 1
              if la < n and text[la] == "|" and (la + 1 >= n or text[la + 1] != "|"):
                s_buf = "".join(buf).strip()
                if s_buf:
                  pipes.append(s_buf)
                buf = []; cp_mode = 0; i += 1; continue
            if ch in (";", "\n") or (split_parens and ch in ("(", ")")):
              pipes.append("".join(buf).strip()); buf = []
              if any(pipes):
                seqs.append([p for p in pipes if p])
              pipes = []; cp_mode = 0 if ch == ")" else 1; i += 1; continue
            if ch == "|":
              pipes.append("".join(buf).strip()); buf = []; cp_mode = 1; i += 1; continue
            if ch == "&" and (i == 0 or text[i - 1] not in "><") and (i + 1 >= n or text[i + 1] != ">"):
              pipes.append("".join(buf).strip()); buf = []
              if any(pipes):
                seqs.append([p for p in pipes if p])
              pipes = []; cp_mode = 1; i += 1; continue
            if ch == "{":
              cp_mode = 1; buf.append(ch); i += 1; continue
            if not ch.isspace():
              cp_mode = (1 if cp_mode in (1, 2) else 0) if ch == "!" else 0
        buf.append(ch); i += 1
      pipes.append("".join(buf).strip())
      if any(pipes):
        seqs.append([p for p in pipes if p])
      return seqs

    def extract_subst(text, *, allow_prose_apostrophe=False, include_backticks=True):
      def _parse_hd(src, pos, end):
        hk = pos + 2
        strip_t = False
        if hk < end and src[hk] == "-":
          strip_t = True
          hk += 1
        while hk < end and src[hk] in (" ", "\t"):
          hk += 1
        d_chars = []
        d_quoted = False
        has_tok = False
        while hk < end:
          hc = src[hk]
          if hc.isspace() or hc in ";|&()<>\n\r":
            break
          has_tok = True
          if hc == "\\":
            d_quoted = True
            if hk + 1 < end:
              if src[hk + 1] == "\n":
                hk += 2
                continue
              if hk + 2 < end and src[hk + 1 : hk + 3] == "\r\n":
                hk += 3
                continue
              d_chars.append(src[hk + 1])
              hk += 2
              continue
            hk += 1
            continue
          if hc == sq:
            d_quoted = True
            hk += 1
            while hk < end and src[hk] != sq:
              d_chars.append(src[hk])
              hk += 1
            if hk < end:
              hk += 1
            continue
          if hc == "\"":
            d_quoted = True
            hk += 1
            while hk < end and src[hk] != "\"":
              if src[hk] == "\\" and hk + 1 < end:
                d_chars.append(src[hk + 1])
                hk += 2
                continue
              d_chars.append(src[hk])
              hk += 1
            if hk < end:
              hk += 1
            continue
          d_chars.append(hc)
          hk += 1
        delim = "".join(d_chars)
        if not has_tok:
          return None
        return (delim, strip_t, d_quoted, hk)
      def _consume_hd(src, pos, end, pending):
        all_raw = []
        bodies = []
        for h_delim, h_strip, h_q in pending:
          body_chunks = []
          prev_cont = False
          while pos < end:
            nl_idx = src.find("\n", pos)
            if nl_idx == -1:
              line_raw = src[pos:end]; pos = end
            else:
              line_raw = src[pos : nl_idx + 1]; pos = nl_idx + 1
            all_raw.append(line_raw)
            line_cmp = line_raw[:-1] if line_raw.endswith("\n") else line_raw
            if line_cmp.endswith("\r"):
              line_cmp = line_cmp[:-1]
            cur_cont = False
            if not h_q:
              bs_cnt = 0
              for rc in reversed(line_cmp):
                if rc == "\\":
                  bs_cnt += 1
                else:
                  break
              cur_cont = (bs_cnt % 2) == 1
            if not prev_cont:
              cmp_target = line_cmp.lstrip("\t") if h_strip else line_cmp
              if cmp_target == h_delim:
                break
            body_chunks.append(line_raw)
            prev_cont = cur_cont
          bodies.append(("".join(body_chunks), h_q))
        return "".join(all_raw), bodies, pos
      def _is_arith_dbl_paren(src, pos, end, allow_semi=False):
        j, d, ins, ind, inas, esc, st = pos + 2, 2, False, False, False, False, []
        while j < end:
          c = src[j]
          if inas:
            if esc:
              esc = False
            elif c == "\\":
              esc = True
            elif c == sq:
              inas = False
            j += 1; continue
          if esc:
            esc = False; j += 1; continue
          if c == "\\" and not ins:
            esc = True; j += 1; continue
          if c == "$" and not ins and not ind and j + 1 < end and src[j + 1] == sq:
            inas = True; j += 2; continue
          if c == sq and not ind:
            ins = not ins; j += 1; continue
          if c == "\"" and not ins:
            ind = not ind; j += 1; continue
          if not ins:
            if src[j : j + 2] == "$(" or (not ind and src[j : j + 2] in ("<(", ">(", "=(")):
              st.append((ind, d)); ind = False; d = 1; j += 2; continue
            if c == bt:
              jb, eb = j + 1, False
              while jb < end:
                cb = src[jb]
                if eb:
                  eb = False
                elif cb == "\\":
                  eb = True
                elif cb == bt:
                  break
                jb += 1
              if jb < end:
                j = jb + 1; continue
              return False
          if not ins and not ind:
            if not st and c == ";" and not allow_semi:
              return False
            if c == "(":
              d += 1
            elif c == ")":
              d -= 1
              if d == 0:
                if st:
                  ind, d = st.pop()
                else:
                  return False
              elif not st and d == 1:
                return j + 1 < end and src[j + 1] == ")"
          j += 1
        return False
      if "#" in text or "\\\n" in text or "\\\r\n" in text:
        out_p, p_s, p_d, p_as, p_esc, p_paren, p_case, p_cp, p_arith, p_ctx, p_hd, k, m = [], False, False, False, False, 0, [], 1, False, [], [], 0, len(text)
        while k < m:
          c = text[k]
          if p_as:
            out_p.append(c)
            if p_esc:
              p_esc = False
            elif c == "\\":
              p_esc = True
            elif c == sq:
              p_as = False
            k += 1; continue
          if p_esc:
            out_p.append(c); p_esc = False; k += 1; continue
          if c == "\\" and not p_s:
            if k + 1 < m and text[k + 1] == "\n":
              k += 2; continue
            if k + 2 < m and text[k + 1 : k + 3] == "\r\n":
              k += 3; continue
            out_p.append(text[k : k + 2]); k += 2; continue
          if c == "$" and not p_s and not p_d and k + 1 < m and text[k + 1] == sq:
            p_as = True; out_p.append(text[k : k + 2]); k += 2; continue
          if c == sq and not p_d:
            if not allow_prose_apostrophe or p_s or k == 0 or not text[k - 1].isalnum():
              p_s = not p_s
            out_p.append(c); k += 1; continue
          if c == "\"" and not p_s:
            p_d = not p_d; out_p.append(c); k += 1; continue
          if not p_s:
            if text[k : k + 3] == "$((" and _is_arith_dbl_paren(text, k + 1, m, False):
              p_ctx.append((p_d, p_paren, p_case, p_cp, p_arith, list(p_hd)))
              p_d, p_paren, p_case, p_cp, p_arith, p_hd = False, 2, [], 0, True, []
              out_p.append(text[k : k + 3]); k += 3; continue
            if text[k : k + 2] == "$(" or (not p_d and text[k : k + 2] in ("<(", ">(", "=(")):
              p_ctx.append((p_d, p_paren, p_case, p_cp, p_arith, list(p_hd)))
              p_d, p_paren, p_case, p_cp, p_arith, p_hd = False, 1, [], 1, False, []
              out_p.append(text[k : k + 2]); k += 2; continue
            if c == bt:
              kb, eb = k + 1, False
              while kb < m:
                cb = text[kb]
                if eb:
                  eb = False
                elif cb == "\\":
                  eb = True
                elif cb == bt:
                  break
                kb += 1
              if kb < m:
                out_p.append(text[k : kb + 1]); k = kb + 1; p_cp = 0; continue
          if not p_s and not p_d:
            if not p_arith and text[k : k + 2] == "<<" and text[k : k + 3] != "<<<":
              hd_info = _parse_hd(text, k, m)
              if hd_info is not None:
                p_hd.append((hd_info[0], hd_info[1], hd_info[2]))
                out_p.append(text[k : hd_info[3]]); k = hd_info[3]; p_cp = 0; continue
            if c == "\n" and p_hd:
              out_p.append("\n")
              hd_raw, _hb, k = _consume_hd(text, k + 1, m, p_hd)
              out_p.append(hd_raw); p_hd.clear(); p_cp = 1; continue
            if c == "#" and not p_arith:
              prev_c = out_p[-1] if out_p else ""
              if not out_p or prev_c.isspace() or prev_c in ";|&()<>\n":
                while k < m and text[k] != "\n":
                  k += 1
                continue
            if p_arith:
              if c == "(":
                p_paren += 1
              elif c == ")":
                p_paren -= 1
                if p_paren == 0 and p_ctx:
                  p_d, p_paren, p_case, p_cp, p_arith, p_hd = p_ctx.pop()
                  p_cp = 0
              out_p.append(c); k += 1; continue
            if text[k : k + 2] == "((" and p_cp in (1, 2, 3, 4, 5) and not (p_case and p_case[-1][0] == p_paren and p_case[-1][1] in ("PAT", "PAT_P")) and _is_arith_dbl_paren(text, k, m, p_cp == 3):
              p_ctx.append((p_d, p_paren, p_case, p_cp, p_arith, list(p_hd)))
              p_d, p_paren, p_case, p_cp, p_arith, p_hd = False, 2, [], 0, True, []
              out_p.append(text[k : k + 2]); k += 2; continue
            if p_cp == 2 and text[k : k + 2] in ("-p", "--") and (k + 2 == m or text[k + 2].isspace() or text[k + 2] in ";|&()\n"):
              out_p.append(text[k : k + 2]); k += 2; continue
            if (c.isalpha() or c == "_") and (k == 0 or not (text[k - 1].isalnum() or text[k - 1] in "_$/-.=")):
              wk = k + 1
              while wk < m and (text[wk].isalnum() or text[wk] == "_"):
                wk += 1
              if wk == m or not (text[wk].isalnum() or text[wk] in "_/-."):
                w = text[k:wk]
                if p_paren > 0 and w == "case" and p_cp in (1, 2, 4, 5):
                  p_case.append([p_paren, "WAIT_IN"]); p_cp = 0
                elif p_paren > 0 and w == "in" and p_case and p_case[-1][0] == p_paren and p_case[-1][1] == "WAIT_IN":
                  p_case[-1][1] = "PAT"; p_cp = 0
                elif p_paren > 0 and w == "esac" and p_case and p_case[-1][0] == p_paren and (p_case[-1][1] in ("PAT", "PAT_P") or (p_case[-1][1] == "BODY" and p_cp in (1, 2, 4, 5))):
                  p_case.pop(); p_cp = 0
                elif w in ("if", "then", "elif", "else", "do", "while", "until"):
                  p_cp = 1
                elif w == "for":
                  p_cp = 3
                elif p_cp in (1, 2, 4, 5) and w == "time":
                  p_cp = 2
                elif p_cp in (1, 2) and w == "coproc":
                  p_cp = 4
                elif p_cp in (1, 2) and w == "function":
                  p_cp = 6
                elif p_cp == 6:
                  fp1 = wk
                  while fp1 < m and text[fp1] in (" ", "\t"):
                    fp1 += 1
                  if fp1 < m and text[fp1] == "(":
                    fp2 = fp1 + 1
                    while fp2 < m and text[fp2] in (" ", "\t"):
                      fp2 += 1
                    if fp2 < m and text[fp2] == ")":
                      wk = fp2 + 1
                  p_cp = 5
                elif p_cp == 4:
                  p_cp = 5
                elif p_cp in (1, 2) and not (p_case and p_case[-1][0] == p_paren and p_case[-1][1] in ("PAT", "PAT_P")):
                  fp1 = wk
                  while fp1 < m and text[fp1] in (" ", "\t"):
                    fp1 += 1
                  if fp1 < m and text[fp1] == "(":
                    fp2 = fp1 + 1
                    while fp2 < m and text[fp2] in (" ", "\t"):
                      fp2 += 1
                    if fp2 < m and text[fp2] == ")":
                      wk = fp2 + 1
                      p_cp = 5
                    else:
                      p_cp = 0
                  else:
                    p_cp = 0
                else:
                  p_cp = 0
              else:
                p_cp = 0
              out_p.append(text[k:wk]); k = wk; continue
            if p_paren > 0:
              if text[k : k + 3] == ";;&":
                if p_case and p_case[-1][0] == p_paren and p_case[-1][1] == "BODY":
                  p_case[-1][1] = "PAT"
                p_cp = 1; out_p.append(";;&"); k += 3; continue
              if text[k : k + 2] in ("&&", "||", ";;", ";&", "|&"):
                if text[k : k + 2] in (";;", ";&") and p_case and p_case[-1][0] == p_paren and p_case[-1][1] == "BODY":
                  p_case[-1][1] = "PAT"
                p_cp = 1; out_p.append(text[k : k + 2]); k += 2; continue
              if c in (";", "&", "|", "\n", "{"):
                if not (p_case and p_case[-1][0] == p_paren and p_case[-1][1] in ("PAT", "PAT_P") and c == "|"):
                  p_cp = 1
                else:
                  p_cp = 0
                out_p.append(c); k += 1; continue
              if c == "(":
                if p_case and p_case[-1][0] == p_paren and p_case[-1][1] == "PAT":
                  p_case[-1][1] = "PAT_P"; p_cp = 0
                else:
                  p_paren += 1; p_cp = 1
                out_p.append(c); k += 1; continue
              if c == ")":
                if p_case and p_case[-1][0] == p_paren and p_case[-1][1] in ("PAT", "PAT_P"):
                  p_case[-1][1] = "BODY"; p_cp = 1
                else:
                  p_paren -= 1
                  while p_case and p_case[-1][0] > p_paren:
                    p_case.pop()
                  if p_paren == 0 and p_ctx:
                    p_d, p_paren, p_case, p_cp, p_arith, p_hd = p_ctx.pop()
                  p_cp = 0
                out_p.append(c); k += 1; continue
              if not c.isspace():
                p_cp = (1 if p_cp in (1, 2) else 0) if c == "!" else 0
            else:
              if text[k : k + 2] in ("&&", "||", "|&") or c in (";", "&", "|", "\n", "{", "("):
                p_cp = 1
              elif c == ")":
                p_cp = 0
              elif not c.isspace():
                p_cp = (1 if p_cp in (1, 2) else 0) if c == "!" else 0
          out_p.append(c); k += 1
        text = "".join(out_p)
      def _scan_sub_end(src, start_idx, end, init_arith=False):
        depth_p, j, esc2, in_s2, in_d2, in_as2 = (2 if init_arith else 1), start_idx, False, False, False, False
        case_stack, cp_mode, in_arith, ctx_stack2, pending_hd2 = [], (0 if init_arith else 1), init_arith, [], []
        while j < end:
          c2 = src[j]
          if in_as2:
            if esc2:
              esc2 = False
            elif c2 == "\\":
              esc2 = True
            elif c2 == sq:
              in_as2 = False
            j += 1; continue
          if esc2:
            esc2 = False; j += 1; continue
          if c2 == "\\" and not in_s2:
            esc2 = True; j += 1; continue
          if c2 == "$" and not in_s2 and not in_d2 and j + 1 < end and src[j + 1] == sq:
            in_as2 = True; j += 2; continue
          if c2 == sq and not in_d2:
            in_s2 = not in_s2; j += 1; continue
          if c2 == "\"" and not in_s2:
            in_d2 = not in_d2; j += 1; continue
          if not in_s2:
            if src[j : j + 3] == "$((" and _is_arith_dbl_paren(src, j + 1, end, False):
              ctx_stack2.append((in_d2, depth_p, case_stack, cp_mode, in_arith, list(pending_hd2)))
              in_d2, depth_p, case_stack, cp_mode, in_arith, pending_hd2 = False, 2, [], 0, True, []
              j += 3; continue
            if src[j : j + 2] == "$(" or (not in_d2 and src[j : j + 2] in ("<(", ">(")):
              ctx_stack2.append((in_d2, depth_p, case_stack, cp_mode, in_arith, list(pending_hd2)))
              in_d2, depth_p, case_stack, cp_mode, in_arith, pending_hd2 = False, 1, [], 1, False, []
              j += 2; continue
            if c2 == bt:
              jb, eb = j + 1, False
              while jb < end:
                cb = src[jb]
                if eb:
                  eb = False
                elif cb == "\\":
                  eb = True
                elif cb == bt:
                  break
                jb += 1
              if jb < end:
                j = jb + 1; cp_mode = 0; continue
          if not in_s2 and not in_d2:
            if not in_arith and src[j : j + 2] == "<<" and src[j : j + 3] != "<<<":
              hd_info = _parse_hd(src, j, end)
              if hd_info is not None:
                pending_hd2.append((hd_info[0], hd_info[1], hd_info[2]))
                j = hd_info[3]; cp_mode = 0; continue
            if c2 == "\n" and pending_hd2:
              _hd_r, _hb, j = _consume_hd(src, j + 1, end, pending_hd2)
              pending_hd2.clear(); cp_mode = 1; continue
            if in_arith:
              if c2 == "(":
                depth_p += 1
              elif c2 == ")":
                depth_p -= 1
                if depth_p == 0:
                  if ctx_stack2:
                    in_d2, depth_p, case_stack, cp_mode, in_arith, pending_hd2 = ctx_stack2.pop()
                    cp_mode = 0
                  else:
                    return j + 1, True
              j += 1; continue
            if c2 == "#" and (j == start_idx or src[j - 1].isspace() or src[j - 1] in ";|&()\n<>"):
              while j < end and src[j] != "\n":
                j += 1
              continue
            if src[j : j + 2] == "((" and cp_mode in (1, 2, 3, 4, 5) and not (case_stack and case_stack[-1][0] == depth_p and case_stack[-1][1] in ("PAT", "PAT_P")) and _is_arith_dbl_paren(src, j, end, cp_mode == 3):
              ctx_stack2.append((in_d2, depth_p, case_stack, cp_mode, in_arith, list(pending_hd2)))
              in_d2, depth_p, case_stack, cp_mode, in_arith, pending_hd2 = False, 2, [], 0, True, []
              j += 2; continue
            if cp_mode == 2 and src[j : j + 2] in ("-p", "--") and (j + 2 == end or src[j + 2].isspace() or src[j + 2] in ";|&()\n"):
              j += 2; continue
            if (c2.isalpha() or c2 == "_") and (j == start_idx or not (src[j - 1].isalnum() or src[j - 1] in "_$/-.=")):
              wk = j + 1
              while wk < end and (src[wk].isalnum() or src[wk] == "_"):
                wk += 1
              if wk == end or not (src[wk].isalnum() or src[wk] in "_/-."):
                w = src[j:wk]
                if w == "case" and cp_mode in (1, 2, 4, 5):
                  case_stack.append([depth_p, "WAIT_IN"]); cp_mode = 0
                elif w == "in" and case_stack and case_stack[-1][0] == depth_p and case_stack[-1][1] == "WAIT_IN":
                  case_stack[-1][1] = "PAT"; cp_mode = 0
                elif w == "esac" and case_stack and case_stack[-1][0] == depth_p and (case_stack[-1][1] in ("PAT", "PAT_P") or (case_stack[-1][1] == "BODY" and cp_mode in (1, 2, 4, 5))):
                  case_stack.pop(); cp_mode = 0
                elif w in ("if", "then", "elif", "else", "do", "while", "until"):
                  cp_mode = 1
                elif w == "for":
                  cp_mode = 3
                elif cp_mode in (1, 2, 4, 5) and w == "time":
                  cp_mode = 2
                elif cp_mode in (1, 2) and w == "coproc":
                  cp_mode = 4
                elif cp_mode in (1, 2) and w == "function":
                  cp_mode = 6
                elif cp_mode == 6:
                  fp1 = wk
                  while fp1 < end and src[fp1] in (" ", "\t"):
                    fp1 += 1
                  if fp1 < end and src[fp1] == "(":
                    fp2 = fp1 + 1
                    while fp2 < end and src[fp2] in (" ", "\t"):
                      fp2 += 1
                    if fp2 < end and src[fp2] == ")":
                      wk = fp2 + 1
                  cp_mode = 5
                elif cp_mode == 4:
                  cp_mode = 5
                elif cp_mode in (1, 2) and not (case_stack and case_stack[-1][0] == depth_p and case_stack[-1][1] in ("PAT", "PAT_P")):
                  fp1 = wk
                  while fp1 < end and src[fp1] in (" ", "\t"):
                    fp1 += 1
                  if fp1 < end and src[fp1] == "(":
                    fp2 = fp1 + 1
                    while fp2 < end and src[fp2] in (" ", "\t"):
                      fp2 += 1
                    if fp2 < end and src[fp2] == ")":
                      wk = fp2 + 1
                      cp_mode = 5
                    else:
                      cp_mode = 0
                  else:
                    cp_mode = 0
                else:
                  cp_mode = 0
              else:
                cp_mode = 0
              j = wk; continue
            if src[j : j + 3] == ";;&":
              if case_stack and case_stack[-1][0] == depth_p and case_stack[-1][1] == "BODY":
                case_stack[-1][1] = "PAT"
              cp_mode = 1; j += 3; continue
            if src[j : j + 2] in ("&&", "||", ";;", ";&", "|&"):
              if src[j : j + 2] in (";;", ";&") and case_stack and case_stack[-1][0] == depth_p and case_stack[-1][1] == "BODY":
                case_stack[-1][1] = "PAT"
              cp_mode = 1; j += 2; continue
            if c2 in (";", "&", "|", "\n", "{"):
              cp_mode = 0 if (case_stack and case_stack[-1][0] == depth_p and case_stack[-1][1] in ("PAT", "PAT_P") and c2 == "|") else 1
            elif c2 == "(":
              if case_stack and case_stack[-1][0] == depth_p and case_stack[-1][1] == "PAT" and src[j - 1] not in ("$", "<", ">"):
                case_stack[-1][1] = "PAT_P"; cp_mode = 0
              else:
                depth_p += 1; cp_mode = 1
            elif c2 == ")":
              if case_stack and case_stack[-1][0] == depth_p and case_stack[-1][1] in ("PAT", "PAT_P"):
                case_stack[-1][1] = "BODY"; cp_mode = 1
              else:
                depth_p -= 1
                while case_stack and case_stack[-1][0] > depth_p:
                  case_stack.pop()
                if depth_p == 0:
                  if ctx_stack2:
                    in_d2, depth_p, case_stack, cp_mode, in_arith, pending_hd2 = ctx_stack2.pop()
                    cp_mode = 0
                  else:
                    return j + 1, True
                else:
                  cp_mode = 0
            elif not c2.isspace():
              cp_mode = (1 if cp_mode in (1, 2) else 0) if c2 == "!" else 0
          j += 1
        return j, False
      subs, in_s, in_d, in_ansi_s, esc, i, n = [], False, False, False, False, 0, len(text)
      cp_mode, in_arith, arith_p, ctx_main, pending_heredocs = 1, False, 0, [], []
      while i < n:
        ch = text[i]
        if in_ansi_s:
          if esc:
            esc = False
          elif ch == "\\":
            esc = True
          elif ch == sq:
            in_ansi_s = False
          i += 1; continue
        if esc:
          esc = False; i += 1; continue
        if ch == "\\" and not in_s:
          esc = True; i += 1; continue
        if ch == "$" and not in_s and not in_d and i + 1 < n and text[i + 1] == sq:
          in_ansi_s = True; i += 2; continue
        if ch == sq and not in_d:
          if not allow_prose_apostrophe or in_s or i == 0 or not text[i - 1].isalnum():
            in_s = not in_s
          i += 1; continue
        if ch == "\"" and not in_s:
          in_d = not in_d; i += 1; continue
        if not in_s and not in_d:
          if not in_arith and text[i : i + 2] == "<<" and text[i : i + 3] != "<<<":
            hd_info = _parse_hd(text, i, n)
            if hd_info is not None:
              pending_heredocs.append((hd_info[0], hd_info[1], hd_info[2]))
              i = hd_info[3]; cp_mode = 0; continue
          if ch == "\n" and pending_heredocs:
            _hd_r, hb_list, cur_pos = _consume_hd(text, i + 1, n, pending_heredocs)
            for hb, h_q in hb_list:
              if not h_q and hb:
                hi, hn, hesc = 0, len(hb), False
                while hi < hn:
                  hc = hb[hi]
                  if hesc:
                    hesc = False; hi += 1; continue
                  if hc == "\\":
                    hesc = True; hi += 1; continue
                  if hb[hi : hi + 3] == "$((" and _is_arith_dbl_paren(hb, hi + 1, hn, False):
                    hj, _closed = _scan_sub_end(hb, hi + 3, hn, True)
                    for sub_h in extract_subst(hb[hi + 1 : hj], allow_prose_apostrophe=allow_prose_apostrophe, include_backticks=include_backticks):
                      subs.append(sub_h)
                    hi = hj; continue
                  if hb[hi : hi + 2] == "$(":
                    hj, closed = _scan_sub_end(hb, hi + 2, hn)
                    subs.append(hb[hi + 2 : hj - 1] if closed else hb[hi + 2 :])
                    hi = hj; continue
                  if include_backticks and hc == bt:
                    hj, eb = hi + 1, False
                    while hj < hn:
                      c2 = hb[hj]
                      if eb:
                        eb = False
                      elif c2 == "\\":
                        eb = True
                      elif c2 == bt:
                        break
                      hj += 1
                    if hj < hn:
                      subs.append(hb[hi + 1 : hj]); hi = hj + 1
                    else:
                      subs.append(hb[hi + 1 :]); hi = hn
                    continue
                  hi += 1
            pending_heredocs.clear(); i = cur_pos; cp_mode = 1; continue
        if not in_s:
          if text[i : i + 3] == "$((" and _is_arith_dbl_paren(text, i + 1, n, False):
            ctx_main.append((in_d, cp_mode, in_arith, arith_p, list(pending_heredocs)))
            in_d, cp_mode, in_arith, arith_p, pending_heredocs = False, 0, True, 2, []
            i += 3; continue
          if text[i : i + 2] == "$(" or (not in_d and text[i : i + 2] in ("<(", ">(")):
            j, closed = _scan_sub_end(text, i + 2, n)
            subs.append(text[i + 2 : j - 1] if closed else text[i + 2 :])
            i = j; cp_mode = 0; continue
          if include_backticks and ch == bt:
            j, esc2 = i + 1, False
            while j < n:
              c2 = text[j]
              if esc2:
                esc2 = False
              elif c2 == "\\":
                esc2 = True
              elif c2 == bt:
                break
              j += 1
            if j < n:
              subs.append(text[i + 1 : j]); i = j + 1; cp_mode = 0; continue
            subs.append(text[i + 1 :]); i = n; continue
        if not in_s and not in_d:
          if in_arith:
            if ch == "(":
              arith_p += 1
            elif ch == ")":
              arith_p -= 1
              if arith_p == 0 and ctx_main:
                in_d, cp_mode, in_arith, arith_p, pending_heredocs = ctx_main.pop()
                cp_mode = 0
            i += 1; continue
          if text[i : i + 2] == "((" and cp_mode in (1, 2, 3, 4, 5) and _is_arith_dbl_paren(text, i, n, cp_mode == 3):
            ctx_main.append((in_d, cp_mode, in_arith, arith_p, list(pending_heredocs)))
            in_d, cp_mode, in_arith, arith_p, pending_heredocs = False, 0, True, 2, []
            i += 2; continue
          if cp_mode == 2 and text[i : i + 2] in ("-p", "--") and (i + 2 == n or text[i + 2].isspace() or text[i + 2] in ";|&()\n"):
            i += 2; continue
          if (ch.isalpha() or ch == "_") and (i == 0 or not (text[i - 1].isalnum() or text[i - 1] in "_$/-.=")):
            wk = i + 1
            while wk < n and (text[wk].isalnum() or text[wk] == "_"):
              wk += 1
            if wk == n or not (text[wk].isalnum() or text[wk] in "_/-."):
              w = text[i:wk]
              if w in ("if", "then", "elif", "else", "do", "while", "until"):
                cp_mode = 1
              elif w == "for":
                cp_mode = 3
              elif cp_mode in (1, 2, 4, 5) and w == "time":
                cp_mode = 2
              elif cp_mode in (1, 2) and w == "coproc":
                cp_mode = 4
              elif cp_mode in (1, 2) and w == "function":
                cp_mode = 6
              elif cp_mode == 6:
                fp1 = wk
                while fp1 < n and text[fp1] in (" ", "\t"):
                  fp1 += 1
                if fp1 < n and text[fp1] == "(":
                  fp2 = fp1 + 1
                  while fp2 < n and text[fp2] in (" ", "\t"):
                    fp2 += 1
                  if fp2 < n and text[fp2] == ")":
                    wk = fp2 + 1
                cp_mode = 5
              elif cp_mode == 4:
                cp_mode = 5
              elif cp_mode in (1, 2):
                fp1 = wk
                while fp1 < n and text[fp1] in (" ", "\t"):
                  fp1 += 1
                if fp1 < n and text[fp1] == "(":
                  fp2 = fp1 + 1
                  while fp2 < n and text[fp2] in (" ", "\t"):
                    fp2 += 1
                  if fp2 < n and text[fp2] == ")":
                    wk = fp2 + 1
                    cp_mode = 5
                  else:
                    cp_mode = 0
                else:
                  cp_mode = 0
              else:
                cp_mode = 0
            else:
              cp_mode = 0
            i = wk; continue
          if text[i : i + 2] in ("&&", "||", "|&") or ch in (";", "&", "|", "\n", "{", "("):
            cp_mode = 1
          elif ch == ")":
            cp_mode = 0
          elif not ch.isspace():
            cp_mode = (1 if cp_mode in (1, 2) else 0) if ch == "!" else 0
        i += 1
      return subs

    def extract_redir_targets(seg):
      outs, ins = [], []
      in_s, in_d, esc, i, n = False, False, False, 0, len(seg)
      while i < n:
        ch = seg[i]
        if esc:
          esc = False; i += 1; continue
        if ch == "\\" and not in_s:
          esc = True; i += 1; continue
        if ch == sq and not in_d:
          in_s = not in_s; i += 1; continue
        if ch == "\"" and not in_s:
          in_d = not in_d; i += 1; continue
        if not in_s and not in_d and ch in (">", "<"):
          if seg[i:i+3] == "<<<":
            i += 3; continue
          if seg[i:i+2] in ("<(", ">(", "<<"):
            i += 2; continue
          is_out = ch == ">"
          j = i + 1
          if j < n and seg[j] in (">", "|"):
            j += 1
          if j < n and seg[j] == "&":
            i = j + 1; continue
          while j < n and seg[j].isspace():
            j += 1
          tbuf, ts, td, te = [], False, False, False
          while j < n:
            c2 = seg[j]
            if te:
              tbuf.append(c2); te = False; j += 1; continue
            if c2 == "\\" and not ts:
              te = True; j += 1; continue
            if c2 == sq and not td:
              ts = not ts; j += 1; continue
            if c2 == "\"" and not ts:
              td = not td; j += 1; continue
            if not ts and not td and (c2.isspace() or c2 in (">", "<", ";", "|", "&")):
              break
            tbuf.append(c2); j += 1
          target = "".join(tbuf)
          if target:
            (outs if is_out else ins).append(target)
          i = j; continue
        i += 1
      return outs, ins

    def _fold_code_lits(code_str):
      n = len(code_str)

      def _read_lit(pos):
        pref = ""
        qpos = pos
        if pos == 0 or not (code_str[pos - 1].isalnum() or code_str[pos - 1] == "_"):
          for plen in (2, 1):
            if pos + plen < n and code_str[pos : pos + plen].lower() in ("r", "f", "b", "u", "rf", "fr", "rb", "br") and code_str[pos + plen] in (sq, "\""):
              pref = code_str[pos : pos + plen]
              qpos = pos + plen
              break
        if qpos >= n or code_str[qpos] not in (sq, "\""):
          return None
        q = code_str[qpos]
        is_triple = code_str[qpos : qpos + 3] == q * 3
        is_raw = "r" in pref.lower()
        is_f = "f" in pref.lower()
        j = qpos + (3 if is_triple else 1)
        segs = []
        has_interp = False
        while j < n:
          if is_triple and code_str[j : j + 3] == q * 3:
            return q, is_triple, segs, j + 3, has_interp
          c2 = code_str[j]
          if not is_triple and c2 == q:
            return q, is_triple, segs, j + 1, has_interp
          if c2 == "\\" and j + 1 < n:
            nx = code_str[j + 1]
            if is_raw:
              if nx == q:
                segs.append("\\" + q)
              elif nx == "\\":
                segs.append("\\\\\\\\")
              else:
                segs.append("\\\\" + nx)
            else:
              segs.append("\\" + nx)
            j += 2
            continue
          if is_f and c2 in ("{", "}"):
            has_interp = True
          segs.append(c2)
          j += 1
        return None

      def _skip_ws_cont(pos):
        while pos < n:
          if code_str[pos].isspace():
            pos += 1
          elif code_str[pos] == "\\" and pos + 1 < n and code_str[pos + 1] == "\n":
            pos += 2
          elif code_str[pos] == "\\" and pos + 2 < n and code_str[pos + 1 : pos + 3] == "\r\n":
            pos += 3
          else:
            break
        return pos

      out_f, i = [], 0
      while i < n:
        lit0 = _read_lit(i)
        if lit0 is not None:
          q, is_tr0, segs_f, cur_end, interp0 = lit0
          if interp0:
            out_f.append(code_str[i:cur_end])
            i = cur_end
            continue
          has_nl = "\n" in "".join(segs_f)
          while True:
            k = _skip_ws_cont(cur_end)
            if k < n and code_str[k] in ("+", "."):
              k2 = _skip_ws_cont(k + 1)
              lit_next = _read_lit(k2)
              if lit_next is None or lit_next[4]:
                break
              k = k2
            else:
              lit_next = _read_lit(k)
              if lit_next is None or lit_next[4]:
                break
            q2, _is_tr2, segs2, nxt_end, _interp2 = lit_next
            norm_s2 = [(("\\" + ch2) if ch2 == q and len(ch2) == 1 else ch2) for ch2 in segs2]
            if "\n" in "".join(norm_s2):
              has_nl = True
            segs_f.extend(norm_s2)
            cur_end = nxt_end
          delim = (q * 3) if has_nl else q
          out_f.append(delim + "".join(segs_f) + delim)
          i = cur_end
          continue
        out_f.append(code_str[i])
        i += 1
      return "".join(out_f)

    def extract_code_cmds(code_str):
      folded = _fold_code_lits(code_str)
      lits, i, n = [], 0, len(folded)
      while i < n:
        ch = folded[i]
        if ch in (sq, "\"", bt):
          q = ch
          if folded[i:i+3] == q * 3:
            end = folded.find(q * 3, i + 3)
            if end != -1:
              lits.append(folded[i+3:end]); i = end + 3; continue
          j, esc2, buf2 = i + 1, False, []
          while j < n:
            c2 = folded[j]
            if esc2:
              buf2.append(c2); esc2 = False
            elif c2 == "\\":
              esc2 = True
            elif c2 == q:
              break
            else:
              buf2.append(c2)
            j += 1
          if j < n:
            lits.append("".join(buf2)); i = j + 1; continue
        i += 1
      lst_pat = "(?:[" + qchars + "]([^" + qchars + "]+)[" + qchars + r"]\s*,\s*)?(?:\[([^\[\]]+)\]|\(([^()]+)\))"
      item_pat = "[" + qchars + "]([^" + qchars + "]*)[" + qchars + "]"
      for m_lst in re.finditer(lst_pat, folded):
        parts = []
        if m_lst.group(1):
          parts.append(m_lst.group(1))
        grp = m_lst.group(2) if m_lst.group(2) is not None else m_lst.group(3)
        for item in re.findall(item_pat, grp):
          parts.append(item)
        if len(parts) >= 2:
          lits.append(" ".join(parts))
      bare_pat = r"\b(?:system|exec|spawn|popen|capture2|capture2e|capture3|popen2|popen2e|popen3)\s+(?!\()((?:[" + qchars + "][^" + qchars + "]*[" + qchars + r"]\s*,\s*)+[" + qchars + "][^" + qchars + "]*[" + qchars + "])"
      for m_b in re.finditer(bare_pat, folded):
        b_parts = re.findall(item_pat, m_b.group(1))
        if len(b_parts) >= 2:
          lits.append(" ".join(b_parts))
      pipe_open_pat = r"\bopen\b[^;\n]*?,\s*[" + qchars + r"](?:\|-|-\|)[" + qchars + r"]\s*,\s*((?:[" + qchars + "][^" + qchars + "]*[" + qchars + r"]\s*,\s*)*[" + qchars + "][^" + qchars + "]*[" + qchars + "])"
      for m_po in re.finditer(pipe_open_pat, folded):
        po_parts = re.findall(item_pat, m_po.group(1))
        if po_parts:
          lits.append(" ".join(po_parts))
      ind_pat = r"\b(?:system|exec)\s*\{\s*[" + qchars + "]([^" + qchars + "]+)[" + qchars + r"]\s*\}\s*\(?\s*((?:[" + qchars + "][^" + qchars + "]*[" + qchars + r"]\s*,\s*)*[" + qchars + "][^" + qchars + "]*[" + qchars + r"])\s*\)?"
      for m_ind in re.finditer(ind_pat, folded):
        prog = m_ind.group(1)
        ind_args = re.findall(item_pat, m_ind.group(2))
        if ind_args:
          lits.append(" ".join([prog] + ind_args[1:]))
          if len(ind_args) >= 2:
            lits.append(" ".join(ind_args))
      return lits

    def format_printf_cmd(p_args):
      if not p_args:
        return []
      args_q = list(p_args)
      if args_q[0] == "--":
        args_q.pop(0)
      if not args_q:
        return []
      fmt = args_q[0]
      vals = args_q[1:]
      def _unesc_pf(text_v):
        res_u = []
        iu, nu = 0, len(text_v)
        smap = {"n": "\n", "r": "\r", "t": "\t", "a": "\a", "b": "\b", "f": "\f", "v": "\x0b", "\\": "\\", "\"": "\"", sq: sq}
        while iu < nu:
          cu = text_v[iu]
          if cu == "\\" and iu + 1 < nu:
            nxu = text_v[iu + 1]
            if nxu in smap:
              res_u.append(smap[nxu]); iu += 2; continue
            if nxu == "x":
              hxu, ku = "", iu + 2
              while ku < nu and len(hxu) < 2 and text_v[ku] in "0123456789abcdefABCDEF":
                hxu += text_v[ku]; ku += 1
              if hxu:
                res_u.append(chr(int(hxu, 16))); iu = ku; continue
            if nxu in "01234567":
              ocu, ku = "", iu + 1
              while ku < nu and len(ocu) < 4 and text_v[ku] in "01234567":
                ocu += text_v[ku]; ku += 1
              res_u.append(chr(int(ocu, 8) & 0xFF)); iu = ku; continue
          res_u.append(cu); iu += 1
        return "".join(res_u)
      fmt_u = _unesc_pf(fmt)
      out_cmds = []
      spec_re = re.compile(r"%%|%[-+ #0]*(?:\d+|\*)?(?:\.(?:\d+|\*))?[sdibcqxXoefgG]")
      if not spec_re.search(fmt_u):
        out_cmds.append(fmt_u)
      else:
        idx_v = 0
        cycles = []
        while True:
          def _sub_spec(m_sp):
            nonlocal idx_v
            sp = m_sp.group(0)
            if sp == "%%":
              return "%"
            if idx_v < len(vals):
              v_raw = vals[idx_v]
              idx_v += 1
              return _unesc_pf(v_raw) if sp.endswith("b") else v_raw
            return ""
          rendered = spec_re.sub(_sub_spec, fmt_u)
          if rendered:
            cycles.append(rendered)
            out_cmds.append(rendered)
          if idx_v >= len(vals) or idx_v == 0:
            break
        if len(cycles) > 1:
          out_cmds.insert(0, "".join(cycles))
      if vals:
        out_cmds.extend(a for a in vals if a)
        if len(vals) > 1:
          out_cmds.append(" ".join(vals))
      return out_cmds

    def extract_proc_subst_ins(seg_s):
      ins_list, ins_i, ins_n, ins_s, ins_d, ins_esc = [], 0, len(seg_s), False, False, False
      while ins_i < ins_n:
        chp = seg_s[ins_i]
        if ins_esc:
          ins_esc = False; ins_i += 1; continue
        if chp == "\\" and not ins_s:
          ins_esc = True; ins_i += 1; continue
        if chp == sq and not ins_d:
          ins_s = not ins_s; ins_i += 1; continue
        if chp == "\"" and not ins_s:
          ins_d = not ins_d; ins_i += 1; continue
        if not ins_s and not ins_d and seg_s[ins_i:ins_i+2] == "<(":
          dp, jp, e2, s2, d2 = 1, ins_i + 2, False, False, False
          while jp < ins_n and dp > 0:
            c2p = seg_s[jp]
            if e2:
              e2 = False
            elif c2p == "\\" and not s2:
              e2 = True
            elif c2p == sq and not d2:
              s2 = not s2
            elif c2p == "\"" and not s2:
              d2 = not d2
            elif not s2 and not d2:
              if c2p == "(":
                dp += 1
              elif c2p == ")":
                dp -= 1
            jp += 1
          if dp == 0:
            ins_list.append(seg_s[ins_i+2:jp-1])
          else:
            ins_list.append(seg_s[ins_i+2:])
          ins_i = jp; continue
        ins_i += 1
      return ins_list

    def _hd_parse(src, pos, end):
      hk, st_t = pos + 2, False
      if hk < end and src[hk] == "-":
        st_t = True; hk += 1
      while hk < end and src[hk] in (" ", "\t"):
        hk += 1
      dc, dq, has_t = [], False, False
      while hk < end:
        hc = src[hk]
        if hc.isspace() or hc in ";|&()<>\n\r":
          break
        has_t = True
        if hc == "\\":
          dq = True
          if hk + 1 < end:
            if src[hk + 1] == "\n":
              hk += 2; continue
            if hk + 2 < end and src[hk + 1 : hk + 3] == "\r\n":
              hk += 3; continue
            dc.append(src[hk + 1]); hk += 2; continue
          hk += 1; continue
        if hc == sq:
          dq = True; hk += 1
          while hk < end and src[hk] != sq:
            dc.append(src[hk]); hk += 1
          if hk < end:
            hk += 1
          continue
        if hc == "\"":
          dq = True; hk += 1
          while hk < end and src[hk] != "\"":
            if src[hk] == "\\" and hk + 1 < end:
              dc.append(src[hk + 1]); hk += 2; continue
            dc.append(src[hk]); hk += 1
          if hk < end:
            hk += 1
          continue
        dc.append(hc); hk += 1
      return ("".join(dc), st_t, dq, hk) if has_t else None

    def _is_arith_dbl(src, pos, end, allow_semi=False):
      j, d, ins, ind, inas, esc, st = pos + 2, 2, False, False, False, False, []
      while j < end:
        c = src[j]
        if inas:
          if esc: esc = False
          elif c == "\\": esc = True
          elif c == sq: inas = False
          j += 1; continue
        if esc: esc = False; j += 1; continue
        if c == "\\" and not ins: esc = True; j += 1; continue
        if c == "$" and not ins and not ind and j + 1 < end and src[j + 1] == sq: inas = True; j += 2; continue
        if c == sq and not ind: ins = not ins; j += 1; continue
        if c == "\"" and not ins: ind = not ind; j += 1; continue
        if not ins:
          if src[j : j + 2] == "$(" or (not ind and src[j : j + 2] in ("<(", ">(", "=(")):
            st.append((ind, d)); ind = False; d = 1; j += 2; continue
          if c == bt:
            jb, eb = j + 1, False
            while jb < end:
              cb = src[jb]
              if eb: eb = False
              elif cb == "\\": eb = True
              elif cb == bt: break
              jb += 1
            if jb < end: j = jb + 1; continue
            return False
        if not ins and not ind:
          if not st and c == ";" and not allow_semi: return False
          if c == "(": d += 1
          elif c == ")":
            d -= 1
            if d == 0:
              if st: ind, d = st.pop()
              else: return False
            elif not st and d == 1:
              return j + 1 < end and src[j + 1] == ")"
        j += 1
      return False

    def _scan_hds(text, collect):
      bodies, cnt, ins, ind, inas, esc, pk, cs, cp, in_ar, st, pend, i, n = [], 0, False, False, False, False, 0, [], 1, False, [], [], 0, len(text)
      while i < n:
        ch = text[i]
        if inas:
          if esc: esc = False
          elif ch == "\\": esc = True
          elif ch == sq: inas = False
          i += 1; continue
        if esc: esc = False; i += 1; continue
        if ch == "\\" and not ins:
          if i + 1 < n and text[i + 1] == "\n": i += 2; continue
          if i + 2 < n and text[i + 1 : i + 3] == "\r\n": i += 3; continue
          esc = True; i += 1; continue
        if ch == "$" and not ins and not ind and i + 1 < n and text[i + 1] == sq: inas = True; i += 2; continue
        if ch == sq and not ind: ins = not ins; i += 1; continue
        if ch == "\"" and not ins: ind = not ind; i += 1; continue
        if not ins:
          if text[i : i + 3] == "$((" and _is_arith_dbl(text, i + 1, n, False):
            st.append((ind, pk, cs, cp, in_ar, list(pend))); ind, pk, cs, cp, in_ar, pend = False, 2, [], 0, True, []; i += 3; continue
          if text[i : i + 2] == "$(" or (not ind and text[i : i + 2] in ("<(", ">(", "=(")):
            st.append((ind, pk, cs, cp, in_ar, list(pend))); ind, pk, cs, cp, in_ar, pend = False, 1, [], 1, False, []; i += 2; continue
          if ch == bt:
            jb, eb = i + 1, False
            while jb < n:
              cb = text[jb]
              if eb: eb = False
              elif cb == "\\": eb = True
              elif cb == bt: break
              jb += 1
            if jb < n: i = jb + 1; cp = 0; continue
        if not ins and not ind:
          if not in_ar and text[i : i + 2] == "<<" and text[i : i + 3] != "<<<":
            hi = _hd_parse(text, i, n)
            if hi is not None:
              if not collect and pk == 0: cnt += 1
              pend.append(hi[:3]); i = hi[3]; cp = 0; continue
          if ch == "\n" and pend:
            cp_p = i + 1
            for hd, hst, hq in pend:
              bc, pcont = [], False
              while cp_p < n:
                nl = text.find("\n", cp_p)
                lr = text[cp_p:n] if nl == -1 else text[cp_p : nl + 1]
                cp_p = n if nl == -1 else nl + 1
                lc = (lr[:-1] if lr.endswith("\n") else lr).rstrip("\r")
                cc = False
                if not hq:
                  bs = 0
                  for rc in reversed(lc):
                    if rc == "\\": bs += 1
                    else: break
                  cc = (bs % 2) == 1
                if not pcont and (lc.lstrip("\t") if hst else lc) == hd: break
                bc.append(lr); pcont = cc
              if collect and pk == 0:
                bodies.append(("".join(bc), hq))
            pend.clear(); i = cp_p; cp = 1; continue
          if ch == "#" and not in_ar and (i == 0 or text[i - 1].isspace() or text[i - 1] in ";|&()\n<>"):
            while i < n and text[i] != "\n": i += 1
            continue
          if in_ar:
            if ch == "(": pk += 1
            elif ch == ")":
              pk -= 1
              if pk == 0 and st:
                ind, pk, cs, cp, in_ar, pend = st.pop(); cp = 0
            i += 1; continue
          if text[i : i + 2] == "((" and cp in (1, 2, 3, 4, 5) and not (cs and cs[-1][0] == pk and cs[-1][1] in ("PAT", "PAT_P")) and _is_arith_dbl(text, i, n, cp == 3):
            st.append((ind, pk, cs, cp, in_ar, list(pend))); ind, pk, cs, cp, in_ar, pend = False, 2, [], 0, True, []; i += 2; continue
          if cp == 2 and text[i : i + 2] in ("-p", "--") and (i + 2 == n or text[i + 2].isspace() or text[i + 2] in ";|&()\n"):
            i += 2; continue
          if (ch.isalpha() or ch == "_") and (i == 0 or not (text[i - 1].isalnum() or text[i - 1] in "_$/-.=")):
            wk = i + 1
            while wk < n and (text[wk].isalnum() or text[wk] == "_"): wk += 1
            if wk == n or not (text[wk].isalnum() or text[wk] in "_/-."):
              w = text[i:wk]
              if pk > 0 and w == "case" and cp in (1, 2, 4, 5): cs.append([pk, "WAIT_IN"]); cp = 0
              elif pk > 0 and w == "in" and cs and cs[-1][0] == pk and cs[-1][1] == "WAIT_IN": cs[-1][1] = "PAT"; cp = 0
              elif pk > 0 and w == "esac" and cs and cs[-1][0] == pk and (cs[-1][1] in ("PAT", "PAT_P") or (cs[-1][1] == "BODY" and cp in (1, 2, 4, 5))): cs.pop(); cp = 0
              elif w in ("if", "then", "elif", "else", "do", "while", "until"): cp = 1
              elif w == "for": cp = 3
              elif cp in (1, 2, 4, 5) and w == "time": cp = 2
              elif cp in (1, 2) and w == "coproc": cp = 4
              elif cp in (1, 2) and w == "function": cp = 6
              elif cp == 6:
                fp1 = wk
                while fp1 < n and text[fp1] in (" ", "\t"): fp1 += 1
                if fp1 < n and text[fp1] == "(":
                  fp2 = fp1 + 1
                  while fp2 < n and text[fp2] in (" ", "\t"): fp2 += 1
                  if fp2 < n and text[fp2] == ")": wk = fp2 + 1
                cp = 5
              elif cp == 4: cp = 5
              elif cp in (1, 2) and not (cs and cs[-1][0] == pk and cs[-1][1] in ("PAT", "PAT_P")):
                fp1 = wk
                while fp1 < n and text[fp1] in (" ", "\t"): fp1 += 1
                if fp1 < n and text[fp1] == "(":
                  fp2 = fp1 + 1
                  while fp2 < n and text[fp2] in (" ", "\t"): fp2 += 1
                  if fp2 < n and text[fp2] == ")": wk = fp2 + 1; cp = 5
                  else: cp = 0
                else: cp = 0
              else: cp = 0
            else: cp = 0
            i = wk; continue
          if pk > 0:
            if text[i : i + 3] == ";;&":
              if cs and cs[-1][0] == pk and cs[-1][1] == "BODY": cs[-1][1] = "PAT"
              cp = 1; i += 3; continue
            if text[i : i + 2] in ("&&", "||", ";;", ";&", "|&"):
              if text[i : i + 2] in (";;", ";&") and cs and cs[-1][0] == pk and cs[-1][1] == "BODY": cs[-1][1] = "PAT"
              cp = 1; i += 2; continue
            if ch in (";", "&", "|", "\n", "{"):
              cp = 0 if (cs and cs[-1][0] == pk and cs[-1][1] in ("PAT", "PAT_P") and ch == "|") else 1
            elif ch == "(":
              if cs and cs[-1][0] == pk and cs[-1][1] == "PAT": cs[-1][1] = "PAT_P"; cp = 0
              else: pk += 1; cp = 1
            elif ch == ")":
              if cs and cs[-1][0] == pk and cs[-1][1] in ("PAT", "PAT_P"): cs[-1][1] = "BODY"; cp = 1
              else:
                pk -= 1
                while cs and cs[-1][0] > pk: cs.pop()
                if pk == 0 and st: ind, pk, cs, cp, in_ar, pend = st.pop()
                cp = 0
            elif not ch.isspace():
              cp = (1 if cp in (1, 2) else 0) if ch == "!" else 0
          else:
            if text[i : i + 2] in ("&&", "||", "|&") or ch in (";", "&", "|", "\n", "{", "("): cp = 1
            elif ch == ")": cp = 0
            elif not ch.isspace(): cp = (1 if cp in (1, 2) else 0) if ch == "!" else 0
        i += 1
      return bodies if collect else cnt

    def extract_heredoc_bodies(text):
      return _scan_hds(text, True)

    def count_top_hds(seg_s):
      return _scan_hds(seg_s, False)

    def _step_opt(toks, idx, short_vals, long_vals):
      opt = toks[idx]
      if opt in long_vals and idx + 1 < len(toks):
        return idx + 2
      if opt.startswith("--"):
        return idx + 1
      for k_ch in range(1, len(opt)):
        if opt[k_ch] in short_vals:
          return (idx + 1) if (k_ch + 1 < len(opt) or idx + 1 >= len(toks)) else (idx + 2)
      return idx + 1

    _wrap_specs = {
    "exec": ("a", (), 0),
    "setsid": ("", (), 0),
    "nice": ("n", ("-n", "--adjustment"), 0),
    "timeout": ("ks", ("-s", "--signal", "-k", "--kill-after"), 1),
    "stdbuf": ("ioe", ("-i", "-o", "-e", "--input", "--output", "--error"), 0),
    "ionice": ("cnpPu", ("-c", "-n", "-p", "-P", "-u", "--class", "--classdata"), 0),
    "chrt": ("TPD", ("-T", "--sched-runtime", "-P", "--sched-period", "-D", "--sched-deadline"), 2),
    "taskset": ("", (), 1),
    "watch": ("nq", ("-n", "--interval", "-q", "--equexit"), 3),
    "strace": ("IbeaosXOSPpuEU", ("--env", "--attach", "--user", "--argv0", "--detach-on", "--output", "--string-size", "--string-limit", "--columns", "--signal", "--trace", "--trace-path", "--trace-fds", "--raw", "--verbose", "--decode-pids", "--abbrev", "--read", "--write", "--kvm", "--const-print-style", "--interruptible", "--syscall-limit", "--status", "--silence", "--decode-fds", "--stack-trace-frame-limit", "--summary-sort-by", "--summary-columns", "--summary-syscall-overhead", "--inject", "--fault"), 4),
    "ltrace": ("aAbDeFlnopsuwx", ("--align", "--config", "--debug", "--expr", "--library", "--output", "--attach", "--strsize", "--user", "--where"), 4),
    }

    def _grep_has_secret(args_l, check_includes):
      g_pat_seen, g_pos, g_stop, gk = False, [], False, 0
      inc_flags = {"--include", "--include-dir", "-g", "--glob", "--iglob"} if check_includes else set()
      file_flags = ("--exclude-from", "--ignore-file", "--ignore-file-case-insensitive")
      arg_flags = {"-e", "--regexp", "-f", "--file", "-m", "--max-count", "-A", "--after-context", "-B", "--before-context", "-C", "--context", "--include", "--include-dir", "--exclude", "--exclude-from", "--exclude-dir", "--label", "-d", "--directories", "-D", "--devices", "--binary-files", "--color", "--colour", "-g", "--glob", "--iglob", "-t", "--type", "-T", "--type-not", "--type-add", "--max-depth", "-j", "--threads", "--encoding", "-E", "--pre", "--pre-glob", "--sort", "--sortr", "--colors", "--context-separator", "--field-context-separator", "--field-match-separator", "--path-separator", "-M", "--max-columns", "--parent-basename", "-O", "--open-files-in-pager", "--ignore-file", "--ignore-file-case-insensitive"}
      while gk < len(args_l):
        ga = args_l[gk]
        if ga == "--" and not g_stop:
          g_stop = True; gk += 1; continue
        if not g_stop and ga in ("-e", "--regexp") and gk + 1 < len(args_l):
          g_pat_seen = True; gk += 2; continue
        if not g_stop and ga.startswith("--regexp="):
          g_pat_seen = True; gk += 1; continue
        if not g_stop and ga in ("-f", "--file") and gk + 1 < len(args_l):
          g_pat_seen = True
          if is_secret_tok(args_l[gk + 1]):
            return True
          gk += 2; continue
        if not g_stop and ga.startswith("--file="):
          g_pat_seen = True
          if is_secret_tok(ga.split("=", 1)[1]):
            return True
          gk += 1; continue
        if not g_stop and ga in file_flags and gk + 1 < len(args_l):
          if is_secret_tok(args_l[gk + 1]):
            return True
          gk += 2; continue
        if not g_stop and any(ga.startswith(ff + "=") for ff in file_flags):
          if is_secret_tok(ga.split("=", 1)[1]):
            return True
          gk += 1; continue
        if check_includes and not g_stop and ga in inc_flags and gk + 1 < len(args_l):
          iv = args_l[gk + 1]
          if not (ga in ("-g", "--glob", "--iglob") and iv.startswith("!")) and is_secret_tok(iv):
            return True
          gk += 2; continue
        if check_includes and not g_stop and ga.startswith(("--include=", "--include-dir=", "--glob=", "--iglob=")):
          iv = ga.split("=", 1)[1]
          if not (ga.startswith(("--glob=", "--iglob=")) and iv.startswith("!")) and is_secret_tok(iv):
            return True
          gk += 1; continue
        if check_includes and not g_stop and ga == "--type-add" and gk + 1 < len(args_l):
          tav = args_l[gk + 1]
          if ":" in tav and is_secret_tok(tav.split(":", 1)[1]):
            return True
          gk += 2; continue
        if check_includes and not g_stop and ga.startswith("--type-add="):
          tav = ga.split("=", 1)[1]
          if ":" in tav and is_secret_tok(tav.split(":", 1)[1]):
            return True
          gk += 1; continue
        if not g_stop and ga in arg_flags and gk + 1 < len(args_l):
          gk += 2; continue
        if not g_stop and ga.startswith("-") and ga != "-":
          if not ga.startswith("--"):
            handled_sh = False
            for k_ch in range(1, len(ga)):
              ch_g = ga[k_ch]
              if ch_g == "e":
                g_pat_seen = True
                gk += 2 if (k_ch + 1 == len(ga) and gk + 1 < len(args_l)) else 1
                handled_sh = True; break
              if ch_g == "f":
                g_pat_seen = True
                fv = ga[k_ch + 1 :] if k_ch + 1 < len(ga) else (args_l[gk + 1] if gk + 1 < len(args_l) else "")
                if fv and is_secret_tok(fv):
                  return True
                gk += 1 if (k_ch + 1 < len(ga) or gk + 1 >= len(args_l)) else 2
                handled_sh = True; break
              if check_includes and ch_g == "g":
                gv = ga[k_ch + 1 :] if k_ch + 1 < len(ga) else (args_l[gk + 1] if gk + 1 < len(args_l) else "")
                if gv and not gv.startswith("!") and is_secret_tok(gv):
                  return True
                gk += 1 if (k_ch + 1 < len(ga) or gk + 1 >= len(args_l)) else 2
                handled_sh = True; break
            if handled_sh:
              continue
          gk += 1; continue
        g_pos.append(ga); gk += 1
      return any(is_secret_tok(gf) for gf in (g_pos if g_pat_seen else g_pos[1:]))

    def _check_git_subcmd(t, gj):
      sub, p = t[gj] if gj < len(t) else "", t[gj + 1 :]
      if sub == "reset" and "--hard" in p:
        return True
      if sub == "clean":
        has_f = any(a == "--force" or (a.startswith("-") and not a.startswith("--") and "f" in a[1:]) for a in p)
        has_n = any(a in ("-n", "--dry-run") or (a.startswith("-") and not a.startswith("--") and "n" in a[1:]) for a in p)
        if has_f and not has_n:
          return True
      if sub == "add":
        stop_add, cwd_real = False, os.path.realpath(hook_cwd).replace("\\", "/").rstrip("/")
        for a in p:
          if a == "--" and not stop_add:
            stop_add = True; continue
          if not stop_add and (a in ("-f", "--force") or (a.startswith("-") and not a.startswith("--") and "f" in a[1:])):
            return True
          if stop_add or not a.startswith("-"):
            a_unw = a
            m_ps = re.match(r"^:\(([^)]*)\)(.*)$", a)
            if m_ps:
              magic_tags = {mt.strip().lower() for mt in m_ps.group(1).split(",") if mt.strip()}
              if "exclude" in magic_tags:
                continue
              a_unw = m_ps.group(2)
            elif a.startswith(":/"):
              a_unw = a[2:]
            na = norm_p(a_unw)
            while na.startswith("./"):
              na = na[2:]
            if na and plan_or_personal_re.search(na):
              return True
            for rv in real_variants(a_unw):
              if plan_or_personal_re.search(rv[len(cwd_real) + 1 :] if rv.startswith(cwd_real + "/") else rv):
                return True
      if sub == "push":
        has_lease, has_del, has_dry_run, pos_push, stop_p = False, False, False, [], False
        for a in p:
          if a == "--" and not stop_p:
            stop_p = True; continue
          if not stop_p and (a in ("-n", "--dry-run") or (a.startswith("-") and not a.startswith("--") and "n" in a[1:])):
            has_dry_run = True
        if not has_dry_run:
          stop_p = False
          for a in p:
            if a == "--" and not stop_p:
              stop_p = True; continue
            if not stop_p and (a == "--force" or a == "--mirror" or (a.startswith("-") and not a.startswith("--") and "f" in a[1:])):
              return True
            if not stop_p and (a == "--delete" or (a.startswith("-") and not a.startswith("--") and "d" in a[1:])):
              has_del = True
            elif not stop_p and a.startswith("--force-with-lease="):
              has_lease = True
              spec = a.split("=", 1)[1].strip()
              if not spec or spec.endswith(":"):
                return True
              ref = spec.split(":", 1)[0].strip().lower()
              if ref in ("main", "master", "refs/heads/main", "refs/heads/master") or ref.endswith(("/main", "/master")):
                return True
            elif not stop_p and a == "--force-with-lease":
              has_lease = True
            elif (stop_p or not a.startswith("-")) and a.startswith("+") and len(a) > 1:
              return True
            elif stop_p or not a.startswith("-"):
              pos_push.append(a)
          for a in pos_push:
            if ":" in a:
              src_r, dst_r = a.split(":", 1)
              dst_clean = dst_r.lstrip("+").strip().lower()
              if dst_r.startswith("+") or (src_r == "" and (dst_clean in ("main", "master", "refs/heads/main", "refs/heads/master") or dst_clean.endswith(("/main", "/master")))):
                return True
          if has_lease or has_del:
            for r in (pos_push[1:] if len(pos_push) >= 2 else pos_push):
              dst = r.lower().split(":")[-1].lstrip("+").strip()
              if dst in ("main", "master", "refs/heads/main", "refs/heads/master") or dst.endswith(("/main", "/master")):
                return True
      return False

    def _check_find_seg(t, depth, eff_xroot, seg_ph):
      f_roots, fi_r = [], 1
      while fi_r < len(t):
        fa = t[fi_r]
        if fa in ("-H", "-L", "-P", "--") or fa.startswith("-O"):
          fi_r += 1
          if fa == "--":
            break
        elif fa == "-D" and fi_r + 1 < len(t):
          fi_r += 2
        else:
          break
      while fi_r < len(t) and t[fi_r] not in ("(", "!", "-not") and not t[fi_r].startswith("-"):
        f_roots.append(t[fi_r]); fi_r += 1
      f_roots = f_roots or ["."]
      fi = 1
      while fi < len(t):
        if t[fi] in ("-exec", "-execdir", "-ok", "-okdir"):
          fj = fi + 1
          ex_toks = []
          while fj < len(t) and t[fj] not in (";", "+"):
            ex_toks.append(t[fj]); fj += 1
          if ex_toks:
            for fr in f_roots:
              if is_bad(" ".join(shlex.quote(fr if x == "{}" else x.replace("{}", fr)) for x in ex_toks), depth + 1, xargs_root=eff_xroot, xargs_ph=seg_ph):
                return True
          fi = fj + 1; continue
        fi += 1
      if "-delete" in t[1:]:
        has_narrow = any(
        fa2 in ("-name", "-iname", "-regex", "-iregex", "-path", "-ipath", "-wholename") and fi2 + 1 < len(t) and t[fi2 + 1].strip(qchars) not in ("", "*", ".*", "**", "*.*")
        for fi2, fa2 in enumerate(t[1:], 1)
        )
        for fr in f_roots:
          nfr = norm_p(fr)
          if path_hits_git(fr) or danger_find_root.fullmatch(fr.strip(qchars)) or danger_find_root.fullmatch(nfr) or "$" in fr or (nfr == "." and not has_narrow):
            return True
      return False

    def _strip_unquoted_redirs(seg):
      out, here_strs = [], []
      in_s, in_d, in_as, esc = False, False, False, False
      paren_d, in_arith, in_dbl_brack = 0, False, False
      cp_pos = True
      tok_start = 0
      i, n = 0, len(seg)
      while i < n:
        ch = seg[i]
        if in_as:
          out.append(ch)
          if esc: esc = False
          elif ch == "\\": esc = True
          elif ch == sq: in_as = False
          i += 1; continue
        if esc:
          out.append(ch); esc = False; i += 1; continue
        if ch == "\\" and not in_s:
          out.append(ch); esc = True; i += 1; continue
        if ch == "$" and not in_s and not in_d and i + 1 < n and seg[i + 1] == sq:
          in_as = True; out.append(seg[i : i + 2]); i += 2; continue
        if ch == sq and not in_d:
          in_s = not in_s; out.append(ch); cp_pos = False; i += 1; continue
        if ch == "\"" and not in_s:
          in_d = not in_d; out.append(ch); cp_pos = False; i += 1; continue
        if not in_s:
          if seg[i : i + 2] == "$(" or (not in_d and seg[i : i + 2] in ("<(", ">(", "=(")):
            paren_d += 1; out.append(seg[i : i + 2]); i += 2; continue
          if ch == bt:
            jb, eb = i + 1, False
            while jb < n:
              cb = seg[jb]
              if eb: eb = False
              elif cb == "\\": eb = True
              elif cb == bt: break
              jb += 1
            if jb < n:
              out.append(seg[i : jb + 1]); i = jb + 1; cp_pos = False; continue
        if not in_s and not in_d:
          if in_arith:
            out.append(ch)
            if ch == "(": paren_d += 1
            elif ch == ")":
              paren_d -= 1
              if paren_d == 0: in_arith = False; cp_pos = False
            i += 1; continue
          if paren_d > 0:
            out.append(ch)
            if ch == "(": paren_d += 1
            elif ch == ")": paren_d -= 1
            i += 1; continue
          if cp_pos and seg[i : i + 2] == "((" and (i == 0 or seg[i - 1].isspace() or seg[i - 1] in ";|&()\n{"):
            in_arith = True; paren_d = 2; out.append("(("); i += 2; continue
          if not in_dbl_brack and cp_pos and seg[i : i + 2] == "[[" and (i + 2 == n or seg[i + 2].isspace()):
            in_dbl_brack = True; out.append("[["); i += 2; tok_start = len(out); continue
          if in_dbl_brack:
            if seg[i : i + 2] == "]]" and (i == 0 or seg[i - 1].isspace()) and (i + 2 == n or seg[i + 2].isspace() or seg[i + 2] in ";|&()\n<>"):
              in_dbl_brack = False; cp_pos = False; out.append("]]"); i += 2; tok_start = len(out); continue
            out.append(ch); i += 1; continue
          if ch in ("<", ">"):
            pref = "".join(out[tok_start:])
            if (pref and all(c.isdigit() for c in pref)) or (pref == "&" and ch == ">"):
              del out[tok_start:]
            op = seg[i : i + 3] if seg[i : i + 3] in ("<<<", "<<-") else (seg[i : i + 2] if seg[i : i + 2] in ("<<", ">>", "<>", ">|", "<&", ">&") else ch)
            k = i + len(op)
            while k < n and seg[k] in (" ", "\t"):
              k += 1
            w_start = k
            w_s, w_d, w_as, w_e, w_p = False, False, False, False, 0
            while k < n:
              cw = seg[k]
              if w_as:
                if w_e: w_e = False
                elif cw == "\\": w_e = True
                elif cw == sq: w_as = False
                k += 1; continue
              if w_e: w_e = False; k += 1; continue
              if cw == "\\" and not w_s: w_e = True; k += 1; continue
              if cw == "$" and not w_s and not w_d and k + 1 < n and seg[k + 1] == sq: w_as = True; k += 2; continue
              if cw == sq and not w_d: w_s = not w_s; k += 1; continue
              if cw == "\"" and not w_s: w_d = not w_d; k += 1; continue
              if not w_s:
                if seg[k : k + 2] == "$(": w_p += 1; k += 2; continue
                if cw == bt:
                  kb, eb2 = k + 1, False
                  while kb < n:
                    cb2 = seg[kb]
                    if eb2: eb2 = False
                    elif cb2 == "\\": eb2 = True
                    elif cb2 == bt: break
                    kb += 1
                  if kb < n: k = kb + 1; continue
              if not w_s and not w_d:
                if w_p > 0:
                  if cw == "(": w_p += 1
                  elif cw == ")": w_p -= 1
                  k += 1; continue
                if cw.isspace() or cw in "<>;|&()":
                  break
              k += 1
            w_raw = seg[w_start:k]
            if op == "<<<" and w_raw:
              try:
                hs_parts = shlex.split(w_raw)
                here_strs.append(" ".join(hs_parts) if hs_parts else w_raw)
              except ValueError:
                here_strs.append(w_raw.strip(qchars) or w_raw)
            if out and not out[-1].isspace() and k < n and not seg[k].isspace():
              out.append(" ")
            tok_start = len(out)
            i = k
            continue
          if ch.isspace() or ch in ";|&()\n":
            out.append(ch); tok_start = len(out)
            if ch in ";|&\n(": cp_pos = True
            i += 1; continue
          cp_pos = (ch == "!" and cp_pos)
        out.append(ch); i += 1
      return "".join(out), here_strs

    def is_bad(s, depth=0, xargs_root=False, xargs_ph="{}"):
      if depth > 6:
        return True
      for sub_cmd in extract_subst(s):
        if is_bad(sub_cmd, depth + 1, xargs_root=xargs_root, xargs_ph=xargs_ph):
          return True
      hd_queue = extract_heredoc_bodies(s) if "<<" in s else []
      hd_cursor = 0
      for pipeline in split_seqs_and_pipes(s):
        pipe_has_root, prev_pipe_cmds, pipe_src_cmds = False, [], []
        for seg in pipeline:
          seg_hd_cnt = count_top_hds(seg) if hd_cursor < len(hd_queue) else 0
          seg_hds = hd_queue[hd_cursor : hd_cursor + seg_hd_cnt]
          hd_cursor += seg_hd_cnt
          seg_dec = decode_ansi_c_quotes(seg)
          r_outs, r_ins = extract_redir_targets(seg_dec)
          if any(path_hits_git(ro) or is_secret_tok(ro) for ro in r_outs) or any(is_secret_tok(ri) for ri in r_ins):
            return True
          seg_clean, seg_hs = _strip_unquoted_redirs(seg_dec)
          try:
            toks, unmatched_q = shlex.split(seg_clean), False
          except ValueError:
            toks, unmatched_q = [w.strip(qchars) or w for w in seg_clean.split()], True
          i, saw_xargs, seg_ph, env_s_cnt = 0, False, xargs_ph, 0
          while i < len(toks):
            cur = toks[i]
            base_cur = cur.rsplit("/", 1)[-1]
            if base_cur in priv_cmds:
              return True
            if base_cur in _wrap_specs:
              sv, lv, tail_mode = _wrap_specs[base_cur]
              i += 1
              while i < len(toks) and toks[i].startswith("-"):
                a = toks[i]
                if a == "--":
                  i += 1; break
                if tail_mode == 4:
                  if a in ("-o", "--output") and i + 1 < len(toks) and (path_hits_git(toks[i + 1]) or is_secret_tok(toks[i + 1])):
                    return True
                  if a.startswith("--output=") and (path_hits_git(a.split("=", 1)[1]) or is_secret_tok(a.split("=", 1)[1])):
                    return True
                i = _step_opt(toks, i, sv, lv)
              if tail_mode == 1 and i < len(toks) and not toks[i].startswith("-"):
                i += 1
              elif tail_mode == 2 and i < len(toks) and re.fullmatch(r"\d+", toks[i]):
                i += 1
              elif tail_mode == 3 and i < len(toks):
                if is_bad(" ".join(toks[i:]), depth + 1, xargs_root=xargs_root or pipe_has_root, xargs_ph=seg_ph):
                  return True
            elif base_cur == "flock":
              i += 1; flock_c = None
              while i < len(toks):
                a = toks[i]
                if a == "--":
                  i += 1; break
                if a in ("-c", "--command") and i + 1 < len(toks):
                  flock_c = toks[i + 1]; i += 2; break
                if a.startswith("--command="):
                  flock_c = a.split("=", 1)[1]; i += 1; break
                if a.startswith("-") and not a.startswith("--") and "c" in a[1:]:
                  c_i = a.find("c")
                  if c_i + 1 < len(a):
                    flock_c = a[c_i + 1 :]; i += 1
                  elif i + 1 < len(toks):
                    flock_c = toks[i + 1]; i += 2
                  else:
                    i += 1
                  break
                if a.startswith("-"):
                  i = _step_opt(toks, i, "wEc", ("-w", "--timeout", "-E", "--conflict-exit-code"))
                else:
                  break
              if flock_c is not None:
                if is_bad(flock_c, depth + 1, xargs_root=xargs_root or pipe_has_root, xargs_ph=seg_ph):
                  return True
                i = len(toks); break
              if i < len(toks):
                if is_secret_tok(toks[i]) or path_hits_git(toks[i]):
                  return True
                i += 1
              if i < len(toks) and toks[i] in ("-c", "--command") and i + 1 < len(toks):
                if is_bad(toks[i + 1], depth + 1, xargs_root=xargs_root or pipe_has_root, xargs_ph=seg_ph):
                  return True
                i = len(toks); break
              if i < len(toks) and toks[i].startswith("--command="):
                if is_bad(toks[i].split("=", 1)[1], depth + 1, xargs_root=xargs_root or pipe_has_root, xargs_ph=seg_ph):
                  return True
                i = len(toks); break
            elif base_cur == "script":
              i += 1; script_c = None
              while i < len(toks):
                a = toks[i]
                if a == "--":
                  i += 1; break
                if a in ("-c", "--command") and i + 1 < len(toks):
                  script_c = toks[i + 1]; i += 2; continue
                if a.startswith("--command="):
                  script_c = a.split("=", 1)[1]; i += 1; continue
                if a.startswith("-") and not a.startswith("--"):
                  h_sc = False
                  for k_ch in range(1, len(a)):
                    ch_o = a[k_ch]
                    if ch_o == "c":
                      script_c = a[k_ch + 1 :] if k_ch + 1 < len(a) else (toks[i + 1] if i + 1 < len(toks) else None)
                      i += 1 if (k_ch + 1 < len(a) or i + 1 >= len(toks)) else 2
                      h_sc = True; break
                    if ch_o in "IOBTmEo":
                      i += 1 if (k_ch + 1 < len(a) or i + 1 >= len(toks)) else 2
                      h_sc = True; break
                  if not h_sc:
                    i += 1
                elif a.startswith("-"):
                  i = _step_opt(toks, i, "", ("--log-in", "--log-out", "--log-io", "--log-timing", "--logging-format", "--echo", "--output-limit"))
                else:
                  break
              if any(path_hits_git(rt) or is_secret_tok(rt) for rt in toks[i:]):
                return True
              if script_c is not None:
                if is_bad(script_c, depth + 1, xargs_root=xargs_root or pipe_has_root, xargs_ph=seg_ph):
                  return True
                i = len(toks); break
            elif cur in shell_keywords or base_cur in ("nohup", "time", "builtin", "busybox", "command"):
              i += 1
              if base_cur in ("time", "command", "nohup", "builtin"):
                while i < len(toks) and toks[i].startswith("-"):
                  fw = toks[i]; i += 1
                  if fw == "--":
                    break
            elif "=" in cur and not cur.startswith("-"):
              if is_secret_tok(cur.split("=", 1)[1]):
                return True
              i += 1
            elif base_cur == "env":
              i += 1
              while i < len(toks):
                a = toks[i]
                if a == "--":
                  i += 1; break
                s_payload, s_next_i = None, i + 1
                if a in ("-S", "--split-string") and i + 1 < len(toks):
                  s_payload, s_next_i = toks[i + 1], i + 2
                elif a.startswith("--split-string="):
                  s_payload, s_next_i = a.split("=", 1)[1], i + 1
                elif a in ("-u", "--unset", "-C", "--chdir", "--argv0") and i + 1 < len(toks):
                  i += 2; continue
                elif a.startswith("-") and not a.startswith("--"):
                  h_env = False
                  for k_ch in range(1, len(a)):
                    ch_o = a[k_ch]
                    if ch_o == "S":
                      rest_s = a[k_ch + 1:]
                      if rest_s:
                        s_payload, s_next_i = rest_s, i + 1
                      elif i + 1 < len(toks):
                        s_payload, s_next_i = toks[i + 1], i + 2
                      h_env = True; break
                    if ch_o in "uC":
                      i += 1 if (k_ch + 1 < len(a) or i + 1 >= len(toks)) else 2
                      h_env = True; break
                  if s_payload is None and h_env:
                    continue
                if s_payload is not None:
                  env_s_cnt += 1
                  if env_s_cnt > 8 or is_bad(s_payload, depth + 1, xargs_root=xargs_root or pipe_has_root, xargs_ph=seg_ph):
                    return True
                  try:
                    s_toks = shlex.split(s_payload)
                  except ValueError:
                    s_toks = s_payload.split()
                  toks = toks[:i] + s_toks + toks[s_next_i:]; continue
                if a.startswith("-"):
                  i += 1
                elif "=" in a:
                  if is_secret_tok(a.split("=", 1)[1]):
                    return True
                  i += 1
                else:
                  break
            elif base_cur == "xargs":
              saw_xargs = True; i += 1
              while i < len(toks):
                a = toks[i]
                if a == "--":
                  i += 1; break
                if a == "-I" and i + 1 < len(toks):
                  seg_ph = toks[i + 1] or "{}"; i += 2
                elif a.startswith("-I") and len(a) > 2:
                  seg_ph = a[2:]; i += 1
                elif a.startswith("--replace="):
                  seg_ph = a.split("=", 1)[1] or "{}"; i += 1
                elif a == "--replace":
                  seg_ph = "{}"; i += 1
                elif a in ("-a", "--arg-file") and i + 1 < len(toks):
                  if is_secret_tok(toks[i + 1]):
                    return True
                  i += 2
                elif a.startswith("--arg-file="):
                  if is_secret_tok(a.split("=", 1)[1]):
                    return True
                  i += 1
                elif a in ("-n", "-P", "-L", "-s", "-d", "-E", "--max-args", "--max-procs", "--max-lines", "--max-chars", "--delimiter", "--eof") and i + 1 < len(toks):
                  i += 2
                elif a.startswith("-") and not a.startswith("--"):
                  h_x = False
                  for k_ch in range(1, len(a)):
                    ch_o = a[k_ch]
                    if ch_o == "I":
                      rest_i = a[k_ch + 1:]
                      if rest_i:
                        seg_ph = rest_i; i += 1
                      elif i + 1 < len(toks):
                        seg_ph = toks[i + 1] or "{}"; i += 2
                      else:
                        i += 1
                      h_x = True; break
                    if ch_o == "a":
                      af = a[k_ch + 1 :] if k_ch + 1 < len(a) else (toks[i + 1] if i + 1 < len(toks) else "")
                      if af and is_secret_tok(af):
                        return True
                      i += 1 if (k_ch + 1 < len(a) or i + 1 >= len(toks)) else 2
                      h_x = True; break
                    if ch_o in "nPLsdE":
                      i += 1 if (k_ch + 1 < len(a) or i + 1 >= len(toks)) else 2
                      h_x = True; break
                  if not h_x:
                    i += 1
                elif a.startswith("-"):
                  i += 1
                else:
                  break
            else:
              break
          t = toks[i:]
          if not t:
            continue
          if any(c in t[0] for c in ("$", bt, "*", "?", "[")):
            return True
          name = t[0].rsplit("/", 1)[-1]
          eff_xroot = xargs_root or (saw_xargs and pipe_has_root)
          if saw_xargs and any(is_secret_tok(pc) for pc in prev_pipe_cmds):
            return True
          if name in shell_names:
            for ps_in in extract_proc_subst_ins(seg_dec):
              if is_bad(ps_in + " | " + name, depth + 1, xargs_root=eff_xroot, xargs_ph=seg_ph):
                return True
            for hi, ha in enumerate(t[1:], 1):
              m_hs = re.match(r"^\d*<<<(.*)$", ha)
              if m_hs:
                hs_val = m_hs.group(1)
                if hs_val:
                  if is_bad(hs_val, depth + 1, xargs_root=eff_xroot, xargs_ph=seg_ph):
                    return True
                elif hi + 1 < len(t):
                  if is_bad(" ".join(t[hi + 1:]) if unmatched_q else t[hi + 1], depth + 1, xargs_root=eff_xroot, xargs_ph=seg_ph):
                    return True
            j, saw_c, saw_s, shell_ops = 1, False, False, []
            while j < len(t):
              a = t[j]
              if a == "--":
                shell_ops.extend(t[j + 1:]); break
              if (a in ("-o", "+o", "-O", "+O", "--init-file", "--rcfile") or re.fullmatch(r"\d*(?:<<<|<<-?)|(?:\d+|&)?(?:>>?\|?|<>|<)", a)) and j + 1 < len(t):
                j += 2; continue
              if re.match(r"^(?:\d*<<|(?:\d+|&)?(?:>>?\|?|<>|<)).+", a):
                j += 1; continue
              if a == "--command" and j + 1 < len(t):
                saw_c = True
                if is_bad(t[j + 1], depth + 1, xargs_root=eff_xroot, xargs_ph=seg_ph):
                  return True
                break
              if a.startswith("--command="):
                saw_c = True
                if is_bad(a.split("=", 1)[1], depth + 1, xargs_root=eff_xroot, xargs_ph=seg_ph):
                  return True
                break
              if a.startswith("-") and not a.startswith("--") and "c" in a[1:]:
                saw_c = True; k = j + 1
                if k < len(t) and t[k] == "--":
                  k += 1
                if k < len(t) and is_bad(t[k], depth + 1, xargs_root=eff_xroot, xargs_ph=seg_ph):
                  return True
                break
              if a.startswith("-") and not a.startswith("--") and "s" in a[1:]:
                saw_s = True
              elif not a.startswith("-") and not (a.startswith("+") and len(a) > 1):
                shell_ops.append(a)
              j += 1
            if not saw_c and (saw_s or not shell_ops or shell_ops[0] == "-"):
              for p_cmd in prev_pipe_cmds:
                if is_bad(p_cmd, depth + 1, xargs_root=eff_xroot, xargs_ph=seg_ph):
                  return True
              for ps_cmd in pipe_src_cmds:
                if is_bad(ps_cmd + " | " + name, depth + 1, xargs_root=eff_xroot, xargs_ph=seg_ph):
                  return True
              for hb, _hq in seg_hds:
                if hb and is_bad(hb, depth + 1, xargs_root=eff_xroot, xargs_ph=seg_ph):
                  return True
              for hstr in seg_hs:
                if hstr and is_bad(hstr, depth + 1, xargs_root=eff_xroot, xargs_ph=seg_ph):
                  return True
          if name == "eval":
            ev_args = [a for a in t[1:] if a != "--"]
            if ev_args and is_bad(" ".join(ev_args), depth + 1, xargs_root=eff_xroot, xargs_ph=seg_ph):
              return True
            for hb, _hq in seg_hds:
              if hb and is_bad(hb, depth + 1, xargs_root=eff_xroot, xargs_ph=seg_ph):
                return True
            for hstr in seg_hs:
              if hstr and is_bad(hstr, depth + 1, xargs_root=eff_xroot, xargs_ph=seg_ph):
                return True
          if name.startswith("python") or name in ("node", "nodejs", "ruby", "perl", "eval") or name in awk_names:
            for arg in list(t[1:]) + [hb for hb, _hq in seg_hds if hb] + [hs for hs in seg_hs if hs]:
              fa = _fold_code_lits(arg)
              has_io = bool(re.search(r"(?:\bos\.|\b(?:open|read|read_text|read_bytes|readFile|readFileSync|readlines|write|write_text|write_bytes|writeFile|writeFileSync|Path|File|fs|fsPromises|shutil|pathlib|glob|iglob|scandir|listdir|walk|subprocess|system|popen|exec|execSync|spawn|spawnSync|create_subprocess|eval|compile|getattr|__builtins__|__import__|dotenv|load_dotenv|dotenv_values|slurp|require|curl|fetch|stat|lstat|exists|unlink|remove|remove_tree|rmtree|rm_rf|rm_r|rmdir|rename|copy|replace|chmod|chown|symlink|getline|pty|Open3|passthru|proc_open)\b|\.\s*rm(?:_rf|_r)?\s*(?:\(|\s*[" + qchars + r"])|\b(?:File|IO)\.write\b)", fa, re.IGNORECASE))
              awk_io = (name in awk_names) and bool(re.search(r"\bsystem\s*\(|\bgetline\b|\|\s*[" + qchars + r"]|(?:^|[^<>=!])>{1,2}\s*(?:[" + qchars + r"(]|[A-Za-z_])", fa))
              if (name == "eval" or has_io or awk_io) and any(not is_env_exempt_base(m.group(0).lower()) for m in env_inline_re.finditer(fa)):
                return True
              if ssh_inline_re.search(fa) and (name == "eval" or has_io or awk_io):
                return True
              if git_inline_re.search(fa) and (git_mut_re.search(fa) or (name in awk_names and bool(re.search(r"(?:^|[^<>=!])>{1,2}\s*(?:[" + qchars + r"(]|[A-Za-z_])", fa)))):
                return True
              if name != "eval" and (has_io or (name in awk_names and bool(re.search(r"\bsystem\s*\(|\bgetline\b|\|\s*[" + qchars + r"]", fa)))):
                has_del = bool(inline_fs_del_re.search(fa))
                for cc in extract_code_cmds(fa):
                  if has_del:
                    nl = norm_p(cc)
                    if danger_rm.fullmatch(cc.strip(qchars)) or danger_rm.fullmatch(nl) or git_path_re.search(nl) or is_secret_tok(cc):
                      return True
                  if is_bad(cc, depth + 1, xargs_root=eff_xroot, xargs_ph=seg_ph):
                    return True
          skip_secret = name in ("echo", "printf")
          gj = -1
          if name in ("grep", "egrep", "fgrep", "rg", "ag", "ack"):
            skip_secret = True
            if _grep_has_secret(t[1:], True):
              return True
          elif name == "git":
            gj = 1
            while gj < len(t):
              ga = t[gj]
              if ga in ("-C", "-c", "--config-env", "--git-dir", "--work-tree", "--namespace", "--exec-path", "--super-prefix"):
                gj += 2
              elif ga.startswith("-"):
                gj += 1
              else:
                break
            gsub = t[gj] if gj < len(t) else ""
            gp = t[gj + 1 :]
            if gsub == "check-ignore" or (gsub == "rm" and "--cached" in gp):
              skip_secret = True
              if any(ssh_re.search(norm_p(gt)) or any(ssh_re.search(rv) for rv in real_variants(gt)) for gt in t[1:]):
                return True
            elif gsub == "grep":
              skip_secret = True
              if any(is_secret_tok(gt) for gt in t[1:gj]) or _grep_has_secret(gp, False):
                return True
            elif gsub in ("log", "whatchanged", "shortlog"):
              skip_secret = True
              if any(is_secret_tok(gt) for gt in t[1:gj]):
                return True
              glk, gl_stop = 0, False
              while glk < len(gp):
                gla = gp[glk]
                if gla == "--" and not gl_stop:
                  gl_stop = True; glk += 1; continue
                if not gl_stop and gla in ("-S", "-G", "--grep", "--author", "--committer") and glk + 1 < len(gp):
                  glk += 2; continue
                if not gl_stop and (gla.startswith(("--grep=", "--author=", "--committer=")) or (gla.startswith(("-S", "-G")) and len(gla) > 2)):
                  glk += 1; continue
                if is_secret_tok(gla):
                  return True
                glk += 1
          if not skip_secret and any(is_secret_tok(tok) for tok in t):
            return True
          for ti, tok in enumerate(t):
            if re.fullmatch(r"(?:\d+|&)?>>?\|?", tok) and ti + 1 < len(t):
              if path_hits_git(t[ti + 1]):
                return True
            else:
              m_rd = re.match(r"^(?:\d+|&)?>>?\|?(.+)$", tok)
              if m_rd and path_hits_git(m_rd.group(1)):
                return True
          if name == "tee" or name in ("truncate", "chmod", "chown"):
            if any(not a.startswith("-") and path_hits_git(a) for a in t[1:]):
              return True
          elif name == "dd":
            if any(a.startswith("of=") and path_hits_git(a[3:]) for a in t[1:]):
              return True
          elif name in ("cp", "mv", "install", "ln"):
            pos_args, t_dirs, k = [], [], 1
            while k < len(t):
              a = t[k]
              if a == "--":
                pos_args.extend(t[k + 1:]); break
              if a in ("-t", "--target-directory") and k + 1 < len(t):
                t_dirs.append(t[k + 1]); k += 2; continue
              if a.startswith("--target-directory="):
                t_dirs.append(a.split("=", 1)[1]); k += 1; continue
              if a.startswith("-t") and len(a) > 2:
                t_dirs.append(a[2:]); k += 1; continue
              if not a.startswith("-"):
                pos_args.append(a)
              k += 1
            if any(path_hits_git(td) for td in t_dirs):
              return True
            if name in ("mv", "ln"):
              if any(path_hits_git(pa) for pa in pos_args):
                return True
            elif len(pos_args) >= 2 and path_hits_git(pos_args[-1]):
              return True
          elif name == "sed":
            has_ip, skip_n, s_args = False, False, []
            for a in t[1:]:
              if skip_n:
                skip_n = False; continue
              if a in ("-e", "-f", "--expression", "--file"):
                skip_n = True; continue
              if a.startswith("--in-place") or (a.startswith("-") and not a.startswith("--") and "i" in a[1:]):
                has_ip = True
              elif not a.startswith("-"):
                s_args.append(a)
            if has_ip and any(path_hits_git(a) for a in s_args):
              return True
          elif name == "find":
            if _check_find_seg(t, depth, eff_xroot, seg_ph):
              return True
          if name == "rm":
            opts, pos, stop = [], [], False
            for a in t[1:]:
              if a == "--" and not stop:
                stop = True
              elif not stop and a.startswith("-") and a != "-":
                opts.append(a)
              else:
                pos.append(a)
            if any(path_hits_git(p) for p in pos):
              return True
            if any(o == "--recursive" or (not o.startswith("--") and any(c in "rR" for c in o[1:])) for o in opts):
              if any(is_danger_rm_target(p) for p in pos) or (eff_xroot and (not pos or any(seg_ph in p for p in pos))):
                return True
          elif name == "git":
            if _check_git_subcmd(t, gj):
              return True
          if name == "echo":
            p_args = list(t[1:])
            while p_args and re.fullmatch(r"-[neE]+", p_args[0]):
              p_args.pop(0)
            prev_pipe_cmds = [a for a in p_args if a] + ([" ".join(p_args)] if len(p_args) > 1 else [])
            pipe_src_cmds = []
          elif name == "printf":
            prev_pipe_cmds = format_printf_cmd(t[1:])
            pipe_src_cmds = []
          elif name == "tee":
            pass
          elif name == "cat":
            cat_ps = extract_proc_subst_ins(seg_dec)
            cat_has_stdin = "-" in t[1:]
            cat_has_files = any(a != "-" and not a.startswith("-") and not a.startswith("<(") for a in t[1:])
            if cat_ps:
              if not cat_has_stdin:
                prev_pipe_cmds = []
              pipe_src_cmds = (pipe_src_cmds if cat_has_stdin else []) + cat_ps
            elif seg_hds or seg_hs:
              prev_pipe_cmds = [hb for hb, _hq in seg_hds if hb] + [hs for hs in seg_hs if hs]
              pipe_src_cmds = []
            elif cat_has_files:
              prev_pipe_cmds, pipe_src_cmds = [], []
          else:
            prev_pipe_cmds, pipe_src_cmds = [], []
          pipe_has_root = pipe_has_root or any(is_danger_rm_target(tok) for tok in t[1:])
      return False

    print(json.dumps({"decision": "deny", "reason": f"Blocked irreversible command by max-agent PreToolUse gate: {cmd.strip()}"}) if is_bad(cmd) else json.dumps({"decision": "allow"}))
except SystemExit:
    raise
except Exception:
    _deny("Blocked by max-agent PreToolUse gate: internal parser error")
