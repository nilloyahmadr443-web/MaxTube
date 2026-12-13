#!/usr/bin/env python3
"""Turn a MeeTube source checkout into MaxTube (name only, everything else stays MeeTube's).

    python3 maxtube_patch.py <meetube-folder> --rev 0 --repo owner/maxtube

Must-have changes (the build stops when one cannot be made):
  * package name io.yash.meetube -> com.maxtube.app (MaxTube installs next to MeeTube)
  * versionCode = MeeTube's versionCode * 100 + rev (always higher than the MaxTube before it)
  * the in-app updater reads MaxTube's own update file (this repo's latest release)
  * the shown name MeeTube -> MaxTube in the app's texts (also "MaxTube TV"; the credits stay)
Nice-to-have changes (skipped with a warning when MeeTube's code moved):
  * light/dark follows the phone by default
  * 2-minute video buffer by default (the user's own choice in Settings is kept)
  * APK files named MaxTube_<version>_<abi>.apk, About -> Source code opens this repo (GPL)
"""
import argparse
import pathlib
import re
import sys

import channel_tabs
import personal_feed
import phone_feed
import phone_look

PACKAGE_OLD = 'applicationId "io.yash.meetube"'
PACKAGE_NEW = 'applicationId "com.maxtube.app"'
BRAND = re.compile(r"MeeTube")  # "MeeTube TV" -> "MaxTube TV" too (owner 2026-12-10)
# MeeTube's music side "MeeTune" is called MaxMusic (owner 2026-12-10); "MeeTuneMix" -> "MaxMusic Mix".
MUSIC = re.compile(r"MeeTune(Mix)?")
MUSIC_NAME = "MaxMusic"
# String names whose MeeTube must stay: reports, credits and thanks go to MeeTube's developer.
SKIP = re.compile(r"^(mobile_report_.*|mobile_about_star|mobile_about_share_text|mobile_about_credit_.*|"
                  r"mobile_update_notify_love|mobile_about_contributors.*|"
                  r"mobile_about_reporters_note)$")
ELEMENT = re.compile(r'<(string|plurals|string-array)\b([^>]*)>(.*?)</\1>', re.S)

warnings = []
criticals = []


def rd(path):
    with open(path, encoding="utf-8", newline="") as f:  # keeps the files' own line endings
        return f.read()


def wr(path, text):
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(text)


def must(cond, msg):
    if not cond:
        sys.exit("MAXTUBE PATCH FAILED: " + msg)


def warn(msg):
    warnings.append(msg)
    print("::warning::" + msg)


def critical(msg):
    """A change MaxTube cannot be published without (access codes, admin panel, APK name): stops the build.
    Everything else only warns: that part keeps MeeTube's own behaviour, so a MeeTube update (often a fix for
    a YouTube change) still reaches the phones instead of MaxTube staying stuck on an old, breaking version."""
    criticals.append(msg)
    warn(msg)


def patch_gradle(root, rev):
    path = root / "mobile" / "build.gradle"
    text = rd(path)
    must(text.count(PACKAGE_OLD) == 1, "applicationId io.yash.meetube not found once in mobile/build.gradle")
    start = text.index(PACKAGE_OLD)
    text = text.replace(PACKAGE_OLD, PACKAGE_NEW)
    m = re.compile(r"^(\s*versionCode\s+)(\d+)", re.M).search(text, start)
    must(m is not None, "stmobile versionCode not found after applicationId")
    upstream = int(m.group(2))
    code = upstream * 100 + rev
    must(code < 2_100_000_000, "versionCode too big")
    text = text[:m.start(2)] + str(code) + text[m.end(2):]
    # the updater must stay on (MeeTube turns it off only for F-Droid builds)
    must('"IN_APP_UPDATES", project.hasProperty(\'fdroid\') ? "false" : "true"' in text
         or '"IN_APP_UPDATES", "true"' in text, "IN_APP_UPDATES switch changed in mobile/build.gradle")
    if '"MeeTube_${version}_' in text:
        text = text.replace('"MeeTube_${version}_', '"MaxTube_${version}_')
    else:
        critical("APK file name pattern not found; files keep MeeTube_ names")
    names = re.findall(r'versionName\b[^\n]*"(\d+\.\d+\.\d+)[^"]*"\s*$', text, re.M)
    must(names, "stmobile versionName not found")
    wr(path, text)
    return upstream, code, names[-1]


def patch_update_urls(root, repo):
    path = root / "common" / "src" / "main" / "res" / "values" / "update_urls.xml"
    must(path.is_file(), "update_urls.xml missing")
    wr(path, 
        '<?xml version="1.0" encoding="utf-8"?>\n<resources>\n'
        '    <!-- MAXTUBE: updates come from MaxTube\'s own releases -->\n'
        '    <string-array name="update_urls">\n'
        f'        <item>https://github.com/{repo}/releases/latest/download/maxtube.json</item>\n'
        '    </string-array>\n</resources>\n')


def rebrand_strings(root):
    changed = 0
    music_changed = [0]
    files = [p for base in (root / "mobile" / "src", root / "common" / "src")
             for p in base.glob("**/res/values*/*.xml")]
    for path in files:
        text = rd(path)
        if "MeeTube" not in text and "MeeTune" not in text:
            continue

        def sub(m):
            nonlocal changed
            name = re.search(r'\bname="([^"]+)"', m.group(2))
            if name and SKIP.match(name.group(1)):
                return m.group(0)
            body, n = BRAND.subn("MaxTube", m.group(3))
            body, n2 = MUSIC.subn(lambda x: MUSIC_NAME + (" Mix" if x.group(1) else ""), body)
            changed += n + n2
            music_changed[0] += n2
            return f"<{m.group(1)}{m.group(2)}>{body}</{m.group(1)}>"

        new = ELEMENT.sub(sub, text)
        if new != text:
            wr(path, new)
    must(changed > 50, f"only {changed} MeeTube names found in the texts")
    must(music_changed[0] > 20, f"only {music_changed[0]} MeeTune names found in the texts")
    # the launcher name
    app = root / "mobile" / "src" / "main" / "res" / "values" / "strings.xml"
    t = rd(app)
    t2 = re.sub(r'(name="app_name"[^>]*>)(<!\[CDATA\[)?[^<\]]*(\]\]>)?<', r"\1<![CDATA[MaxTube]]><", t)
    must('<![CDATA[MaxTube]]>' in t2, "app_name not set")
    wr(app, t2)
    return changed


