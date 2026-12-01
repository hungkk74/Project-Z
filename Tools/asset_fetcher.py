import argparse
import html
import os
import re
import sys
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

ALLOWED_EXTS = {".png", ".wav", ".ogg", ".ttf", ".otf", ".txt", ".md", ".license"}
USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) SandboundAssetAudit/1.0"


def fetch_text(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=20) as resp:
        return resp.read().decode("utf-8", errors="replace")


def download_file(url: str, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=60) as resp, open(dest, "wb") as f:
        while True:
            chunk = resp.read(65536)
            if not chunk:
                break
            f.write(chunk)


def safe_extract_zip(zip_path: Path, out_dir: Path) -> list[str]:
    extracted = []
    out_resolved = out_dir.resolve()
    with zipfile.ZipFile(zip_path, "r") as zf:
        for info in zf.infolist():
            if info.is_dir():
                continue
            ext = Path(info.filename).suffix.lower()
            if ext not in ALLOWED_EXTS:
                continue
            target = (out_dir / info.filename).resolve()
            if not str(target).startswith(str(out_resolved)):
                continue
            target.parent.mkdir(parents=True, exist_ok=True)
            with zf.open(info, "r") as src, open(target, "wb") as dst:
                dst.write(src.read())
            extracted.append(info.filename)
    return extracted


def clean_html_snippet(raw: str) -> str:
    text = re.sub(r"<script[\s\S]*?</script>", " ", raw, flags=re.IGNORECASE)
    text = re.sub(r"<style[\s\S]*?</style>", " ", text, flags=re.IGNORECASE)
    text = re.sub(r"<[^>]+>", " ", text)
    text = html.unescape(text)
    return re.sub(r"\s+", " ", text).strip()


def inspect_pages(urls: list[str]) -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    for url in urls:
        print("=" * 72)
        print("URL:", url)
        try:
            raw = fetch_text(url)
        except Exception as ex:
            print(f"FETCH_FAILED: {ex}")
            continue

        title_m = re.search(r"<title>(.*?)</title>", raw, re.IGNORECASE | re.DOTALL)
        print("TITLE:", html.unescape(title_m.group(1)).strip() if title_m else "N/A")

        plain = clean_html_snippet(raw)
        for kw in ("License", "CC0", "Creative Commons", "OFL", "Public Domain"):
            idx = plain.find(kw)
            if idx != -1:
                start = max(0, idx - 60)
                end = min(len(plain), idx + 280)
                print(f"MATCH[{kw}]: {plain[start:end]}")

        # Find direct zip / ttf / mp3 / wav links
        links = re.findall(r'href=["\']([^"\']+\.(?:zip|ttf|txt|ogg|wav))["\']', raw, re.IGNORECASE)
        if links:
            print("DIRECT_LINKS:", sorted(set(links))[:8])


def main() -> int:
    parser = argparse.ArgumentParser(description="Safe asset license inspector & downloader")
    parser.add_argument("--inspect", nargs="+", help="Inspect exact URLs for license text & zip links")
    parser.add_argument("--download", nargs=2, metavar=("URL", "PACK_DIR"), help="Download zip/file to Assets_Raw/<pack>")
    args = parser.parse_args()

    if args.inspect:
        inspect_pages(args.inspect)
        return 0

    if args.download:
        url, pack_dir_str = args.download
        pack_dir = Path(pack_dir_str)
        pack_dir.mkdir(parents=True, exist_ok=True)
        filename = url.split("/")[-1].split("?")[0] or "download.bin"
        dest = pack_dir / filename
        try:
            download_file(url, dest)
            print(f"DOWNLOADED: {dest} ({dest.stat().st_size} bytes)")
            if dest.suffix.lower() == ".zip":
                kept = safe_extract_zip(dest, pack_dir / "extracted")
                print(f"EXTRACTED_SAFE_FILES: {len(kept)}")
            elif dest.suffix.lower() not in ALLOWED_EXTS:
                dest.unlink(missing_ok=True)
                print("REJECTED_UNSAFE_EXTENSION")
                return 2
        except Exception as ex:
            print(f"DOWNLOAD_FAILED: {ex}")
            return 1
        return 0

    parser.print_help()
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
