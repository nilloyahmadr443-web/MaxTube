package com.maxtube.web

import com.liskovsoft.googlecommon.common.helpers.YouTubeHelper
import com.liskovsoft.mediaserviceinterfaces.data.MediaGroup
import com.liskovsoft.mediaserviceinterfaces.data.MediaItem
import com.liskovsoft.youtubeapi.common.models.impl.mediaitem.BaseMediaItem
import com.liskovsoft.youtubeapi.web.WebSession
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
    private const val MIN_ITEMS = 24
    private const val MAX_PAGES = 3

    private val MUSIC = listOf("music", "মিউজিক", "সংগীত", "সঙ্গীত", "গান", "musik", "música", "संगीत")
    private val LIVE = listOf("live", "লাইভ", "সরাসরি", "en vivo", "लाइव")

    private val SKIP = setOf(
        "adSlotRenderer", "promotedVideoRenderer", "compactPromotedVideoRenderer", "promotedSparklesWebRenderer",
        "displayAdRenderer", "inFeedAdLayoutRenderer", "statementBannerRenderer", "brandVideoShelfRenderer",
        "brandVideoSingletonRenderer", "feedFilterChipBarRenderer", "chipCloudRenderer", "chipBarViewModel",
        "shortsLockupViewModel", "reelItemRenderer", "reelShelfRenderer", "playlistRenderer", "radioRenderer",
        "channelRenderer", "postRenderer", "backstagePostThreadRenderer", "searchPyvRenderer"
    )

    // ---- Ready before it is opened (owner 2026-12-11: "section switch করলে অনেক সময় load নেয়") ----
    // While Home loads, Music, Live and the liked songs are fetched in the background once; opening that tab
    // takes the result (or waits for the fetch already running) instead of starting from nothing. One use per
    // fetch and only for a few minutes, so pulling to refresh always asks YouTube again.

    private const val READY_MS = 4 * 60 * 1000L
    private val ready = java.util.concurrent.ConcurrentHashMap<String, Pair<Long, java.util.concurrent.Future<Any?>>>()
    private val pool = java.util.concurrent.Executors.newFixedThreadPool(2) { r ->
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
                    try { load() } catch (e: Throwable) { null }
                }))
            } catch (e: Throwable) {
                // pool refused: the tab simply loads when opened
            }
        }
    }

    /** The background result for [key] when fresh (waits for a fetch still running), else null. Used once. */
    @JvmStatic
    @Suppress("UNCHECKED_CAST")
    fun <T> take(key: String): T? {
        val entry = ready.remove(key) ?: return null
        if (System.currentTimeMillis() - entry.first > READY_MS) return null
        return try {
            entry.second.get(25, java.util.concurrent.TimeUnit.SECONDS) as T?
        } catch (e: Throwable) {
            null
        }
    }

    @JvmStatic
    fun signedIn(): Boolean = try {
        WebSession.isSignedIn()
    } catch (e: Throwable) {
        false
    }

    /** The account's Home, as YouTube's phone app shows it. */
    @JvmStatic
    fun home(type: Int): MediaGroup? = load(type, false) {
        browse(JSONObject().put("browseId", HOME)).also { first ->
            val found = LinkedHashMap<String, String>()
            chips(first, found)
            if (found.isNotEmpty()) homeChips = Pair(System.currentTimeMillis(), found)
        }
    }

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
        return try {
            val page = Page()
            walk(browse(JSONObject().put("continuation", token)), page, r.music)
            val seen = r.seen
            val items = page.items.filter { seen.add(it.vid) }
            MaxtubeWebRow(r.type, items, page.token, r.music, seen)
        } catch (e: Throwable) {
            android.util.Log.w(TAG, "web more: ${e.javaClass.simpleName}")
            null
        }
    }

    private fun chip(type: Int, names: List<String>, music: Boolean): MediaGroup? {
        if (!signedIn()) return null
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
                return null
            }
            load(type, music) { browse(JSONObject().put("continuation", token)) }
        } catch (e: Throwable) {
            android.util.Log.w(TAG, "web chip ${names.first()}: ${e.javaClass.simpleName}")
            null
        }
    }

    private fun load(type: Int, music: Boolean, first: () -> JSONObject): MediaGroup? {
        if (!signedIn()) return null
        return try {
            val page = Page()
            walk(first(), page, music)
            var pages = 1
            while (page.items.size < MIN_ITEMS && page.token != null && pages < MAX_PAGES) {
                val token = page.token
                page.token = null
                walk(browse(JSONObject().put("continuation", token)), page, music)
                pages++
            }
            val seen = HashSet<String>()
            val items = page.items.filter { seen.add(it.vid) }
            android.util.Log.d(TAG, "web feed type=$type music=$music items=${items.size} pages=$pages more=${page.token != null}")
            if (items.isEmpty()) null else MaxtubeWebRow(type, items, page.token, music, seen)
        } catch (e: Throwable) {
            android.util.Log.w(TAG, "web feed type=$type: ${e.javaClass.simpleName}")
            null
        }
    }

    private fun browse(body: JSONObject): JSONObject = WebSession.post("browse", body)

    private class Page {
        val items = ArrayList<MaxtubeWebItem>()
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
    override val isShortsItem: Boolean? get() = false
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