def patch_music_code(root):
    """The few names written in MeeTube's code itself (not in the texts): Discord, the car, a file name."""
    j = root / "mobile" / "src" / "stmobile" / "java" / "com" / "newtube" / "mobile"
    edits = [
        (j / "discord" / "DiscordPresence.java",
         '.put("name", music ? "MeeTune" : "MeeTube")', f'.put("name", music ? "{MUSIC_NAME}" : "MaxTube")'),
        (j / "ui" / "meetune" / "MeeTuneActivity.java",
         'Intent.EXTRA_TITLE, "MeeTune library.json"', f'Intent.EXTRA_TITLE, "{MUSIC_NAME} library.json"'),
        (j / "car" / "CarMediaService.java", 'folder(ROOT, "MeeTune")', f'folder(ROOT, "{MUSIC_NAME}")'),
        (j / "car" / "CarMediaService.java", '"meetune", "mee", "tune",', '"meetune", "mee", "tune", "maxmusic", "max",'),
    ]
    for path, old, new in edits:
        if not path.exists():
            warn(f"{path.name} not found (MaxMusic name)")
            continue
        t = rd(path)
        if old not in t:
            warn(f"{path.name}: MeeTune name not found, left as is")
            continue
        wr(path, t.replace(old, new, 1))


def patch_source_link(root, repo):
    path = root / "common" / "src" / "main" / "res" / "values" / "strings.xml"
    t = rd(path)
    t2 = re.sub(r'(name="about_source_code_url"[^>]*>)[^<]*<', rf"\1https://github.com/{repo}<", t)
    if t2 == t:
        warn("about_source_code_url not found")
    wr(path, t2)


def patch_tv_install(root, repo):
    """Install on TV / About card: MaxTube TV from this repo's tv-v* releases (maxtube_tv.py builds them)."""
    base = root / "mobile" / "src" / "stmobile"
    tv = base / "java" / "com" / "newtube" / "mobile" / "ui" / "settings" / "TvInstall.java"
    if not tv.is_file():
        warn("TvInstall.java not found; Install on TV stays MeeTube TV's")
        return
    t = rd(tv)
    old_rel = '"https://api.github.com/repos/yashoncode/meetube-tv/releases?per_page=30"'
    reps = [(old_rel, f'"https://api.github.com/repos/{repo}/releases?per_page=100"'),
            ('"monkey -p io.yash.meetube.tv ', '"monkey -p com.maxtube.tv '),
            ('release.getString("tag_name").substring(4);', 'release.getString("tag_name").substring(4).replaceFirst("-m\\\\d+$", "");')]
    for a, b in reps:
        if a in t:
            t = t.replace(a, b)
        else:
            warn(f"TvInstall: {a[:40]} not found")
    t = t.replace('setRequestProperty("User-Agent", "MeeTube")', 'setRequestProperty("User-Agent", "MaxTube")')
    wr(tv, t)
    pages = base / "java" / "com" / "newtube" / "mobile" / "ui" / "settings" / "SettingsPages.java"
    if pages.is_file():
        p = rd(pages)
        n = p.count('"https://github.com/yashoncode/meetube-tv"')
        if n:
            wr(pages, p.replace('"https://github.com/yashoncode/meetube-tv"', f'"https://github.com/{repo}"'))
        else:
            warn("SettingsPages: MeeTube TV link not found")
    for xml in base.glob("res/values*/strings_mobile.xml"):
        s = rd(xml)
        s2 = re.sub(r'(name="mobile_about_tv_repo_url"[^>]*>)[^<]*<', rf"\g<1>github.com/{repo}<", s)
        if s2 != s:
            wr(xml, s2)


def patch_about(root):
    """About: no Creator card (photo, coffee, Star/Share/Send log) - owner 2026-12-10. Source code + License rows stay."""
    path = root / "mobile" / "src" / "stmobile" / "java" / "com" / "newtube" / "mobile" / "ui" / "settings" / "SettingsPages.java"
    if not path.is_file():
        warn("SettingsPages.java not found; the Creator card stays")
        return
    t = rd(path)
    lines = ['        rows.add(SettingsRow.header(context.getString(R.string.mobile_about_creator)));\n',
             '        rows.add(SettingsRow.custom(context.getString(R.string.mobile_about_dev_name), SettingsPages::aboutCard));\n']
    if all(l in t for l in lines):
        for l in lines:
            t = t.replace(l, "", 1)
    else:
        warn("About: Creator card rows not found; the card stays")
    # Issue reporters, Contributors and Source code rows go too (owner 2026-12-10). The License row stays:
    # GPL-3.0 section 5(d) needs it, and the MaxTube repository it points to holds the source.
    for start, end in (("rows.add(SettingsRow.page(R.drawable.ic_about_groups,", "ABOUT_REPORTERS));\n"),
                       ("rows.add(SettingsRow.page(R.drawable.ic_about_handshake,", "ABOUT_CONTRIBUTORS));\n"),
                       ("rows.add(icon(R.drawable.ic_about_code,", "about_source_code_url)))));\n")):
        i = t.find(start)
        j = t.find(end, i)
        if i < 0 or j < 0:
            warn(f"About: row {start[:45]} not found")
            continue
        i = t.rfind("\n", 0, i) + 1
        t = t[:i] + t[j + len(end):]
    # License: no big row any more (owner 2026-12-10, "ছোট করে লুকিয়ে দাও"), but a small grey line at the very
    # bottom of About still names the GPL-3.0 and opens it - GPL-3.0 section 5(d) needs a visible notice.
    lic_start, lic_end = "rows.add(icon(R.drawable.ic_about_gavel,", "about_license_url)))));\n"
    tv = "        rows.add(SettingsRow.custom(context.getString(R.string.mobile_about_tv_title), SettingsPages::tvTeaser));\n"
    anchor = "    /** MEETUBE(about): an About row's icon"
    i = t.find(lic_start)
    j = t.find(lic_end, i)
    if i < 0 or j < 0 or t.count(tv) != 1 or t.count(anchor) != 1:
        warn("About: License row not found; it stays as it is")
    else:
        i = t.rfind("\n", 0, i) + 1
        t = t[:i] + t[j + len(lic_end):]
        t = t.replace(tv, tv + "        rows.add(SettingsRow.custom(context.getString(R.string.about_license), SettingsPages::maxtubeLicenseNote));\n")
        t = t.replace(anchor, LICENSE_NOTE + anchor)
    wr(path, t)


