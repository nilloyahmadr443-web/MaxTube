"""MaxTube channel page like YouTube's (owner 2026-12-10), applied by maxtube_patch.py.

Tabs in YouTube's order: Home (the channel's own shelves - "For You", "Popular videos", ... - together),
Videos, Shorts, Live, Playlists, then the rest. The Videos tab gets YouTube's Latest / Popular / Oldest
chips under the tabs (the old Sort pill is hidden); the Shorts tab gets the same chips (owner 2026-12-10). Posts stays at the top. All or nothing: if MeeTube's
code moved, nothing is changed and the build only warns.
"""
import re

ACT = "mobile/src/stmobile/java/com/newtube/mobile/ui/channel/MobileChannelActivity.java"
LAYOUT = "mobile/src/stmobile/res/layout/activity_mobile_channel.xml"
PRESENTER = "common/src/main/java/com/liskovsoft/smartyoutubetv2/common/app/presenters/ChannelPresenter.java"
HEADER = "mobile/src/stmobile/res/layout/mobile_channel_header.xml"
PILL = "mobile/src/stmobile/res/drawable/maxtube_community_pill.xml"
STRINGS = "mobile/src/stmobile/res/values/maxtube_channel.xml"
STRINGS_BN = "mobile/src/stmobile/res/values-bn/maxtube_channel.xml"
# MAXTUBE(shorts sort): YouTube's Latest / Popular / Oldest chips of the channel's Shorts tab (WEB)
CORE_IFACE = "MediaServiceCore/mediaserviceinterfaces/src/main/java/com/liskovsoft/mediaserviceinterfaces/ContentService.java"
CORE_SVC = "MediaServiceCore/youtubeapi/src/main/java/com/liskovsoft/youtubeapi/service/YouTubeContentService.java"
CORE_BROWSE = "MediaServiceCore/youtubeapi/src/main/java/com/liskovsoft/youtubeapi/browse/v2/BrowseService2.kt"
IFACE_OLD = "    Observable<List<MediaGroup>> getChannelSortingOptionsObserve(MediaItem item);\n"
IFACE_NEW = IFACE_OLD + (
    "    /** MAXTUBE(shorts sort): the channel's Shorts tab chips - Latest, Popular, Oldest. */\n"
    "    default Observable<List<MediaGroup>> getChannelShortsSortingOptionsObserve(String channelId) {\n"
    "        return Observable.empty();\n    }\n")
SVC_OLD = "    @Override\n    public Observable<List<MediaGroup>> getChannelSortingOptionsObserve(MediaItem item) {\n"
SVC_NEW = ("    @Override\n    public Observable<List<MediaGroup>> getChannelShortsSortingOptionsObserve(String channelId) {\n"
           "        return RxHelper.fromCallable(() -> { // MAXTUBE(shorts sort)\n"
           "            checkSigned();\n"
           "            return getBrowseService2().getChannelShortsSortingOptions(channelId);\n"
           "        });\n    }\n\n") + SVC_OLD
BROWSE_OLD = "    open fun getChannel(channelId: String?, params: String?): Pair<List<MediaGroup?>?, String?>? {\n"
BROWSE_NEW = (
    "    /** MAXTUBE(shorts sort): Latest, Popular, Oldest of the channel's Shorts tab. */\n"
    "    fun getChannelShortsSortingOptions(channelId: String?): List<MediaGroup?>? {\n"
    "        if (channelId == null) {\n            return null\n        }\n\n"
    "        val options = MediaGroupOptions.create(MediaGroup.TYPE_CHANNEL_UPLOADS)\n"
    "        val shorts = mBrowseApi.getBrowseResult(BrowseApiHelper.getChannelShortsQuery(AppClient.WEB, channelId))\n\n"
    "        return RetrofitHelper.get(shorts, false)?.let {\n"
    "            it.getChips()?.mapNotNull { if (it != null) ChipMediaGroup(it, options) else null }\n"
    "        }\n    }\n\n") + BROWSE_OLD

FIELDS = '''    private static final int SORTED_GROUP_ID = 144;
    /** MAXTUBE(channel tabs): the Home tab - the channel's shelves together, like YouTube's Home. */
    private static final int HOME_ID = -900;
    private static final int RANK_HOME = 0, RANK_VIDEOS = 1, RANK_SHORTS = 2, RANK_LIVE = 3, RANK_PLAYLISTS = 4,
            RANK_OTHER = 5, RANK_SHELF = 9;
    /** MAXTUBE(sort chips): Latest / Popular / Oldest under the tabs, on the Videos tab. */
    @Nullable
    private android.view.ViewGroup mSortChips;
    private int mSortChip;
    /** MAXTUBE(sort chips): the Shorts tab's own Latest / Popular / Oldest pick. */
    private int mSortChipShorts;
    private boolean mChipsShown;
'''

