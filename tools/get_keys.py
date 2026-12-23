"""Collect the free AI keys, on your own PC. For every service that has no working key it opens the page where you make one;
you sign in and copy the key; the tool reads it from the clipboard, tests it with one tiny call, and stores it in .env and in
the GitHub secrets. A key is never printed. One account per service: their free plans are per person.

    python tools/get_keys.py            every service without a working key
    python tools/get_keys.py zai groq   only these, also when a key is stored already
    python tools/get_keys.py --check    only test what is stored in .env

Every step is also written, without any key, to output/get_keys.log, so that somebody helping can follow along."""
import os
import re
import subprocess
import sys
import time
import tkinter
import webbrowser
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from blogwriter.apicheck import why  # noqa: E402
from blogwriter.config import Settings  # noqa: E402
from blogwriter.llm import LLMClient  # noqa: E402

LOG = ROOT / "output" / "get_keys.log"
SERVICES = {                                             # where the key is made; the settings field; the secret
    "groq": ("https://console.groq.com/keys", "groq_keys", "GROQ_API_KEYS"),
    "gemini": ("https://aistudio.google.com/apikey", "gemini_keys", "GEMINI_API_KEYS"),
    "openrouter": ("https://openrouter.ai/settings/keys", "openrouter_keys", "OPENROUTER_API_KEYS"),
    "nvidia": ("https://build.nvidia.com/settings/api-keys", "nvidia_keys", "NVIDIA_API_KEYS"),
    "cloudflare": ("https://dash.cloudflare.com/profile/api-tokens", "cloudflare_accounts", "CLOUDFLARE_ACCOUNTS"),
    "zai": ("https://z.ai/manage-apikey/apikey-list", "zai_keys", "ZAI_API_KEYS"),
    "vaaya": ("https://vaaya.ai", "vaaya_keys", "VAAYA_API_KEYS"),
    "inferaft": ("https://inferaft.com", "inferaft_keys", "INFERAFT_API_KEYS"),
    "requesty": ("https://app.requesty.ai", "requesty_keys", "REQUESTY_API_KEYS"),
    "agnes": ("https://platform.agnes-ai.com", "agnes_keys", "AGNES_API_KEYS"),
    "tokenharbor": ("https://tokenharbor.ai", "tokenharbor_keys", "TOKENHARBOR_API_KEYS"),
    "mistral": ("https://console.mistral.ai/api-keys", "mistral_keys", "MISTRAL_API_KEYS"),
    "sambanova": ("https://cloud.sambanova.ai/apis", "sambanova_keys", "SAMBANOVA_API_KEYS"),
    "ollamacloud": ("https://ollama.com/settings/keys", "ollamacloud_keys", "OLLAMACLOUD_API_KEYS"),
}


def say(text: str) -> None:
    """On screen and in the log. Never call it with a key or with a service's own words."""
    print(text, flush=True)
    LOG.parent.mkdir(exist_ok=True)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(f"{time.strftime('%H:%M:%S')} {text.strip()}\n")


def test(service: str, key: str) -> str:
    """"OK", "OK (limit reached)" or the kind of failure; never the key or the service's own words."""
    s = replace(Settings.from_env(), providers=[service], **{SERVICES[service][1]: [key]})
    try:
        LLMClient(s, log=lambda m: None)._endpoints()[0][1]("", 'Reply with only this JSON: {"ok": true}', 600, 0.0)
        return "OK"
    except Exception as exc:              # any failure is the answer
        return {"HTTP 429": "OK (limit reached)", "HTTP 404": "OK, but its model is retired: change it in .env"}.get(why(exc), why(exc))


def with_line(text: str, name: str, value: str) -> str:
    """The .env text with NAME=value: its line replaced, or a new one at the end; everything else untouched."""
    line, found = f"{name}={value}", re.search(rf"(?m)^{name}=[^\r\n]*", text)
    if found:
        return text[:found.start()] + line + text[found.end():]
    return text + ("" if not text or text.endswith("\n") else "\n") + line + "\n"


