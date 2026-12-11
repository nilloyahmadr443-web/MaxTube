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
PANEL = ""  # set by maxtube_patch.py (--panel): where the speed report goes
# MaxTube's Gmail sign-in runs in the phone's browser and makes no web sign-in: Home asks for it once (again after a day)
MBA = "mobile/src/stmobile/java/com/newtube/mobile/ui/browse/MobileBrowseActivity.java"
PROMPT_DEST = "mobile/src/stmobile/java/com/maxtube/remote/MaxTubeWebPrompt.java"
PROMPT_SRC = pathlib.Path(__file__).resolve().parent / "app" / "MaxTubeWebPrompt.java"
RESUME_OLD = "    protected void onResume() {\n        super.onResume();\n"
MWS = "mobile/src/stmobile/java/com/newtube/mobile/ui/signin/MobileWebSignInActivity.java"
LOAD_OLD = "web.loadUrl(mWebDone ? mThenUrl : isAdding() ? ADD_URL : SIGN_IN_URL);"
LOAD_NEW = ("web.loadUrl(mWebDone ? mThenUrl : com.maxtube.remote.MaxTubeWebPrompt.withHint(getIntent(), "
            "isAdding() ? ADD_URL : SIGN_IN_URL)); // MAXTUBE: the Gmail picked from the phone's accounts")
MANIFEST = "mobile/src/stmobile/AndroidManifest.xml"
PICK_ACTIVITY = ('        <activity android:name="com.maxtube.remote.MaxTubeWebPrompt$Pick" android:exported="false"\n'
                 '            android:theme="@android:style/Theme.Translucent.NoTitleBar" android:excludeFromRecents="true" />\n')
RESUME_NEW = RESUME_OLD + "        com.maxtube.remote.MaxTubeWebPrompt.maybe(this); // MAXTUBE(phone YouTube feed): ask for the web sign-in\n"

HOME_OLD = "        AnonymousHome.watchAccountChanges()\n"
HOME_NEW = HOME_OLD + ("        // MAXTUBE(phone YouTube feed): the account's Home exactly as the YouTube phone app shows it; once it is\n"
                       "        // shown, Music, Live and the liked songs get ready one after another in the background (fast tabs)\n"
                       "        com.maxtube.web.MaxtubeWeb.home(MediaGroup.TYPE_HOME)?.let {\n"
                       "            com.maxtube.web.MaxtubeWeb.warm(mapOf(\"music\" to { maxtubeLoadMusic() }, \"live\" to { maxtubeLoadLive() },\n"
                       "                \"liked\" to { maxtubeLoadLikedMusic() }))\n"
                       "            return Pair(it, null)\n"
                       "        }\n")
MUSIC_OLD = "    fun getMusic(): Pair<List<MediaGroup?>?, String?>? {\n"
MUSIC_NEW = ("    fun getMusic(): Pair<List<MediaGroup?>?, String?>? =\n"
             "        com.maxtube.web.MaxtubeWeb.take(\"music\") ?: maxtubeLoadMusic() // MAXTUBE: ready while Home loaded\n\n"
             "    private fun maxtubeLoadMusic(): Pair<List<MediaGroup?>?, String?>? {\n") + ("        // MAXTUBE(phone YouTube feed): the Music chip of the account's YouTube Home\n"
                         "        com.maxtube.web.MaxtubeWeb.music(MediaGroup.TYPE_MUSIC)?.let { return Pair(listOf(it), null) }\n")
LIVE_OLD = "    fun getLive(): Pair<List<MediaGroup?>?, String?>? {\n"
LIVE_NEW = ("    fun getLive(): Pair<List<MediaGroup?>?, String?>? =\n"
            "        com.maxtube.web.MaxtubeWeb.take(\"live\") ?: maxtubeLoadLive() // MAXTUBE: ready while Home loaded\n\n"
            "    private fun maxtubeLoadLive(): Pair<List<MediaGroup?>?, String?>? {\n") + ("        // MAXTUBE(phone YouTube feed): the Live chip of the account's YouTube Home\n"
                       "        com.maxtube.web.MaxtubeWeb.live(MediaGroup.TYPE_LIVE)?.let { return Pair(listOf(it), null) }\n")
