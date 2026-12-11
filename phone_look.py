"""MaxTube look like the official app (owner 2026-12-11, from his screen recording of YouTube):

* Opening the app: after the logo, a small ▶ with a thin line beside it that fills red while Home loads
  (LaunchSplash style LINE, the default for everyone; still a choice in Settings > Launch animation).
* Pull to refresh: the cards stay on screen (a playing preview keeps playing) with only the small spinner
  over them, and the new cards replace them in one go - no empty page with grey placeholders in between.
"""

LINE_CLASS = r'''
    /** MAXTUBE(launch line): YouTube-style opening, a small play with a thin line filling red. */
    public static final int LINE = 6;
    private static final String STYLE_MX = "style_mx";
    private static LaunchLine sLine;

    private static void playLine(Activity activity) {
        LaunchLine line = new LaunchLine(activity);
        line.setBackgroundColor(ContextCompat.getColor(activity, R.color.mobile_color_background));
        line.setClickable(true); // nothing under it takes a tap before it is gone
        ((ViewGroup) activity.getWindow().getDecorView()).addView(line,
                new ViewGroup.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT));
        sLine = line;
        line.start();
        line.postDelayed(LaunchSplash::ready, 2500); // Home slow: the skeleton takes over
    }

    /** Home's first cards are on screen: the line fills up and leaves. Any thread. */
    public static void ready() {
        LaunchLine line = sLine;
        if (line == null) {
            return;
        }
        sLine = null;
        line.post(line::finish);
    }

    private static final class LaunchLine extends android.view.View {
        private final android.graphics.Paint mPaint = new android.graphics.Paint(android.graphics.Paint.ANTI_ALIAS_FLAG);
        private final android.graphics.Path mPlay = new android.graphics.Path();
        private final float mDp;
        private final int mInk;
        private final int mTrack;
        private float mGrow;
        private float mFill;
        private long mStart;
        private boolean mFinishing;

        LaunchLine(Context context) {
            super(context);
            mDp = context.getResources().getDisplayMetrics().density;
            int bg = ContextCompat.getColor(context, R.color.mobile_color_background);
            boolean dark = androidx.core.graphics.ColorUtils.calculateLuminance(bg) < 0.5;
            mInk = dark ? 0xFFF1F1F1 : 0xFF0F0F0F;
            mTrack = dark ? 0x40FFFFFF : 0x33000000;
            mPaint.setStrokeCap(android.graphics.Paint.Cap.ROUND);
        }

        void start() {
            mStart = android.os.SystemClock.uptimeMillis();
            android.animation.ValueAnimator grow = android.animation.ValueAnimator.ofFloat(0f, 1f).setDuration(300);
            grow.setInterpolator(new android.view.animation.DecelerateInterpolator());
            grow.addUpdateListener(a -> {
                mGrow = (float) a.getAnimatedValue();
                invalidate();
            });
            grow.start();
            android.animation.ValueAnimator fill = android.animation.ValueAnimator.ofFloat(0f, 0.85f).setDuration(1800);
            fill.setStartDelay(150);
            fill.setInterpolator(new android.view.animation.DecelerateInterpolator(1.5f));
            fill.addUpdateListener(a -> {
                if (!mFinishing) {
                    mFill = (float) a.getAnimatedValue();
                    invalidate();
                }
            });
            fill.start();
        }

        void finish() {
            long wait = Math.max(0, 650 - (android.os.SystemClock.uptimeMillis() - mStart));
            postDelayed(() -> {
                mFinishing = true;
                android.animation.ValueAnimator end = android.animation.ValueAnimator.ofFloat(mFill, 1f).setDuration(160);
                end.addUpdateListener(a -> {
                    mFill = (float) a.getAnimatedValue();
                    invalidate();
                });
                end.start();
                animate().alpha(0f).setStartDelay(150).setDuration(FADE_MS).setInterpolator(Motion.STANDARD)
                        .withEndAction(() -> {
                            if (getParent() instanceof ViewGroup) {
                                ((ViewGroup) getParent()).removeView(this);
                            }
                        });
            }, wait);
        }

        @Override
        protected void onDraw(android.graphics.Canvas canvas) {
            float d = mDp;
            float len = (36 + 104 * mGrow) * d;
            float tri = 10 * d;
            float gap = 7 * d;
            float x0 = (getWidth() - (tri + gap + len)) / 2f;
            float cy = getHeight() / 2f;
            mPlay.reset();
            mPlay.moveTo(x0, cy - 5.5f * d);
            mPlay.lineTo(x0 + tri, cy);
            mPlay.lineTo(x0, cy + 5.5f * d);
            mPlay.close();
            mPaint.setStyle(android.graphics.Paint.Style.FILL);
            mPaint.setColor(mInk);
            canvas.drawPath(mPlay, mPaint);
            float lx = x0 + tri + gap;
            mPaint.setStyle(android.graphics.Paint.Style.STROKE);
            mPaint.setStrokeWidth(2.5f * d);
            mPaint.setColor(mTrack);
            canvas.drawLine(lx, cy, lx + len, cy, mPaint);
            if (mFill > 0f) {
                mPaint.setColor(0xFFFF0033);
                canvas.drawLine(lx, cy, lx + len * mFill, cy, mPaint);
            }
        }
    }
'''