NEW_REBUILD = r'''    /** MAXTUBE(channel tabs): the channel page uses the list look (thumbnail left, title right) unless set to cards. */
    private boolean channelList() {
        int own = getSharedPreferences("meetube_ui", MODE_PRIVATE).getInt("video_list_channels", -1);
        return own == -1 || own == 1;
    }

    private boolean isSectionTab(int position) {
        TabLayout.Tab tab = mTabs.getTabAt(position);
        return tab != null && tab.getTag() instanceof Integer;
    }

    /** MAXTUBE(channel tabs): a link tab (Live, Playlists, ... shortcut or Posts) opens its page; the tab shown stays. */
    private void openLinkTab(Object tag) {
        if (tag instanceof Video && mPresenter != null) {
            mPresenter.onVideoItemClicked((Video) tag);
        } else if ("posts".equals(tag)) {
            MobileChannelPostsActivity.open(this, sortChannelId(), mTitleView.getText().toString());
        }
        mTabs.post(() -> {
            mSuppressTabCallback = true;
            for (int i = 0; i < mTabs.getTabCount(); i++) {
                TabLayout.Tab t = mTabs.getTabAt(i);
                if (t != null && t.getTag() instanceof Integer && (Integer) t.getTag() == mActiveSectionId) {
                    t.select();
                    break;
                }
            }
            mSuppressTabCallback = false;
        });
    }

    private void rebuildTabs() {
        mSuppressTabCallback = true;
        int wasActive = mActiveSectionId;
        refreshHome(); // MAXTUBE(channel tabs)

        // MAXTUBE(channel tabs): YouTube's order. A section is a tab (Integer tag); the channel's tab
        // shortcuts (Live, Playlists, Shows, ...) and Posts are tabs that open their own page.
        List<Object[]> entries = new ArrayList<>(); // {tag, title, rank}
        java.util.Set<String> have = new java.util.HashSet<>();
        List<Video> links = new ArrayList<>();
        for (Section section : mSections.values()) {
            int rank = rankOf(section);
            if (rank == RANK_SHELF) continue;
            if (ChannelTabShortcuts.isShortcutRow(section.videos)) {
                links.addAll(section.videos);
                if (section.id == mActiveSectionId) mActiveSectionId = -1;
                continue;
            }
            String title = section.title != null && !section.title.isEmpty() ? section.title
                    : getString(R.string.mobile_channel_tab_videos);
            have.add(title.trim().toLowerCase(java.util.Locale.ROOT));
            entries.add(new Object[]{section.id, title, rank});
        }
        if (mActiveSectionId == -1 && !entries.isEmpty()) mActiveSectionId = (Integer) entries.get(0)[0];
        for (Video link : links) {
            String title = link.title != null ? link.title.trim() : "";
            String key = title.toLowerCase(java.util.Locale.ROOT);
            if (title.isEmpty() || have.contains(key)) continue;
            int rank = rankOfTitle(key);
            if (rank == RANK_SHELF) rank = RANK_OTHER;
            if (rank == RANK_VIDEOS || rank == RANK_SHORTS) continue; // already tabs here
            have.add(key);
            entries.add(new Object[]{link, title, rank});
        }
        if (!entries.isEmpty()) entries.add(new Object[]{"posts", getString(R.string.mobile_channel_posts), 8});
        java.util.Collections.sort(entries, (a, b) -> Integer.compare((Integer) a[2], (Integer) b[2]));

        int index = 0;
        for (Object[] e : entries) {
            TabLayout.Tab tab = index < mTabs.getTabCount() ? mTabs.getTabAt(index) : null;
            if (tab == null) {
                tab = mTabs.newTab();
                mTabs.addTab(tab, false);
            }
            if (!e[0].equals(tab.getTag())) {
                tab.setTag(e[0]);
            }
            String title = (String) e[1];
            if (!title.contentEquals(tab.getText() != null ? tab.getText() : "")) {
                tab.setText(title);
            }
            if (e[0] instanceof Integer && (Integer) e[0] == mActiveSectionId && !tab.isSelected()) {
                tab.select();
            }
            index++;
        }
        while (mTabs.getTabCount() > entries.size()) {
            mTabs.removeTabAt(mTabs.getTabCount() - 1);
        }

        mTabs.setVisibility(entries.size() > 1 ? View.VISIBLE : View.GONE);
        mTabsSpace.setVisibility(mTabs.getVisibility());

        mSuppressTabCallback = false;
        if (wasActive != mActiveSectionId && mSections.get(mActiveSectionId) != null) {
            mTabs.post(() -> showActiveSection(false));
        }
    }
'''

