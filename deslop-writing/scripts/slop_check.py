#!/usr/bin/env python3
"""slop_check: a local, offline detector for AI-writing tells.

No network, no model, stdlib only. It scores prose and lists each hit with a
line number, so an agent can rewrite the exact sentence.

Usage:
  slop_check.py FILE...            check files (exit 1 when any fails)
  slop_check.py -                  check stdin
  slop_check.py --json FILE        machine-readable result
  slop_check.py --hook pre|post    Claude Code hook mode (reads hook JSON on stdin)
"""
import json, os, re, shlex, sys

# Rules are data in patterns.py, so they change without touching the scorer.
sys.dont_write_bytecode = True  # never leave .pyc in a skill or fleet release dir
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from patterns import PATTERNS  # noqa: E402

WEIGHT = {"high": 10, "med": 4, "low": 1}
# Fail on any high hit, or on penalty per 100 words above MAX_DENSITY. Short
# texts use raw penalty: one medium hit in a 30-word title is already loud.
MAX_DENSITY = 3.0
SHORT_WORDS = 120
MAX_SHORT_PENALTY = 8

PROSE_EXT = {".md", ".mdx", ".markdown", ".txt", ".rst", ".adoc"}
SKIP_PATH_PARTS = (
    "/node_modules/", "/vendor/", "/.git/", "/memory/", "/.claude/projects/",
    "/transcripts/", "/fixtures/", "/__snapshots__/",
)
SKIP_STEMS = {"changelog", "license", "notice", "third-party-notices"}
COMPILED = [(pid, sev, re.compile(rx, re.IGNORECASE | re.MULTILINE), msg)
            for pid, sev, rx, msg in PATTERNS]


def disabled(text):
    """True when the front matter block, and only it, says `deslop: off`."""
    m = re.match(r"\A---\n(.*?)\n---\s*\n", text, re.S)
    return bool(m and re.search(r"^deslop:\s*off\s*$", m.group(1), re.M))


def strip_ignored(text):
    """Blank out regions the detector must not judge, keeping line numbers."""
    def blank(m):
        return re.sub(r"[^\n]", " ", m.group(0))

    if disabled(text):
        return ""
    text = re.sub(r"<!--\s*deslop:off\s*-->.*?(?:<!--\s*deslop:on\s*-->|\Z)", blank, text, flags=re.S)
    text = re.sub(r"\A---\n.*?\n---\n", blank, text, flags=re.S)       # front matter
    text = re.sub(r"^[ \t]*(```|~~~).*?^[ \t]*\1[^\n]*$", blank, text, flags=re.S | re.M)
    text = re.sub(r"<!--.*?-->", blank, text, flags=re.S)
    text = re.sub(r"`[^`\n]+`", blank, text)
    text = re.sub(r"^\s*>.*$", blank, text, flags=re.M)
    return re.sub(r"https?://\S+", blank_url, text)


def blank_url(m):
    """Blank a URL but keep its tracking parameters, so the utm rule sees them."""
    url = m.group(0)
    kept = "".join(re.findall(r"[?&](?:utm_source|referrer)=[^&\s]*", url, re.I))
    return kept + " " * (len(url) - len(kept))


def check(text):
    clean = strip_ignored(text)
    cjk = len(re.findall(r"[\u3400-\u9fff\uf900-\ufaff]", clean))
    words = len(re.findall(r"\b\w+\b", re.sub(r"[\u3400-\u9fff\uf900-\ufaff]+", " ", clean))) + cjk // 2
    found = sorted(((m.start(), m.end(), -WEIGHT[sev], pid, sev, msg, m.group(0))
                    for pid, sev, rx, msg in COMPILED for m in rx.finditer(clean)))
    hits, end = [], -1
    for start, stop, _, pid, sev, msg, text in found:  # one phrase scores once
        if start < end:
            continue
        end = stop
        hits.append({"id": pid, "severity": sev, "line": clean.count("\n", 0, start) + 1,
                     "match": text.strip()[:60], "message": msg})
    hits.sort(key=lambda h: (h["line"], h["id"]))
    penalty = sum(WEIGHT[h["severity"]] for h in hits)
    density = round(penalty * 100 / max(words, 1), 2)
    high = any(h["severity"] == "high" for h in hits)
    if words < SHORT_WORDS:
        ok = not high and penalty <= MAX_SHORT_PENALTY
    else:
        ok = not high and density <= MAX_DENSITY
    return {"pass": ok, "words": words, "penalty": penalty, "density": density, "hits": hits}


def render(result, label, limit=25):
    head = (f"{label}: {'PASS' if result['pass'] else 'FAIL'} "
            f"(penalty {result['penalty']}, {result['density']}/100 words, {result['words']} words)")
    lines = [head]
    for h in result["hits"][:limit]:
        lines.append(f"  L{h['line']} [{h['severity']}] {h['id']}: \"{h['match']}\" - {h['message']}")
    if len(result["hits"]) > limit:
        lines.append(f"  ... {len(result['hits']) - limit} more")
    return "\n".join(lines)


# ---------------------------------------------------------------- hook mode

PUBLISH_KEYS = {"body", "description", "content", "text", "message", "comment",
                "notes", "title", "summary", "post", "caption"}
GH_TEXT_FLAGS = {"--body": "v", "-b": "v", "--title": "v", "-t": "v", "--notes": "v",
                 "-n": "v", "--body-file": "f", "-F": "f", "--notes-file": "f",
                 "--template": "f", "-T": "f"}