LICENSE_NOTE = """    /** MAXTUBE: the licence as one small grey line at the bottom of About (GPL-3.0 section 5(d)). */
    private static android.view.View maxtubeLicenseNote(@NonNull android.view.ViewGroup parent, @NonNull SettingsAdapter.Listener page) {
        Context context = parent.getContext();
        float dp = context.getResources().getDisplayMetrics().density;
        android.widget.TextView note = new android.widget.TextView(context);
        note.setText(context.getString(R.string.about_license) + " \u00b7 " + context.getString(R.string.about_license_name));
        note.setTextSize(android.util.TypedValue.COMPLEX_UNIT_SP, 10);
        note.setTextColor(androidx.core.content.ContextCompat.getColor(context, R.color.mobile_color_on_surface_secondary));
        note.setAlpha(0.55f);
        note.setGravity(android.view.Gravity.CENTER);
        note.setPadding(0, Math.round(18 * dp), 0, Math.round(24 * dp));
        note.setLayoutParams(new android.view.ViewGroup.LayoutParams(android.view.ViewGroup.LayoutParams.MATCH_PARENT,
                android.view.ViewGroup.LayoutParams.WRAP_CONTENT));
        note.setOnClickListener(v -> Utils.openLinkExt(context, context.getString(R.string.about_license_url)));
        return note;
    }

"""


def patch_signin(root):
    """Sign-in (owner 2026-12-10): Google's approval page opens in the phone's browser (Chrome Custom Tab),
    which already knows the accounts signed in on the phone - pick one, Continue, Allow - instead of MeeTube's
    in-app page that always asked for the email and password. The web sign-in (live chat, likes on posts)
    is still offered by those features when they need it. Owner 2026-12-11: no password - pick the Gmail, Continue,
    done; so this stays (an in-app sign-in that also does the web part asks for the password)."""
    path = root / "mobile/src/stmobile/java/com/newtube/mobile/ui/signin/MobileSignInActivity.java"
    pairs = [("        mOpenButton.setOnClickListener(v -> openInApp());", "        mOpenButton.setOnClickListener(v -> openSignInUrl()); // MAXTUBE"),
             ("        mReopenButton.setOnClickListener(v -> openInApp());", "        mReopenButton.setOnClickListener(v -> openSignInUrl()); // MAXTUBE"),
             ("                openInApp();\n                overridePendingTransition(0, 0);",
              "                openSignInUrl(); // MAXTUBE: the phone's own Google accounts\n                overridePendingTransition(0, 0);")]
    if not path.is_file():
        warn("sign-in: MobileSignInActivity not found; sign-in unchanged")
        return
    t = rd(path)
    if any(t.count(old) != 1 for old, _ in pairs) or "private void openSignInUrl()" not in t:
        warn("sign-in: MeeTube's sign-in code changed; sign-in unchanged")
        return
    for old, new in pairs:
        t = t.replace(old, new)
    wr(path, t)


AUTO_SRC = pathlib.Path(__file__).resolve().parent / "app" / "MaxTubeAutoInstall.java"


