package com.maxtube.web

import com.liskovsoft.googlecommon.common.helpers.YouTubeHelper
import com.liskovsoft.mediaserviceinterfaces.data.MediaGroup
import com.liskovsoft.mediaserviceinterfaces.data.MediaItem
import com.liskovsoft.youtubeapi.common.models.impl.mediaitem.BaseMediaItem
import com.liskovsoft.youtubeapi.web.WebSession
import okhttp3.MediaType.Companion.toMediaType
import okhttp3.RequestBody.Companion.toRequestBody
import org.json.JSONArray
import org.json.JSONObject

/**
 * MAXTUBE(phone YouTube feed, owner 2026-12-11): Home, Music and Live exactly as youtube.com / the YouTube phone app
 * shows them to the signed-in Google account - the same request the phone app makes (WEB client, the account's own
 * web sign-in that MaxTube's Gmail sign-in already made), so YouTube's own algorithm picks every video.
 *
 * MaxTube's own code: it reads YouTube's answer itself and only needs MeeTube's web sign-in ([WebSession]) and its
 * item/row types. Every call returns null on any problem and MeeTube's own feed is used instead, so nothing breaks.
 */
object MaxtubeWeb {
    private const val TAG = "MaxTube"
    private const val HOME = "FEwhat_to_watch"
    private const val MIN_ITEMS = 12
    private const val MAX_PAGES = 2

    private val MUSIC = listOf("music", "মিউজিক", "সংগীত", "সঙ্গীত", "গান", "musik", "música", "संगीत")
    private val LIVE = listOf("live", "লাইভ", "সরাসরি", "en vivo", "लाइव")

    private val SKIP = setOf(
        "adSlotRenderer", "promotedVideoRenderer", "compactPromotedVideoRenderer", "promotedSparklesWebRenderer",
        "displayAdRenderer", "inFeedAdLayoutRenderer", "statementBannerRenderer", "brandVideoShelfRenderer",
        "brandVideoSingletonRenderer", "feedFilterChipBarRenderer", "chipCloudRenderer", "chipBarViewModel",
        "playlistRenderer", "radioRenderer",
        "channelRenderer", "postRenderer", "backstagePostThreadRenderer", "searchPyvRenderer"
    )

    // ---- Ready before it is opened (owner 2026-12-11: "section switch করলে অনেক সময় load নেয়") ----
    // While Home loads, Music, Live and the liked songs are fetched in the background once; opening that tab
    // takes the result (or waits for the fetch already running) instead of starting from nothing. One use per
    // fetch and only for a few minutes, so pulling to refresh always asks YouTube again.

    private const val READY_MS = 4 * 60 * 1000L
    private val ready = java.util.concurrent.ConcurrentHashMap<String, Pair<Long, java.util.concurrent.Future<Any?>>>()
    private val pool = java.util.concurrent.Executors.newFixedThreadPool(1) { r ->
        Thread(r, "maxtube-ready").apply { isDaemon = true; priority = Thread.MIN_PRIORITY }
    }

    /** Starts the background fetches (each at most once per [READY_MS]). */
    @JvmStatic
    fun warm(loads: Map<String, () -> Any?>) {
        val now = System.currentTimeMillis()
        for ((key, load) in loads) {
            val old = ready[key]
            if (old != null && now - old.first < READY_MS) continue
            try {
                ready[key] = Pair(now, pool.submit(java.util.concurrent.Callable<Any?> {
                    try { waitForPlayer(); load() } catch (e: Throwable) { null }
                }))
            } catch (e: Throwable) {
                // pool refused: the tab simply loads when opened
            }
        }
    }

    // ---- The video comes first (owner 2026-12-11: "video play load হয় অনেক"): while a video is being opened,
    // the background fetches wait, so the phone's whole connection goes to the video.
    @Volatile
    private var playAt = 0L
    private const val PLAY_QUIET_MS = 6000L

    @Volatile
    private var frameAt = 0L

    /** The video's first picture is on screen: speed report of tap -> picture (once per open). */
    @JvmStatic
    fun firstFrame() {
        val at = playAt
        val now = System.currentTimeMillis()
        if (at == 0L || frameAt == at || now - at > 60_000) return
        frameAt = at
        report("frame", now - at, 1)
    }

