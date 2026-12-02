"""Operator-invoked external HTTPS check; use only an authorized published hostname."""

import argparse
import urllib.error
import urllib.parse
import urllib.request


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", required=True)
    args = parser.parse_args()
    parsed = urllib.parse.urlsplit(args.url)
    if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
        raise SystemExit("An authorized HTTPS origin without credentials is required.")
    if parsed.path not in ("", "/") or parsed.query or parsed.fragment:
        raise SystemExit("Use an origin without path/query/fragment.")
    opener = urllib.request.build_opener(NoRedirect())
    for path, method, expected in (
        ("/health/live", "GET", 200),
        ("/demo", "GET", 200),
        ("/demo/alder-replay", "GET", 200),
        ("/demo/unpublished", "GET", 404),
        ("/metrics", "GET", 403),
        ("/api/v1/documents", "GET", 403),
        ("/accounts/login/", "POST", 403),
        ("/admin/", "GET", 403),
    ):
        request = urllib.request.Request(args.url.rstrip("/") + path, method=method)
        try:
            with opener.open(request, timeout=15) as response:
                status = response.status
        except urllib.error.HTTPError as error:
            status = error.code
        if status != expected:
            raise SystemExit("HTTPS smoke failed; unexpected status (response body not logged).")
    print("Verified TLS and read-only routes over external HTTPS; no paid request made.")
