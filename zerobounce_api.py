"""ZeroBounce API helper

Provides a small helper to call the ZeroBounce validate endpoint
without adding extra dependencies (uses urllib).

Usage:
    from zerobounce_api import verify_email, is_valid_for_registration

    result = verify_email(api_key='YOUR_KEY', email='user@example.com')
    if result.get('error'):
        # handle network/API error
    else:
        if is_valid_for_registration(result):
            # proceed with registration
        else:
            # reject registration (disposable/spamtrap/invalid)

Note: You need a valid ZeroBounce API key. This module only performs
an HTTP GET to ZeroBounce and returns the parsed response as a dict.
"""

from typing import Dict, Any
import urllib.request
import urllib.parse
import json
import socket

ZEROBOUNCE_VALIDATE_URL = "https://api.zerobounce.net/v2/validate"


def verify_email(api_key: str, email: str, timeout: int = 10) -> Dict[str, Any]:
    """Call ZeroBounce validate endpoint and return parsed JSON response.

    Returns a dict with the parsed JSON on success. On error returns a dict
    with an 'error' key and a short message.

    Example successful keys (may vary by ZeroBounce API):
      - status: 'valid'|'invalid'|'catch_all'|'disposable'|'unknown'|'risky'
      - sub_status: e.g. 'spamtrap', 'disposable', 'role_based', etc.
      - free_email: True/False
      - domain: domain part
      - domain_age_days, domain_age_months (if returned)

    This helper is intentionally permissive: it returns the API response
    unchanged (except in error cases) so your application can inspect
    whatever fields you need.
    """
    if not api_key or not email:
        return {"error": "api_key and email are required"}

    params = {
        "api_key": api_key,
        "email": email,
    }
    url = ZEROBOUNCE_VALIDATE_URL + "?" + urllib.parse.urlencode(params)

    try:
        req = urllib.request.Request(url, method="GET")
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8")
            try:
                parsed = json.loads(raw)
            except json.JSONDecodeError:
                return {"error": "invalid_json_response", "raw": raw}
            return parsed

    except urllib.error.HTTPError as e:
        try:
            body = e.read().decode("utf-8")
            data = json.loads(body) if body else {}
        except Exception:
            data = {"http_error_body": body if 'body' in locals() else None}
        return {"error": "http_error", "status": e.code, "details": data}
    except urllib.error.URLError as e:
        # Could be DNS failure, refused connection, etc.
        reason = e.reason if hasattr(e, 'reason') else str(e)
        return {"error": "url_error", "reason": str(reason)}
    except socket.timeout:
        return {"error": "timeout"}
    except Exception as e:
        return {"error": "unexpected_error", "reason": str(e)}


def is_valid_for_registration(zb_result: Dict[str, Any]) -> bool:
    """Return True if the ZeroBounce result is acceptable for creating a user.

    Basic rules applied here (you can adjust):
      - If API returned an error -> return False (being conservative)
      - If status == 'valid' -> accept
      - If status == 'catch_all' -> accept but consider flagging (catch-all means address might accept anything)
      - If status == 'disposable' or sub_status indicates 'spamtrap' or 'disposable' -> reject
      - If status == 'invalid' or 'unknown' or 'risky' -> reject

    These heuristics are opinionated; tweak them to match your risk tolerance.
    """
    if not isinstance(zb_result, dict):
        return False
    if 'error' in zb_result:
        return False

    status = zb_result.get('status', '').lower()
    sub_status = zb_result.get('sub_status', '')
    if sub_status:
        sub_status = sub_status.lower()

    # Definitive rejects
    if status in ('invalid', 'risky'):
        return False
    if sub_status in ('spamtrap', 'disposable', 'role_based'):
        return False

    # Disposable explicit
    if status == 'disposable':
        return False

    # Unknown -> reject
    if status in ('unknown', ''):
        return False

    # catch_all: allow but you might want to mark or require confirmation
    if status == 'catch_all':
        return True

    # valid -> accept
    if status == 'valid':
        return True

    # Fallback conservative
    return False


if __name__ == '__main__':
    # quick local test example (won't work without a valid API key)
    import os
    key = os.environ.get('ZEROBOUNCE_API_KEY', '')
    test_email = 'test@example.com'
    print('Calling ZeroBounce for', test_email)
    res = verify_email(key, test_email)
    print(res)