    /** A video played (its picture came) after [ms]: the feeds fetched before it are out of date. */
    @JvmStatic
    fun watchedSince(ms: Long): Boolean = frameAt > ms

    private val histDone = java.util.Collections.synchronizedSet(HashSet<String>())

    /** Speed report: did watching reach the account's history (first time per video only). */
    @JvmStatic
    fun history(videoId: String?, ok: Boolean, auth: Boolean) {
        if (videoId != null && histDone.add(videoId)) report("hist", 0, if (ok) 1 else 0, if (auth) "auth" else "anon")
    }

    // ---- New on refresh (owner 2026-12-11: "একি ভিডিও বারবার সামনে আনে"): what Home / Music / Live showed in the
    // last 30 minutes is not shown again by the next load of that feed (YouTube's own first page repeats a lot);
    // pages are read on until enough new ones are there. The Shorts walk's Home loads (forShorts) count nothing.
    private const val SHOWN_MS = 30 * 60 * 1000L
    private val shown = java.util.concurrent.ConcurrentHashMap<String, Long>()
    private val shortsRound = ThreadLocal<Boolean>()

    /** Runs a Home load done only for its Shorts shelf (nothing is marked as shown). */
    @JvmStatic
    fun <T> forShorts(load: () -> T): T {
        shortsRound.set(true)
        try {
            return load()
        } finally {
            shortsRound.remove()
        }
    }

    private fun counting(): Boolean = shortsRound.get() != true

    private fun shownLately(id: String): Boolean = shown[id]?.let { System.currentTimeMillis() - it < SHOWN_MS } == true

    private fun markShown(items: List<MaxtubeWebItem>) {
        if (!counting()) return
        val now = System.currentTimeMillis()
        items.forEach { shown[it.vid] = now }
        if (shown.size > 3000) shown.entries.removeIf { now - it.value > SHOWN_MS }
    }

    /** A video is being opened now. */
    @JvmStatic
    fun playing(videoId: String?) {
        playAt = System.currentTimeMillis()
        if (videoId != null) opened(videoId)
    }

    // ---- Variety (owner 2026-12-11: "এক ভিডিও বার বার সামনে দেয়"). Kept on the phone only (app cache folder):
    // the videos opened in MaxTube (left out of the feeds for a few days; songs only moved down, since songs are
    // played again) and how often a video sat at the top of Home without being opened (moved down after twice).
    private const val DAY = 24 * 60 * 60 * 1000L
    private const val WATCHED_DAYS = 7
    private const val SONG_DAYS = 2
    private const val TOP = 10
    private val memLock = Any()
    private val watched = LinkedHashMap<String, Long>()
    private val shownTop = LinkedHashMap<String, Int>()
    private var memLoaded = false

    private fun memFile(): java.io.File? = System.getProperty("java.io.tmpdir")?.let { java.io.File(it, "maxtube-seen.txt") }

    private fun loadMem() {
        if (memLoaded) return
        memLoaded = true
        try {
            val now = System.currentTimeMillis()
            memFile()?.takeIf { it.isFile }?.readLines()?.forEach { line ->
                val p = line.split(' ')
                if (p.size == 3 && p[0] == "w") p[2].toLongOrNull()?.let { if (now - it < WATCHED_DAYS * DAY) watched[p[1]] = it }
                if (p.size == 3 && p[0] == "s") p[2].toIntOrNull()?.let { shownTop[p[1]] = it }
            }
        } catch (e: Throwable) {
        }
    }

    private fun saveMem() {
        while (watched.size > 800) watched.remove(watched.keys.first())
        while (shownTop.size > 400) shownTop.remove(shownTop.keys.first())
        val text = StringBuilder()
        watched.forEach { (id, at) -> text.append("w ").append(id).append(' ').append(at).append('\n') }
        shownTop.forEach { (id, n) -> text.append("s ").append(id).append(' ').append(n).append('\n') }
        val file = memFile() ?: return
        Thread({
            try {
                val tmp = java.io.File(file.path + ".tmp")
                tmp.writeText(text.toString())
                tmp.renameTo(file)
            } catch (e: Throwable) {
            }
        }, "maxtube-seen").apply { isDaemon = true }.start()
    }

    private fun opened(videoId: String) {
        synchronized(memLock) {
            loadMem()
            watched.remove(videoId)
            watched[videoId] = System.currentTimeMillis()
            shownTop.remove(videoId)
            saveMem()
        }
    }