def patch_auto_install(root):
    """Updates install themselves in the background (owner 2026-12-10): the hourly background check downloads
    a new version and MaxTube installs it through PackageInstaller with no tap where Android allows it
    (MaxTubeAutoInstall). A phone that still wants a confirmation gets one "tap to finish" notification."""
    upd = root / "mobile/src/stmobile/java/com/newtube/mobile/update"
    au, wk = upd / "AppUpdates.java", upd / "UpdateNotifyWorker.java"
    man = root / "mobile/src/stmobile/AndroidManifest.xml"
    if not (au.is_file() and wk.is_file() and man.is_file()):
        warn("auto install: MeeTube's update files moved; updates stay manual")
        return
    a, w, m = rd(au), rd(wk), rd(man)
    a_edits = [
        ("    /**\n     * The system app that installs {@code view}'s APK",
         "    /** MAXTUBE(auto install): the downloaded update, installed without the sheet. @return true when handed over */\n"
         "    public boolean installQuietly() {\n"
         "        if (mInfo == null || mInfo.apkPath == null || mInfo.versionCode <= mInstalledCode) {\n"
         "            return false;\n"
         "        }\n"
         "        mPrefs.edit()\n"
         "                .putInt(KEY_INSTALLING_CODE, mInfo.versionCode)\n"
         "                .putString(KEY_INSTALLING_NOTES, toJson(mInfo.newReleases))\n"
         "                .commit();\n"
         "        return MaxTubeAutoInstall.install(mContext, mInfo.apkPath);\n"
         "    }\n\n"
         "    /**\n     * The system app that installs {@code view}'s APK"),
        ("            } else {\n                UpdateDownloadService.postReady(mContext, mInfo);\n            }",
         "            } else if (!installQuietly()) { // MAXTUBE(auto install)\n"
         "                UpdateDownloadService.postReady(mContext, mInfo);\n            }"),
    ]
    w_edits = [
        ("ExistingPeriodicWorkPolicy.KEEP,\n                new PeriodicWorkRequest.Builder(UpdateNotifyWorker.class, 12, TimeUnit.HOURS)",
         "ExistingPeriodicWorkPolicy.UPDATE, // MAXTUBE: every 15 min (Android minimum), so updates arrive by themselves\n"
         "                new PeriodicWorkRequest.Builder(UpdateNotifyWorker.class, 15, TimeUnit.MINUTES)"),
        ("        await(answered, CHECK_TIMEOUT_S);\n",
         "        await(answered, CHECK_TIMEOUT_S);\n"
         "        // MAXTUBE(auto install): with the app in the background, download the update and install it\n"
         "        if (!inForeground()) {\n"
         "            CountDownLatch fetched = new CountDownLatch(1);\n"
         "            AppUpdates.Listener progress = () -> {\n"
         "                if (updates.getPhase() != AppUpdates.Phase.DOWNLOADING) {\n"
         "                    fetched.countDown();\n"
         "                }\n"
         "            };\n"
         "            main.post(() -> {\n"
         "                if (updates.getPhase() == AppUpdates.Phase.AVAILABLE) {\n"
         "                    updates.addListener(progress);\n"
         "                    updates.download(); // when it lands, AppUpdates installs it (app not in front)\n"
         "                    if (updates.getPhase() != AppUpdates.Phase.DOWNLOADING) {\n"
         "                        fetched.countDown();\n"
         "                    }\n"
         "                } else {\n"
         "                    if (updates.getPhase() == AppUpdates.Phase.READY) {\n"
         "                        updates.installQuietly();\n"
         "                    }\n"
         "                    fetched.countDown();\n"
         "                }\n"
         "            });\n"
         "            await(fetched, 9 * 60);\n"
         "            main.post(() -> updates.removeListener(progress));\n"
         "        }\n"),
    ]
    for old, new in a_edits:
        if a.count(old) != 1:
            warn("auto install: AppUpdates changed; updates stay manual")
            return
        a = a.replace(old, new)
    for old, new in w_edits:
        if w.count(old) != 1:
            warn("auto install: UpdateNotifyWorker changed; updates stay manual")
            return
        w = w.replace(old, new)
    end = "    </application>"
    if m.count(end) != 1:
        warn("auto install: manifest changed; updates stay manual")
        return
    perm = '    <uses-permission android:name="android.permission.VIBRATE" />\n'
    if m.count(perm) != 1:
        warn("auto install: manifest changed; every update asks for a tap")
    else:
        # Owner 2026-12-11 ("আবার install করতে বলছে"): without this Android asks for a tap on every update, even
        # when MaxTube installed itself; with it, from the next update on it asks nothing (Android 12+).
        m = m.replace(perm, perm + '    <uses-permission android:name="android.permission.UPDATE_PACKAGES_WITHOUT_USER_ACTION" />\n')
    m = m.replace(end, '        <!-- MAXTUBE(auto install): the result of an update MaxTube installed itself, and "updated" after it -->\n'
                       '        <receiver android:name="com.newtube.mobile.update.MaxTubeAutoInstall" android:exported="false">\n'
                       '            <intent-filter>\n'
                       '                <action android:name="android.intent.action.MY_PACKAGE_REPLACED" />\n'
                       '            </intent-filter>\n'
                       '        </receiver>\n' + end)
    # Owner 2026-12-11 ("Play Store-এর মতো: Update চাপবো, ডাউনলোড হবে, done"): the sheet's Install goes through
    # MaxTube's own PackageInstaller session (no Xiaomi "checking package / unverified app" screens; from the second
    # update on Android 12+ asks nothing), showing "Installing…"; a phone that refuses it gets the old installer.
    ua = root / "mobile/src/stmobile/java/com/newtube/mobile/ui/update/MobileUpdateActivity.java"
    u = rd(ua) if ua.is_file() else ""
    u_edits = [
        ("    private boolean mInstallerMissing;\n",
         "    private boolean mInstallerMissing;\n"
         "    /** MAXTUBE(one-tap update): MaxTube's own install is under way. */\n"
         "    private boolean mMaxInstalling;\n"),
        ("        mAskingPermission = false;\n        mInstallerMissing = !mUpdates.install(this);\n        render();\n    }\n",
         "        mAskingPermission = false;\n"
         "        if (mUpdates.installQuietly()) { // MAXTUBE(one-tap update)\n"
         "            mMaxInstalling = true;\n"
         "            render();\n"
         "            getWindow().getDecorView().postDelayed(() -> {\n"
         "                mMaxInstalling = false; // still here (cancelled, or the old installer took over)\n"
         "                if (!isFinishing()) {\n"
         "                    render();\n"
         "                }\n"
         "            }, 25_000);\n"
         "            return;\n"
         "        }\n"
         "        mInstallerMissing = !mUpdates.install(this);\n        render();\n    }\n"),
        ("        if (mInstallerMissing) {\n",
         "        if (mMaxInstalling) { // MAXTUBE(one-tap update)\n"
         "            show(getString(R.string.maxtube_update_installing), getString(R.string.mobile_update_app_version, newVersion),\n"
         "                    getString(R.string.maxtube_update_installing_body), null);\n"
         "            showProgress(true, 0);\n"
         "            setButtons(0, null, 0, null);\n"
         "            return;\n"
         "        }\n\n"
         "        if (mInstallerMissing) {\n"),
    ]
    for old_u, new_u in u_edits:
        if u.count(old_u) != 1:
            warn("one-tap update: MobileUpdateActivity changed; Install opens the phone's installer as before")
            u = None
            break
        u = u.replace(old_u, new_u)
    if u:
        wr(ua, u)
    wr(au, a)
    wr(wk, w)
    wr(man, m)
    wr(upd / "MaxTubeAutoInstall.java", AUTO_SRC.read_text(encoding="utf-8"))
    for d, ch, title, text, inst, inst_body, done, done_text in (
            ("values", "Automatic updates", "MaxTube update ready", "Tap to finish installing the new version",
             "Installing the update…", "Just a moment. MaxTube closes when the new version is in place.",
             "MaxTube updated", "Tap to open the new version"),
            ("values-bn", "স্বয়ংক্রিয় আপডেট", "MaxTube-এর আপডেট প্রস্তুত", "নতুন ভার্সন ইনস্টল শেষ করতে চাপ দিন",
             "আপডেট ইনস্টল হচ্ছে…", "অনুগ্রহ করে একটু অপেক্ষা করুন। নতুন ভার্সন বসে গেলে MaxTube বন্ধ হয়ে যাবে।",
             "MaxTube আপডেট হয়েছে", "নতুন ভার্সন খুলতে চাপ দিন")):
        path = root / "mobile/src/stmobile/res" / d / "maxtube_update.xml"
        path.parent.mkdir(parents=True, exist_ok=True)
        wr(path, '<?xml version="1.0" encoding="utf-8"?>\n<resources>\n'
                 f'    <string name="maxtube_auto_update_channel">{ch}</string>\n'
                 f'    <string name="maxtube_auto_update_title">{title}</string>\n'
                 f'    <string name="maxtube_auto_update_text">{text}</string>\n'
                 f'    <string name="maxtube_update_installing">{inst}</string>\n'
                 f'    <string name="maxtube_update_installing_body">{inst_body}</string>\n'
                 f'    <string name="maxtube_updated_title">{done}</string>\n'
                 f'    <string name="maxtube_updated_text">{done_text}</string>\n</resources>\n')