HELPERS = r'''    /** MAXTUBE(channel tabs): where a section goes - YouTube's tabs first, the shelves into Home. */
    private int rankOf(Section s) {
        if (s.id == HOME_ID) return RANK_HOME;
        if (s.shorts) return RANK_SHORTS;
        String t = s.title == null ? "" : s.title.trim().toLowerCase(java.util.Locale.ROOT);
        if (t.isEmpty()) return ChannelTabShortcuts.isShortcutRow(s.videos) ? RANK_OTHER : RANK_VIDEOS;
        return rankOfTitle(t);
    }

    private int rankOfTitle(String t) {
        if (t.equals("videos") || t.equals("uploads") || t.equals("ভিডিও") || t.equals("ভিডিওগুলি")
                || t.equals(getString(R.string.mobile_channel_tab_videos).toLowerCase(java.util.Locale.ROOT))) return RANK_VIDEOS;
        if (t.equals("shorts") || t.equals(getString(R.string.header_shorts).toLowerCase(java.util.Locale.ROOT))) return RANK_SHORTS;
        if (t.equals("live") || t.equals("লাইভ")) return RANK_LIVE;
        if (t.equals("playlists") || t.equals("created playlists") || t.equals("প্লেলিস্ট") || t.equals("প্লেলিস্টগুলি")) return RANK_PLAYLISTS;
        if (t.equals("podcasts") || t.equals("releases") || t.equals("courses") || t.equals("store")
                || t.equals("posts") || t.equals("community") || t.equals("more")
                || t.equals(getString(R.string.mobile_channel_tab_more).toLowerCase(java.util.Locale.ROOT))) return RANK_OTHER;
        return RANK_SHELF;
    }

    /** MAXTUBE(channel tabs): the tabs shown, in YouTube's order (the shelves live in Home). */
    private List<Section> tabSections() {
        List<Section> list = new ArrayList<>();
        for (Section s : mSections.values()) {
            if (rankOf(s) != RANK_SHELF) list.add(s);
        }
        java.util.Collections.sort(list, (a, b) -> Integer.compare(rankOf(a), rankOf(b)));
        return list;
    }

    /** MAXTUBE(channel tabs): Home = every shelf's videos, in the channel's order. */
    private void refreshHome() {
        List<Video> merged = new ArrayList<>();
        java.util.Set<String> seen = new java.util.HashSet<>();
        boolean shelves = false;
        for (Section s : mSections.values()) {
            if (s.id == HOME_ID || rankOf(s) != RANK_SHELF) continue;
            shelves = true;
            for (Video v : s.videos) {
                if (v.videoId == null || seen.add(v.videoId)) merged.add(v);
            }
        }
        Section home = mSections.get(HOME_ID);
        if (!shelves) {
            if (home != null) mSections.remove(HOME_ID);
            return;
        }
        if (home == null) {
            home = new Section(HOME_ID, getString(R.string.maxtube_channel_home));
            mSections.put(HOME_ID, home);
        }
        home.videos.clear();
        home.videos.addAll(merged);
        Section active = mSections.get(mActiveSectionId);
        if (active != null && rankOf(active) == RANK_SHELF) mActiveSectionId = HOME_ID;
    }

    /** MAXTUBE(sort chips): Latest / Popular / Oldest, built once. */
    private void setupSortChips() {
        mSortChips = findViewById(R.id.maxtube_sort_chips);
        if (mSortChips == null) return;
        int[] labels = {R.string.maxtube_sort_latest, R.string.maxtube_sort_popular, R.string.maxtube_sort_oldest};
        float dp = getResources().getDisplayMetrics().density;
        for (int i = 0; i < labels.length; i++) {
            final int idx = i;
            TextView chip = new TextView(this);
            chip.setText(labels[i]);
            chip.setTextSize(14);
            chip.setGravity(android.view.Gravity.CENTER);
            chip.setPadding(Math.round(14 * dp), 0, Math.round(14 * dp), 0);
            android.widget.LinearLayout.LayoutParams lp = new android.widget.LinearLayout.LayoutParams(
                    android.view.ViewGroup.LayoutParams.WRAP_CONTENT, Math.round(32 * dp));
            lp.setMarginEnd(Math.round(8 * dp));
            chip.setLayoutParams(lp);
            chip.setOnClickListener(v -> onSortChip(idx));
            mSortChips.addView(chip);
        }
        paintSortChips();
    }

    private void paintSortChips() {
        if (mSortChips == null) return;
        int on = androidx.core.content.ContextCompat.getColor(this, R.color.mobile_color_on_surface);
        int bg = androidx.core.content.ContextCompat.getColor(this, R.color.mobile_color_background);
        float dp = getResources().getDisplayMetrics().density;
        Section shown = mSections.get(mActiveSectionId);
        int sel = shown != null && shown.shorts ? mSortChipShorts : mSortChip;
        for (int i = 0; i < mSortChips.getChildCount(); i++) {
            TextView chip = (TextView) mSortChips.getChildAt(i);
            boolean picked = i == sel;
            android.graphics.drawable.GradientDrawable d = new android.graphics.drawable.GradientDrawable();
            d.setCornerRadius(10 * dp);
            d.setColor(picked ? on : (on & 0x00FFFFFF) | 0x1F000000);
            chip.setBackground(d);
            chip.setTextColor(picked ? bg : on);
            chip.setTypeface(android.graphics.Typeface.create(android.graphics.Typeface.DEFAULT,
                    picked ? android.graphics.Typeface.BOLD : android.graphics.Typeface.NORMAL));
        }
    }

    private void onSortChip(int idx) {
        Section active = mSections.get(mActiveSectionId);
        boolean shorts = active != null && active.shorts; // MAXTUBE: the Shorts tab sorts its own shorts
        Section target = shorts ? active : null;
        if (!shorts) {
            for (Section s : tabSections()) {
                if (rankOf(s) == RANK_VIDEOS) {
                    target = s;
                    break;
                }
            }
        }
        String channelId = sortChannelId();
        if (target == null || mPresenter == null || channelId == null || idx == (shorts ? mSortChipShorts : mSortChip)) return;
        if (shorts) {
            mSortChipShorts = idx;
        } else {
            mSortChip = idx;
        }
        paintSortChips();
        mSortTargetId = target.id;
        if (shorts) {
            mPresenter.sortChannelShortsBy(channelId, idx);
        } else {
            mPresenter.sortChannelBy(channelId, idx);
        }
    }

    /** MAXTUBE(shorts speed): the short whose video was last resolved ahead of a tap. */
    @Nullable
    private String mShortPrefetched;

    /**
     * MAXTUBE(shorts speed, owner 2026-12-10: "the first short takes long to open"): resolve a short's
     * video (MeeTube's speculative /player prefetch) before the tap; the tap then opens from the cache.
     */
    private void prefetchShort(@Nullable Video v) {
        if (v == null || v.videoId == null || v.isLocal() || isFinishing() || v.videoId.equals(mShortPrefetched)) return;
        try {
            if (com.liskovsoft.smartyoutubetv2.common.misc.MediaServiceManager.instance().speculativePrefetchFormatInfo(v)) {
                mShortPrefetched = v.videoId;
            }
        } catch (Throwable ignored) {
        }
    }

    /** MAXTUBE(shorts speed): the Shorts tab on screen - its first short is the likeliest tap. */
    private void prefetchFirstShort(@Nullable Section active) {
        if (active == null || !active.shorts || active.videos.isEmpty()) return;
        Video first = active.videos.get(0);
        mGrid.postDelayed(() -> {
            if (mSections.get(mActiveSectionId) == active) prefetchShort(first);
        }, 400);
    }

    /** MAXTUBE(shorts speed): a finger resting on a short starts its video at once (a scroll does not). */
    private void setupShortsPrefetch() {
        final float slop = android.view.ViewConfiguration.get(this).getScaledTouchSlop();
        final float[] down = new float[2];
        final Video[] pressed = {null};
        final Runnable fire = () -> prefetchShort(pressed[0]);
        mGrid.addOnItemTouchListener(new RecyclerView.SimpleOnItemTouchListener() {
            @Override
            public boolean onInterceptTouchEvent(@NonNull RecyclerView rv, @NonNull MotionEvent e) {
                try {
                    int action = e.getActionMasked();
                    if (action == MotionEvent.ACTION_DOWN) {
                        rv.removeCallbacks(fire);
                        pressed[0] = null;
                        Section active = mSections.get(mActiveSectionId);
                        View child = rv.findChildViewUnder(e.getX(), e.getY());
                        int pos = child != null ? rv.getChildAdapterPosition(child) : RecyclerView.NO_POSITION;
                        List<Video> list = mAdapter.getCurrentList();
                        if (active != null && active.shorts && pos >= 0 && pos < list.size()) {
                            pressed[0] = list.get(pos);
                            down[0] = e.getX();
                            down[1] = e.getY();
                            rv.postDelayed(fire, 40);
                        }
                    } else if (action == MotionEvent.ACTION_MOVE) {
                        if (Math.abs(e.getX() - down[0]) > slop || Math.abs(e.getY() - down[1]) > slop) rv.removeCallbacks(fire);
                    } else if (action == MotionEvent.ACTION_CANCEL) {
                        rv.removeCallbacks(fire);
                    }
                } catch (Throwable ignored) {
                }
                return false; // only watches: the tiles' own taps and scrolling are unchanged
            }
        });
    }

    /** MAXTUBE(sort chips): shown on the Videos and Shorts tabs; the cards move down by the chips' height. */
    private void updateSortChips(@Nullable Section active) {
        prefetchFirstShort(active); // MAXTUBE(shorts speed)
        if (mSortChips == null) return;
        paintSortChips();
        boolean show = active != null && !mSearchOpen && (active.shorts || rankOf(active) == RANK_VIDEOS)
                && mTabsSpace.getVisibility() == View.VISIBLE;
        if (show == mChipsShown) return;
        mChipsShown = show;
        mSortChips.setVisibility(show ? View.VISIBLE : View.GONE);
        float dp = getResources().getDisplayMetrics().density;
        int extra = show ? Math.round(44 * dp) : 0;
        int base = Math.round(104 * dp);
        android.view.ViewGroup.LayoutParams sp = mTabsSpace.getLayoutParams();
        sp.height = Math.round(48 * dp) + extra;
        mTabsSpace.setLayoutParams(sp);
        View frame = (View) mSwipe.getParent();
        android.view.ViewGroup.MarginLayoutParams fp = (android.view.ViewGroup.MarginLayoutParams) frame.getLayoutParams();
        fp.topMargin = -(base + extra);
        frame.setLayoutParams(fp);
        mGrid.setPadding(mGrid.getPaddingLeft(), base + extra, mGrid.getPaddingRight(), mGrid.getPaddingBottom());
        mPeek.setPadding(mPeek.getPaddingLeft(), base + extra, mPeek.getPaddingRight(), mPeek.getPaddingBottom());
    }

''' + NEW_REBUILD

