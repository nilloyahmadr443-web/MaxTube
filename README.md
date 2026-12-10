# MaxTube

MaxTube is [MeeTube](https://github.com/yashoncode/meetube) with its own name. Everything else is
MeeTube's work, unchanged. All credit goes to MeeTube's developer and contributors.

## How it updates

`.github/workflows/build.yml` runs every 10 minutes. When MeeTube publishes a new release it:

1. downloads that release's source,
2. runs `maxtube_patch.py` (name MeeTube → MaxTube, its music side MeeTune → MaxMusic, package `com.maxtube.app`, MaxTube's own update file),
3. builds and signs the app with MaxTube's key, and
4. publishes a release here with one `MaxTube.apk` (works on every phone) and `maxtube.json` (`make_manifest.py`).

Download page (Bangla): https://maxtube.nilloyahmadr443.workers.dev (`site/`, Cloudflare Worker `maxtube`).
Direct link that always gives the newest version: https://github.com/nilloyahmadr443-web/MaxTube/releases/latest/download/MaxTube.apk

Installed MaxTube apps read `maxtube.json` from the latest release and offer the update
(Settings → About → Check for updates).

## MaxTube TV

The same workflow (job `tv`) watches [MeeTube TV](https://github.com/yashoncode/meetube-tv) (tags `tv-vX.Y.Z`).
For a new one it runs `maxtube_tv.py patch` (name MeeTube TV → MaxTube TV, package `com.maxtube.tv`),
builds and signs with the same key, publishes release `tv-vX.Y.Z-mN` (never marked "latest", so phones keep
getting `MaxTube.apk`) with `MaxTubeTV_<version>_{armeabi-v7a,arm64-v8a,universal}.apk`, and commits
`maxtube_tv.json` (the TVs' update file) to `main`. MaxTube's Settings → About → "Install on my TV" installs
the newest of these releases over Wi-Fi; the download page links it at `/MaxTube-TV.apk`.

## Access codes (MaxTube Premium)

When the owner switches it on (admin panel → সাবস্ক্রিপশন), MaxTube and MaxTube TV run only for a Google account
with time left:

- The customer buys a code on maxottify.com (Buy Now in the app opens the link set in the panel). Codes are
  made in the panel (1 / 4 / 6 / 8 / 12 months or any number of days) and put into that product's stock.
- In the app: sign in with Google, enter the code once. Its days are added to that Gmail, so every phone and TV
  signed in with it works until the date; no code or Buy screen shows meanwhile. When the time is over the code
  screen comes back.
- The owner can also give or stop access for a Gmail, see used / unused codes and every account's date.
- While the switch is off (the default), or before a phone ever reached the panel, the app runs as before.
- Code: `app/MaxTubeLicense.java` (screen + check), `panel/src/license.js` (server).

## License

GPL-3.0, like MeeTube (see `LICENSE`). The full source of every MaxTube release is MeeTube's source at
the tag named in the release plus `maxtube_patch.py` from this repository.

## Admin panel

`panel/` is a Cloudflare Worker + D1 (`maxtube-admin`). Installed apps say "hello" to it
(`app/MaxTubeRemote.java`, added by `maxtube_patch.py --panel`) with an anonymous random install id,
app version, Android version, phone model and language; it answers with the owner's settings:
quick settings (theme, liquid glass, launch animation, video buffer) and optionally a full settings file
(the app's own Settings → Backup → "Save settings to a file" format). Each can be a default for new
installs or pushed once to every phone. No account, history or anything watched is ever sent.