def patch_you_support(root):
    """You page: no "Support MaxTube" pill at the bottom (owner 2026-12-10)."""
    path = root / "mobile/src/stmobile/java/com/newtube/mobile/ui/browse/MobileBrowseActivity.java"
    old = "        mYouRows.addView(support, params);\n"
    if not path.is_file() or rd(path).count(old) != 1 or "R.string.mobile_you_support" not in rd(path):
        warn("You page: Support pill not found; it stays")
        return
    wr(path, rd(path).replace(old, "        // MAXTUBE: no Support pill on the You page (owner 2026-12-10)\n"))


HOME_TABS_METHODS = """
    // MAXTUBE(home tabs, owner 2026-12-11): the top row like the official app - Home, Subs, Music, Live, More - on its
    // own strip, so it also stays over Subscriptions (whose channel avatars keep using mStrip under it).
    private static final int[] MAXTUBE_MAIN_TABS = {MediaGroup.TYPE_MUSIC, MediaGroup.TYPE_LIVE};
    private static final int[] MAXTUBE_MORE_TABS = {MediaGroup.TYPE_GAMING, MediaGroup.TYPE_NEWS, MediaGroup.TYPE_SPORTS};
    private static final long MAXTUBE_MORE_ID = 3_000_000;
    // MAXTUBE(official tabs, owner 2026-12-11): "+" before Home and Podcasts after Live, as the official row.
    private static final long MAXTUBE_PLUS_ID = 3_000_001;
    private static final long MAXTUBE_PODCASTS_ID = 3_000_002;

    private List<FeedStrip.Item> maxtubeHomeTabs() {
        List<FeedStrip.Item> tabs = new ArrayList<>();
        tabs.add(new FeedStrip.Item(MAXTUBE_PLUS_ID, "+", null, null));
        tabs.add(new FeedStrip.Item(MediaGroup.TYPE_HOME, "Home", null, null));
        if (findKnownSection(MediaGroup.TYPE_SUBSCRIPTIONS) != null) {
            tabs.add(new FeedStrip.Item(MediaGroup.TYPE_SUBSCRIPTIONS, "Subs", null, null));
        }
        for (int id : MAXTUBE_MAIN_TABS) {
            if (id == MediaGroup.TYPE_MUSIC && com.newtube.mobile.PhoneOnlyPrefs.hidesMusic(this)) {
                continue;
            }
            BrowseSection section = findKnownSection(id);
            if (section != null) {
                tabs.add(new FeedStrip.Item(id, section.getTitle(), null, null));
            }
        }
        tabs.add(new FeedStrip.Item(MAXTUBE_PODCASTS_ID, "Podcasts", null, null));
        boolean more = false;
        for (int id : MAXTUBE_MORE_TABS) {
            BrowseSection section = findKnownSection(id);
            if (section == null) {
                continue;
            }
            more = true;
            if (id == mCurrentSectionId) { // the topic picked from More shows as a tab while it is open
                tabs.add(new FeedStrip.Item(id, section.getTitle(), null, null));
            }
        }
        if (more) {
            tabs.add(new FeedStrip.Item(MAXTUBE_MORE_ID, "More", null, null));
        }
        return tabs;
    }

    private void syncTabs() {
        if (mTabs == null || mStrip == null) {
            return;
        }
        if (mStrip.mode() == FeedStrip.MODE_CHIPS) {
            mTabs.show(FeedStrip.MODE_CHIPS, mStrip.list(), mStrip.selected());
        } else if (mCurrentSectionId == MediaGroup.TYPE_SUBSCRIPTIONS
                && com.newtube.mobile.ui.common.HomeBar.chipsShown(this)) {
            mTabs.show(FeedStrip.MODE_CHIPS, maxtubeHomeTabs(), MediaGroup.TYPE_SUBSCRIPTIONS);
        } else {
            mTabs.show(FeedStrip.MODE_NONE, null, 0);
        }
    }

    private void onTabPicked(FeedStrip.Item item) {
        if (item.id == MAXTUBE_MORE_ID) {
            showMoreTabs();
            return;
        }
        if (item.id == MAXTUBE_PLUS_ID || item.id == MAXTUBE_PODCASTS_ID) { // they open Search; the pick stays
            mTabs.select(mTabs.selected());
            SearchPresenter.instance(this).startSearch(item.id == MAXTUBE_PODCASTS_ID ? "podcast" : null);
            return;
        }
        if (mStrip.mode() != FeedStrip.MODE_CHIPS) { // over Subscriptions: a tab opens its section
            if (item.id == mCurrentSectionId) {
                return;
            }
            mSectionFromYou = false;
            onSectionChosen((int) item.id);
            return;
        }
        onStripPicked(item);
        if (mStrip.mode() == FeedStrip.MODE_CHIPS) {
            mTabs.select(mStrip.selected());
        }
    }

    private void showMoreTabs() {
        View anchor = mChipBar == mChipBarTrack ? mChipTrack : mChipRow;
        android.widget.PopupMenu menu = new android.widget.PopupMenu(this, anchor, android.view.Gravity.END);
        for (int id : MAXTUBE_MORE_TABS) {
            BrowseSection section = findKnownSection(id);
            if (section != null) {
                menu.getMenu().add(0, id, 0, section.getTitle());
            }
        }
        menu.setOnMenuItemClickListener(mi -> {
            mSectionFromYou = false;
            onSectionChosen(mi.getItemId());
            return true;
        });
        menu.setOnDismissListener(m -> mTabs.select(mTabs.selected())); // the pill back off More
        menu.show();
    }

    /** Which strip the current section shows: chips on Home and its topics, avatars on Subscriptions. */
"""