PRES = r'''    /** MAXTUBE(sort chips): Latest / Popular / Oldest straight from a chip - YouTube's sort options 0 / 1 / 2. */
    public void sortChannelBy(String channelId, int index) {
        sortChannel(channelId, index, false);
    }

    /** MAXTUBE(sort chips): the channel's Shorts tab, Latest / Popular / Oldest. */
    public void sortChannelShortsBy(String channelId, int index) {
        sortChannel(channelId, index, true);
    }

    private void sortChannel(String channelId, int index, boolean shorts) {
        if (channelId == null || index < 0) {
            return;
        }
        RxHelper.disposeActions(mSortAction);
        LoadingManager.showLoading(getContext(), true);
        boolean[] sorted = {false};
        String[] names = {"latest", "popular", "oldest"};
        String loaded = mChannelId != null && mChannelId.startsWith("UC") && !mChannelId.equals(channelId) ? mChannelId : null;
        mSortAction = (shorts ? getContentService().getChannelShortsSortingOptionsObserve(channelId)
                : getContentService().getChannelSortingOptionsObserve(channelId))
                .onErrorReturnItem(new ArrayList<>())
                .flatMap(items -> loaded == null || (items != null && !items.isEmpty()) ? Observable.just(items)
                        : (shorts ? getContentService().getChannelShortsSortingOptionsObserve(loaded) // MAXTUBE(sort fix): the page's own channel
                        : getContentService().getChannelSortingOptionsObserve(loaded)))
                .flatMap(items -> {
                    if (items == null || items.isEmpty()) {
                        return Observable.<MediaGroup>empty();
                    }
                    MediaGroup pick = index < items.size() ? items.get(index) : null;
                    for (MediaGroup g : items) { // English titles: match by name, else YouTube's order
                        if (index < names.length && g != null && g.getTitle() != null
                                && g.getTitle().toLowerCase().startsWith(names[index])) {
                            pick = g;
                            break;
                        }
                    }
                    return pick != null ? getContentService().continueGroupObserve(pick) : Observable.<MediaGroup>empty();
                })
                .subscribe(mediaGroup -> {
                    if (getView() == null || mediaGroup == null || mediaGroup.isEmpty()) {
                        return;
                    }
                    sorted[0] = true;
                    LoadingManager.showLoading(getContext(), false);
                    VideoGroup replace = VideoGroup.from(mediaGroup);
                    replace.setId(144);
                    replace.setPosition(0);
                    replace.setAction(VideoGroup.ACTION_REPLACE);
                    getView().update(replace);
                    if (!shorts) {
                        mSortIdx = index;
                    }
                }, this::onSortFailed, () -> {
                    if (!sorted[0]) {
                        onSortFailed(null);
                    }
                });
    }

    private void onSortFailed(Throwable error) {'''