LIKED_OLD = "    fun getLikedMusic(): MediaGroup? {\n"
LIKED_NEW = ("    fun getLikedMusic(): MediaGroup? =\n"
             "        com.maxtube.web.MaxtubeWeb.take(\"liked\") ?: maxtubeLoadLikedMusic() // MAXTUBE: ready while Home loaded\n\n"
             "    private fun maxtubeLoadLikedMusic(): MediaGroup? {\n")
MORE_OLD = '        Log.d(TAG, "Continue group " + mediaGroup.getTitle() + "...");\n'
MORE_NEW = MORE_OLD + ("        if (mediaGroup instanceof com.maxtube.web.MaxtubeWebRow) { // MAXTUBE(phone YouTube feed): next page\n"
                       "            return com.maxtube.web.MaxtubeWeb.more(mediaGroup);\n"
                       "        }\n")


PLAY = "MediaServiceCore/youtubeapi/src/main/java/com/liskovsoft/youtubeapi/service/YouTubeMediaItemService.java"
PLAY_OLD = """        VideoInfo videoInfo = getVideoInfoService().getVideoInfo(videoId, clickTrackingParams,
                flight != null ? flight::isCanceled : null, role);
"""
PLAY_NEW = """        // MAXTUBE(owner 2026-12-11: "video play load হয় অনেক"): background feed fetches wait while a video opens,
        // and the speed report records how long opening took (time only, no video id)
        boolean maxtubeOpen = role != VideoInfoService.WalkRole.SPECULATIVE;
        if (maxtubeOpen) com.maxtube.web.MaxtubeWeb.playing(videoId);
        long maxtubeT0 = System.currentTimeMillis();
        VideoInfo videoInfo = getVideoInfoService().getVideoInfo(videoId, clickTrackingParams,
                flight != null ? flight::isCanceled : null, role);
        if (maxtubeOpen) com.maxtube.web.MaxtubeWeb.report("play", System.currentTimeMillis() - maxtubeT0,
                videoInfo != null ? 1 : 0, String.valueOf(role));
"""


def apply_play(root, rd, wr, warn):
    f = root / PLAY
    s = rd(f) if f.is_file() else ""
    o, n = PLAY_OLD, PLAY_NEW  # this file mixes line endings: try the lines as they are, then with \r\n
    if s.count(o) != 1:
        o, n = PLAY_OLD.replace("\n", "\r\n"), PLAY_NEW.replace("\n", "\r\n")
    if s.count(o) != 1:
        warn("phone feed: MeeTube's player code changed; the video-open timer is left out")
        return
    wr(f, s.replace(o, n))


ROUND_OLD = "            page = getBrowseService2().getHome();\r\n            sHomeRounds++;"
ROUND_NEW = ("            page = com.maxtube.web.MaxtubeWeb.forShorts(() -> getBrowseService2().getHome()); // MAXTUBE\r\n"
             "            sHomeRounds++;")
MPA = "mobile/src/stmobile/java/com/newtube/mobile/ui/playback/MobilePlaybackActivity.java"
FRAME_OLD = "        public void onRenderedFirstFrame() {\n            if (mScrubbing && mScrubSeekAt >= 0) {"
FRAME_NEW = ("        public void onRenderedFirstFrame() {\n"
             "            com.maxtube.web.MaxtubeWeb.firstFrame(); // MAXTUBE: speed report - tap to picture\n"
             "            if (mScrubbing && mScrubSeekAt >= 0) {")

# Learning like YouTube (owner 2026-12-11: "YouTube video দেখলে যেমন নতুন করে algorithm set হতে থাকে")
VSC = "common/src/main/java/com/liskovsoft/smartyoutubetv2/common/app/models/playback/controllers/VideoStateController.java"
SONGS_OLD = "        if (video == null || mIncognito || (sOwnHistory != null && sOwnHistory.test(video)) || getPlayer() == null"
SONGS_NEW = ("        // MAXTUBE: songs played in MeeTune reach YouTube's history too, so YouTube learns the account's music\n"
             "        if (video == null || mIncognito || getPlayer() == null")
BP = "common/src/main/java/com/liskovsoft/smartyoutubetv2/common/app/presenters/BrowsePresenter.java"
FRESH_OLD = "        Long fetchedMs = mSectionFetchTimeMs.get(section.getId());\n"
FRESH_NEW = (FRESH_OLD + "        // MAXTUBE: a video watched since this feed was fetched -> YouTube has re-ranked it; fetch it again\n"
             "        if (fetchedMs != null && com.maxtube.web.MaxtubeWeb.watchedSince(fetchedMs)) {\n"
             "            return false;\n"
             "        }\n")