def patch_home_tabs(root):
    """Home's top row like the official YouTube app (owner 2026-12-11): Home, Subs, Music, Live, More (Gaming, News,
    Sports) - no chips with the names of channels the account watched - and the row stays over Subscriptions, with
    the channel avatars under it."""
    base = root / "mobile/src/stmobile/java/com/newtube/mobile/ui/browse"
    path, strip = base / "MobileBrowseActivity.java", base / "FeedStrip.java"
    if not (path.is_file() and strip.is_file()):
        warn("home tabs: MobileBrowseActivity/FeedStrip not found; Home chips unchanged")
        return
    t, f = rd(path), rd(strip)
    nl = "\r\n" if "\r\n" in t else "\n"
    fnl = "\r\n" if "\r\n" in f else "\n"
    loop_start = "            long selected = mCurrentSectionId;\n            for (int chip : HOME_CHIPS) {\n"
    loop_end = "            mStrip.show(chips.size() > 1 && com.newtube.mobile.ui.common.HomeBar.chipsShown(this)"
    edits = [
        ("    private FeedStrip mStrip;\n",
         "    private FeedStrip mStrip;\n    private FeedStrip mTabs; // MAXTUBE(home tabs)\n"),
        ("        mChipRow.setAdapter(mStrip.items());\n",
         "        mTabs = new FeedStrip(this::onTabPicked, findViewById(R.id.mobile_blur_target)); // MAXTUBE(home tabs)\n"
         "        mChipRow.setAdapter(mTabs.items());\n"),
        ("        mStrip.setTrack(mChipTrack);\n", "        mTabs.setTrack(mChipTrack); // MAXTUBE(home tabs)\n"),
        ("        boolean active = mStrip.mode() == FeedStrip.MODE_CHIPS && !mYouShowing;\n",
         "        syncTabs(); // MAXTUBE(home tabs)\n        boolean active = mTabs.mode() == FeedStrip.MODE_CHIPS && !mYouShowing;\n"),
        ("    private void loadHomeChips() {\n        if (mHomeChips == null) {\n",
         "    private void loadHomeChips() {\n"
         "        mHomeChips = new ArrayList<>(); // MAXTUBE: no chips with channel names on Home (official look)\n"
         "        if (mHomeChips.isEmpty()) {\n            return;\n        }\n"
         "        if (mHomeChips == null) {\n"),
        ("    /** Which strip the current section shows: chips on Home and its topics, avatars on Subscriptions. */\n",
         HOME_TABS_METHODS.lstrip("\n")),
    ]
    edits = [(o.replace("\n", nl), n.replace("\n", nl)) for o, n in edits]
    ls, le = loop_start.replace("\n", nl), loop_end
    bad = [o[:60] for o, _ in edits if t.count(o) != 1]
    if bad or t.count(ls) != 1 or t.count(le) != 1 or t.index(ls) > t.index(le):
        warn("home tabs: MeeTube's Home chip code changed; Home chips unchanged")
        return
    f_old = "    int mode() {\n".replace("\n", fnl)
    if f.count(f_old) != 1 or "mItems.mList" not in f:
        warn("home tabs: FeedStrip changed; Home chips unchanged")
        return
    for o, n in edits:
        t = t.replace(o, n)
    i, j = t.index(ls), t.index(le)
    t = t[:i] + ("            long selected = mCurrentSectionId;" + nl
                 + "            chips.addAll(maxtubeHomeTabs()); // MAXTUBE(home tabs)" + nl) + t[j:]
    f = f.replace(f_old, ("    /** MAXTUBE(home tabs): the items shown now; the top row mirrors Home's chips. */\n"
                          "    List<Item> list() {\n        return new ArrayList<>(mItems.mList);\n    }\n\n"
                          "    int mode() {\n").replace("\n", fnl))
    wr(path, t)
    wr(strip, f)


def patch_theme(root):
    path = root / "mobile/src/stmobile/java/com/newtube/mobile/ui/common/ThemeMode.java"
    old = ("        if (!prefs.contains(KEY_MODE)) {\n"
           "            int initial = DARK; // MEETUBE: the floating-glass design is dark-first\n")
    # the "done once" mark lives in MaxTube's own file: a settings file import rewrites newtube_theme
    new = ("        android.content.SharedPreferences maxtube = app.getSharedPreferences(\"maxtube_flags\", Context.MODE_PRIVATE);\n"
           "        if (!prefs.contains(KEY_MODE) || !maxtube.getBoolean(\"theme_v1\", prefs.getBoolean(\"maxtube_theme_v1\", false))) {\n"
           "            // MAXTUBE: follow the phone's light/dark setting by default (once, also for earlier MaxTube installs)\n"
           "            maxtube.edit().putBoolean(\"theme_v1\", true).apply();\n"
           "            int initial = SYSTEM;\n")
    if not path.is_file() or old not in rd(path):
        warn("theme default: MeeTube's code changed, kept MeeTube's default")
        return
    wr(path, rd(path).replace(old, new))


