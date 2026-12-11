#!/usr/bin/env python3
"""Write maxtube.json, the file MaxTube's in-app updater reads, from MeeTube's own meetube.json.

    python3 make_manifest.py --upstream meetube.json --dist dist --tag v3.7.2-m0 --name 3.7.2 \
        --code 3070200 --repo owner/maxtube --out dist/maxtube.json

Same format as MeeTube's (SharedModules appupdatechecker2 UpdateManifest): "package" with the
download links and sizes per ABI, then one object per version with its versionCode and changelog.
Version codes become MeeTube's x 100 (the newest one: --code), the links point at this repo's
release, MeeTube -> MaxTube and MeeTune -> MaxMusic in the notes, and MeeTube's "buy me a coffee" line is left out.
"""
import argparse
import json
import pathlib
import re

ABIS = ["arm64-v8a", "armeabi-v7a", "x86"]
BRAND = re.compile(r"MeeTube")
MUSIC = re.compile(r"MeeTune(Mix)?")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--upstream")
    ap.add_argument("--dist", required=True)
    ap.add_argument("--tag", required=True)
    ap.add_argument("--name", required=True)
    ap.add_argument("--code", type=int, required=True)
    ap.add_argument("--repo", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--mirror", default="https://maxtube.nilloyahmadr443.workers.dev")
    a = ap.parse_args()

    upstream = {}
    if a.upstream and pathlib.Path(a.upstream).is_file():
        try:
            upstream = json.loads(pathlib.Path(a.upstream).read_text(encoding="utf-8"))
        except ValueError:
            upstream = {}

    dist = pathlib.Path(a.dist)
    base = f"https://github.com/{a.repo}/releases/download/{a.tag}"
    # One APK for every phone (owner 2026-12-10): MaxTube.apk, the universal build. Every ABI's entry
    # points at it too, so the in-app updater finds it whichever list it reads.
    apk = dist / "MaxTube.apk"
    if not apk.is_file():
        raise SystemExit(f"MaxTube.apk is missing from {dist}")
    # Cloudflare copy first (owner 2026-12-11: GitHub downloads are slow in Bangladesh): the site Worker serves
    # /dl/<tag>/MaxTube.apk from Cloudflare's cache; GitHub stays second, the updater falls back to it.
    url = ([f"{a.mirror.rstrip('/')}/dl/{a.tag}/MaxTube.apk"] if a.mirror else []) + [f"{base}/MaxTube.apk"]
    size = apk.stat().st_size
    package = {"downloadUrlList": url, "downloadSize": size}
    for abi in ABIS:
        package[f"downloadUrlList_{abi}"] = url
        package[f"downloadSize_{abi}"] = size

    manifest = {"package": package}
    for version, entry in upstream.items():
        if version == "package" or not isinstance(entry, dict) or "versionCode" not in entry:
            continue
        out = {"versionCode": a.code if version == a.name else int(entry["versionCode"]) * 100}
        if out["versionCode"] > a.code:
            continue  # never offer anything newer than what this release holds
        for key, lines in entry.items():
            if key.startswith("changelog") and isinstance(lines, list):
                lines = [MUSIC.sub(lambda m: "MaxMusic" + (" Mix" if m.group(1) else ""), BRAND.sub("MaxTube", str(x)))
                         for x in lines]
                if version == a.name and lines and ("coffee" in lines[-1].lower() or "❤" in lines[-1]):
                    lines = lines[:-1]  # MeeTube developer's donation line
                out[key] = lines
        out.setdefault("changelog", [])
        manifest[version] = out
    if a.name not in manifest:
        manifest[a.name] = {"versionCode": a.code, "changelog": []}

    pathlib.Path(a.out).write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{a.out}: {len(manifest) - 1} versions, newest {a.name} = {a.code}")


if __name__ == "__main__":
    main()
