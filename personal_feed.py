"""MaxTube: the account's own feed (owner 2026-12-11).

MeeTube fills Home with YouTube's popular topic feeds (Music, Gaming, News, Sports of the country) whenever the
TV Home answers with no shelves, and its Music tab is always the country's popular music page. A signed-in owner
then sees songs YouTube never suggests to him. Here, for a signed-in account:
 - Home, when YouTube's own Home is empty, is built from the account's watch history: YouTube's "up next"
   suggestions (asked with the account) for the videos watched last, mixed together, already-watched ones left out.
   Only when that gives nothing do the popular topic feeds come back.
 - Music (signed in) holds only songs: liked songs (not other liked videos), the songs on YouTube's own Home for
   the account, and YouTube's "up next" songs after the songs / videos it played last. The country's popular music
   page only when no song turns up at all; signed out, MeeTube's music page as before.
 - Home, when neither YouTube's Home nor the history gives anything: the account's subscriptions feed.
 - Live (signed in): the live streams on the account's Home and in its subscriptions; YouTube's live page only
   when there are none.
 - Shorts (signed in) start from YouTube's shorts sequence after the shorts / videos the account watched last,
   instead of the same seedless mix every visitor gets.
"""

BS2 = "MediaServiceCore/youtubeapi/src/main/java/com/liskovsoft/youtubeapi/browse/v2/BrowseService2.kt"

IMPORT_OLD = "import com.liskovsoft.youtubeapi.service.YouTubeSignInService\n"
IMPORT_NEW = IMPORT_OLD + "import com.liskovsoft.youtubeapi.next.v2.WatchNextServiceWrapper // MAXTUBE(personal feed)\n"

HOME_OLD = """        return AnonymousHome.resolve(
            { getBrowseRowsTV(BrowseApiHelper::getHomeQuery, MediaGroup.TYPE_HOME) },
            listOf(BrowseApiHelper::getMusicQuery, BrowseApiHelper::getGamingQuery,
                BrowseApiHelper::getNewsQuery, BrowseApiHelper::getSportsQuery).map { query ->
                { getBrowseRowsTV(query, MediaGroup.TYPE_HOME) }
            }
        )
    }
"""

HOME_NEW = """        // MAXTUBE(personal feed): an empty Home is filled from the account's own history first; the
        // country's popular topic feeds only when that gives nothing (signed out, or no history).
        val topics: List<() -> HomeRows?> = listOf(BrowseApiHelper::getMusicQuery, BrowseApiHelper::getGamingQuery,
            BrowseApiHelper::getNewsQuery, BrowseApiHelper::getSportsQuery).map { query ->
            { getBrowseRowsTV(query, MediaGroup.TYPE_HOME) }
        }
        return AnonymousHome.resolve(
            { getBrowseRowsTV(BrowseApiHelper::getHomeQuery, MediaGroup.TYPE_HOME) },
            listOf<() -> HomeRows?>({
                maxtubePersonalRows(MediaGroup.TYPE_HOME, false) ?: maxtubeSubsRows()
                    ?: AnonymousHome.mergeTopicFeeds(AnonymousHome.fetchAll(topics))
            })
        )
    }

    /**
     * MAXTUBE(personal feed, owner 2026-12-11): the signed-in account's own feed - YouTube's suggestions for the
     * videos it watched last (asked with the account, so YouTube's own algorithm picks them), mixed in turn,
     * without videos already watched. [music]: seeded with the songs in the history and kept to music.
     * Null when signed out, without history, on any failure, or when too little came back.
     * (maxtubeSubsRows: the account's subscriptions feed, the next fallback for an empty Home.)
     */
    private fun maxtubeSubsRows(): HomeRows? {
        try {
            if (!YouTubeSignInService.instance().isSigned) {
                return null
            }
            val items = getSubscriptions()?.mediaItems?.filterNotNull()?.filter { it.videoId != null } ?: return null
            return if (items.isEmpty()) null else Pair(listOf(MaxtubeFeedRow(MediaGroup.TYPE_HOME, items)), null)
        } catch (e: Exception) {
            android.util.Log.w("MaxTube", "subs feed: $e")
            return null
        }
    }

    private fun maxtubePersonalRows(type: Int, music: Boolean): HomeRows? {
        try {
            if (!YouTubeSignInService.instance().isSigned) {
                return null
            }
            val watched = getHistory()?.mediaItems?.filterNotNull()
                ?.filter { it.videoId != null && !it.isShorts && !it.isLive } ?: return null
            val pool = if (music) watched.filter { it.isMusic } else watched
            // the newest half of the seeds stays; the rest changes each time from the 15 before them (variety)
            val all = pool.distinctBy { it.videoId }.distinctBy { it.channelId ?: it.videoId }
            val n = if (music) MAXTUBE_MUSIC_SEEDS else MAXTUBE_HOME_SEEDS
            val seeds = all.take(n / 2) + all.drop(n / 2).take(15).shuffled().take(n - n / 2)
            if (seeds.isEmpty()) {
                return null
            }
            val seen = watched.mapNotNull { it.videoId }.toHashSet()
            val lists = AnonymousHome.fetchAll(seeds.map { seed ->
                {
                    WatchNextServiceWrapper.getMetadata(seed.videoId)?.suggestions?.filterNotNull()
                        ?.flatMap { it.mediaItems?.filterNotNull() ?: emptyList() }
                        ?.filter { it.videoId != null && !it.isShorts && it.videoId !in seen } ?: emptyList()
                }
            }).map { it.getOrNull() ?: emptyList() }
            val mixed = LinkedHashMap<String, MediaItem>()
            val longest = lists.maxOfOrNull { it.size } ?: 0
            for (i in 0 until longest) {
                for (list in lists) {
                    list.getOrNull(i)?.let { if (!mixed.containsKey(it.videoId)) mixed[it.videoId] = it }
                }
            }
            var items = mixed.values.toList()
            if (music) {
                val songs = items.filter { it.isMusic }
                if (songs.size >= MAXTUBE_MIN_ITEMS) {
                    items = songs
                }
            }
            if (items.size < MAXTUBE_MIN_ITEMS) {
                return null
            }
            return Pair(listOf(MaxtubeFeedRow(type, items.take(MAXTUBE_MAX_ITEMS))), null)
        } catch (e: Exception) {
            android.util.Log.w("MaxTube", "personal feed: $e")
            return null
        }
    }
"""