BUFFER_METHOD = '''
    /**
     * MAXTUBE(no jump back, owner 2026-12-13): MaxTube used to set the 2-minute (HIGHEST) buffer by default. Its
     * byte budget is half the app's memory, so long / high-quality videos ran out of memory, the player restarted
     * and the video jumped a few seconds back. Back to MeeTube's own default (HIGH, 75 s) once, unless the user
     * picked a buffer in Settings.
     */
    private void maxTubeBufferOnce() {
        SharedPreferences prefs = mContext.getSharedPreferences(PLAYER_PREFS_NAME, Context.MODE_PRIVATE);
        // the "done once" mark lives in MaxTube's own file: a settings file import rewrites the player's
        SharedPreferences maxtube = mContext.getSharedPreferences("maxtube_flags", Context.MODE_PRIVATE);
        if (maxtube.getBoolean("buffer_v2", false)) {
            return;
        }
        PlayerData playerData = PlayerData.instance(mContext);
        if (!prefs.getBoolean(PlayerData.KEY_BUFFER_USER_CHOSEN, false)
                && playerData.getVideoBufferType() == PlayerData.BUFFER_HIGHEST) {
            playerData.setVideoBufferType(PlayerData.BUFFER_HIGH);
            playerData.persistNow();
        }
        com.liskovsoft.smartyoutubetv2.common.utils.Utils.post(
                () -> maxtube.edit().putBoolean("buffer_v1", true).putBoolean("buffer_v2", true).apply());
    }
'''


def patch_buffer(root):
    path = root / "mobile/src/stmobile/java/com/newtube/mobile/player/Media3PlayerInitializer.java"
    anchor = "        alignBufferDefaultOnce();\n    }\n"
    if not path.is_file():
        warn("buffer default: player file moved, kept MeeTube's default")
        return
    t = rd(path)
    needed = ["PLAYER_PREFS_NAME", "KEY_BUFFER_USER_CHOSEN", "BUFFER_HIGHEST", "BUFFER_HIGH", "persistNow", "getVideoBufferType"]
    player_data = next(iter(root.glob("**/prefs/PlayerData.java")), None)
    pd = rd(player_data) if player_data else ""
    if t.count(anchor) != 1 or "PLAYER_PREFS_NAME" not in t or not all(n in pd + t for n in needed[1:]):
        warn("buffer default: MeeTube's code changed, kept MeeTube's default")
        return
    t = t.replace(anchor, "        alignBufferDefaultOnce();\n        maxTubeBufferOnce();\n    }\n" + BUFFER_METHOD, 1)
    wr(path, t)


def patch_exact_recovery(root):
    """Owner 2026-12-13 ("short/video কিছুক্ষণ চলার পর আবার পিছনে চলে যায়"): MeeTube resumes EXACTLY after a source
    error's reload, but after any other error (decoder, out of memory) the engine restarts, the controller is new and
    the resume snaps to the keyframe before the spot: the video jumps 2-6 s back. Every error now marks the exact
    resume, and the mark lives across the engine restart."""
    path = root / "mobile/src/stmobile/java/com/newtube/mobile/player/Media3PlayerController.java"
    if not path.is_file():
        warn("exact recovery: player file moved, kept MeeTube's resume")
        return
    t = rd(path)
    field = "    private String mRecoveryResumeVideoId;\n"
    call = ("        // The legacy TYPE_* int values match media3's, so the shared error-fixer logic holds.\n"
            "        mEventListener.onEngineError(type, rendererIndex, nested);\n")
    if t.count(field) != 1 or t.count(call) != 1 or "private void noteRecoveryResume()" not in t:
        warn("exact recovery: MeeTube's player changed, kept MeeTube's resume")
        return
    t = t.replace(field, "    private static String mRecoveryResumeVideoId; // MAXTUBE(no jump back): survives the engine restart\n", 1)
    t = t.replace(call, "        noteRecoveryResume(); // MAXTUBE(no jump back): every error's reload resumes where the picture stopped\n" + call, 1)
    wr(path, t)


def patch_update_check(root):
    """The app looks for a new MaxTube every 10 minutes (on start / back on Home) instead of every hour."""
    path = root / "mobile/src/stmobile/java/com/newtube/mobile/update/AppUpdates.java"
    old = "private static final long AUTO_CHECK_MS = 60 * 60 * 1_000L;"
    if not path.is_file() or rd(path).count(old) != 1:
        warn("update check: MeeTube's code changed, kept MeeTube's interval")
        return
    wr(path, rd(path).replace(old, "private static final long AUTO_CHECK_MS = 10 * 60 * 1_000L; // MAXTUBE: every 10 min", 1))


REMOTE_SRC = pathlib.Path(__file__).resolve().parent / "app" / "MaxTubeRemote.java"


