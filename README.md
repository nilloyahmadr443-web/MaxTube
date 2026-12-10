# MaxTube

MaxTube is [MeeTube](https://github.com/yashoncode/meetube) with its own name. Everything else is
MeeTube's work, unchanged. All credit goes to MeeTube's developer and contributors.

## How it updates

`.github/workflows/build.yml` runs every 2 hours. When MeeTube publishes a new release it:

1. downloads that release's source,
2. runs `maxtube_patch.py` (name MeeTube → MaxTube, its music side MeeTune → MaxMusic, package `com.maxtube.app`, MaxTube's own update file),
3. builds and signs the app with MaxTube's key, and
4. publishes a release here with one `MaxTube.apk` (works on every phone) and `maxtube.json` (`make_manifest.py`).

Download page (Bangla): https://maxtube.nilloyahmadr443.workers.dev (`site/`, Cloudflare Worker `maxtube`).
Direct link that always gives the newest version: https://github.com/nilloyahmadr443-web/MaxTube/releases/latest/download/MaxTube.apk

Installed MaxTube apps read `maxtube.json` from the latest release and offer the update
(Settings → About → Check for updates).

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
