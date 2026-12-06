"""Expose local Ollama (127.0.0.1:11434) online via free Cloudflare Tunnel and sync Vercel."""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
TRY_CLOUDFLARE_RE = re.compile(r"https://[a-zA-Z0-9-]+\.trycloudflare\.com")


def find_cloudflared() -> str | None:
    found = shutil.which("cloudflared")
    if found:
        return found
    candidates = [
        Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "cloudflared" / "cloudflared.exe",
        Path(r"C:\Program Files (x86)\cloudflared\cloudflared.exe"),
        Path(r"C:\Program Files\cloudflared\cloudflared.exe"),
        Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft" / "WinGet" / "Links" / "cloudflared.exe",
    ]
    for path in candidates:
        if path.exists():
            return str(path)
    winget_pkgs = Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft" / "WinGet" / "Packages"
    if winget_pkgs.exists():
        for match in winget_pkgs.rglob("cloudflared*.exe"):
            return str(match)
    return None


def ensure_local_ollama(model: str = "qwen3:4b") -> None:
    def _ping() -> bool:
        try:
            with urllib.request.urlopen("http://127.0.0.1:11434/api/tags", timeout=1.5) as r:
                return r.status == 200
        except Exception:
            return False

    if not _ping():
        ollama_bin = shutil.which("ollama") or str(
            Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "Ollama" / "ollama.exe"
        )
        if not Path(ollama_bin).exists() and not shutil.which("ollama"):
            raise RuntimeError("Ollama is not installed on this PC.")
        print("[1/4] Starting local Ollama daemon...")
        creation_flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        subprocess.Popen([ollama_bin, "serve"], creationflags=creation_flags)
        for _ in range(15):
            if _ping():
                break
            time.sleep(0.5)
    if not _ping():
        raise RuntimeError("Local Ollama failed to start on http://127.0.0.1:11434")

    print(f"[1/4] Local Ollama is live. Pre-warming {model} in memory...")
    try:
        req = urllib.request.Request(
            "http://127.0.0.1:11434/api/generate",
            data=json.dumps({"model": model, "prompt": "", "stream": False, "keep_alive": "60m"}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        urllib.request.urlopen(req, timeout=30).read()
    except Exception as exc:
        print(f"      Warning during warm-up (continuing): {exc}")


def run_vercel_env(name: str, value: str) -> None:
    cmd = (
        f'npx --yes vercel env add {name} --environment production,preview '
        f'--value "{value}" --force --yes'
    )
    res = subprocess.run(cmd, cwd=str(PROJECT_ROOT), shell=True, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"vercel env add {name} failed: {res.stderr or res.stdout}")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", default="qwen3.5:4b")
    parser.add_argument("--no-deploy", action="store_true")
    parser.add_argument("--url-file", default="")
    args = parser.parse_args()

    cf_exe = find_cloudflared()
    if not cf_exe:
        print("ERROR: cloudflared.exe not found. Run: winget install Cloudflare.cloudflared")
        return 1

    ensure_local_ollama(args.model)

    print(f"[2/4] Starting Cloudflare Tunnel ({cf_exe}) -> http://127.0.0.1:11434 ...")
    proc = subprocess.Popen(
        [
            cf_exe,
            "tunnel",
            "--url",
            "http://127.0.0.1:11434",
            "--http-host-header",
            "127.0.0.1:11434",
            "--no-autoupdate",
        ],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
        bufsize=1,
    )

    tunnel_url = None
    assert proc.stdout is not None
    deadline = time.time() + 30
    while time.time() < deadline:
        line = proc.stdout.readline()
        if not line:
            if proc.poll() is not None:
                break
            time.sleep(0.1)
            continue
        m = TRY_CLOUDFLARE_RE.search(line)
        if m:
            tunnel_url = m.group(0)
            break

    if not tunnel_url:
        print("ERROR: Timed out waiting for trycloudflare.com URL.")
        proc.terminate()
        return 1

    print(f"[2/4] Tunnel URL allocated: {tunnel_url}")
    if args.url_file:
        Path(args.url_file).write_text(tunnel_url, encoding="utf-8")

    # Wait on Cloudflare DoH BEFORE using OS DNS so Windows never negative-caches NXDOMAIN
    host_only = tunnel_url.replace("https://", "").split("/", 1)[0]
    for _ in range(20):
        try:
            doh_req = urllib.request.Request(
                f"https://1.1.1.1/dns-query?name={host_only}&type=A",
                headers={"Accept": "application/dns-json"},
            )
            with urllib.request.urlopen(doh_req, timeout=3) as dr:
                doh_data = json.loads(dr.read().decode("utf-8"))
                if doh_data.get("Answer"):
                    break
        except Exception:
            pass
        time.sleep(1.0)
    time.sleep(2.0)

    for _ in range(10):
        try:
            req = urllib.request.Request(f"{tunnel_url}/api/tags", headers={"User-Agent": "CropSense/2.0"})
            with urllib.request.urlopen(req, timeout=4) as r:
                if r.status == 200:
                    print(f"[2/4] Verified live tunnel -> {tunnel_url}/api/tags HTTP 200")
                    break
        except Exception:
            time.sleep(1.0)

    if not args.no_deploy:
        print("[3/4] Updating Vercel environment variables (OLLAMA_URL, OLLAMA_MODEL, OLLAMA_TIMEOUT)...")
        run_vercel_env("OLLAMA_URL", tunnel_url)
        run_vercel_env("OLLAMA_MODEL", args.model)
        run_vercel_env("OLLAMA_TIMEOUT", "22")

        print("[4/4] Redeploying Vercel production (https://cropsense-theta.vercel.app)...")
        res = subprocess.run("npx --yes vercel --prod --yes", cwd=str(PROJECT_ROOT), shell=True)
        if res.returncode != 0:
            print("Warning: Vercel deploy returned non-zero code.")

    print("=" * 64)
    print(f"ONLINE OLLAMA IS LIVE AT: {tunnel_url}")
    print("Keep this window open so online Vercel visitors can use Ollama!")
    print("Press Ctrl+C to stop the tunnel.")
    print("=" * 64)

    try:
        for line in proc.stdout:
            pass
    except KeyboardInterrupt:
        proc.terminate()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