def patch_remote(root, panel):
    """MaxTube admin panel link: copy MaxTubeRemote.java in and start it from the Application."""
    if not panel:
        critical("no --panel given: admin panel link left out")
        return
    must(re.fullmatch(r"https://[a-z0-9.-]+(/[A-Za-z0-9._/-]*)?", panel) is not None, "bad --panel URL")
    app = root / "mobile/src/stmobile/java/com/newtube/mobile/MobileMainApplication.java"
    if not app.is_file():
        critical("admin panel: MobileMainApplication.java moved, panel link left out")
        return
    t = rd(app)
    call = "com.maxtube.remote.MaxTubeRemote.init(this); // MAXTUBE: admin panel link\n"
    m = re.search(r"^([ \t]*)ThemeMode\.init\(this,[^\n]*\n", t, re.M)
    if m is None:
        m = re.search(r"^([ \t]*)super\.onCreate\(\);[^\n]*\n", t, re.M)
    if m is None:
        critical("admin panel: no place to start it in MobileMainApplication, panel link left out")
        return
    wr(app, t[:m.end()] + m.group(1) + call + t[m.end():])
    dest = root / "mobile/src/stmobile/java/com/maxtube/remote/MaxTubeRemote.java"
    dest.parent.mkdir(parents=True, exist_ok=True)
    wr(dest, rd(REMOTE_SRC).replace("@@MAXTUBE_PANEL@@", panel.rstrip("/")))


LICENSE_SRC = pathlib.Path(__file__).resolve().parent / "app" / "MaxTubeLicense.java"


def license_source(panel, signin, free, tv):
    return (LICENSE_SRC.read_text(encoding="utf-8").replace("@@MAXTUBE_PANEL@@", panel.rstrip("/"))
            .replace("@@SIGNIN@@", signin).replace("@@FREE@@", ",".join(free)).replace("@@TV@@", "true" if tv else "false"))


LICENSE_ACTIVITY = ('        <!-- MAXTUBE(access codes): the code / Buy Now screen -->\n'
                    '        <activity android:name="com.maxtube.remote.MaxTubeLicense$Gate" android:exported="false"\n'
                    '            android:theme="@android:style/Theme.Material.NoActionBar"\n'
                    '            android:configChanges="orientation|screenSize|screenLayout|smallestScreenSize|keyboardHidden|keyboard|uiMode"\n'
                    '            android:windowSoftInputMode="adjustResize" />\n')


def patch_license(root, panel):
    """Access codes (owner 2026-12-10): MaxTube runs only for a Google account with time left (MaxTubeLicense)."""
    if not panel:
        critical("no --panel given: access codes left out")
        return
    app = root / "mobile/src/stmobile/java/com/newtube/mobile/MobileMainApplication.java"
    man = root / "mobile/src/stmobile/AndroidManifest.xml"
    signin = root / "mobile/src/stmobile/java/com/newtube/mobile/ui/signin/MobileSignInActivity.java"
    t = rd(app) if app.is_file() else ""
    anchor = "com.maxtube.remote.MaxTubeRemote.init(this); // MAXTUBE: admin panel link\n"
    if t.count(anchor) != 1 or not man.is_file() or rd(man).count("    </application>") != 1 or not signin.is_file():
        critical("access codes: MeeTube's app start, manifest or sign-in moved; access codes left out")
        return
    m = re.search(r"^([ \t]*)" + re.escape(anchor), t, re.M)
    wr(app, t[:m.end()] + m.group(1) + "com.maxtube.remote.MaxTubeLicense.init(this); // MAXTUBE: access codes\n" + t[m.end():])
    wr(man, rd(man).replace("    </application>", LICENSE_ACTIVITY + "    </application>"))
    dest = root / "mobile/src/stmobile/java/com/maxtube/remote/MaxTubeLicense.java"
    wr(dest, license_source(panel, "com.newtube.mobile.ui.signin.MobileSignInActivity",
                            ["com.newtube.mobile.ui.signin.", "com.newtube.mobile.ui.update.", "com.maxtube."], False))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("root")
    ap.add_argument("--rev", type=int, default=0)
    ap.add_argument("--repo", required=True)
    ap.add_argument("--panel", default="")
    ap.add_argument("--github-output")
    ap.add_argument("--strict", action="store_true",
                    help="stop on a warning about a change MaxTube cannot ship without (access codes, admin panel, name); "
                         "any other change that no longer fits keeps MeeTube's behaviour for that part and is listed")
    ap.add_argument("--safe", action="store_true",
                    help="only the changes MaxTube needs (name, updates, sign-in, access codes, admin panel); used when the "
                         "full build does not compile, so a MeeTube fix still reaches the phones")
    a = ap.parse_args()
    must(0 <= a.rev <= 99, "rev must be 0..99")
    root = pathlib.Path(a.root)
    upstream, code, name = patch_gradle(root, a.rev)
    patch_update_urls(root, a.repo)
    n = rebrand_strings(root)
    patch_music_code(root)
    patch_source_link(root, a.repo)
    patch_tv_install(root, a.repo)
    patch_signin(root)
    patch_auto_install(root)
    patch_update_check(root)
    if not a.safe:
        patch_about(root)
        patch_you_support(root)
        patch_home_tabs(root)
        channel_tabs.apply(root, rd, wr, warn)
        personal_feed.apply(root, rd, wr, warn)
        phone_feed.PANEL = a.panel
        phone_feed.apply(root, rd, wr, warn)
        phone_look.apply(root, rd, wr, warn)
        patch_theme(root)
        patch_buffer(root)
    patch_exact_recovery(root)
    patch_remote(root, a.panel)
    patch_license(root, a.panel)
    print(f"MaxTube {name}: versionCode {code} (MeeTube {upstream}, rev {a.rev}), {n} names changed, "
          f"{len(warnings)} warnings ({len(criticals)} critical){' - SAFE build' if a.safe else ''}")
    if criticals and a.strict:
        for w in criticals:
            print("::error::" + w)
        sys.exit("MAXTUBE PATCH STOPPED: a change MaxTube cannot ship without no longer fits MeeTube's new code - "
                 "nothing is published, phones keep the current MaxTube until maxtube_patch.py is updated")
    if a.github_output:
        with open(a.github_output, "a") as f:
            f.write(f"code={code}\nname={name}\nupstream_code={upstream}\n")
            f.write("skipped=" + " | ".join(w.replace("\n", " ") for w in warnings)[:3000] + "\n")


if __name__ == "__main__":
    main()
