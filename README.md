# MaxTube

MaxTube is [MeeTube](https://github.com/yashoncode/meetube) with its own name. Everything else is
MeeTube's work, unchanged. All credit goes to MeeTube's developer and contributors.

## How it updates

`.github/workflows/build.yml` runs every 2 hours. When MeeTube publishes a new release it:

1. downloads that release's source,
2. runs `maxtube_patch.py` (name MeeTube → MaxTube, package `com.maxtube.app`, MaxTube's own update file),
3. builds and signs the APKs with MaxTube's key, and
4. publishes a release here with the APKs and `maxtube.json` (`make_manifest.py`).

Installed MaxTube apps read `maxtube.json` from the latest release and offer the update
(Settings → About → Check for updates).

## License

GPL-3.0, like MeeTube (see `LICENSE`). The full source of every MaxTube release is MeeTube's source at
the tag named in the release plus `maxtube_patch.py` from this repository.
