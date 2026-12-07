"""Offline tests: run without Discourse/Docker. python3 test_offline.py"""
import json, tempfile, types
from pathlib import Path
import scan
from audit_lib import load_tokens, token_regex

toks = load_tokens("tokens.example.json")
rx = token_regex(toks)
assert len(toks) == 10 and toks[0][1] == "alice/post"

# --- postgres parser
dump = [
 "COPY public.posts (id, user_id, raw, cooked) FROM stdin;",
 "5\t2\tHello CanaryAlice8Post3k world\t<p>nothing</p>",
 "6\t3\tclean\t<p>canarybob4post6k</p>",
 "\\.",
 "COPY public.post_search_data (post_id, search_data) FROM stdin;",
 "5\t'canaryalice8post3k':2",
 "\\.",
]
f = scan.scan_postgres(types.SimpleNamespace(), toks, rx, lines=dump)
locs = sorted((x["location"].split(" ")[0], x["label"]) for x in f)
print(locs)
assert ("public.posts.raw", "alice/post") in locs
assert ("public.posts.cooked", "bob/post") in locs
assert ("public.post_search_data.search_data", "alice/post") in locs

# --- redis marker parsing + full scan with a fake redis
out = "@@KEY@@ 0\nstring\n@@KEY@@ 1\nlist\n"
assert scan.parse_redis_segments(out) == {0: "string", 1: "list"}
store = {"user_stuff:2": ("string", "x canaryalice8bio2m y"), "other": ("list", "nothing"),
         "canarybob4pm3q:key": ("string", "v")}
def fake(a, stdin=None, scan=False):
    if scan: return "\n".join(store) + "\n"
    out = []
    lines = stdin.strip().split("\n")
    i = 0
    cur = None
    for l in lines:
        if l.startswith("ECHO"):
            cur = l.split()[-1]; out.append(f"@@KEY@@ {cur}"); continue
        k = l.split('"')[1]
        t, v = store[k]
        out.append(t if l.startswith("TYPE") else v)
    return "\n".join(out) + "\n"
scan._redis = fake
r = scan.scan_redis(types.SimpleNamespace(), toks, rx)
print([(x["location"], x["label"]) for x in r])
assert any("user_stuff:2" in x["location"] and x["label"] == "alice/profile" for x in r)
assert any("key name" in x["location"] and x["label"] == "bob/pm" for x in r)
print("ALL OFFLINE TESTS PASSED")