MUSIC_OLD = """    fun getMusic(): Pair<List<MediaGroup?>?, String?>? {
        return getBrowseRowsTV(BrowseApiHelper::getMusicQuery, MediaGroup.TYPE_MUSIC)
    }
"""

MUSIC_NEW = """    fun getMusic(): Pair<List<MediaGroup?>?, String?>? {
        // MAXTUBE(personal feed, owner 2026-12-11): signed in, the Music tab holds only songs YouTube suggests to this
        // account (never ordinary videos, never the country's popular music page while the account has songs).
        if (YouTubeSignInService.instance().isSigned) {
            maxtubePersonalMusic()?.let { return it }
        }
        return getBrowseRowsTV(BrowseApiHelper::getMusicQuery, MediaGroup.TYPE_MUSIC)
    }

    /**
     * MAXTUBE(personal feed): the account's songs. Seeds: the songs it played, the songs on YouTube's own Home for
     * it, and the videos it watched last. YouTube's "up next" (asked with the account) after each seed, songs only
     * (a song is what YouTube marks with the music icon), mixed in turn, already-played ones left out; when that
     * gives few, one more round after the songs found. Null when no song turns up at all.
     */
    private fun maxtubePersonalMusic(): HomeRows? {
        try {
            val watched = getHistory()?.mediaItems?.filterNotNull()
                ?.filter { it.videoId != null && !it.isShorts && !it.isLive } ?: emptyList()
            val seen = watched.mapNotNull { it.videoId }.toHashSet()
            val homeSongs = getBrowseRowsTV(BrowseApiHelper::getHomeQuery, MediaGroup.TYPE_HOME)?.first.orEmpty()
                .filterNotNull().flatMap { it.mediaItems?.filterNotNull() ?: emptyList() }
                .filter { it.videoId != null && !it.isShorts && !it.isLive && it.isMusic }
            val songSeeds = (watched.filter { it.isMusic } + homeSongs)
                .distinctBy { it.videoId }.distinctBy { it.channelId ?: it.videoId }.take(MAXTUBE_MUSIC_SEEDS)
            val videoSeeds = watched.filter { !it.isMusic }
                .distinctBy { it.channelId ?: it.videoId }.take(MAXTUBE_MUSIC_SEEDS)
            val songsAfter = { seeds: List<MediaItem> ->
                AnonymousHome.fetchAll(seeds.map { seed ->
                    {
                        WatchNextServiceWrapper.getMetadata(seed.videoId)?.suggestions?.filterNotNull()
                            ?.flatMap { it.mediaItems?.filterNotNull() ?: emptyList() }
                            ?.filter { it.videoId != null && it.isMusic && !it.isShorts && !it.isLive && it.videoId !in seen }
                            ?: emptyList()
                    }
                }).map { it.getOrNull() ?: emptyList() }
            }
            val mixed = LinkedHashMap<String, MediaItem>()
            val mix = { lists: List<List<MediaItem>> ->
                val longest = lists.maxOfOrNull { it.size } ?: 0
                for (i in 0 until longest) {
                    for (list in lists) {
                        list.getOrNull(i)?.let { if (!mixed.containsKey(it.videoId)) mixed[it.videoId] = it }
                    }
                }
            }
            mix(listOf(homeSongs.filter { it.videoId !in seen }) + songsAfter(songSeeds + videoSeeds))
            if (mixed.isNotEmpty() && mixed.size < MAXTUBE_MUSIC_FEW) {
                val more = mixed.values.filter { it.videoId !in songSeeds.map { s -> s.videoId } }
                    .distinctBy { it.channelId ?: it.videoId }.take(MAXTUBE_MUSIC_SEEDS)
                mix(songsAfter(more))
            }
            if (mixed.isEmpty()) {
                return null
            }
            return Pair(listOf(MaxtubeFeedRow(MediaGroup.TYPE_MUSIC, mixed.values.take(MAXTUBE_MAX_ITEMS))), null)
        } catch (e: Exception) {
            android.util.Log.w("MaxTube", "personal music: $e")
            return null
        }
    }
"""

