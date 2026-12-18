"""Canary token format (same format is used for Discourse).

A token is cnry + app code + user letter + data type code + 6 random hex chars,
e.g. cnryghapt3f9c1e = Ghost, user a, published post title.

We only use lowercase letters and digits with no separators so the token doesn't get
changed by slugs, lowercasing, URL encoding or HTML escaping. Each user + data type gets
its own token, so when we find one we know whose data it was and what kind.

The scanner also looks for ids that Ghost generates itself (user id, uuid, email),
since those can't contain a token.
"""
import json
import secrets

PREFIX = "cnry"

DATA_TYPES = {
    "nm": "display name",
    "em": "email address",
    "bi": "profile bio",
    "lo": "profile location",
    "ws": "profile website",
    "pi": "profile image upload (filename)",
    "ci": "cover image upload (filename)",
    "pt": "published post title",
    "pb": "published post body",
    "rv": "earlier post revision (text later edited away)",
    "dr": "draft post body",
    "pg": "page body",
    "ca": "co-authored post body",
    "im": "image uploaded into a post (filename)",
    "cm": "comment body",
    "rp": "reply body",
    "nt": "admin note on member",
    "lb": "member label",
    "rf": "signup referrer URL (attribution)",
    "un": "name after self-service profile update",
}


class Registry:
    def __init__(self, app, run_id=None):
        self.app = app
        self.run_id = run_id or secrets.token_hex(2)
        self.tokens = {}       # token -> {user, type, desc}
        self.identifiers = {}  # value -> {user, kind}

    def token(self, user, dtype):
        assert dtype in DATA_TYPES, dtype
        tok = f"{PREFIX}{self.app}{user}{dtype}{secrets.token_hex(3)}"
        self.tokens[tok] = {"user": user, "type": dtype, "desc": DATA_TYPES[dtype]}
        return tok

    def identifier(self, user, kind, value):
        if value:
            self.identifiers[str(value)] = {"user": user, "kind": kind}

    def save(self, path):
        with open(path, "w") as f:
            json.dump({"app": self.app, "run_id": self.run_id,
                       "tokens": self.tokens, "identifiers": self.identifiers}, f, indent=2)
