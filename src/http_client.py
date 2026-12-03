"""
http_client.py  —  one shared, browser-impersonating HTTP client
==================================================================
WHY THIS EXISTS:
Blinkit and Zepto both sit behind Cloudflare, which blocks plain Python
`requests` at the TLS-fingerprint level. This is NOT something correct
headers can fix — Cloudflare fingerprints the TLS handshake itself,
which happens BEFORE any header is even sent. A Python request "looks
like Python" no matter how perfect the headers are, and gets a 403 +
an HTML challenge/block page instead of JSON.

THE FIX:
`curl_cffi` sends a request whose TLS + HTTP/2 fingerprint matches a
real Chrome browser. Its API deliberately mimics `requests`, so the
change is tiny. We wrap it here so both extract_blinkit.py and
extract_zepto.py can share the exact same client.

GRACEFUL FALLBACK:
If curl_cffi isn't installed for some reason, this falls back to plain
`requests` so nothing crashes outright — it'll just likely get the 403
again, and the console message tells you to install curl_cffi.

HONEST LIMITATION:
curl_cffi clears the PASSIVE TLS-fingerprint gate (which is what a
plain 403 + HTML page indicates). It runs no JavaScript, so it CANNOT
solve an active "checking your browser" / Turnstile challenge. If you
ever see a cf_clearance cookie or a visible challenge widget in the
response, that's the harder wall, and the real answer there is browser
automation (Playwright), not this.
"""

# Try curl_cffi first (browser TLS impersonation). Fall back to plain
# requests if it isn't available, so the import never hard-crashes.
try:
    from curl_cffi import requests as _curl_requests
    _HAVE_CURL_CFFI = True
except ImportError:
    import requests as _plain_requests
    _HAVE_CURL_CFFI = False


# Which browser fingerprint to impersonate. "chrome" (no version) tells
# curl_cffi to always use its newest available Chrome profile, so this
# keeps working as the library updates — no version to maintain by hand.
_IMPERSONATE_TARGET = "chrome"


def do_request(method, url, headers=None, params=None, json=None,
               cookies=None, timeout=10):
    """
    Send one HTTP request using the best available client.

    Same argument names as requests, so callers don't need to know or
    care which underlying library is being used.

    Returns the response object (both libraries expose .status_code,
    .text, and .json() the same way).
    """
    if _HAVE_CURL_CFFI:
        # curl_cffi: the ONE extra argument (impersonate=...) is what
        # makes the whole difference — it swaps Python's TLS fingerprint
        # for a real Chrome one.
        return _curl_requests.request(
            method,
            url,
            headers=headers,
            params=params,
            json=json,
            cookies=cookies,
            timeout=timeout,
            impersonate=_IMPERSONATE_TARGET,
        )
    else:
        # Fallback: plain requests (will likely be blocked by Cloudflare,
        # but keeps the program running rather than crashing on import).
        print(
            "  [warning] curl_cffi not installed — falling back to plain "
            "requests, which Cloudflare will likely block.\n"
            "  Fix: pip install curl_cffi"
        )
        return _plain_requests.request(
            method,
            url,
            headers=headers,
            params=params,
            json=json,
            cookies=cookies,
            timeout=timeout,
        )


def using_curl_cffi():
    """Small helper so scripts can print which client is actually active."""
    return _HAVE_CURL_CFFI
