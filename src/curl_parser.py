"""
curl_parser.py  —  turn a saved "Copy as cURL" text file into usable Python
============================================================================
THE PROBLEM THIS SOLVES:
Every time a session token expires, you had to re-copy a cURL from Chrome
and hand-edit ENDPOINT_URL / HEADERS / COOKIES inside a Python file. That's
slow and error-prone — easy to miss one field, or paste a value into the
wrong dict key.

THE FIX:
Save the raw cURL text into a plain .txt file (e.g. curls/curl_zepto.txt).
This module reads that file and hands back a clean, ready-to-use:
  - the URL
  - the HTTP method (GET/POST/etc)
  - a dict of query-string parameters (the ?key=value&... part of the URL)
  - a dict of ALL headers, INCLUDING cookies (see note below)
  - the request body, if any (parsed as JSON if possible)

From now on, when a token expires: re-copy the cURL in Chrome, paste it
over the OLD text in the same .txt file, save, and rerun your script.
No Python editing required.

>>> WHY COOKIES LIVE INSIDE THE HEADERS DICT, NOT A SEPARATE ONE <<<
Chrome's "Copy as cURL" puts your cookies into one header line:
    -H 'cookie: name1=val1; name2=val2; ...'
We keep that exactly as-is and send it as a normal header. This avoids
needing to split it into a separate dict — one less thing that can go
wrong, and it's exactly what your browser itself does.

>>> LIMITATIONS (be aware) <<<
- Built for the common "Copy as cURL (bash)" format Chrome produces.
- If Chrome ever uses $'...' (ANSI-C quoting) for tricky characters, this
  parser does a best-effort cleanup, but very unusual characters in a
  header value could still trip it up. If parsing looks wrong, open the
  .txt file and check for stray $ characters near quotes.
"""

import json
import shlex
from urllib.parse import urlparse, parse_qsl


# Flags that take NO following value (so we don't accidentally treat the
# next token as their argument). Not exhaustive, but covers what Chrome's
# "Copy as cURL" commonly includes.
_NO_VALUE_FLAGS = {
    "--compressed", "-s", "--silent", "-k", "--insecure", "-i", "--include",
    "-v", "--verbose", "-L", "--location",
}

# Flags that DO take a following value, mapped to what that value means.
_HEADER_FLAGS = {"-H", "--header"}
_METHOD_FLAGS = {"-X", "--request"}
_DATA_FLAGS = {"-d", "--data", "--data-raw", "--data-binary", "--data-ascii"}
_COOKIE_FLAGS = {"-b", "--cookie"}


def parse_curl(curl_text):
    """
    Parse raw cURL command text into a dict:
        {
            "method": "POST",
            "url": "https://example.com/path",
            "query_params": {"key": "value", ...},   # from the URL's ?...
            "headers": {"Header-Name": "value", ...},  # includes cookies
            "body": {...} or "raw string" or None,
        }
    """
    # Chrome sometimes uses ANSI-C quoting ($'...') for tricky header
    # values. shlex doesn't understand that syntax, so we do a simple,
    # best-effort cleanup: turn $'...' into a plain '...'.
    cleaned = curl_text.replace("$'", "'")

    # Join line-continuations (a backslash at the end of a line) into one
    # long logical line, the way a shell would before parsing it.
    cleaned = cleaned.replace("\\\n", " ").replace("\\\r\n", " ")

    tokens = shlex.split(cleaned, posix=True)

    if not tokens or tokens[0] != "curl":
        raise ValueError(
            "This doesn't look like a cURL command — expected it to start "
            "with 'curl'. Check the saved .txt file for stray text."
        )

    method = None
    url = None
    headers = {}
    body_raw = None
    cookie_parts = []

    i = 1
    while i < len(tokens):
        tok = tokens[i]

        if tok in _HEADER_FLAGS:
            i += 1
            if i >= len(tokens):
                break
            key, _, value = tokens[i].partition(":")
            headers[key.strip()] = value.strip()

        elif tok in _METHOD_FLAGS:
            i += 1
            if i >= len(tokens):
                break
            method = tokens[i].strip().upper()

        elif tok in _DATA_FLAGS:
            i += 1
            if i >= len(tokens):
                break
            body_raw = tokens[i]

        elif tok in _COOKIE_FLAGS:
            i += 1
            if i >= len(tokens):
                break
            cookie_parts.append(tokens[i].strip())

        elif tok in _NO_VALUE_FLAGS:
            pass  # no following value to consume

        elif tok.startswith("-"):
            # An unrecognized flag. Assume it takes no value rather than
            # risk eating the URL by mistake — safer to under-parse than
            # to silently misinterpret the URL as a flag's argument.
            pass

        elif url is None:
            # The first bare (non-flag) token is the URL.
            url = tok.strip()

        i += 1

    if url is None:
        raise ValueError(
            "Could not find a URL in this cURL command. Make sure the "
            "full command (starting with the URL right after 'curl') was "
            "pasted into the .txt file."
        )

    # If a -b/--cookie value was given separately (rare with Chrome's
    # copy, which usually puts cookies in a -H 'cookie: ...' header
    # instead), fold it into the headers dict the same way.
    if cookie_parts:
        existing = headers.get("cookie", "")
        combined = "; ".join(p for p in ([existing] + cookie_parts) if p)
        headers["cookie"] = combined

    # Default method: if no -X was given but there IS a body, it's almost
    # certainly POST (this matches what Chrome itself usually does anyway
    # by including an explicit -X POST, but we cover the rare case it doesn't).
    if method is None:
        method = "POST" if body_raw is not None else "GET"

    # Split the URL into its base path and query-string parameters, so
    # callers can easily override just the search-term-related keys later
    # without needing to re-parse a raw URL string themselves.
    parsed = urlparse(url)
    base_url = f"{parsed.scheme}://{parsed.netloc}{parsed.path}"
    query_params = dict(parse_qsl(parsed.query))

    # Try to parse the body as JSON (most APIs, including Zepto's, send
    # JSON). If it's not valid JSON, keep it as a raw string instead of
    # crashing — some APIs send form-encoded or plain text bodies.
    body = None
    if body_raw is not None:
        try:
            body = json.loads(body_raw)
        except (json.JSONDecodeError, TypeError):
            body = body_raw

    return {
        "method": method,
        "url": base_url,
        "query_params": query_params,
        "headers": headers,
        "body": body,
    }


def load_curl_config(path):
    """
    Read a saved cURL .txt file from disk and parse it.
    This is the function your extract_*.py files call at startup.
    """
    with open(path, "r", encoding="utf-8") as f:
        text = f.read()
    return parse_curl(text)