    /** Leaves out (videos) or moves to the end (songs) what was opened lately. Keeps the list when too little would stay. */
    private fun fresh(items: List<MaxtubeWebItem>, music: Boolean): List<MaxtubeWebItem> = synchronized(memLock) {
        loadMem()
        val now = System.currentTimeMillis()
        val days = if (music) SONG_DAYS else WATCHED_DAYS
        val (old, rest) = items.partition { at -> watched[at.vid]?.let { now - it < days * DAY } == true }
        when {
            old.isEmpty() -> items
            music -> rest + old
            rest.size >= 4 -> rest
            else -> items
        }
    }

    /** Home: what already sat at the top twice without being opened goes further down; counts this top. */
    private fun rotateTop(items: List<MaxtubeWebItem>): List<MaxtubeWebItem> = synchronized(memLock) {
        loadMem()
        val head = items.take(TOP)
        val stale = head.filter { (shownTop[it.vid] ?: 0) >= 2 }.toSet()
        val out = if (stale.isEmpty() || items.size <= TOP) items else {
            val keep = items.filter { it !in stale }
            keep.take(TOP * 2) + stale + keep.drop(TOP * 2)
        }
        out.take(TOP).forEach { shownTop[it.vid] = (shownTop.remove(it.vid) ?: 0) + 1 }
        saveMem()
        out
    }

    /** Waits (at most [PLAY_QUIET_MS] at a time, 20 s in all) while a video is being opened. */
    @JvmStatic
    fun waitForPlayer() {
        val end = System.currentTimeMillis() + 20_000
        while (System.currentTimeMillis() - playAt < PLAY_QUIET_MS && System.currentTimeMillis() < end) {
            try { Thread.sleep(400) } catch (e: InterruptedException) { return }
        }
    }

    /** The background result for [key] when fresh (waits for a fetch still running), else null. Used once. */
    @JvmStatic
    @Suppress("UNCHECKED_CAST")
    fun <T> take(key: String): T? {
        val entry = ready.remove(key)
        if (entry == null || System.currentTimeMillis() - entry.first > READY_MS) {
            report("ready_$key", 0, 0, if (entry == null) "none" else "old")
            return null
        }
        val t0 = System.currentTimeMillis()
        return try {
            (entry.second.get(25, java.util.concurrent.TimeUnit.SECONDS) as T?).also {
                report("ready_$key", System.currentTimeMillis() - t0, if (it == null) 0 else 1, "hit")
            }
        } catch (e: Throwable) {
            report("ready_$key", System.currentTimeMillis() - t0, 0, e.javaClass.simpleName)
            null
        }
    }

    // ---- Speed report (owner 2026-12-11: "অনেক load নেয়"): how long each feed took, how many videos came, whether
    // the web sign-in was there. No account, no video, no personal data: only event name, time, count, short note.
    private const val PANEL = "@@MAXTUBE_PANEL@@"
    private val reports = java.util.concurrent.atomic.AtomicInteger()
    private val install = java.util.UUID.randomUUID().toString().substring(0, 8)

    @JvmStatic
    fun report(ev: String, ms: Long, n: Int, note: String = "") {
        if (!PANEL.startsWith("https://") || reports.incrementAndGet() > 300) return
        val body = JSONObject().put("ev", ev).put("ms", ms).put("n", n).put("note", note).put("run", install).toString()
        Thread({
            try {
                val c = java.net.URL("$PANEL/api/app/diag").openConnection() as java.net.HttpURLConnection
                c.requestMethod = "POST"
                c.connectTimeout = 8000
                c.readTimeout = 8000
                c.doOutput = true
                c.setRequestProperty("content-type", "application/json")
                c.outputStream.use { it.write(body.toByteArray()) }
                c.responseCode
                c.disconnect()
            } catch (e: Throwable) {
            }
        }, "maxtube-report").apply { isDaemon = true }.start()
    }

    // ---- One sign-in (owner 2026-12-11: "একবার sign in, password যাতে না চায়, সবার ফোনে"): YouTube's website
    // feed is asked with the app's own sign-in (the TV token from the Chrome sign-in, no password). The website's
    // own sign-in (cookies) is used only when it is there; the token is dropped for this run when YouTube answers
    // as signed out, and only then does MaxTube ask for the website sign-in.
    @Volatile
    private var token = 0 // 0 not tried yet, 1 YouTube took it, -1 YouTube answered signed out

