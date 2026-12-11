"""MaxTube look like the official app (owner 2026-12-11, from his screen recording of YouTube):

* Opening the app: after the logo, a small ▶ with a thin line beside it that fills red while Home loads
  (LaunchSplash style LINE, a choice in Settings > Launch animation; MeeTube's opening stays the default).
* Pull to refresh: the cards stay on screen (a playing preview keeps playing) with only the small spinner
  over them, and the new cards replace them in one go - no empty page with grey placeholders in between.
"""

LINE_CLASS = r'''
    /** MAXTUBE(launch line): YouTube-style opening, a small play with a thin line filling red. */
    public static final int LINE = 6;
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
            mInk = dark ? 0xFFF1F1F1 : 0xFF000000;
            mTrack = dark ? 0xFF5A5A5A : 0xFF9E9E9E;
            mPaint.setStrokeCap(android.graphics.Paint.Cap.BUTT); // square ends, as the official line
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
            // The official app's sizes (owner's screenshot, 2026-12-11): a ▶ 16dp wide and 19dp tall, a
            // 10.6dp gap, a 208dp line 3.5dp thick - grey, filling red with a pink head.
            float d = mDp;
            float tri = 16 * d;
            float gap = 10.6f * d;
            float full = Math.min(208 * d, getWidth() - tri - gap - 64 * d);
            float len = full * (0.8f + 0.2f * mGrow);
            float x0 = (getWidth() - (tri + gap + full)) / 2f;
            float cy = getHeight() / 2f;
            mPlay.reset();
            mPlay.moveTo(x0, cy - 9.5f * d);
            mPlay.lineTo(x0 + tri, cy);
            mPlay.lineTo(x0, cy + 9.5f * d);
            mPlay.close();
            mPaint.setShader(null);
            mPaint.setStyle(android.graphics.Paint.Style.FILL);
            mPaint.setColor(mInk);
            canvas.drawPath(mPlay, mPaint);
            float lx = x0 + tri + gap;
            mPaint.setStyle(android.graphics.Paint.Style.STROKE);
            mPaint.setStrokeWidth(3.5f * d);
            mPaint.setColor(mTrack);
            canvas.drawLine(lx, cy, lx + len, cy, mPaint);
            if (mFill > 0f) {
                float fx = lx + len * mFill;
                mPaint.setColor(0xFFEE3340);
                mPaint.setShader(new android.graphics.LinearGradient(Math.max(lx, fx - 48 * d), 0, fx, 0,
                        0xFFEE3340, 0xFFE8418C, android.graphics.Shader.TileMode.CLAMP));
                canvas.drawLine(lx, cy, fx, cy, mPaint);
                mPaint.setShader(null);
            }
        }
    }
'''