PREVIEW = '''<?xml version="1.0" encoding="utf-8"?>
<!-- MAXTUBE(launch line): the Settings preview of the opening line. -->
<vector xmlns:android="http://schemas.android.com/apk/res/android"
    android:width="96dp" android:height="96dp" android:viewportWidth="240" android:viewportHeight="240">
    <path android:fillColor="#FF808080" android:pathData="M52,108 L74,120 L52,132 Z" />
    <path android:strokeColor="#40808080" android:strokeWidth="6" android:strokeLineCap="round" android:pathData="M90,120 L190,120" />
    <path android:strokeColor="#FFFF0033" android:strokeWidth="6" android:strokeLineCap="round" android:pathData="M90,120 L150,120" />
</vector>
'''


def _edit(text, edits, warn, what):
    for old, new in edits:
        if text.count(old) != 1:
            warn(what)
            return None
        text = text.replace(old, new)
    return text


def apply_launch_line(root, rd, wr, warn):
    base = root / "mobile/src/stmobile"
    ls = base / "java/com/newtube/mobile/ui/common/LaunchSplash.java"
    ap = base / "java/com/newtube/mobile/ui/settings/AppPages.java"
    lm = base / "java/com/newtube/mobile/LaunchMilestones.java"
    if not (ls.is_file() and ap.is_file() and lm.is_file()):
        warn("launch line: MeeTube's launch files moved; the old launch animation stays")
        return
    s = _edit(rd(ls), [
        ("        return prefs(context).getInt(STYLE, GLASS_TILE);",
         "        return prefs(context).getInt(STYLE_MX, LINE); // MAXTUBE: the line for everyone, a new key"),
        ("        prefs(context).edit().putInt(STYLE, style).apply();",
         "        prefs(context).edit().putInt(STYLE_MX, style).apply();"),
        ("        if (style == OFF) {\n            return;\n        }\n",
         "        if (style == OFF) {\n            return;\n        }\n"
         "        if (style == LINE) {\n            playLine(activity);\n            return;\n        }\n"),
    ], warn, "launch line: LaunchSplash changed; the old launch animation stays")
    if s is None:
        return
    end = s.rstrip().rfind("}")
    s = s[:end] + LINE_CLASS + "}\n"
    a = _edit(rd(ap), [
        ("                .option(context.getString(R.string.mobile_launch_glass_tile),",
         "                .option(context.getString(R.string.maxtube_launch_line), context.getString(R.string.maxtube_launch_line_desc), R.drawable.maxtube_launch_line, com.newtube.mobile.ui.common.LaunchSplash.LINE)\n"
         "                .option(context.getString(R.string.mobile_launch_glass_tile),"),
        ("                96, Tiles.SPLASH, Tiles.SPLASH, Tiles.SPLASH, Tiles.SPLASH, Tiles.SPLASH, Tiles.SPLASH));",
         "                96, Tiles.SPLASH, Tiles.SPLASH, Tiles.SPLASH, Tiles.SPLASH, Tiles.SPLASH, Tiles.SPLASH, Tiles.SPLASH));"),
    ], warn, "launch line: Settings' launch list changed; the line works but is not listed")
    m = _edit(rd(lm), [
        ("    public static void onFeedSnapshotPainted(int sectionId, int items) {\n",
         "    public static void onFeedSnapshotPainted(int sectionId, int items) {\n"
         "        if (items > 0) com.newtube.mobile.ui.common.LaunchSplash.ready(); // MAXTUBE(launch line)\n"),
        ("    public static void onFeedFreshBound(int sectionId, int items) {\n",
         "    public static void onFeedFreshBound(int sectionId, int items) {\n"
         "        if (items > 0) com.newtube.mobile.ui.common.LaunchSplash.ready(); // MAXTUBE(launch line)\n"),
    ], warn, "launch line: LaunchMilestones changed; the line leaves after 2.5 s")
    wr(ls, s)
    if a:
        wr(ap, a)
    if m:
        wr(lm, m)
    wr(base / "res/drawable/maxtube_launch_line.xml", PREVIEW)
    for d, name, desc in (("values", "Loading line", "A small play with a thin line filling red, like YouTube"),
                          ("values-bn", "লোডিং লাইন", "YouTube-এর মতো ▶ চিহ্নের পাশে একটি সরু লাল লাইন")):
        path = base / "res" / d / "maxtube_look.xml"
        path.parent.mkdir(parents=True, exist_ok=True)
        wr(path, '<?xml version="1.0" encoding="utf-8"?>\n<resources>\n'
                 f'    <string name="maxtube_launch_line">{name}</string>\n'
                 f'    <string name="maxtube_launch_line_desc">{desc}</string>\n</resources>\n')


