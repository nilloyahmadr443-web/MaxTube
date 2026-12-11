"""MaxTube: Home, Music and Live from the YouTube phone app's own feed (owner 2026-12-11).

"TV-র জায়গায় ফোনের YouTube use করো, algorithm একদম YouTube-এর মতো": signed in on the web (MaxTube's Gmail sign-in
already does it), Home / Music / Live ask youtube.com exactly what the YouTube phone app asks for this account
(app/MaxtubeWeb.kt, MaxTube's own code, copied in). Each tab falls back to the earlier MaxTube/MeeTube feed when the
web sign-in is missing or anything fails. Scrolling to the end loads YouTube's next page.

Separate from personal_feed.py on purpose: if one no longer fits MeeTube's code, the other still applies.
"""
import pathlib

BS2 = "MediaServiceCore/youtubeapi/src/main/java/com/liskovsoft/youtubeapi/browse/v2/BrowseService2.kt"
YCS = "MediaServiceCore/youtubeapi/src/main/java/com/liskovsoft/youtubeapi/service/YouTubeContentService.java"
DEST = "MediaServiceCore/youtubeapi/src/main/java/com/maxtube/web/MaxtubeWeb.kt"
SRC = pathlib.Path(__file__).resolve().parent / "app" / "MaxtubeWeb.kt"

HOME_OLD = "        AnonymousHome.watchAccountChanges()\n"
HOME_NEW = HOME_OLD + ("        // MAXTUBE(phone YouTube feed): the account's Home exactly as the YouTube phone app shows it\n"
                       "        com.maxtube.web.MaxtubeWeb.home(MediaGroup.TYPE_HOME)?.let { return Pair(listOf(it), null) }\n")
MUSIC_OLD = "    fun getMusic(): Pair<List<MediaGroup?>?, String?>? {\n"
MUSIC_NEW = MUSIC_OLD + ("        // MAXTUBE(phone YouTube feed): the Music chip of the account's YouTube Home\n"
                         "        com.maxtube.web.MaxtubeWeb.music(MediaGroup.TYPE_MUSIC)?.let { return Pair(listOf(it), null) }\n")
LIVE_OLD = "    fun getLive(): Pair<List<MediaGroup?>?, String?>? {\n"
LIVE_NEW = LIVE_OLD + ("        // MAXTUBE(phone YouTube feed): the Live chip of the account's YouTube Home\n"
                       "        com.maxtube.web.MaxtubeWeb.live(MediaGroup.TYPE_LIVE)?.let { return Pair(listOf(it), null) }\n")
MORE_OLD = '        Log.d(TAG, "Continue group " + mediaGroup.getTitle() + "...");\n'
MORE_NEW = MORE_OLD + ("        if (mediaGroup instanceof com.maxtube.web.MaxtubeWebRow) { // MAXTUBE(phone YouTube feed): next page\n"
                       "            return com.maxtube.web.MaxtubeWeb.more(mediaGroup);\n"
                       "        }\n")


def apply(root, rd, wr, warn):
    bs, ycs = root / BS2, root / YCS
    if not (bs.is_file() and ycs.is_file() and (root / "MediaServiceCore/youtubeapi/src/main/java/com/liskovsoft/youtubeapi/web/WebSession.kt").is_file()):
        warn("phone feed: MeeTube's feed or web sign-in files moved; Home/Music/Live keep the earlier feed")
        return
    t, y = rd(bs), rd(ycs)
    nl, ynl = ("\r\n" if "\r\n" in t else "\n"), ("\r\n" if "\r\n" in y else "\n")
    edits = [(o.replace("\n", nl), n.replace("\n", nl)) for o, n in
             [(HOME_OLD, HOME_NEW), (MUSIC_OLD, MUSIC_NEW), (LIVE_OLD, LIVE_NEW)]]
    more = (MORE_OLD.replace("\n", ynl), MORE_NEW.replace("\n", ynl))
    bad = [o.strip()[:50] for o, _ in edits if t.count(o) != 1] + ([more[0].strip()[:50]] if y.count(more[0]) != 1 else [])
    if bad:
        warn("phone feed: MeeTube's code changed (" + "; ".join(bad) + "); Home/Music/Live keep the earlier feed")
        return
    for o, n in edits:
        t = t.replace(o, n)
    wr(bs, t)
    wr(ycs, y.replace(*more))
    dest = root / DEST
    dest.parent.mkdir(parents=True, exist_ok=True)
    wr(dest, rd(SRC))
    print("phone feed: Home, Music and Live from the YouTube phone app's feed for the signed-in account")