PREVIEW = '''<?xml version="1.0" encoding="utf-8"?>
<!-- MAXTUBE(launch line): the Settings preview of the opening line. -->
<vector xmlns:android="http://schemas.android.com/apk/res/android"
    android:width="96dp" android:height="96dp" android:viewportWidth="240" android:viewportHeight="240">
    <path android:fillColor="#FF808080" android:pathData="M30,108 L46,120 L30,132 Z" />
    <path android:strokeColor="#FF9E9E9E" android:strokeWidth="5" android:pathData="M58,120 L210,120" />
    <path android:strokeColor="#FFEE3340" android:strokeWidth="5" android:pathData="M58,120 L140,120" />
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
    # Owner 2026-12-11 (later): "UI আগের মতো MeeTube-এর মতো" - MeeTube's opening stays the default; the line is
    # one of Settings > Launch animation's choices.
    s = _edit(rd(ls), [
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
         "                chip.setTextSize(TypedValue.COMPLEX_UNIT_SP, 18); // MAXTUBE: the official tabs' size\n"
         "                int tabPad = Math.round(9 * mDp); // 18dp between two words, as the official row\n"
         "                chip.setPadding(tabPad, 0, tabPad, 0);\n"
         "                if (\"+\".contentEquals(mLabels.get(i))) { // MAXTUBE: the thin + before Home\n"
         "                    chip.setTextSize(TypedValue.COMPLEX_UNIT_SP, 28);\n"
         "                    chip.setTypeface(android.graphics.Typeface.create(\"sans-serif-light\", android.graphics.Typeface.NORMAL));\n"
         "                    chip.setPadding(Math.round(10 * mDp), 0, Math.round(16 * mDp), Math.round(2 * mDp));\n"
         "                }"),
        ("                chip.setTextColor(mLightTheme ? Color.BLACK : Color.WHITE);\n",
         "                chip.setTextColor(mLightTheme ? Color.BLACK : Color.WHITE);\n"
         "                if (\"+\".contentEquals(chip.getText())) {\n"
         "                    continue; // MAXTUBE: keeps its thin face\n"
         "                }\n"),
        ("                        i == on ? android.graphics.Typeface.BOLD : android.graphics.Typeface.NORMAL));",
         "                        android.graphics.Typeface.NORMAL)); // MAXTUBE: the pill marks the pick"),
        ("    private void pick(int index) {\n",
         "    private void pick(int index) {\n"
         "        if (mTabs && index < mLabels.size() && \"+\".contentEquals(mLabels.get(index))) {\n"
         "            if (mPicked != null) { // MAXTUBE: + opens Search; it is no tab, the pill stays\n"
         "                mPicked.onPicked(index);\n"
         "            }\n"
         "            return;\n"
         "        }\n"),
        ("""                if (mSelected >= 0) { // the line under the pick, its text's width
                    float inset = CHIP_PAD * mDp;
                    float line = 3 * mDp;
                    float y = (getHeight() + CHIP_H * mDp) / 2f - line;
                    mPaint.setStyle(Paint.Style.FILL);
                    mPaint.setColor(mUnderline);
                    mRect.set(mLeft.getValue() + inset, y, mRight.getValue() - inset, y + line);
                    canvas.drawRoundRect(mRect, line / 2f, line / 2f, mPaint);
                }""",
         """                if (mSelected >= 0) { // MAXTUBE: the official pick - a soft grey pill 37dp tall, a thin pink rim
                    float h = 37 * mDp;
                    float y = (getHeight() - h) / 2f;
                    float out = 1.5f * mDp;
                    mRect.set(mLeft.getValue() - out, y, mRight.getValue() + out, y + h);
                    mPaint.setStyle(Paint.Style.FILL);
                    mPaint.setShader(new android.graphics.LinearGradient(0, mRect.top, 0, mRect.bottom,
                            mLightTheme ? 0xFFEFE5E9 : 0x38FFFFFF, mLightTheme ? 0xFFE5E5E8 : 0x24FFFFFF,
                            android.graphics.Shader.TileMode.CLAMP));
                    canvas.drawRoundRect(mRect, h / 2f, h / 2f, mPaint);
                    float rim = 1.1f * mDp;
                    mRect.inset(rim / 2f, rim / 2f);
                    mPaint.setStyle(Paint.Style.STROKE);
                    mPaint.setStrokeWidth(rim);
                    mPaint.setShader(new android.graphics.LinearGradient(mRect.left, mRect.top, mRect.right, mRect.bottom,
                            mLightTheme ? 0xFFF0A9BC : 0x99FF7A9A, mLightTheme ? 0xFFE9CDD6 : 0x55FF7A9A,
                            android.graphics.Shader.TileMode.CLAMP));
                    canvas.drawRoundRect(mRect, mRect.height() / 2f, mRect.height() / 2f, mPaint);
                    mPaint.setShader(null);
                    mPaint.setStyle(Paint.Style.FILL);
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


BELL_CLASS = r"""package com.newtube.mobile.ui.common;

import android.content.Context;
import android.content.SharedPreferences;
import android.graphics.Canvas;
import android.graphics.ColorFilter;
import android.graphics.Paint;
import android.graphics.PixelFormat;
import android.graphics.RectF;
import android.graphics.drawable.Drawable;
import android.widget.ImageButton;

import androidx.core.content.ContextCompat;

import com.liskovsoft.smartyoutubetv2.tv.R;
import com.newtube.mobile.notify.NotifyHistory;

/**
 * MAXTUBE(official look, owner 2026-12-11): the top bar's bell with the official app's red count
 * ("9+" above nine) for the new-upload notifications the bell has not shown yet. A tap on the bell
 * marks them seen.
 */
public final class MaxTubeBell {
    private static final String PREFS = "maxtube_bell";
    private static final String KEY_SEEN = "seen_at";

    private MaxTubeBell() {
    }

    public static void sync(ImageButton bell) {
        Context context = bell.getContext();
        long seen = prefs(context).getLong(KEY_SEEN, 0);
        int count = 0;
        try {
            for (NotifyHistory.Entry entry : NotifyHistory.all(context)) {
                if (entry.at > seen) {
                    count++;
                }
            }
        } catch (RuntimeException e) {
            count = 0;
        }
        Drawable icon = ContextCompat.getDrawable(context, R.drawable.maxtube_bell);
        bell.setImageDrawable(count > 0 && icon != null ? new Badged(context, icon, count) : icon);
    }

    public static void seen(ImageButton bell) {
        prefs(bell.getContext()).edit().putLong(KEY_SEEN, System.currentTimeMillis()).apply();
        sync(bell);
    }

    private static SharedPreferences prefs(Context context) {
        return context.getSharedPreferences(PREFS, Context.MODE_PRIVATE);
    }

    /** The bell, and a red pill with a white rim from its middle to past its top-right corner. */
    private static final class Badged extends Drawable {
        private final Drawable mIcon;
        private final String mText;
        private final float mDp;
        private final Paint mPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final RectF mRect = new RectF();

        Badged(Context context, Drawable icon, int count) {
            mIcon = icon;
            mText = count > 9 ? "9+" : String.valueOf(count);
            mDp = context.getResources().getDisplayMetrics().density;
            mPaint.setTextSize(10.5f * context.getResources().getDisplayMetrics().scaledDensity);
            mPaint.setTypeface(android.graphics.Typeface.create("sans-serif", android.graphics.Typeface.NORMAL));
            mPaint.setTextAlign(Paint.Align.CENTER);
        }

        @Override
        protected void onBoundsChange(android.graphics.Rect bounds) {
            mIcon.setBounds(bounds);
        }

        @Override
        public void draw(Canvas canvas) {
            mIcon.draw(canvas);
            android.graphics.Rect b = getBounds();
            float h = 16 * mDp;
            float w = Math.max(h, mPaint.measureText(mText) + 11 * mDp);
            float left = b.exactCenterX() - 1 * mDp;
            float top = b.top - 3 * mDp;
            float rim = 1.6f * mDp;
            mRect.set(left - rim, top - rim, left + w + rim, top + h + rim);
            mPaint.setStyle(Paint.Style.FILL);
            mPaint.setColor(0xFFFFFFFF);
            canvas.drawRoundRect(mRect, mRect.height() / 2f, mRect.height() / 2f, mPaint);
            mRect.set(left, top, left + w, top + h);
            mPaint.setColor(0xFFD3262E);
            canvas.drawRoundRect(mRect, h / 2f, h / 2f, mPaint);
            mPaint.setColor(0xFFFFFFFF);
            Paint.FontMetrics fm = mPaint.getFontMetrics();
            canvas.drawText(mText, mRect.centerX(), mRect.centerY() - (fm.ascent + fm.descent) / 2f, mPaint);
        }

        @Override
        public int getIntrinsicWidth() {
            return mIcon.getIntrinsicWidth();
        }

        @Override
        public int getIntrinsicHeight() {
            return mIcon.getIntrinsicHeight();
        }

        @Override
        public void setAlpha(int alpha) {
            mIcon.setAlpha(alpha);
        }

        @Override
        public void setColorFilter(ColorFilter filter) {
            mIcon.setColorFilter(filter);
        }

        @Override
        public int getOpacity() {
            return PixelFormat.TRANSLUCENT;
        }
    }
}
"""

# Our own outline icons in the official app's weight (2.2dp lines on a 24dp box) - not YouTube's artwork.
ICON_HEAD = ('<?xml version="1.0" encoding="utf-8"?>\n<!-- MAXTUBE(official look): MaxTube\'s own icon, drawn in the '
             'official app\'s weight. -->\n<vector xmlns:android="http://schemas.android.com/apk/res/android"\n'
             '    android:width="24dp" android:height="24dp" android:viewportWidth="24" android:viewportHeight="24"{tint}>\n')
HOUSE = "M4,10.4 L12,3.6 L20,10.4 L20,19.2 Q20,20.8 18.4,20.8 L14.6,20.8 L14.6,15.4 Q14.6,14.2 13.4,14.2 L10.6,14.2 Q9.4,14.2 9.4,15.4 L9.4,20.8 L5.6,20.8 Q4,20.8 4,19.2 Z"
ICONS = {
    "ic_nav_home_outline": f'    <path android:strokeColor="#FFFFFFFF" android:strokeWidth="2.2" android:strokeLineJoin="round" android:pathData="{HOUSE}" />\n',
    "ic_nav_home_fill": f'    <path android:fillColor="#FFFFFFFF" android:strokeColor="#FFFFFFFF" android:strokeWidth="2.2" android:strokeLineJoin="round" android:pathData="M4,10.4 L12,3.6 L20,10.4 L20,19.2 Q20,20.8 18.4,20.8 L5.6,20.8 Q4,20.8 4,19.2 Z" />\n',
    "ic_nav_shorts_outline": '    <path android:strokeColor="#FFFFFFFF" android:strokeWidth="2.2" android:strokeLineJoin="round" android:pathData="M9,2.6h6a3.4,3.4 0,0 1,3.4 3.4v12a3.4,3.4 0,0 1,-3.4 3.4h-6a3.4,3.4 0,0 1,-3.4 -3.4v-12a3.4,3.4 0,0 1,3.4 -3.4z" />\n'
                             '    <path android:fillColor="#FFFFFFFF" android:pathData="M10.3,8.9v6.2l5,-3.1z" />\n',
    "ic_nav_shorts_fill": '    <path android:fillColor="#FFFFFFFF" android:fillType="evenOdd" android:pathData="M9,1.5h6a4.5,4.5 0,0 1,4.5 4.5v12a4.5,4.5 0,0 1,-4.5 4.5h-6a4.5,4.5 0,0 1,-4.5 -4.5v-12a4.5,4.5 0,0 1,4.5 -4.5zM10.3,8.9v6.2l5,-3.1z" />\n',
    # the Downloads slot wears the official bar's round plus
    "maxtube_nav_create_outline": '    <path android:strokeColor="#FFFFFFFF" android:strokeWidth="2.2" android:pathData="M12,2.7a9.3,9.3 0,1 1,0 18.6a9.3,9.3 0,1 1,0 -18.6z" />\n'
                                '    <path android:strokeColor="#FFFFFFFF" android:strokeWidth="2.2" android:strokeLineCap="round" android:pathData="M12,7.6v8.8M7.6,12h8.8" />\n',
    "maxtube_nav_create_fill": '    <path android:fillColor="#FFFFFFFF" android:fillType="evenOdd" android:pathData="M12,1.6a10.4,10.4 0,1 1,0 20.8a10.4,10.4 0,1 1,0 -20.8zM10.9,7.6v3.3h-3.3v2.2h3.3v3.3h2.2v-3.3h3.3v-2.2h-3.3v-3.3z" />\n',
    "maxtube_bell": '    <path android:strokeColor="#FFFFFFFF" android:strokeWidth="2" android:strokeLineJoin="round" android:pathData="M12,3.4c-3.4,0 -5.9,2.6 -5.9,6v4.1l-1.9,2.9v0.8h15.6v-0.8l-1.9,-2.9v-4.1c0,-3.4 -2.5,-6 -5.9,-6z" />\n'
                    '    <path android:strokeColor="#FFFFFFFF" android:strokeWidth="2" android:strokeLineCap="round" android:pathData="M9.7,19.6a2.4,2.4 0,0 0,4.6 0" />\n',
    "ic_mobile_search": '    <path android:strokeColor="#FFFFFFFF" android:strokeWidth="2.2" android:pathData="M10.6,3.9a6.7,6.7 0,1 1,0 13.4a6.7,6.7 0,1 1,0 -13.4z" />\n'
                        '    <path android:strokeColor="#FFFFFFFF" android:strokeWidth="2.2" android:strokeLineCap="round" android:pathData="M15.5,15.5L20.4,20.4" />\n',
}
TINTED = {"maxtube_bell", "ic_mobile_search"}  # the top bar's: in the page's ink


def apply_icons(root, rd, wr, warn):
    res = root / "mobile/src/stmobile/res/drawable"
    if not (res / "ic_nav_home_outline.xml").is_file() or not (res / "ic_mobile_search.xml").is_file():
        warn("official icons: MeeTube's icons moved; the old icons stay")
        return
    for name, body in ICONS.items():
        tint = '\n    android:tint="@color/mobile_color_on_surface"' if name in TINTED else ""
        wr(res / f"{name}.xml", ICON_HEAD.format(tint=tint) + body + "</vector>\n")
    wr(res / "maxtube_nav_create.xml", '<?xml version="1.0" encoding="utf-8"?>\n'
       '<selector xmlns:android="http://schemas.android.com/apk/res/android">\n'
       '    <item android:drawable="@drawable/maxtube_nav_create_fill" android:state_checked="true" />\n'
       '    <item android:drawable="@drawable/maxtube_nav_create_outline" />\n</selector>\n')
    browse = root / "mobile/src/stmobile/java/com/newtube/mobile/ui/browse/MobileBrowseActivity.java"
    t = _edit(rd(browse), [
        ("            case VideoDownloads.SECTION_ID:\n                return R.drawable.ic_nav_downloads;\n",
         "            case VideoDownloads.SECTION_ID: // MAXTUBE(official look): the bar's round plus\n"
         "                return R.drawable.maxtube_nav_create;\n"),
    ], warn, "official icons: the bar's icon code changed; Downloads keeps its own icon")
    if t:
        wr(browse, t)


def apply_header(root, rd, wr, warn):
    """The official top bar's sizes (owner's screenshot): logo 30dp, name 25sp, bell and search 48dp apart-ish, no Cast."""
    base = root / "mobile/src/stmobile"
    j = base / "java/com/newtube/mobile"
    hb = j / "ui/common/HomeBar.java"
    t = _edit(rd(hb) if hb.is_file() else "", [
        ("getBoolean(KEY_CAST, true);", "getBoolean(KEY_CAST, false); // MAXTUBE: no Cast in the bar, as the official app"),
    ], warn, "official header: HomeBar changed; Cast stays in the bar")
    if t:
        wr(hb, t)
    lay = base / "res/layout/activity_mobile_browse.xml"
    t = _edit(rd(lay), [
        ("""                    android:id="@+id/mobile_bell_button"
                    android:layout_width="44dp"
                    android:layout_height="44dp"
                    android:visibility="gone"
                    android:background="?attr/selectableItemBackgroundBorderless"
                    android:contentDescription="@string/mobile_settings_home_bell"
                    android:padding="11dp"
                    android:src="@drawable/ic_menu_bell" />""",
         """                    android:id="@+id/mobile_bell_button"
                    android:layout_width="50dp"
                    android:layout_height="44dp"
                    android:visibility="gone"
                    android:background="?attr/selectableItemBackgroundBorderless"
                    android:contentDescription="@string/mobile_settings_home_bell"
                    android:paddingHorizontal="14dp"
                    android:paddingVertical="11dp"
                    android:src="@drawable/maxtube_bell" />"""),
        ("""                    android:id="@+id/mobile_search_button"
                    android:layout_width="44dp"
                    android:layout_height="44dp"
                    android:visibility="gone"
                    android:background="?attr/selectableItemBackgroundBorderless"
                    android:contentDescription="@string/mobile_search_button"
                    android:padding="11dp\"""",
         """                    android:id="@+id/mobile_search_button"
                    android:layout_width="50dp"
                    android:layout_height="44dp"
                    android:visibility="gone"
                    android:background="?attr/selectableItemBackgroundBorderless"
                    android:contentDescription="@string/mobile_search_button"
                    android:paddingHorizontal="14dp"
                    android:paddingVertical="11dp\""""),
    ], warn, "official header: the top bar layout changed; the bell keeps its old look")
    if t is None:
        return
    browse = j / "ui/browse/MobileBrowseActivity.java"
    b = _edit(rd(browse), [
        ("        mark.getLayoutParams().width = Math.round(28 * density);\n"
         "        mark.getLayoutParams().height = Math.round(28 * density);\n",
         "        mark.getLayoutParams().width = Math.round(30 * density); // MAXTUBE: the official logo's size\n"
         "        mark.getLayoutParams().height = Math.round(30 * density);\n"
         "        ((ViewGroup.MarginLayoutParams) mark.getLayoutParams()).setMarginEnd(Math.round(3 * density));\n"),
        ("        name.setTextSize(android.util.TypedValue.COMPLEX_UNIT_SP, 21);\n",
         "        name.setTextSize(android.util.TypedValue.COMPLEX_UNIT_SP, 25); // MAXTUBE: as the official name\n"),
        ("        mBellButton.setOnClickListener(v -> com.newtube.mobile.ui.notifications.MobileNotificationsActivity.open(this));\n",
         "        mBellButton.setOnClickListener(v -> {\n"
         "            com.newtube.mobile.ui.common.MaxTubeBell.seen(mBellButton); // MAXTUBE: the red count goes\n"
         "            com.newtube.mobile.ui.notifications.MobileNotificationsActivity.open(this);\n"
         "        });\n"),
        ("        mBellButton.setVisibility(bellShown ? View.VISIBLE : View.GONE);\n",
         "        mBellButton.setVisibility(bellShown ? View.VISIBLE : View.GONE);\n"
         "        if (bellShown) {\n"
         "            com.newtube.mobile.ui.common.MaxTubeBell.sync(mBellButton); // MAXTUBE: the red count\n"
         "        }\n"),
    ], warn, "official header: Home's top bar code changed; the bell keeps its old look")
    if b is None:
        return
    wr(lay, t)
    wr(browse, b)
    wr(j / "ui/common/MaxTubeBell.java", BELL_CLASS)


def apply_plus_tab(root, rd, wr, warn):
    """The top row's "+" opens Search and is no tab: the pill stays where it was."""
    track = root / "mobile/src/stmobile/java/com/newtube/mobile/ui/common/GlassChipTrack.java"
    t = _edit(rd(track) if track.is_file() else "", [
        ("    private void pick(int index) {\n",
         "    private void pick(int index) {\n"
         "        if (index < mLabels.size() && \"+\".contentEquals(mLabels.get(index))) {\n"
         "            if (mPicked != null) { // MAXTUBE: + opens Search; it is no tab, the pill stays\n"
         "                mPicked.onPicked(index);\n"
         "            }\n"
         "            return;\n"
         "        }\n"),
    ], warn, "plus tab: the chip track changed; + moves the pill for a moment")
    if t:
        wr(track, t)


def apply(root, rd, wr, warn):
    apply_launch_line(root, rd, wr, warn)
    apply_refresh(root, rd, wr, warn)
    apply_notify(root, rd, wr, warn)
    apply_plus_tab(root, rd, wr, warn)
    # Owner 2026-12-11 (later): "UI টা আগের মতো MeeTube-এর মতো করো, শুধু উপরের section আর feed-এর load system
    # আমাদের থাকবে" - the official-app look (apply_official, apply_icons, apply_header) is off; kept for later.
