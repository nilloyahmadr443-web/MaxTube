#!/usr/bin/env python3
"""MaxTube TV: turn a MeeTube TV source checkout into MaxTube TV (name only), and write its update file.

    python3 maxtube_tv.py patch <meetube-tv-folder> --rev 1 --repo owner/maxtube [--github-output FILE]
    python3 maxtube_tv.py manifest --upstream meetube_tv.json --dist dist --tag tv-v1.1.7-m1 \
        --name 1.1.7 --code 1010701 --repo owner/maxtube --out maxtube_tv.json

Must-have changes (the build stops when one cannot be made):
  * package io.yash.meetube.tv -> com.maxtube.tv (installs next to MeeTube TV)
  * versionCode = MeeTube TV's versionCode * 100 + rev
  * the TV's in-app updater reads maxtube_tv.json on this repo's main branch
  * the name "MeeTube TV" -> "MaxTube TV" (launcher, texts), APK files MaxTubeTV_<version>_<abi>.apk
Everything else (look, features, icons) stays MeeTube TV's. Donation texts keep MeeTube's name.
"""
import argparse
import json
import pathlib
import re
import sys

PACKAGE_OLD = 'applicationId "io.yash.meetube.tv"'
PACKAGE_NEW = 'applicationId "com.maxtube.tv"'
BRAND = re.compile(r"MeeTube")
SKIP = re.compile(r"^(donate_.*)$")
ELEMENT = re.compile(r'<(string|plurals|string-array)\b([^>]*)>(.*?)</\1>', re.S)
ABIS = ["armeabi-v7a", "arm64-v8a"]
MIRROR = "https://maxtube.nilloyahmadr443.workers.dev"  # site/ Worker: /dl/<tag>/<file> = the release file, cached by Cloudflare
SITE = "https://maxtube.nilloyahmadr443.workers.dev"

warnings = []
criticals = []  # access codes: never published without them; any other change that no longer fits only warns


def rd(path):
    with open(path, encoding="utf-8", newline="") as f:
        return f.read()


def wr(path, text):
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(text)


def must(cond, msg):
    if not cond:
        sys.exit("MAXTUBE TV PATCH FAILED: " + msg)


def warn(msg):
    warnings.append(msg)
    print("::warning::" + msg)


def update_url(repo):
    return f"https://raw.githubusercontent.com/{repo}/main/maxtube_tv.json"


def patch_gradle(root, rev):
    path = root / "smarttubetv" / "build.gradle"
    text = rd(path)
    must(text.count(PACKAGE_OLD) == 1, "applicationId io.yash.meetube.tv not found once")
    text = text.replace(PACKAGE_OLD, PACKAGE_NEW)
    m = re.compile(r"^(\s*versionCode\s+)(\d+)", re.M).search(text)
    must(m is not None, "versionCode not found")
    upstream = int(m.group(2))
    code = upstream * 100 + rev
    must(code < 2_100_000_000, "versionCode too big")
    text = text[:m.start(2)] + str(code) + text[m.end(2):]
    names = re.findall(r'^\s*versionName\s+"(\d+\.\d+\.\d+)"', text, re.M)
    must(names, "versionName not found")
    must('def project = "MeeTubeTV"' in text, "APK file name pattern not found")
    text = text.replace('def project = "MeeTubeTV"', 'def project = "MaxTubeTV"')
    wr(path, text)
    return upstream, code, names[0]


def patch_update_urls(root, repo):
    path = root / "common" / "src" / "ststable" / "res" / "values" / "update_urls.xml"
    must(path.is_file(), "ststable update_urls.xml missing")
    wr(path,
       '<?xml version="1.0" encoding="utf-8"?>\n<resources>\n'
       "    <!-- MAXTUBE: MaxTube TV's own update file on this repo's main branch -->\n"
       '    <string-array name="update_urls">\n'
       f"        <item>{update_url(repo)}</item>\n"
       "    </string-array>\n</resources>\n")


def rebrand_strings(root):
    changed = 0
    files = [p for base in (root / "smarttubetv" / "src", root / "common" / "src")
             for p in base.glob("**/res/values*/*.xml")]
    for path in files:
        text = rd(path)
        if "MeeTube" not in text:
            continue

        def sub(m):
            nonlocal changed
            name = re.search(r'\bname="([^"]+)"', m.group(2))
            if name and SKIP.match(name.group(1)):
                return m.group(0)
            body, n = BRAND.subn("MaxTube", m.group(3))
            changed += n
            return f"<{m.group(1)}{m.group(2)}>{body}</{m.group(1)}>"

        new = ELEMENT.sub(sub, text)
        if new != text:
            wr(path, new)
    app = root / "smarttubetv" / "src" / "ststable" / "res" / "values" / "strings.xml"
    t = rd(app)
    must("MaxTube TV" in t, "launcher name MaxTube TV not set")
    return changed


def patch_links(root, repo):
    path = root / "common" / "src" / "main" / "res" / "values" / "unlocalized-strings.xml"
    if not path.is_file():
        warn("unlocalized-strings.xml missing; About links stay MeeTube TV's")
        return
    t = rd(path)
    for name, url in (("releases_url", f"https://github.com/{repo}/releases"),
                      ("sources_url", f"https://github.com/{repo}"),
                      ("web_site_url", SITE)):
        t2 = re.sub(rf'(name="{name}"[^>]*>)[^<]*<', rf"\g<1>{url}<", t)
        if t2 == t:
            warn(f"{name} not found")
        t = t2
    wr(path, t)