COMMUNITY = """        <!-- MAXTUBE: YouTube's Community pill beside Subscribe, opens the channel's posts -->
        <TextView
            android:id="@+id/maxtube_channel_community"
            android:layout_width="0dp"
            android:layout_height="48dp"
            android:layout_marginStart="8dp"
            android:layout_weight="1"
            android:background="@drawable/maxtube_community_pill"
            android:fontFamily="?attr/appFontMedium"
            android:gravity="center"
            android:maxLines="1"
            android:text="@string/maxtube_channel_community"
            android:textColor="@color/mobile_color_on_surface"
            android:textSize="14sp" />

"""

PILL_XML = """<?xml version="1.0" encoding="utf-8"?>
<!-- MAXTUBE: the Community pill - glass fill like the bell, lit on a press. -->
<inset xmlns:android="http://schemas.android.com/apk/res/android" android:insetTop="4dp" android:insetBottom="4dp">
    <layer-list>
        <item>
            <shape android:shape="rectangle">
                <corners android:radius="100dp"/>
                <solid android:color="@color/meetube_glass_fill"/>
                <stroke android:width="0.5dp" android:color="@color/meetube_glass_stroke"/>
            </shape>
        </item>
        <item>
            <selector android:enterFadeDuration="90" android:exitFadeDuration="380">
                <item android:state_pressed="true">
                    <shape android:shape="rectangle">
                        <corners android:radius="100dp"/>
                        <gradient android:angle="270" android:startColor="@color/glass_press_top" android:endColor="@color/glass_press_bottom"/>
                        <stroke android:width="0.5dp" android:color="@color/glass_press_rim"/>
                    </shape>
                </item>
                <item android:drawable="@android:color/transparent"/>
            </selector>
        </item>
    </layer-list>
</inset>
"""