HIST_OLD = """        getTrackingService().updateWatchTime(
                formatInfo.getVideoId(), positionSec, Helpers.parseFloat(formatInfo.getLengthSeconds()), formatInfo.getEventId(),
                formatInfo.getVisitorMonitoringData(), formatInfo.getOfParam());
"""
HIST_NEW = """        try { // MAXTUBE: speed report - whether watching reaches the account's history (once per video)
            getTrackingService().updateWatchTime(
                    formatInfo.getVideoId(), positionSec, Helpers.parseFloat(formatInfo.getLengthSeconds()), formatInfo.getEventId(),
                    formatInfo.getVisitorMonitoringData(), formatInfo.getOfParam());
            com.maxtube.web.MaxtubeWeb.history(videoId, true, formatInfo.isAuth());
        } catch (RuntimeException e) {
            com.maxtube.web.MaxtubeWeb.history(videoId, false, formatInfo.isAuth());
            throw e;
        }
"""


def apply_extra(root, rd, wr, warn):
    for path, pairs in ((VSC, [(SONGS_OLD, SONGS_NEW)]), (BP, [(FRESH_OLD, FRESH_NEW)]),
                        (PLAY, [(HIST_OLD, HIST_NEW), (HIST_OLD.replace("\n", "\r\n"), HIST_NEW.replace("\n", "\r\n"))]),
                        (YCS, [(ROUND_OLD, ROUND_NEW), (ROUND_OLD.replace("\r\n", "\n"), ROUND_NEW.replace("\r\n", "\n"))]),
                        (MPA, [(FRAME_OLD, FRAME_NEW), (FRAME_OLD.replace("\n", "\r\n"), FRAME_NEW.replace("\n", "\r\n"))])):
        f = root / path
        s = rd(f) if f.is_file() else ""
        for o, n in pairs:
            if s.count(o) == 1:
                wr(f, s.replace(o, n))
                break
        else:
            warn("phone feed: " + path.rsplit("/", 1)[-1] + " changed; one speed/variety detail left out")


def apply(root, rd, wr, warn):
    bs, ycs = root / BS2, root / YCS
    if not (bs.is_file() and ycs.is_file() and (root / "MediaServiceCore/youtubeapi/src/main/java/com/liskovsoft/youtubeapi/web/WebSession.kt").is_file()):
        warn("phone feed: MeeTube's feed or web sign-in files moved; Home/Music/Live keep the earlier feed")
        return
    t, y = rd(bs), rd(ycs)
    nl, ynl = ("\r\n" if "\r\n" in t else "\n"), ("\r\n" if "\r\n" in y else "\n")
    edits = [(o.replace("\n", nl), n.replace("\n", nl)) for o, n in
             [(HOME_OLD, HOME_NEW), (MUSIC_OLD, MUSIC_NEW), (LIVE_OLD, LIVE_NEW), (LIKED_OLD, LIKED_NEW)]]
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
    src = rd(SRC)
    if PANEL.startswith("https://"):
        src = src.replace("@@MAXTUBE_PANEL@@", PANEL.rstrip("/"))
    wr(dest, src)
    apply_play(root, rd, wr, warn)
    apply_extra(root, rd, wr, warn)
    mba = root / MBA
    m = rd(mba) if mba.is_file() else ""
    mnl = "\r\n" if "\r\n" in m else "\n"
    mws, man = root / MWS, root / MANIFEST
    w = rd(mws) if mws.is_file() else ""
    mf = rd(man) if man.is_file() else ""
    if m.count(RESUME_OLD.replace("\n", mnl)) != 1 or w.count(LOAD_OLD) != 1 or mf.count("    </application>") != 1:
        warn("phone feed: Home's onResume, the web sign-in page or the manifest changed; MaxTube does not ask for the YouTube web sign-in by itself")
    else:
        wr(mba, m.replace(RESUME_OLD.replace("\n", mnl), RESUME_NEW.replace("\n", mnl)))
        wr(mws, w.replace(LOAD_OLD, LOAD_NEW))
        wr(man, mf.replace("    </application>", PICK_ACTIVITY + "    </application>"))
        (root / PROMPT_DEST).parent.mkdir(parents=True, exist_ok=True)
        wr(root / PROMPT_DEST, rd(PROMPT_SRC))
    print("phone feed: Home, Music and Live from the YouTube phone app's feed for the signed-in account")