def apply_refresh(root, rd, wr, warn):
    f = root / "mobile/src/stmobile/java/com/newtube/mobile/ui/browse/MobileBrowseActivity.java"
    if not f.is_file():
        warn("refresh: MobileBrowseActivity moved; refresh shows the placeholders as before")
        return
    old = ("        if (mPresenter != null) {\n            mPresenter.refresh(false);\n"
           "        } else {\n            mContentSwipe.setRefreshing(false);\n        }\n")
    new = ("        if (mPresenter != null) {\n"
           "            // MAXTUBE(refresh like YouTube): the cards stay with the small spinner over them; the\n"
           "            // presenter's clear is skipped (keepScreenOnClear) and the new cards swap in at once.\n"
           "            if (!mCurrentVideos.isEmpty() && !isDownloadsSectionShowing()) {\n"
           "                mAwaitingFreshContent = true;\n"
           "            }\n"
           "            mPresenter.refresh(false);\n"
           "        } else {\n            mContentSwipe.setRefreshing(false);\n        }\n")
    t = _edit(rd(f), [(old, new)], warn, "refresh: refreshFeed changed; refresh shows the placeholders as before")
    if t:
        wr(f, t)


NOTIFY_METHODS = r'''
    /**
     * MAXTUBE(owner 2026-12-11: "subscribe করা না এমন channel-এর notification কেন আসে?"): only channels in
     * the account's subscribed-channel list notify, whatever else YouTube's feed carries. Ids and
     * "n:" + lower-case names, refreshed every 3 h; null = the list could not be read (no filter).
     */
    private static Set<String> maxtubeSubscribed(Context context) {
        SharedPreferences p = prefs(context);
        Set<String> cached = p.getStringSet("mx_subs", null);
        if (cached != null && System.currentTimeMillis() - p.getLong("mx_subs_at", 0) < 3 * 3600_000L) {
            return cached;
        }
        try {
            MediaGroup channels = YouTubeServiceManager.instance().getContentService().getSubscribedChannels();
            List<MediaItem> list = channels != null ? channels.getMediaItems() : null;
            if (list != null && !list.isEmpty()) {
                Set<String> subs = new java.util.HashSet<>();
                for (MediaItem channel : list) {
                    if (channel == null) {
                        continue;
                    }
                    if (channel.getChannelId() != null) {
                        subs.add(channel.getChannelId());
                    }
                    if (channel.getTitle() != null) {
                        subs.add("n:" + channel.getTitle().trim().toLowerCase());
                    }
                }
                p.edit().putStringSet("mx_subs", subs).putLong("mx_subs_at", System.currentTimeMillis()).apply();
                return subs;
            }
        } catch (Exception e) {
            Log.w(TAG, "subscribed channels: " + e);
        }
        return cached;
    }

    private static boolean maxtubeIsSubscribed(Set<String> subs, MediaItem item) {
        if (subs == null) {
            return true;
        }
        String id = item.getChannelId();
        if (id != null && subs.contains(id)) {
            return true;
        }
        String name = channelName(item.getAuthor());
        return name != null && subs.contains("n:" + name.trim().toLowerCase());
    }
'''