LIKED_OLD = """    fun getLikedMusic(): MediaGroup? {
        return getLikedMusicTV() ?: getLikedMusicWeb()
    }
"""

LIKED_NEW = """    fun getLikedMusic(): MediaGroup? {
        val liked = getLikedMusicTV() ?: getLikedMusicWeb()
        if (!YouTubeSignInService.instance().isSigned) {
            return liked
        }
        // MAXTUBE(personal feed, owner 2026-12-11): the Music tab's first row - only the liked SONGS (YouTube puts
        // other liked videos in it too, and they made the Music tab look like Home)
        val songs = liked?.mediaItems?.filterNotNull()?.filter { it.isMusic && !it.isShorts } ?: return null
        return if (songs.isEmpty()) null else MaxtubeFeedRow(MediaGroup.TYPE_MUSIC, songs)
    }
"""

SHORTS1_OLD = """    fun getShorts(): MediaGroup? {
        return getShortsTV() ?: getShortsWeb()
    }
"""

SHORTS1_NEW = """    fun getShorts(): MediaGroup? {
        // MAXTUBE(personal feed): signed in, the account's own shorts before the reel every visitor gets
        return getShortsTV() ?: maxtubePersonalShorts() ?: getShortsWeb()
    }
"""

LIVE_OLD = """    fun getLive(): Pair<List<MediaGroup?>?, String?>? {
        return getBrowseRowsTV(BrowseApiHelper::getLiveQuery, MediaGroup.TYPE_LIVE)
    }
"""

LIVE_NEW = """    fun getLive(): Pair<List<MediaGroup?>?, String?>? {
        // MAXTUBE(personal feed): signed in, the live streams YouTube's Home offers the account and those of its
        // subscriptions first; YouTube's live page only when the account has none.
        maxtubePersonalLive()?.let { return it }
        return getBrowseRowsTV(BrowseApiHelper::getLiveQuery, MediaGroup.TYPE_LIVE)
    }

    private fun maxtubePersonalLive(): HomeRows? {
        try {
            if (!YouTubeSignInService.instance().isSigned) {
                return null
            }
            val sources = AnonymousHome.fetchAll(listOf<() -> List<MediaItem>>(
                {
                    getBrowseRowsTV(BrowseApiHelper::getHomeQuery, MediaGroup.TYPE_HOME)?.first.orEmpty()
                        .filterNotNull().flatMap { it.mediaItems?.filterNotNull() ?: emptyList() }
                },
                { getSubscriptions()?.mediaItems?.filterNotNull() ?: emptyList() }
            )).map { it.getOrNull() ?: emptyList() }
            val live = LinkedHashMap<String, MediaItem>()
            sources.flatten().filter { it.isLive && it.videoId != null }
                .forEach { if (!live.containsKey(it.videoId)) live[it.videoId] = it }
            if (live.isEmpty()) {
                return null
            }
            return Pair(listOf(MaxtubeFeedRow(MediaGroup.TYPE_LIVE, live.values.toList())), null)
        } catch (e: Exception) {
            android.util.Log.w("MaxTube", "personal live: $e")
            return null
        }
    }
"""

SHORTS_OLD = """    fun getShorts2(): MediaGroup? {
        return getShortsWeb()
    }
"""