REBUILD_END = "        mSuppressTabCallback = false;\n    }\n"

LAYOUT_OLD = re.compile(r'(\n([ \t]*)<com\.google\.android\.material\.tabs\.TabLayout\s+android:id="@\+id/mobile_channel_tabs".*?/>)', re.S)


def apply(root, rd, wr, warn):
    act, lay, pres, head = root / ACT, root / LAYOUT, root / PRESENTER, root / HEADER
    if not (act.is_file() and lay.is_file() and pres.is_file() and head.is_file()):
        warn("channel tabs: MeeTube's channel files moved; channel page unchanged")
        return
    a, l, p, h = rd(act), rd(lay), rd(pres), rd(head)
    ci, cs, cb = root / CORE_IFACE, root / CORE_SVC, root / CORE_BROWSE
    if not (ci.is_file() and cs.is_file() and cb.is_file()):
        warn("channel tabs: MediaServiceCore's channel files moved; channel page unchanged")
        return
    ti, ts, tb = rd(ci), rd(cs), rd(cb)
    # each file keeps its own line endings (some of MediaServiceCore's are CRLF)
    nl = lambda t, x: x.replace("\n", "\r\n") if "\r\n" in t else x
    IO, IN, SO, SN, BO, BN = (nl(ti, IFACE_OLD), nl(ti, IFACE_NEW), nl(ts, SVC_OLD), nl(ts, SVC_NEW),
                              nl(tb, BROWSE_OLD), nl(tb, BROWSE_NEW))
    if (ti.count(IO) != 1 or ts.count(SO) != 1 or tb.count(BO) != 1
            or "fun getChannelShortsQuery(" not in rd(cb.parent / "BrowseApiHelper.kt")
            or "getChannelSortingOptionsWeb" not in tb or "ChipMediaGroup" not in tb):
        warn("channel tabs: MediaServiceCore's sort code moved; channel page unchanged")
        return
    bell = "        <!-- MEETUBE(issue #239): the new-uploads bell"
    if h.count(bell) != 1 or 'android:id="@+id/mobile_channel_subscribe"' not in h:
        warn("channel tabs: channel header moved; channel page unchanged")
        return
    h = h.replace(bell, COMMUNITY + bell)
    REBUILD_OLD = None
    edits = [
        ("field", "    private static final int SORTED_GROUP_ID = 144;\n", FIELDS),
        ("helpers", REBUILD_OLD, HELPERS),
        ("tab link", "                if (mSuppressTabCallback || !(tab.getTag() instanceof Integer)) {",
         "                if (!mSuppressTabCallback && tab.getTag() != null && !(tab.getTag() instanceof Integer)) {\n"
         "                    openLinkTab(tab.getTag()); // MAXTUBE(channel tabs): Live, Playlists, Posts ... open their page\n"
         "                    return;\n                }\n"
         "                if (mSuppressTabCallback || !(tab.getTag() instanceof Integer)) {"),
        ("swipe commit", "boolean commit = dx != 0 && target >= 0 && target < mTabs.getTabCount()\n",
         "boolean commit = dx != 0 && target >= 0 && target < mTabs.getTabCount() && isSectionTab(target)\n"),
        ("swipe peek", "        if (dx == 0 || width == 0 || target < 0 || target >= mTabs.getTabCount()) {",
         "        if (dx == 0 || width == 0 || target < 0 || target >= mTabs.getTabCount() || !isSectionTab(target)) {"),
        ("posts pill", "        findViewById(R.id.mobile_channel_posts).setVisibility(bar);",
         "        findViewById(R.id.mobile_channel_posts).setVisibility(View.GONE); // MAXTUBE: Posts is a tab + Community pill"),
        ("search target", "        for (Section tab : mSections.values()) {\n            if (!tab.shorts) {",
         "        for (Section tab : tabSections()) { // MAXTUBE: Videos, never Home\n            if (!tab.shorts && tab.id != HOME_ID) {"),
        ("sort pill", "        sort.setVisibility(active != null && !active.shorts && !mSearchOpen ? View.VISIBLE : View.GONE);",
         "        sort.setVisibility(View.GONE); // MAXTUBE: the Latest / Popular / Oldest chips instead\n        updateSortChips(active);"),
        ("search sort", "        findViewById(R.id.mobile_channel_sort).setVisibility(!open && active != null && !active.shorts ? View.VISIBLE : View.GONE);",
         "        findViewById(R.id.mobile_channel_sort).setVisibility(View.GONE);\n        updateSortChips(active);"),
        ("show active", "            if (id == mActiveSectionId) {\n                showActiveSection(false);",
         "            if (id == mActiveSectionId || (mActiveSectionId == HOME_ID && mSections.get(id) != null\n"
         "                    && rankOf(mSections.get(id)) == RANK_SHELF)) {\n                showActiveSection(false);"),
        ("clear", "            mSections.clear();\n", "            mSections.clear();\n            mSortChip = 0; // MAXTUBE(sort chips)\n            mSortChipShorts = 0;\n"),
        ("setup", "        setupChannelSearch();\n\n        mPresenter = ChannelPresenter.instance(this);",
         "        setupChannelSearch();\n        setupSortChips(); // MAXTUBE\n        setupShortsPrefetch(); // MAXTUBE\n"
         "        findViewById(R.id.mobile_channel_posts).setVisibility(View.GONE);\n"
         "        findViewById(R.id.maxtube_channel_community).setOnClickListener(v -> // MAXTUBE: Community pill\n"
         "                MobileChannelPostsActivity.open(this, sortChannelId(), mTitleView.getText().toString()));\n"
         "\n        mPresenter = ChannelPresenter.instance(this);"),
        # MAXTUBE(sort fix, owner 2026-12-11): a channel page brought back to the front (REORDER_TO_FRONT skips onCreate)
        # takes the presenter back, so the Latest / Popular / Oldest result reaches the page on screen.
        ("resume view", "        if (mPresenter != null) {\n            mPresenter.onViewResumed();",
         "        if (mPresenter != null) {\n            mPresenter.setView(this); // MAXTUBE(sort fix)\n            mPresenter.onViewResumed();"),
    ]
    LIST_OLD = "com.newtube.mobile.ui.browse.HomeLayout.isVideoList(this, com.newtube.mobile.ui.browse.HomeLayout.PAGE_CHANNELS)"
    if a.count(LIST_OLD) != 2:
        warn("channel tabs: list layout call moved; channel page unchanged")
        return
    a = a.replace(LIST_OLD, "channelList()")
    i = a.find("    private void rebuildTabs() {")
    j = a.find(REBUILD_END, i)
    if i < 0 or j < 0:
        warn("channel tabs: rebuildTabs moved; channel page unchanged")
        return
    REBUILD_OLD = a[i:j + len(REBUILD_END)]
    edits[1] = ("helpers", REBUILD_OLD, HELPERS)
    for name, old, new in edits:
        if a.count(old) != 1:
            warn(f"channel tabs: '{name}' not found once in MobileChannelActivity; channel page unchanged")
            return
        a = a.replace(old, new)
    old_p = "    private void onSortFailed(Throwable error) {"
    if p.count(old_p) != 1 or "getChannelSortingOptionsObserve" not in p or "continueGroupObserve" not in p:
        warn("channel tabs: ChannelPresenter sort code moved; channel page unchanged")
        return
    p = p.replace(old_p, PRES)
    # MAXTUBE(sort fix): a channel opened by id (a link, a post) after one opened from a video or short kept that
    # video as "the channel", so its id - and the Latest / Popular / Oldest sort - stayed the earlier channel's.
    stale_old = "        mChannelId = channelId;\n\n        if (getView() != null) {\n            getView().clear();\n"
    stale_new = ("        mChannelId = channelId;\n"
                 "        if (mChannel != null && mChannel.channelId != null && !channelId.equals(mChannel.channelId)) {\n"
                 "            mChannel = null; // MAXTUBE(sort fix): another channel than the video's\n        }\n"
                 "\n        if (getView() != null) {\n            getView().clear();\n")
    if "\r\n" in p:
        stale_old, stale_new = stale_old.replace("\n", "\r\n"), stale_new.replace("\n", "\r\n")
    if p.count(stale_old) != 1 or "import java.util.ArrayList;" not in p:
        warn("channel tabs: ChannelPresenter.openChannel moved; channel page unchanged")
        return
    p = p.replace(stale_old, stale_new)
    m = LAYOUT_OLD.search(l)
    if not m:
        warn("channel tabs: TabLayout not found in the channel layout; channel page unchanged")
        return
    ind = m.group(2)
    l = l[:m.start(1)] + (
        f'\n{ind}<LinearLayout\n{ind}    android:layout_width="match_parent"\n{ind}    android:layout_height="wrap_content"\n'
        f'{ind}    android:orientation="vertical">\n' + m.group(1).replace("\n", "\n    ") +
        f'\n\n{ind}    <!-- MAXTUBE(sort chips): Latest / Popular / Oldest, filled in code -->\n'
        f'{ind}    <LinearLayout\n{ind}        android:id="@+id/maxtube_sort_chips"\n'
        f'{ind}        android:layout_width="match_parent"\n{ind}        android:layout_height="44dp"\n'
        f'{ind}        android:gravity="center_vertical"\n{ind}        android:orientation="horizontal"\n'
        f'{ind}        android:paddingStart="12dp"\n{ind}        android:visibility="gone" />\n{ind}</LinearLayout>'
    ) + l[m.end(1):]
    wr(ci, ti.replace(IO, IN))
    wr(cs, ts.replace(SO, SN))
    wr(cb, tb.replace(BO, BN))
    wr(act, a)
    wr(pres, p)
    wr(lay, l)
    wr(head, h)
    wr(root / PILL, PILL_XML)
    for path, home, latest, popular, oldest, community in (
            (root / STRINGS, "Home", "Latest", "Popular", "Oldest", "Community"),
            (root / STRINGS_BN, "হোম", "সর্বশেষ", "জনপ্রিয়", "পুরনো", "কমিউনিটি")):
        path.parent.mkdir(parents=True, exist_ok=True)
        wr(path, '<?xml version="1.0" encoding="utf-8"?>\n<resources>\n'
                 f'    <string name="maxtube_channel_home">{home}</string>\n'
                 f'    <string name="maxtube_sort_latest">{latest}</string>\n'
                 f'    <string name="maxtube_sort_popular">{popular}</string>\n'
                 f'    <string name="maxtube_sort_oldest">{oldest}</string>\n'
                 f'    <string name="maxtube_channel_community">{community}</string>\n</resources>\n')
    print("channel tabs: list look, Home / Videos / Shorts / Live / Playlists / ... / Posts tabs, Latest / Popular / Oldest chips (Videos + Shorts), Community pill")