    private fun cookies(): Boolean = try {
        WebSession.isSignedIn()
    } catch (e: Throwable) {
        false
    }

    private fun tvSignedIn(): Boolean = try {
        com.liskovsoft.googlecommon.common.helpers.RetrofitOkHttpHelper.authHeaders["Authorization"] != null
    } catch (e: Throwable) {
        false
    }

    @JvmStatic
    fun signedIn(): Boolean = cookies() || (token >= 0 && tvSignedIn())

    /** The website sign-in is still needed: no cookies and YouTube did not take the app's own sign-in. */
    @JvmStatic
    fun needsWebSignIn(): Boolean = !cookies() && token < 0

    /** The account's Home, as YouTube's phone app shows it. */
    @JvmStatic
    fun home(type: Int): List<MediaGroup>? {
        val shorts = ArrayList<MaxtubeWebItem>()
        // Asked again soon after (the Shorts walk's fresh mixes, a refresh): one page is enough, more comes on scroll
        val now = System.currentTimeMillis()
        val again = now - lastHome < 5 * 60 * 1000L
        if (again) waitForPlayer()
        if (counting()) lastHome = now
        // the Shorts walk needs only the first page; a load for the screen reads on until enough are new
        val row = load(type, false, shorts, if (counting()) 4 else 1) {
            browse(JSONObject().put("browseId", HOME)).also { first ->
                val found = LinkedHashMap<String, String>()
                chips(first, found)
                if (found.isNotEmpty()) homeChips = Pair(System.currentTimeMillis(), found)
            }
        } ?: return null
        // The account's Shorts shelf of the same Home: shown as Home's Shorts shelf and the start of the Shorts tab
        val seen = HashSet<String>()
        val picks = fresh(shorts.filter { seen.add(it.vid) }, false)
        val home = (row as? MaxtubeWebRow)?.let { r ->
            val items = r.mediaItems.filterIsInstance<MaxtubeWebItem>()
            MaxtubeWebRow(r.type, if (counting()) rotateTop(items) else items, r.nextPageKey, r.music, r.seen)
        } ?: row
        return if (picks.isEmpty()) listOf(home) else listOf(home, MaxtubeWebRow(type, picks, null, false, seen))
    }

    @Volatile
    private var lastHome = 0L

    /** The chips of the last Home (title -> token), so opening Music / Live skips asking for Home again. */
    @Volatile
    private var homeChips: Pair<Long, Map<String, String>>? = null
    private const val CHIPS_MS = 10 * 60 * 1000L

    /** The account's own Music / Live chip of its Home (YouTube shows that chip only when it fits the account). */
    @JvmStatic
    fun music(type: Int): MediaGroup? = chip(type, MUSIC, true)

    @JvmStatic
    fun live(type: Int): MediaGroup? = chip(type, LIVE, false)

    /** The next page of a row made here. */
    @JvmStatic
    fun more(row: MediaGroup?): MediaGroup? {
        val r = row as? MaxtubeWebRow ?: return null
        val token = r.nextPageKey ?: return null
        val t0 = System.currentTimeMillis()
        return try {
            // A page that only repeats what was shown is skipped (up to 3), so scrolling never stops on repeats
            val seen = r.seen
            var next: String? = token
            var items: List<MaxtubeWebItem> = emptyList()
            var got = 0
            var tries = 0
            while (next != null && items.isEmpty() && tries < 3) {
                val page = Page()
                walk(browse(JSONObject().put("continuation", next)), page, r.music)
                got += page.items.size
                items = fresh(page.items.filter { seen.add(it.vid) }, r.music)
                next = page.token
                tries++
            }
            markShown(items)
            report("more${r.type}", System.currentTimeMillis() - t0, items.size, "got$got t$tries next=${next != null}")
            MaxtubeWebRow(r.type, items, next, r.music, seen)
        } catch (e: Throwable) {
            android.util.Log.w(TAG, "web more: ${e.javaClass.simpleName}")
            report("more${r.type}", System.currentTimeMillis() - t0, 0, e.javaClass.simpleName)
            null
        }
    }

