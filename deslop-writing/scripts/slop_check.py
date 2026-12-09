#!/usr/bin/env python3
"""slop_check: a local, offline detector for AI-writing tells.

No network, no model, stdlib only. It scores prose and lists each hit with a
line number, so an agent can rewrite the exact sentence.

Usage:
  slop_check.py FILE...            check files (exit 1 when any fails)
  slop_check.py -                  check stdin
  slop_check.py --json FILE        machine-readable result
  slop_check.py --hook pre|post    Claude Code hook mode (reads hook JSON on stdin)
Ignored regions (code, quotes, deslop:off) are listed in ../SKILL.md.
"""
import json, os, re, shlex, sys

# The vocabulary and phrase lists live in patterns.py next to this file. They
# are data, so a contributor can extend them without touching the scorer.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from patterns import PATTERNS  # noqa: E402

WEIGHT = {"high": 10, "med": 4, "low": 1}
# A text fails when it has any high hit, or when its penalty per 100 words
# passes this density. Short texts are judged on raw penalty instead, because
# one medium hit in a 30-word PR title is already loud.
MAX_DENSITY = 3.0
SHORT_WORDS = 120
MAX_SHORT_PENALTY = 8

PROSE_EXT = {".md", ".mdx", ".markdown", ".txt", ".rst", ".adoc"}
SKIP_PATH_PARTS = (
    "/node_modules/", "/vendor/", "/.git/", "/memory/", "/.claude/projects/",
    "/transcripts/", "/fixtures/", "/__snapshots__/", "/deslop", "/slop",
    "CHANGELOG", "LICENSE", "NOTICE",
)
COMPILED = [(pid, sev, re.compile(rx, re.IGNORECASE | re.MULTILINE), msg)
            for pid, sev, rx, msg in PATTERNS]


def strip_ignored(text):
    """Blank out regions the detector must not judge, keeping line numbers."""
    def blank(m):
        return re.sub(r"[^\n]", " ", m.group(0))

    if re.match(r"\A---\n(?:.*\n)*?deslop:\s*off\s*\n(?:.*\n)*?---", text):
        return ""
    text = re.sub(r"<!--\s*deslop:off\s*-->.*?(?:<!--\s*deslop:on\s*-->|\Z)", blank, text, flags=re.S)
    text = re.sub(r"\A---\n.*?\n---\n", blank, text, flags=re.S)       # front matter
    text = re.sub(r"^(```|~~~).*?^\1[^\n]*$", blank, text, flags=re.S | re.M)
    text = re.sub(r"<!--.*?-->", blank, text, flags=re.S)
    text = re.sub(r"`[^`\n]+`", blank, text)
    text = re.sub(r"^\s*>.*$", blank, text, flags=re.M)
    text = re.sub(r"https?://\S+", blank, text)
    return text


def check(text):
    clean = strip_ignored(text)
    words = len(re.findall(r"\b\w+\b", clean))
    hits = []
    for pid, sev, rx, msg in COMPILED:
        for m in rx.finditer(clean):
            line = clean.count("\n", 0, m.start()) + 1
            hits.append({"id": pid, "severity": sev, "line": line,
                         "match": m.group(0).strip()[:60], "message": msg})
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
                 "-n": "v", "--body-file": "f", "-F": "f", "--notes-file": "f"}
GH_PUBLISH = {("pr", "create"), ("pr", "edit"), ("pr", "comment"), ("pr", "review"),
              ("issue", "create"), ("issue", "edit"), ("issue", "comment"),
              ("release", "create"), ("release", "edit")}


def is_prose_path(path):
    if not path or os.path.splitext(path)[1].lower() not in PROSE_EXT:
        return False
    return not any(part in path for part in SKIP_PATH_PARTS)


def file_disabled(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            head = fh.read(4000)
    except OSError:
        return False
    return bool(re.match(r"\A---\n(?:.*\n)*?deslop:\s*off\s*\n", head))


def unheredoc(value):
    m = re.match(r"\s*\$\(cat\s+<<-?\s*['\"]?(\w+)['\"]?\n(.*)\n\1\s*\)\s*\Z", value, re.S)
    return m.group(2) if m else value


def gh_texts(command):
    """Text a `gh` publish command would post, or [] when it posts none."""
    texts = []
    for segment in re.split(r"(?:&&|\|\||;|\n(?=\s*gh\s))", command):
        try:
            argv = shlex.split(segment, posix=True)
        except ValueError:
            continue
        while argv and re.match(r"^\w+=", argv[0]):
            argv.pop(0)
        if len(argv) < 3 or os.path.basename(argv[0]) != "gh" or (argv[1], argv[2]) not in GH_PUBLISH:
            continue
        i = 3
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
    elif isinstance(node, str) and key in PUBLISH_KEYS and len(node.split()) >= 3:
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
        out = {"decision": "block", "reason": f"deslop: {report}\n{advice}"}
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