def apply_notify(root, rd, wr, warn):
    f = root / "mobile/src/stmobile/java/com/newtube/mobile/notify/NewUploadsWorker.java"
    if not f.is_file():
        warn("notify: NewUploadsWorker moved; notifications follow YouTube's feed as before")
        return
    t = _edit(rd(f), [
        ("        boolean channelsOn = isChannelsOn(context); // off: still marked seen, so on again starts quiet\n",
         "        boolean channelsOn = isChannelsOn(context); // off: still marked seen, so on again starts quiet\n"
         "        Set<String> subscribed = first ? null : maxtubeSubscribed(context); // MAXTUBE: subscribed only\n"),
        ("            if (!first && channelsOn && !isMuted(muted, item)) {\n",
         "            if (!first && channelsOn && !isMuted(muted, item) && maxtubeIsSubscribed(subscribed, item)) {\n"),
        ("    private static SharedPreferences prefs(Context context) {\n",
         NOTIFY_METHODS.lstrip("\n") + "\n    private static SharedPreferences prefs(Context context) {\n"),
    ], warn, "notify: NewUploadsWorker changed; notifications follow YouTube's feed as before")
    if t:
        wr(f, t)


CARD_EDITS = [
    # the channel picture under the title (YouTube 2026), 12dp in from the edge
    ("""            android:id="@+id/video_avatar"
            android:layout_width="36dp"
            android:layout_height="36dp"
            android:layout_marginStart="4dp"
            android:layout_marginTop="12dp"
            android:background="?attr/selectableItemBackgroundBorderless"
            android:visibility="gone"
            app:layout_constraintStart_toStartOf="parent"
            app:layout_constraintTop_toBottomOf="@id/video_thumbnail_frame" />""",
     """            android:id="@+id/video_avatar"
            android:layout_width="36dp"
            android:layout_height="36dp"
            android:layout_marginStart="12dp"
            android:layout_marginTop="10dp"
            android:background="?attr/selectableItemBackgroundBorderless"
            android:visibility="gone"
            app:layout_constraintStart_toStartOf="parent"
            app:layout_constraintTop_toBottomOf="@+id/video_title" />"""),
    # the title first, across the whole card
    ("""            android:layout_marginStart="12dp"
            android:layout_marginTop="10dp"
            android:layout_marginEnd="4dp"
            android:ellipsize="end"
            android:fontFamily="?attr/appFontMedium"
            android:lineSpacingExtra="2sp"
            android:maxLines="2"
            android:textColor="@color/mobile_color_on_surface"
            android:textSize="16sp"
            app:layout_constraintEnd_toStartOf="@+id/video_overflow"
            app:layout_constraintStart_toEndOf="@id/video_avatar"
            app:layout_constraintTop_toBottomOf="@id/video_thumbnail_frame"
            app:layout_goneMarginStart="4dp\"""",
     """            android:layout_marginStart="12dp"
            android:layout_marginTop="12dp"
            android:layout_marginEnd="12dp"
            android:ellipsize="end"
            android:fontFamily="?attr/appFontMedium"
            android:lineSpacingExtra="2sp"
            android:maxLines="2"
            android:textColor="@color/mobile_color_on_surface"
            android:textSize="16sp"
            app:layout_constraintEnd_toEndOf="parent"
            app:layout_constraintStart_toStartOf="parent"
            app:layout_constraintTop_toBottomOf="@id/video_thumbnail_frame\""""),
    # ⋮ level with the channel line
    ("""            android:layout_marginTop="4dp"
            android:background="@drawable/ripple_round"
            android:contentDescription="@string/mobile_player_more"
            android:padding="8dp"
            android:src="@drawable/ic_mobile_more_vert"
            app:layout_constraintEnd_toEndOf="parent"
            app:layout_constraintTop_toBottomOf="@id/video_thumbnail_frame" />""",
     """            android:layout_marginEnd="4dp"
            android:background="@drawable/ripple_round"
            android:contentDescription="@string/mobile_player_more"
            android:padding="8dp"
            android:src="@drawable/ic_mobile_more_vert"
            app:layout_constraintEnd_toEndOf="parent"
            app:layout_constraintTop_toTopOf="@+id/video_meta"
            app:layout_constraintBottom_toBottomOf="@+id/video_meta" />"""),
    # channel on the first line, views and age on the second, beside the picture
    ("""            android:layout_marginStart="12dp"
            android:layout_marginTop="3dp"
            android:layout_marginEnd="4dp"
            android:layout_marginBottom="10dp"
            android:ellipsize="end"
            android:maxLines="1\"""",
     """            android:layout_marginStart="10dp"
            android:layout_marginTop="10dp"
            android:layout_marginEnd="4dp"
            android:layout_marginBottom="14dp"
            android:ellipsize="end"
            android:lineSpacingExtra="2sp"
            android:maxLines="2\""""),
    ("""            app:layout_constraintTop_toBottomOf="@id/video_title"
            app:layout_goneMarginStart="4dp"
            tools:text="Channel name""",
     """            app:layout_constraintTop_toBottomOf="@id/video_title"
            app:layout_goneMarginStart="12dp"
            tools:text="Channel name"""),
]