    private fun chip(type: Int, names: List<String>, music: Boolean): MediaGroup? {
        if (!signedIn()) {
            report("noweb$type", 0, 0)
            return null
        }
        return try {
            val saved = homeChips?.takeIf { System.currentTimeMillis() - it.first < CHIPS_MS }?.second
            val chips = LinkedHashMap<String, String>()
            if (saved != null) chips.putAll(saved) else chips(browse(JSONObject().put("browseId", HOME)), chips)
            val token = chips.entries.firstOrNull { (title, _) ->
                val t = title.trim().lowercase()
                names.any { t == it || t.startsWith("$it ") }
            }?.value
            if (token == null) {
                android.util.Log.d(TAG, "web chip ${names.first()}: not offered to this account (${chips.size} chips)")
                report("nochip_${names.first()}", 0, chips.size, if (saved != null) "saved" else "fetched")
                return null
            }
            load(type, music) { browse(JSONObject().put("continuation", token)) }
        } catch (e: Throwable) {
            android.util.Log.w(TAG, "web chip ${names.first()}: ${e.javaClass.simpleName}")
            null
        }
    }

    private fun load(type: Int, music: Boolean, shortsOut: MutableList<MaxtubeWebItem>? = null, maxPages: Int = MAX_PAGES,
                     first: () -> JSONObject): MediaGroup? {
        if (!signedIn()) {
            report("noweb$type", 0, 0)
            return null
        }
        val t0 = System.currentTimeMillis()
        return try {
            val page = Page()
            walk(first(), page, music)
            var pages = 1
            while (page.items.distinctBy { it.vid }.count { !shownLately(it.vid) } < MIN_ITEMS && page.token != null
                && pages < maxPages) {
                val token = page.token
                page.token = null
                walk(browse(JSONObject().put("continuation", token)), page, music)
                pages++
            }
            shortsOut?.addAll(page.shorts)
            val seen = HashSet<String>()
            val unique = page.items.filter { seen.add(it.vid) }
            val unseen = if (counting()) unique.filter { !shownLately(it.vid) } else unique
            val items = fresh(if (unseen.size >= 6) unseen else unique, music)
            markShown(items)
            android.util.Log.d(TAG, "web feed type=$type music=$music items=${items.size} pages=$pages more=${page.token != null}")
            report("feed$type", System.currentTimeMillis() - t0, items.size, "p$pages s${page.shorts.size} new${unseen.size}/${unique.size} next=${page.token != null}")
            if (items.isEmpty()) null else MaxtubeWebRow(type, items, page.token, music, seen)
        } catch (e: Throwable) {
            android.util.Log.w(TAG, "web feed type=$type: ${e.javaClass.simpleName}")
            report("feed$type", System.currentTimeMillis() - t0, 0, e.javaClass.simpleName)
            null
        }
    }

    private fun browse(body: JSONObject): JSONObject {
        if (token >= 0 && tvSignedIn()) {
            try {
                return browseWithToken(body)
            } catch (e: Exception) {
                if (token >= 0 || !cookies()) throw e // a network error stays an error; signed out -> cookies
            }
        }
        if (cookies()) return webPost(body)
        throw IllegalStateException("signed out")
    }

    // ---- Refresh never hangs (owner 2026-12-13: "refresh দিলে অনেক সময় লাগে"): the speed report showed feed loads of
    // 21 s and 265 s - the app's HTTP client bounds only the connect for /browse, so a stalled answer could hold the
    // web sign-in's one lock (every feed waits in that line) for minutes. MaxTube's feed calls end after FEED_CALL_S;
    // a failed load falls back to the earlier feed at once.
    private const val FEED_CALL_S = 10L
    private val feedClient: okhttp3.OkHttpClient by lazy {
        com.liskovsoft.googlecommon.common.helpers.RetrofitOkHttpHelper.client.newBuilder()
            .callTimeout(FEED_CALL_S, java.util.concurrent.TimeUnit.SECONDS).build()
    }

    private fun webPost(body: JSONObject): JSONObject {
        val locale = com.liskovsoft.googlecommon.common.locale.LocaleManager.instance()
        val visitor = runCatching { com.liskovsoft.youtubeapi.app.AppService.instance().visitorData }.getOrNull()
        return WebSession.postWithClient(
            endpoint = "browse",
            body = body,
            language = locale.language.orEmpty(),
            country = locale.country,
            visitor = visitor,
            callFactory = feedClient,
            nowSeconds = { System.currentTimeMillis() / 1000 },
        )
    }