SHORTS_NEW = """    fun getShorts2(): MediaGroup? {
        return maxtubePersonalShorts() ?: getShortsWeb() // MAXTUBE(personal feed)
    }

    /**
     * MAXTUBE(personal feed, owner 2026-12-11): the Shorts tab from the account's own history - YouTube's shorts
     * sequence after the shorts (else videos) it watched last, mixed in turn, without ones already seen. Scrolling
     * on continues the first one's sequence. Null when signed out, without history or when too little came back.
     */
    private fun maxtubePersonalShorts(): MediaGroup? {
        try {
            if (!YouTubeSignInService.instance().isSigned) {
                return null
            }
            val watched = getHistory()?.mediaItems?.filterNotNull()?.filter { it.videoId != null && !it.isLive }
                ?: return null
            val seeds = (watched.filter { it.isShorts } + watched.filter { !it.isShorts })
                .distinctBy { it.videoId }.distinctBy { it.channelId ?: it.videoId }.take(MAXTUBE_SHORTS_SEEDS)
            if (seeds.isEmpty()) {
                return null
            }
            val groups = AnonymousHome.fetchAll(seeds.map { seed ->
                { continueShortsWeb(BrowseApiHelper.getReelSequenceParams(seed.videoId)) }
            }).mapNotNull { it.getOrNull() }.filter { !it.mediaItems.isNullOrEmpty() }
            val first = groups.firstOrNull() ?: return null
            val seen = watched.mapNotNull { it.videoId }.toHashSet()
            val lists = groups.map { group -> group.mediaItems?.filterNotNull()?.filter { it.videoId != null } ?: emptyList() }
            val mixed = LinkedHashMap<String, MediaItem>()
            val longest = lists.maxOfOrNull { it.size } ?: 0
            for (i in 0 until longest) {
                for (list in lists) {
                    list.getOrNull(i)?.let { if (it.videoId !in seen && !mixed.containsKey(it.videoId)) mixed[it.videoId] = it }
                }
            }
            if (mixed.size < MAXTUBE_MIN_SHORTS) {
                return null
            }
            val items = first.mediaItems ?: return null
            items.clear()
            items.addAll(mixed.values)
            return first
        } catch (e: Exception) {
            android.util.Log.w("MaxTube", "personal shorts: $e")
            return null
        }
    }
"""

ROW_CLASS = """
/** MAXTUBE(personal feed): a ready list of the account's own suggestions; it does not continue. */
internal class MaxtubeFeedRow(private val rowType: Int, private val rowItems: List<MediaItem>) : MediaGroup {
    override fun getType(): Int = rowType
    override fun getMediaItems(): List<MediaItem> = rowItems
    override fun getTitle(): String? = null
    override fun getChannelId(): String? = null
    override fun getParams(): String? = null
    override fun getReloadPageKey(): String? = null
    override fun getNextPageKey(): String? = null
    override fun getChannelUrl(): String? = null
    override fun isEmpty(): Boolean = rowItems.isEmpty()
}

private const val MAXTUBE_HOME_SEEDS = 6
private const val MAXTUBE_MUSIC_SEEDS = 6
private const val MAXTUBE_MUSIC_FEW = 40
private const val MAXTUBE_MIN_ITEMS = 8
private const val MAXTUBE_MAX_ITEMS = 150
private const val MAXTUBE_SHORTS_SEEDS = 3
private const val MAXTUBE_MIN_SHORTS = 6
"""


def apply(root, rd, wr, warn):
    path = root / BS2
    if not path.is_file():
        warn("personal feed: BrowseService2.kt not found; Home/Music/Shorts unchanged")
        return
    t = rd(path)
    nl = "\r\n" if "\r\n" in t else "\n"
    edits = [(IMPORT_OLD, IMPORT_NEW), (HOME_OLD, HOME_NEW), (MUSIC_OLD, MUSIC_NEW), (SHORTS_OLD, SHORTS_NEW),
             (SHORTS1_OLD, SHORTS1_NEW), (LIVE_OLD, LIVE_NEW), (LIKED_OLD, LIKED_NEW)]
    edits = [(o.replace("\n", nl), n.replace("\n", nl)) for o, n in edits]
    bad = [o.strip()[:50] for o, _ in edits if t.count(o) != 1]
    if bad or "internal typealias HomeRows" not in t or "object AnonymousHome" not in t:
        warn("personal feed: MeeTube's Home/Music code changed (" + "; ".join(bad) + "); Home/Music/Shorts/Live unchanged")
        return
    for o, n in edits:
        t = t.replace(o, n)
    t = t.rstrip("\r\n") + nl + ROW_CLASS.replace("\n", nl)
    wr(path, t)
