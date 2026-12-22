"""Which keys work: one tiny read-only call per key of every service. Prints pass/fail only, never a key, a URL or a
response body (the repository and its run logs are public). Run it from Actions > Check the APIs."""
import base64
import io
import os
import re
import smtplib
from dataclasses import replace

import requests

from . import footage
from .config import Settings
from .llm import LLMClient


def why(exc: Exception) -> str:
    """Only the status code or the kind of error: a message can carry a URL with a token in it."""
    code = re.search(r"HTTP (\d{3})", str(exc))
    return f"HTTP {code.group(1)}" if code else type(exc).__name__


def check(rows: list, name: str, fn) -> None:
    try:
        fn()
        rows.append((name, "OK"))
    except Exception as exc:        # any failure is the answer, not a crash
        rows.append((name, why(exc)))
    print(f"{rows[-1][1]:<22} {name}", flush=True)


def ok(r: requests.Response) -> None:
    if r.status_code != 200:
        raise RuntimeError(f"HTTP {r.status_code}")


def run(s: Settings) -> list:
    rows: list = []
    client = LLMClient(replace(s, providers=[p for p in s.providers if p != "ollama"]), log=lambda m: None)
    for name, call in client._endpoints():
        check(rows, f"text    {name}", lambda: call("", 'Reply with only this JSON: {"ok": true}', 600, 0.0))

    from PIL import Image
    pic = io.BytesIO()
    Image.new("RGB", (64, 64), "red").save(pic, "JPEG")
    seen = replace(s, gemini_keys=[], groq_keys=[], cloudflare_accounts=[], vaaya_keys=[], zai_keys=[], ovh_vision_models=[], inferaft_keys=[], requesty_keys=[], agnes_keys=[], tokenharbor_keys=[])
    for field, label in (("gemini_keys", "gemini"), ("groq_keys", "groq"), ("cloudflare_accounts", "cloudflare"),
                         ("vaaya_keys", "vaaya"), ("zai_keys", "zai"), ("ovh_vision_models", "ovh"),
                         ("inferaft_keys", "inferaft"), ("requesty_keys", "requesty"), ("agnes_keys", "agnes"), ("tokenharbor_keys", "tokenharbor")):
        for i, key in enumerate(getattr(s, field)):
            def look(one=replace(seen, **{field: [key]})):
                footage._down.clear()
                if footage.gemini_json(one, 'What colour is this image? {"colour": "..."}', [pic.getvalue()]) is None:
                    raise RuntimeError("no answer")
            check(rows, f"picture {label}#{i + 1}", look)

    env = os.environ.get
    if s.gnews_key:
        check(rows, "news    gnews", lambda: ok(requests.get("https://gnews.io/api/v4/search", timeout=20,
                                                            params={"q": "science", "max": 1, "apikey": s.gnews_key})))
    if s.newsapi_key:
        check(rows, "news    newsapi", lambda: ok(requests.get("https://newsapi.org/v2/everything", timeout=20,
                                                              params={"q": "science", "pageSize": 1},
                                                              headers={"X-Api-Key": s.newsapi_key})))
    if s.pixabay_key:
        check(rows, "footage pixabay", lambda: ok(requests.get("https://pixabay.com/api/videos/", timeout=20,
                                                              params={"key": s.pixabay_key, "q": "sky", "per_page": 3})))
    if s.gumroad_token:
        check(rows, "shop    gumroad", lambda: ok(requests.get("https://api.gumroad.com/v2/user", timeout=20,
                                                              headers={"Authorization": f"Bearer {s.gumroad_token}"})))
    if env("IG_ACCESS_TOKEN"):
        check(rows, "social  instagram", lambda: ok(requests.get(
            "https://graph.facebook.com/v25.0/me", timeout=20,
            headers={"Authorization": f"Bearer {env('IG_ACCESS_TOKEN')}"})))
    if env("YT_REFRESH_TOKEN"):
        check(rows, "social  youtube", lambda: ok(requests.post(
            "https://oauth2.googleapis.com/token", timeout=20,
            data={"client_id": env("YT_CLIENT_ID"), "client_secret": env("YT_CLIENT_SECRET"),
                  "refresh_token": env("YT_REFRESH_TOKEN"), "grant_type": "refresh_token"})))
    if s.s3_bucket:
        def bucket():
            from .storage import _client
            _client(s).list_objects_v2(Bucket=s.s3_bucket, MaxKeys=1)
        check(rows, "storage s3", bucket)
    if s.smtp_host:
        def mail():
            server = smtplib.SMTP_SSL if s.smtp_port == 465 else smtplib.SMTP
            with server(s.smtp_host, s.smtp_port, timeout=30) as smtp:
                if s.smtp_port != 465:
                    smtp.starttls()
                smtp.login(s.smtp_user, s.smtp_password)        # signs in only; nothing is sent
        check(rows, "email   smtp", mail)
    return rows


if __name__ == "__main__":
    result = run(Settings.from_env())
    total = f"{sum(1 for _, r in result if r == 'OK')} of {len(result)} working"
    print(total)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
            f.write(f"### {total}\n\n| Key | Result |\n|---|---|\n" + "".join(f"| {n} | {r} |\n" for n, r in result))