    private fun browseWithToken(body: JSONObject): JSONObject {
        val client = JSONObject().put("clientName", "WEB")
            .put("clientVersion", com.liskovsoft.youtubeapi.common.helpers.AppClient.WEB.clientVersion)
        try {
            val locale = com.liskovsoft.googlecommon.common.locale.LocaleManager.instance()
            locale.language?.takeIf { it.isNotEmpty() }?.let { client.put("hl", it) }
            locale.country?.takeIf { Regex("[A-Z]{2}").matches(it) }?.let { client.put("gl", it) }
        } catch (e: Throwable) {
        }
        body.put("context", JSONObject().put("client", client))
        // no Authorization header here: the app's HTTP client adds the signed-in account's own
        val request = okhttp3.Request.Builder().url("https://www.youtube.com/youtubei/v1/browse")
            .post(body.toString().toRequestBody("application/json; charset=utf-8".toMediaType()))
            .header("X-Youtube-Client-Name", "1")
            .header("X-Youtube-Client-Version", com.liskovsoft.youtubeapi.common.helpers.AppClient.WEB.clientVersion)
            .header("Origin", "https://www.youtube.com")
            .build()
        val json = feedClient.newCall(request).execute().use { r ->
            if (!r.isSuccessful) {
                if (r.code == 400 || r.code == 401 || r.code == 403) dropToken("http${r.code}")
                throw java.io.IOException("http ${r.code}")
            }
            JSONObject(r.body?.string() ?: "{}")
        }
        val loggedOut = json.optJSONObject("responseContext")?.optJSONObject("mainAppWebResponseContext")?.optBoolean("loggedOut", true)
        if (loggedOut != false) {
            dropToken("loggedOut")
            throw IllegalStateException("signed out")
        }
        if (token == 0) {
            token = 1
            report("token_ok", 0, 1)
        }
        return json
    }

    private fun dropToken(why: String) {
        if (token == 1) return // took it before: one bad answer is not a verdict
        if (token == 0) report("token_bad", 0, 0, why)
        token = -1
    }

    private class Page {
        val items = ArrayList<MaxtubeWebItem>()
        val shorts = ArrayList<MaxtubeWebItem>()
        var token: String? = null
    }

    private fun walk(node: Any?, page: Page, music: Boolean) {
        when (node) {
            is JSONObject -> {
                val keys = node.keys()
                while (keys.hasNext()) {
                    val key = keys.next()
                    val value = node.opt(key)
                    when (key) {
                        in SKIP -> {}
                        "videoRenderer", "gridVideoRenderer", "compactVideoRenderer" ->
                            (value as? JSONObject)?.let { video(it, music) }?.let { page.items.add(it) }
                        "lockupViewModel" -> (value as? JSONObject)?.let { lockup(it, music) }?.let { page.items.add(it) }
                        "shortsLockupViewModel", "reelItemRenderer" ->
                            (value as? JSONObject)?.let { short(it) }?.let { page.shorts.add(it) }
                        "continuationItemRenderer" -> token(value)?.let { page.token = it }
                        else -> walk(value, page, music)
                    }
                }
            }
            is JSONArray -> for (i in 0 until node.length()) walk(node.opt(i), page, music)
        }
    }

    private fun chips(node: Any?, out: MutableMap<String, String>) {
        when (node) {
            is JSONObject -> {
                val keys = node.keys()
                while (keys.hasNext()) {
                    val key = keys.next()
                    val value = node.opt(key)
                    if ((key == "chipCloudChipRenderer" || key == "chipViewModel") && value is JSONObject) {
                        val title = text(value.opt("text")) ?: value.optString("text").takeIf { it.isNotBlank() }
                        val token = token(value)
                        if (title != null && token != null && !out.containsKey(title)) out[title] = token
                    } else {
                        chips(value, out)
                    }
                }
            }
            is JSONArray -> for (i in 0 until node.length()) chips(node.opt(i), out)
        }
    }

    private fun token(node: Any?): String? =
        (find(node, "continuationCommand") as? JSONObject)?.optString("token")?.takeIf { it.isNotBlank() }