TWO_LINE = r"""
        /** MAXTUBE(official look): the channel on the first line, views and age under it (YouTube 2026). */
        private void maxtubeTwoLineMeta() {
            CharSequence text = mMeta.getText();
            int name = channelNameLength();
            if (text == null || name <= 0 || name >= text.length()) {
                return;
            }
            String rest = text.subSequence(name, text.length()).toString();
            String tail = rest.replaceFirst("^\\s*[·•]\\s*", "");
            if (tail.length() == rest.length() || tail.isEmpty()) {
                return;
            }
            mMeta.setText(new android.text.SpannableStringBuilder(text.subSequence(0, name)).append('\n').append(tail));
        }

        /** Length of the channel name that leads the meta line, or 0 when it doesn't lead it. */"""


def apply_official(root, rd, wr, warn):
    """Owner 2026-12-11 (screen recording, official app beside MaxTube): the official look by default."""
    base = root / "mobile/src/stmobile"
    j = base / "java/com/newtube/mobile"
    simple = [
        # flat top bar with Search, square cards, the bottom bar docked flat (MeeTube's YouTube mode)
        (j / "ui/common/YouTubeMode.java", '                .getBoolean("on", false);', '                .getBoolean("on", true); // MAXTUBE: on by default'),
        # icons only in the bottom bar
        (j / "ui/browse/NavTabs.java", "        return prefs(context).getBoolean(KEY_LABELS, true);",
         "        return prefs(context).getBoolean(KEY_LABELS, false); // MAXTUBE: icons only, as YouTube"),
        # the card in the middle plays silently (on Wi-Fi: no one's data spent unasked)
        (j / "ui/browse/HomePreview.java", '        return prefs(context).getInt("home_autoplay", OFF);',
         '        return prefs(context).getInt("home_autoplay", WIFI); // MAXTUBE: as YouTube, on Wi-Fi'),
    ]
    for f, old, new in simple:
        t = rd(f) if f.is_file() else ""
        t = _edit(t, [(old, new)], warn, f"official look: {f.name} changed; that part keeps MeeTube's default")
        if t:
            wr(f, t)

    track = j / "ui/common/GlassChipTrack.java"
    t = _edit(rd(track) if track.is_file() else "", [
        ("                chip.setTextSize(TypedValue.COMPLEX_UNIT_SP, 15);",
         "                chip.setTextSize(TypedValue.COMPLEX_UNIT_SP, 16); // MAXTUBE: as YouTube's tabs"),
        ("                        i == on ? android.graphics.Typeface.BOLD : android.graphics.Typeface.NORMAL));",
         "                        android.graphics.Typeface.NORMAL)); // MAXTUBE: the pill marks the pick"),
        ("""                if (mSelected >= 0) { // the line under the pick, its text's width
                    float inset = CHIP_PAD * mDp;
                    float line = 3 * mDp;
                    float y = (getHeight() + CHIP_H * mDp) / 2f - line;
                    mPaint.setStyle(Paint.Style.FILL);
                    mPaint.setColor(mUnderline);
                    mRect.set(mLeft.getValue() + inset, y, mRight.getValue() - inset, y + line);
                    canvas.drawRoundRect(mRect, line / 2f, line / 2f, mPaint);
                }""",
         """                if (mSelected >= 0) { // MAXTUBE: a soft accent pill behind the pick, as YouTube 2026
                    float h = CHIP_H * mDp * 0.86f;
                    float y = (getHeight() - h) / 2f;
                    mPaint.setStyle(Paint.Style.FILL);
                    mPaint.setColor((mUnderline & 0x00FFFFFF) | (mLightTheme ? 0x26000000 : 0x47000000));
                    mRect.set(mLeft.getValue(), y, mRight.getValue(), y + h);
                    canvas.drawRoundRect(mRect, h / 2f, h / 2f, mPaint);
                }"""),
    ], warn, "official look: the tab row changed; it keeps the line under the pick")
    if t:
        wr(track, t)

    card = base / "res/layout/item_video_card.xml"
    t = _edit(rd(card) if card.is_file() else "", CARD_EDITS, warn,
              "official look: the video card changed; it keeps MeeTube's layout")
    adapter = j / "ui/browse/VideoCardAdapter.java"
    a = rd(adapter) if adapter.is_file() else ""
    meta_set = "            mMeta.setText(meta == null || meta.length() == 0 ? video.getAuthor() : meta);\n"
    if t and a.count(meta_set) == 2:
        a = a.replace(meta_set, meta_set + "            maxtubeTwoLineMeta();\n")
        a = _edit(a, [
            ("\n        /** Length of the channel name that leads the meta line, or 0 when it doesn't lead it. */", TWO_LINE),
            ("            int left = !shortCard ? edge : column == 0 ? edge : inner;\n"
             "            int right = !shortCard ? edge : column == 1 ? edge : inner; // 2: in a sideways strip\n",
             "            // MAXTUBE(official look): on a phone the pictures run edge to edge, as YouTube's\n"
             "            int side = com.newtube.mobile.ui.common.YouTubeMode.isOn(itemView.getContext())\n"
             "                    && mThumbnailFrame.getLayoutParams().width == 0\n"
             "                    && itemView.getResources().getConfiguration().screenWidthDp < 600 ? 0 : edge;\n"
             "            int left = !shortCard ? side : column == 0 ? edge : inner;\n"
             "            int right = !shortCard ? side : column == 1 ? edge : inner; // 2: in a sideways strip\n"),
        ], warn, "official look: the card adapter changed; it keeps MeeTube's layout")
        if a:
            wr(card, t)
            wr(adapter, a)
    elif t:
        warn("official look: the card adapter changed; it keeps MeeTube's layout")

    browse = j / "ui/browse/MobileBrowseActivity.java"
    b = _edit(rd(browse), [
        ("    private void setUpYouTubeTopBar() {\n",
         "    private void setUpYouTubeTopBar() {\n"
         "        if (getResources().getConfiguration().screenWidthDp < 600) { // MAXTUBE: edge-to-edge pictures\n"
         "            View grid = findViewById(R.id.mobile_content_grid);\n"
         "            grid.setPadding(0, grid.getPaddingTop(), 0, grid.getPaddingBottom());\n"
         "        }\n"),
    ], warn, "official look: Home's top bar changed; the grid keeps its side gaps")
    if b:
        wr(browse, b)


def apply(root, rd, wr, warn):
    apply_launch_line(root, rd, wr, warn)
    apply_refresh(root, rd, wr, warn)
    apply_notify(root, rd, wr, warn)
    apply_official(root, rd, wr, warn)
