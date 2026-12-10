"""MaxTube channel page like YouTube's (owner 2026-12-10), applied by maxtube_patch.py.

Tabs in YouTube's order: Home (the channel's own shelves - "For You", "Popular videos", ... - together),
Videos, Shorts, Live, Playlists, then the rest. The Videos tab gets YouTube's Latest / Popular / Oldest
chips under the tabs (the old Sort pill is hidden). Posts stays at the top. All or nothing: if MeeTube's
code moved, nothing is changed and the build only warns.
"""
import re

ACT = "mobile/src/stmobile/java/com/newtube/mobile/ui/channel/MobileChannelActivity.java"
LAYOUT = "mobile/src/stmobile/res/layout/activity_mobile_channel.xml"
PRESENTER = "common/src/main/java/com/liskovsoft/smartyoutubetv2/common/app/presenters/ChannelPresenter.java"
STRINGS = "mobile/src/stmobile/res/values/maxtube_channel.xml"
STRINGS_BN = "mobile/src/stmobile/res/values-bn/maxtube_channel.xml"

FIELDS = '''    private static final int SORTED_GROUP_ID = 144;
    /** MAXTUBE(channel tabs): the Home tab - the channel's shelves together, like YouTube's Home. */
    private static final int HOME_ID = -900;
    private static final int RANK_HOME = 0, RANK_VIDEOS = 1, RANK_SHORTS = 2, RANK_LIVE = 3, RANK_PLAYLISTS = 4,
            RANK_OTHER = 5, RANK_SHELF = 9;
    /** MAXTUBE(sort chips): Latest / Popular / Oldest under the tabs, on the Videos tab. */
    @Nullable
    private android.view.ViewGroup mSortChips;
    private int mSortChip;
    private boolean mChipsShown;
'''

HELPERS = r'''    /** MAXTUBE(channel tabs): where a section goes - YouTube's tabs first, the shelves into Home. */
    private int rankOf(Section s) {
        if (s.id == HOME_ID) return RANK_HOME;
        if (s.shorts) return RANK_SHORTS;
        String t = s.title == null ? "" : s.title.trim().toLowerCase(java.util.Locale.ROOT);
        if (t.isEmpty()) return ChannelTabShortcuts.isShortcutRow(s.videos) ? RANK_OTHER : RANK_VIDEOS;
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
        for (int i = 0; i < mSortChips.getChildCount(); i++) {
            TextView chip = (TextView) mSortChips.getChildAt(i);
            boolean picked = i == mSortChip;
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
        Section videos = null;
        for (Section s : tabSections()) {
            if (rankOf(s) == RANK_VIDEOS) {
                videos = s;
                break;
            }
        }
        String channelId = sortChannelId();
        if (videos == null || mPresenter == null || channelId == null || idx == mSortChip) return;
        mSortChip = idx;
        paintSortChips();
        mSortTargetId = videos.id;
        mPresenter.sortChannelBy(channelId, idx);
    }

    /** MAXTUBE(sort chips): shown on the Videos tab; the cards move down by the chips' height. */
    private void updateSortChips(@Nullable Section active) {
        if (mSortChips == null) return;
        paintSortChips();
        boolean show = active != null && !mSearchOpen && !active.shorts && rankOf(active) == RANK_VIDEOS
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

    private void rebuildTabs() {'''

PRES = r'''    /** MAXTUBE(sort chips): Latest / Popular / Oldest straight from a chip - YouTube's sort options 0 / 1 / 2. */
    public void sortChannelBy(String channelId, int index) {
        if (channelId == null || index < 0) {
            return;
        }
        RxHelper.disposeActions(mSortAction);
        LoadingManager.showLoading(getContext(), true);
        boolean[] sorted = {false};
        String[] names = {"latest", "popular", "oldest"};
        mSortAction = getContentService().getChannelSortingOptionsObserve(channelId)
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
                    mSortIdx = index;
                }, this::onSortFailed, () -> {
                    if (!sorted[0]) {
                        onSortFailed(null);
                    }
                });
    }

    private void onSortFailed(Throwable error) {'''