    private fun video(v: JSONObject, music: Boolean): MaxtubeWebItem? {
        val id = v.optString("videoId").takeIf { it.length == 11 } ?: return null
        if (find(v.opt("navigationEndpoint"), "reelWatchEndpoint") != null) return null // a short
        val overlays = v.opt("thumbnailOverlays")
        val styles = strings(overlays, "style") + strings(v.opt("badges"), "style")
        if (styles.any { it.contains("SHORTS") }) return null
        val byline = v.opt("ownerText") ?: v.opt("longBylineText") ?: v.opt("shortBylineText")
        val thumbs = v.optJSONObject("thumbnail")?.optJSONArray("thumbnails")
        return MaxtubeWebItem(
            vid = id,
            titleText = text(v.opt("title")) ?: return null,
            user = text(byline),
            channel = (find(byline, "browseId") as? String)?.takeIf { it.startsWith("UC") },
            length = text(v.opt("lengthText")),
            views = text(v.opt("shortViewCountText")) ?: text(v.opt("viewCountText")),
            published = text(v.opt("publishedTimeText")),
            thumb = thumbs?.optJSONObject(thumbs.length() - 1)?.optString("url"),
            live = styles.any { it.contains("LIVE") } && !v.has("lengthText"),
            upcoming = v.has("upcomingEventData"),
            percent = (find(overlays, "percentDurationWatched") as? Number)?.toInt(),
            music = music,
        )
    }

    /** A short of a Shorts shelf (new shortsLockupViewModel or older reelItemRenderer). */
    private fun short(s: JSONObject): MaxtubeWebItem? {
        val id = (s.optString("videoId").takeIf { it.length == 11 }
            ?: (find(s, "reelWatchEndpoint") as? JSONObject)?.optString("videoId"))?.takeIf { it.length == 11 } ?: return null
        val overlay = s.optJSONObject("overlayMetadata")
        val title = text(overlay?.opt("primaryText")) ?: text(s.opt("headline")) ?: text(s.opt("accessibilityText")) ?: ""
        val views = text(overlay?.opt("secondaryText")) ?: text(s.opt("viewCountText"))
        val sources = (s.optJSONObject("thumbnail")?.let { it.optJSONArray("sources") ?: it.optJSONArray("thumbnails") })
        return MaxtubeWebItem(
            vid = id, titleText = title, user = null, channel = null, length = null, views = views, published = null,
            thumb = sources?.optJSONObject(0)?.optString("url") ?: "https://i.ytimg.com/vi/$id/oar2.jpg",
            live = false, upcoming = false, percent = null, music = false, shorts = true,
        )
    }

    private fun lockup(l: JSONObject, music: Boolean): MaxtubeWebItem? {
        if (l.optString("contentType") != "LOCKUP_CONTENT_TYPE_VIDEO") return null // mixes, playlists
        val id = l.optString("contentId").takeIf { it.length == 11 } ?: return null
        val meta = l.optJSONObject("metadata")?.optJSONObject("lockupMetadataViewModel") ?: return null
        val rows = meta.optJSONObject("metadata")?.optJSONObject("contentMetadataViewModel")?.optJSONArray("metadataRows")
        val lines = ArrayList<List<String>>()
        for (i in 0 until (rows?.length() ?: 0)) {
            val parts = rows!!.optJSONObject(i)?.optJSONArray("metadataParts") ?: continue
            val line = (0 until parts.length()).mapNotNull { text(parts.optJSONObject(it)?.opt("text")) }
            if (line.isNotEmpty()) lines.add(line)
        }
        val image = l.optJSONObject("contentImage")
        val sources = find(image, "sources") as? JSONArray
        val badges = ArrayList<JSONObject>()
        collect(image, "thumbnailBadgeViewModel", badges)
        val live = badges.any { it.optString("badgeStyle").contains("LIVE") }
        val length = badges.mapNotNull { text(it.opt("text")) }.firstOrNull { it.matches(Regex("\\d+(:\\d{2}){1,2}")) }
        val info = lines.drop(1).flatten()
        return MaxtubeWebItem(
            vid = id,
            titleText = text(meta.opt("title")) ?: return null,
            user = lines.firstOrNull()?.firstOrNull(),
            channel = (find(meta, "browseId") as? String)?.takeIf { it.startsWith("UC") },
            length = length,
            views = info.getOrNull(0),
            published = info.getOrNull(1),
            thumb = sources?.optJSONObject(sources.length() - 1)?.optString("url"),
            live = live,
            upcoming = false,
            percent = (find(image, "startPercent") as? Number)?.toInt(),
            music = music,
        )
    }