def patch_license(root, panel):
    """Access codes: MaxTube TV runs only for a Google account with time left (same panel and code as the phone)."""
    import maxtube_patch
    if not panel:
        criticals.append("access codes")
        warn("no --panel given: access codes left out")
        return
    app = root / "smarttubetv/src/main/java/com/liskovsoft/smartyoutubetv2/tv/ui/main/MainApplication.java"
    man = root / "smarttubetv/src/main/AndroidManifest.xml"
    t = rd(app) if app.is_file() else ""
    m = re.search(r"^([ \t]*)super\.onCreate\(\);[^\n]*\n", t, re.M)
    if m is None or not man.is_file() or rd(man).count("    </application>") != 1 \
            or "com.liskovsoft.smartyoutubetv2.tv.ui.signin.SignInActivity" not in rd(man):
        criticals.append("access codes")
        warn("access codes: MeeTube TV's app start or manifest moved; access codes left out")
        return
    wr(app, t[:m.end()] + m.group(1) + "com.maxtube.remote.MaxTubeLicense.init(this); // MAXTUBE: access codes\n" + t[m.end():])
    wr(man, rd(man).replace("    </application>", maxtube_patch.LICENSE_ACTIVITY + "    </application>"))
    dest = root / "smarttubetv/src/main/java/com/maxtube/remote/MaxTubeLicense.java"
    dest.parent.mkdir(parents=True, exist_ok=True)
    wr(dest, maxtube_patch.license_source(panel, "com.liskovsoft.smartyoutubetv2.tv.ui.signin.SignInActivity",
                                         ["com.liskovsoft.smartyoutubetv2.tv.ui.signin.", "com.maxtube."], True))


def patch(a):
    root = pathlib.Path(a.root)
    upstream, code, name = patch_gradle(root, a.rev)
    patch_update_urls(root, a.repo)
    n = rebrand_strings(root)
    patch_links(root, a.repo)
    patch_license(root, a.panel)
    print(f"MaxTube TV {name}: versionCode {code} (MeeTube TV {upstream}, rev {a.rev}), {n} names changed, "
          f"{len(warnings)} warnings")
    if criticals and a.strict:
        for w in warnings:
            print("::error::" + w)
        sys.exit("MAXTUBE TV PATCH STOPPED: access codes no longer fit MeeTube TV's new code - nothing is published")
    if a.github_output:
        with open(a.github_output, "a") as f:
            f.write(f"code={code}\nname={name}\nupstream_code={upstream}\n")


def manifest(a):
    upstream = {}
    if a.upstream and pathlib.Path(a.upstream).is_file():
        try:
            upstream = json.loads(pathlib.Path(a.upstream).read_text(encoding="utf-8"))
        except ValueError:
            upstream = {}
    dist = pathlib.Path(a.dist)
    base = f"https://github.com/{a.repo}/releases/download/{a.tag}/MaxTubeTV_{a.name}"
    for abi in ABIS + ["universal"]:
        must((dist / f"MaxTubeTV_{a.name}_{abi}.apk").is_file(), f"MaxTubeTV_{a.name}_{abi}.apk missing")
    # Cloudflare copy first (owner 2026-12-11: GitHub downloads are slow in Bangladesh), GitHub as the fallback;
    # the updater takes the first link that gives a whole APK.
    fast = f"{a.mirror.rstrip('/')}/dl/{a.tag}/MaxTubeTV_{a.name}" if a.mirror else ""
    both = lambda suffix: ([f"{fast}{suffix}"] if fast else []) + [f"{base}{suffix}"]
    package = {"downloadUrl": f"{base}_universal.apk",
               "downloadUrlList": both("_universal.apk")}
    for abi in ABIS:
        package[f"downloadUrlList_{abi}"] = both(f"_{abi}.apk")
    out = {"package": package}
    for version, entry in upstream.items():
        if version == "package" or not isinstance(entry, dict) or "versionCode" not in entry:
            continue
        code = a.code if version == a.name else int(entry["versionCode"]) * 100
        if code > a.code:
            continue
        item = {"versionCode": code}
        for key, lines in entry.items():
            if key.startswith("changelog") and isinstance(lines, list):
                item[key] = [BRAND.sub("MaxTube", str(x)) for x in lines]
        item.setdefault("changelog", [])
        out[version] = item
    if a.name not in out:
        out[a.name] = {"versionCode": a.code, "changelog": []}
    pathlib.Path(a.out).write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{a.out}: {len(out) - 1} versions, newest {a.name} = {a.code}")


def main():
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)
    p = sp.add_parser("patch")
    p.add_argument("root")
    p.add_argument("--rev", type=int, default=1)
    p.add_argument("--repo", required=True)
    p.add_argument("--github-output")
    p.add_argument("--strict", action="store_true")
    p.add_argument("--panel", default="")
    m = sp.add_parser("manifest")
    m.add_argument("--upstream")
    m.add_argument("--dist", required=True)
    m.add_argument("--tag", required=True)
    m.add_argument("--name", required=True)
    m.add_argument("--code", type=int, required=True)
    m.add_argument("--repo", required=True)
    m.add_argument("--out", required=True)
    m.add_argument("--mirror", default=MIRROR)
    a = ap.parse_args()
    if a.cmd == "patch":
        must(0 <= a.rev <= 99, "rev must be 0..99")
        patch(a)
    else:
        manifest(a)


if __name__ == "__main__":
    main()