GH_PUBLISH = {("pr", "create"), ("pr", "edit"), ("pr", "comment"), ("pr", "review"),
              ("issue", "create"), ("issue", "edit"), ("issue", "comment"),
              ("release", "create"), ("release", "edit")}


def is_prose_path(path):
    if not path or os.path.splitext(path)[1].lower() not in PROSE_EXT:
        return False
    stem = os.path.splitext(os.path.basename(path))[0].lower()
    return stem not in SKIP_STEMS and not any(part in "/" + path for part in SKIP_PATH_PARTS)


def file_disabled(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            return disabled(fh.read(4000))
    except OSError:
        return False


def unheredoc(value):
    m = re.match(r"\s*\$\(cat\s+<<-?\s*['\"]?(\w+)['\"]?\n(.*)\n\1\s*\)\s*\Z", value, re.S)
    return m.group(2) if m else value


def gh_texts(command):
    """Text a `gh` publish command would post. One tokenize pass keeps `;` in a
    quoted body. Fails open on a `$VAR` body and on `--body-file -`."""
    lexer = shlex.shlex(command, posix=True, punctuation_chars=";&|")
    lexer.whitespace_split = True
    try:
        tokens = list(lexer)
    except ValueError:
        return []
    texts, argv = [], []
    for token in tokens + [";"]:
        if token and set(token) <= set(";&|"):
            texts.extend(gh_argv_texts(argv))
            argv = []
        else:
            argv.append(token)
    return texts


def gh_argv_texts(argv):
    while argv and (argv[0] == "env" or re.match(r"^\w+=", argv[0])):
        argv = argv[1:]
    if not argv or os.path.basename(argv[0]) != "gh":
        return []
    # Group is the first positional; action is the first later positional that
    # names a publish verb, so flags and their values may sit anywhere.
    pos = [a for k, a in enumerate(argv[1:], 1) if not a.startswith("-") and argv[k - 1] not in ("-R", "--repo")]
    if not pos or not any((pos[0], a) in GH_PUBLISH for a in pos[1:]):
        return []
    texts, i = [], 1
    while i < len(argv):
        arg, value = argv[i], None
        if "=" in arg and arg.split("=", 1)[0] in GH_TEXT_FLAGS:
            arg, value = arg.split("=", 1)
        elif arg in GH_TEXT_FLAGS and i + 1 < len(argv):
            value = argv[i + 1]
            i += 1
        if value is not None:
            if GH_TEXT_FLAGS[arg] == "v":
                texts.append(unheredoc(value))
            elif value != "-":
                try:
                    with open(value, encoding="utf-8", errors="replace") as fh:
                        texts.append(fh.read())
                except OSError:
                    pass
        i += 1
    return texts


def collect_strings(node, out, key=None):
    if isinstance(node, dict):
        for k, v in node.items():
            collect_strings(v, out, k)
    elif isinstance(node, list):
        for v in node:
            collect_strings(v, out, key)
    elif isinstance(node, str) and key in PUBLISH_KEYS and (len(node.split()) >= 2 or re.search(r"[\u3400-\u9fff]", node)):
        out.append(node)


def hook_texts(event):
    tool = event.get("tool_name", "")
    data = event.get("tool_input") or {}
    if tool == "Bash":
        return "a publish command", gh_texts(data.get("command", ""))
    if tool in ("Write", "Edit", "MultiEdit"):
        path = data.get("file_path", "")
        if not is_prose_path(path) or file_disabled(path):
            return path, []
        if tool == "Write":
            return path, [data.get("content", "")]
        if tool == "Edit":
            return path, [data.get("new_string", "")]
        return path, [e.get("new_string", "") for e in data.get("edits", [])]
    if tool.startswith("mcp__"):
        out = []
        collect_strings(data, out)
        return tool.split("__")[-1], out
    return tool, []


def hook(mode):
    try:
        event = json.load(sys.stdin)
    except ValueError:
        return 0
    label, texts = hook_texts(event)
    texts = [t for t in texts if t and t.strip()]
    if not texts:
        return 0
    result = check("\n\n".join(texts))
    if result["pass"]:
        return 0
    report = render(result, label, limit=15)
    advice = ("Rewrite with the deslop-writing skill: fix every listed line, then retry. "
              "Quote a tell in backticks or a code block when you must name it.")
    if mode == "pre":
        out = {"hookSpecificOutput": {"hookEventName": "PreToolUse",
                                      "permissionDecision": "deny",
                                      "permissionDecisionReason": f"deslop: {report}\n{advice}"}}
    else:
        # additionalContext reaches the agent without stopping its turn.
        out = {"hookSpecificOutput": {"hookEventName": "PostToolUse",
                                      "additionalContext": f"deslop: {report}\n{advice}"}}
    print(json.dumps(out))
    return 0


def main(argv):
    if len(argv) >= 2 and argv[0] == "--hook":
        return hook(argv[1])
    as_json = "--json" in argv
    paths = [a for a in argv if a != "--json"] or ["-"]
    results, failed = {}, False
    for path in paths:
        try:
            text = sys.stdin.read() if path == "-" else open(path, encoding="utf-8").read()
        except OSError as err:
            print(f"slop_check: {err}", file=sys.stderr)
            return 2
        res = check(text)
        failed |= not res["pass"]
        results[path] = res
        if not as_json:
            print(render(res, "stdin" if path == "-" else path))
    if as_json:
        print(json.dumps(results, indent=2))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