    private fun find(node: Any?, key: String): Any? {
        when (node) {
            is JSONObject -> {
                if (node.has(key)) return node.opt(key)
                val keys = node.keys()
                while (keys.hasNext()) find(node.opt(keys.next()), key)?.let { return it }
            }
            is JSONArray -> for (i in 0 until node.length()) find(node.opt(i), key)?.let { return it }
        }
        return null
    }

    private fun collect(node: Any?, key: String, out: MutableList<JSONObject>) {
        when (node) {
            is JSONObject -> {
                val keys = node.keys()
                while (keys.hasNext()) {
                    val k = keys.next()
                    val v = node.opt(k)
                    if (k == key && v is JSONObject) out.add(v) else collect(v, key, out)
                }
            }
            is JSONArray -> for (i in 0 until node.length()) collect(node.opt(i), key, out)
        }
    }

    private fun strings(node: Any?, key: String): List<String> {
        val out = ArrayList<String>()
        fun go(n: Any?) {
            when (n) {
                is JSONObject -> {
                    val keys = n.keys()
                    while (keys.hasNext()) {
                        val k = keys.next()
                        val v = n.opt(k)
                        if (k == key && v is String) out.add(v) else go(v)
                    }
                }
                is JSONArray -> for (i in 0 until n.length()) go(n.opt(i))
            }
        }
        go(node)
        return out
    }

    private fun text(value: Any?): String? {
        if (value is String) return value.takeIf { it.isNotBlank() }
        if (value !is JSONObject) return null
        value.optString("simpleText").takeIf { it.isNotBlank() }?.let { return it }
        value.optString("content").takeIf { it.isNotBlank() }?.let { return it }
        val runs = value.optJSONArray("runs") ?: return null
        return (0 until runs.length()).joinToString("") { runs.optJSONObject(it)?.optString("text").orEmpty() }
            .takeIf { it.isNotBlank() }
    }
}

/** One video of the phone YouTube feed. */
class MaxtubeWebItem(
    internal val vid: String,
    private val titleText: String,
    private val user: String?,
    private val channel: String?,
    private val length: String?,
    private val views: String?,
    private val published: String?,
    thumb: String?,
    private val live: Boolean,
    private val upcoming: Boolean,
    private val percent: Int?,
    private val music: Boolean,
    private val shorts: Boolean = false,
) : BaseMediaItem() {
    private val card = thumb?.takeIf { it.startsWith("https://") } ?: "https://i.ytimg.com/vi/$vid/hqdefault.jpg"
    override val videoIdItem: String? get() = vid
    override val titleItem: String? get() = titleText
    override val userName: String? get() = user
    override val viewCountText: CharSequence? get() = views
    override val publishedTime: String? get() = published
    override val secondTitleItem: CharSequence? get() = YouTubeHelper.createInfo(user, views, published)
    override val lengthText: String? get() = length
    override val cardThumbImageUrl: String? get() = card
    override val backgroundThumbImageUrl: String? get() = "https://i.ytimg.com/vi/$vid/hqdefault.jpg"
    override val channelIdItem: String? get() = channel
    override val isLiveItem: Boolean? get() = live
    override val isUpcomingItem: Boolean? get() = upcoming
    override val isShortsItem: Boolean? get() = shorts
    override val isMusicItem: Boolean? get() = music
    override val percentWatchedItem: Int? get() = percent
}

/** A row of the phone YouTube feed; scrolling to its end asks YouTube for the next page ([MaxtubeWeb.more]). */
class MaxtubeWebRow(
    private val rowType: Int,
    private val rowItems: List<MediaItem>,
    private val next: String?,
    internal val music: Boolean,
    internal val seen: HashSet<String>,
) : MediaGroup {
    override fun getType(): Int = rowType
    override fun getMediaItems(): List<MediaItem> = rowItems
    override fun getTitle(): String? = null
    override fun getChannelId(): String? = null
    override fun getParams(): String? = null
    override fun getReloadPageKey(): String? = null
    override fun getNextPageKey(): String? = next
    override fun getChannelUrl(): String? = null
    override fun isEmpty(): Boolean = rowItems.isEmpty()
}