def clipboard(clear: bool = False) -> str:
    box = tkinter.Tk()
    box.withdraw()
    try:
        text = box.clipboard_get()
    except tkinter.TclError:              # empty, or a picture
        text = ""
    if clear:
        box.clipboard_clear()
        box.update()
    box.destroy()
    return text.strip()


def show(url: str) -> None:
    """In the Edge that is already open, with its sign-ins; the default browser where there is no Edge."""
    try:
        os.startfile("microsoft-edge:" + url)
    except (AttributeError, OSError):
        webbrowser.open(url)


def yes(question: str) -> bool:
    return input(f"{question} [y/N] ").strip().lower() == "y"


def on_github() -> set:
    r = subprocess.run(["gh", "secret", "list", "--json", "name", "--jq", ".[].name"], cwd=ROOT, capture_output=True, text=True)
    if r.returncode:
        sys.exit("GitHub is not signed in on this PC. Run: gh auth login")
    return set(r.stdout.split())


def store(service: str, keys: list, secrets: set) -> None:
    name, env = SERVICES[service][2], ROOT / ".env"
    old = env.read_bytes().decode("utf-8") if env.exists() else ""
    env.write_bytes(with_line(old, name, ",".join(keys)).encode("utf-8"))
    if name in secrets and not yes(f"  GitHub already holds {name}. Replace all of it with the {len(keys)} key(s) in your .env?"):
        say(f"  {service}: kept in .env only")
        return
    r = subprocess.run(["gh", "secret", "set", name], cwd=ROOT, input=",".join(keys), capture_output=True, text=True)
    say(f"  {service}: stored in .env and GitHub" if r.returncode == 0 else f"  {service}: stored in .env; GitHub refused it")


def collect(service: str, good: list, secrets: set) -> None:
    show(SERVICES[service][0])
    say(f"  {service}: page opened, waiting for the key")
    account = ""
    if service == "cloudflare":
        print("  Make a token with the permission \"Workers AI: Read\".")
        account = input("  Account ID (32 letters and digits, on the account's home page): ").strip()
    while True:
        if input(f"  {service}: sign in, make a key, COPY it, then press Enter here (s = skip): ").strip().lower() == "s":
            say(f"  {service}: skipped")
            return
        key = clipboard()
        if not re.fullmatch(r"[\w.:\-]{16,400}", key):
            say(f"  {service}: the clipboard does not hold a key; copy it again")
            continue
        key = f"{account}:{key}" if account else key
        result = test(service, key)
        say(f"  {service}: test of the new key: {result}")
        if result.startswith("OK"):
            clipboard(clear=True)
            store(service, good + [key] if key not in good else good, secrets)
            return


def main() -> None:
    asked = [a.lower() for a in sys.argv[1:] if a != "--check"]
    unknown = set(asked) - set(SERVICES)
    if unknown:
        sys.exit(f"Not known: {', '.join(sorted(unknown))}. Known: {', '.join(SERVICES)}")
    check, s = "--check" in sys.argv, Settings.from_env()
    secrets = set() if check else on_github()
    for service in asked or SERVICES:
        _, field, name = SERVICES[service]
        keys = getattr(s, field)
        with ThreadPoolExecutor(4) as pool:
            results = list(pool.map(lambda k: test(service, k), keys))
        good = [k for k, r in zip(keys, results) if r.startswith("OK")]
        bad = sorted({r for r in results if r != "OK"})
        state = f"{len(good)} of {len(keys)} keys in .env work" + (f" ({', '.join(bad)})" if bad else "")
        say(f"{service:<12} " + (state if keys else "stored on GitHub only" if name in secrets else "no key in .env"))
        if check or (not asked and (good or (not keys and name in secrets))):
            continue
        # only keys the service itself refuses are dropped; one that failed for another reason (busy, no network) stays
        collect(service, [k for k, r in zip(keys, results) if r not in ("HTTP 401", "HTTP 403")], secrets)


if __name__ == "__main__":
    say("started")
    try:
        main()
        say("finished")
    except (KeyboardInterrupt, EOFError):
        say("stopped by the user")
    except Exception as exc:              # its message could hold a key: only the kind goes in the log
        say(f"crashed: {type(exc).__name__}")
        raise