LAYOUT_OLD = re.compile(r'(\n([ \t]*)<com\.google\.android\.material\.tabs\.TabLayout\s+android:id="@\+id/mobile_channel_tabs".*?/>)', re.S)


def apply(root, rd, wr, warn):
    act, lay, pres = root / ACT, root / LAYOUT, root / PRESENTER
    if not (act.is_file() and lay.is_file() and pres.is_file()):
        warn("channel tabs: MeeTube's channel files moved; channel page unchanged")
        return
    a, l, p = rd(act), rd(lay), rd(pres)
    edits = [
        ("field", "    private static final int SORTED_GROUP_ID = 144;\n", FIELDS),
        ("helpers", "    private void rebuildTabs() {", HELPERS),
        ("rebuild loop", "        int index = 0;\n        for (Section section : mSections.values()) {",
         "        refreshHome(); // MAXTUBE(channel tabs)\n        List<Section> shownTabs = tabSections();\n"
         "        int index = 0;\n        for (Section section : shownTabs) {"),
        ("rebuild count", "        while (mTabs.getTabCount() > mSections.size()) {", "        while (mTabs.getTabCount() > shownTabs.size()) {"),
        ("rebuild visible", "mTabs.setVisibility(mSections.size() > 1 ? View.VISIBLE : View.GONE);",
         "mTabs.setVisibility(shownTabs.size() > 1 ? View.VISIBLE : View.GONE);"),
        ("search target", "        for (Section tab : mSections.values()) {\n            if (!tab.shorts) {",
         "        for (Section tab : tabSections()) { // MAXTUBE: Videos, never Home\n            if (!tab.shorts && tab.id != HOME_ID) {"),
        ("sort pill", "        sort.setVisibility(active != null && !active.shorts && !mSearchOpen ? View.VISIBLE : View.GONE);",
         "        sort.setVisibility(View.GONE); // MAXTUBE: the Latest / Popular / Oldest chips instead\n        updateSortChips(active);"),
        ("search sort", "        findViewById(R.id.mobile_channel_sort).setVisibility(!open && active != null && !active.shorts ? View.VISIBLE : View.GONE);",
         "        findViewById(R.id.mobile_channel_sort).setVisibility(View.GONE);\n        updateSortChips(active);"),
        ("show active", "            if (id == mActiveSectionId) {\n                showActiveSection(false);",
         "            if (id == mActiveSectionId || (mActiveSectionId == HOME_ID && mSections.get(id) != null\n"
         "                    && rankOf(mSections.get(id)) == RANK_SHELF)) {\n                showActiveSection(false);"),
        ("clear", "            mSections.clear();\n", "            mSections.clear();\n            mSortChip = 0; // MAXTUBE(sort chips)\n"),
        ("setup", "        setupChannelSearch();\n\n        mPresenter = ChannelPresenter.instance(this);",
         "        setupChannelSearch();\n        setupSortChips(); // MAXTUBE\n\n        mPresenter = ChannelPresenter.instance(this);"),
    ]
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
    wr(act, a)
    wr(pres, p)
    wr(lay, l)
    for path, home, latest, popular, oldest in (
            (root / STRINGS, "Home", "Latest", "Popular", "Oldest"),
            (root / STRINGS_BN, "হোম", "সর্বশেষ", "জনপ্রিয়", "পুরনো")):
        path.parent.mkdir(parents=True, exist_ok=True)
        wr(path, '<?xml version="1.0" encoding="utf-8"?>\n<resources>\n'
                 f'    <string name="maxtube_channel_home">{home}</string>\n'
                 f'    <string name="maxtube_sort_latest">{latest}</string>\n'
                 f'    <string name="maxtube_sort_popular">{popular}</string>\n'
                 f'    <string name="maxtube_sort_oldest">{oldest}</string>\n</resources>\n')
    print("channel tabs: Home / Videos / Shorts / Live / Playlists + Latest / Popular / Oldest chips")
