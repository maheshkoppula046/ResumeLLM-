"""
API Connection Diagnostic
Run this to find out exactly why the Anthropic API is failing.

Usage:
    python check_connection.py
"""

import os
import sys

print("=" * 60)
print("CV Sorter — API Connection Diagnostic")
print("=" * 60)

# ── 1. Check API key ─────────────────────────────────────────
key = os.environ.get("ANTHROPIC_API_KEY", "")
if not key:
    print("\n[FAIL] ANTHROPIC_API_KEY is not set!")
    print("       Fix: set ANTHROPIC_API_KEY=sk-ant-...")
    sys.exit(1)
elif not key.startswith("sk-ant-"):
    print(f"\n[WARN] Key found but looks unusual: {key[:12]}...")
    print("       Expected format: sk-ant-api03-...")
else:
    print(f"\n[ OK ] API key found: {key[:14]}...{key[-4:]}")

# ── 2. Check anthropic package ───────────────────────────────
try:
    import anthropic
    print(f"[ OK ] anthropic package installed (version: {anthropic.__version__})")
except ImportError:
    print("\n[FAIL] anthropic package not installed!")
    print("       Fix: pip install anthropic")
    sys.exit(1)

# ── 3. Test raw HTTPS to api.anthropic.com ───────────────────
print("\n[...] Testing network reach to api.anthropic.com ...")
try:
    import urllib.request
    req = urllib.request.Request(
        "https://api.anthropic.com",
        headers={"User-Agent": "cv-sorter-diag/1.0"}
    )
    with urllib.request.urlopen(req, timeout=8) as resp:
        print(f"[ OK ] api.anthropic.com reachable (HTTP {resp.status})")
except Exception as e:
    print(f"[FAIL] Cannot reach api.anthropic.com: {e}")
    print()
    print("  Possible causes:")
    print("  - No internet connection")
    print("  - Corporate firewall / proxy blocking the request")
    print("  - VPN required or interfering")
    print()
    print("  Try opening this URL in your browser:")
    print("  https://api.anthropic.com")
    sys.exit(1)

# ── 4. Make a real minimal API call ─────────────────────────
print("\n[...] Making a real API call (1 token) ...")
try:
    client = anthropic.Anthropic(api_key=key)
    msg = client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=5,
        messages=[{"role": "user", "content": "Say: OK"}]
    )
    reply = msg.content[0].text.strip()
    print(f"[ OK ] API call succeeded! Response: '{reply}'")
    print()
    print("=" * 60)
    print("SUCCESS — Everything is working. Run: python main.py demo")
    print("=" * 60)

except anthropic.AuthenticationError:
    print("[FAIL] Authentication error — your API key is invalid or expired.")
    print("       Go to https://console.anthropic.com → API Keys → create a new one.")

except anthropic.PermissionDeniedError:
    print("[FAIL] Permission denied — your account may have no credits.")
    print("       Go to https://console.anthropic.com → Billing → add credits.")

except anthropic.RateLimitError:
    print("[WARN] Rate limit hit — your key works but you've hit usage limits.")
    print("       Wait a minute then try again.")

except anthropic.APIConnectionError as e:
    print(f"[FAIL] Connection error even though the host is reachable: {e}")
    print("       This may be a proxy/SSL issue. Try setting:")
    print("       set HTTPS_PROXY=http://your-proxy:port")

except Exception as e:
    print(f"[FAIL] Unexpected error: {type(e).__name__}: {e}")
