package com.maxtube.remote;

import android.app.Activity;
import android.app.Application;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.net.Uri;
import android.os.Bundle;
import android.os.SystemClock;
import android.provider.Settings;
import android.content.ComponentName;
import android.content.pm.PackageInfo;
import android.content.pm.PackageManager;
import android.content.pm.ServiceInfo;
import android.os.Handler;
import android.os.Looper;
import android.text.InputType;
import android.util.TypedValue;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.view.inputmethod.EditorInfo;
import android.widget.Button;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;
import android.widget.Toast;

import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.text.SimpleDateFormat;
import java.util.Date;
import java.util.Locale;
import java.util.TimeZone;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * MAXTUBE(access codes, owner 2026-12-10): MaxTube runs only for a Google account with time left.
 * A code bought on maxottify.com is entered once on the code screen ({@link Gate}); the panel adds its
 * days to the account signed in to MaxTube, so every phone and TV signed in with that account works
 * until the date, with no code or Buy screen in between. When the time is over the code screen comes
 * back at once, also in the middle of a video (a 15-second check while the app is open; playback that
 * continues in the background is stopped). The owner turns this on/off and sets the Buy Now link in the
 * admin panel. Fail closed (owner 2026-12-10, "no way around it"):
 *  - until the panel has answered once, MaxTube counts as locked;
 *  - the end date is kept twice: on the phone's clock and on the time since the phone started
 *    (SystemClock.elapsedRealtime, which a user cannot change), so turning the clock back does not help;
 *  - a clock that went backwards locks the app until the panel confirms the time left again;
 *  - "lock off" learned from the panel is believed for 3 days at most without a new answer.
 */
public final class MaxTubeLicense {
    private static final String BASE = "@@MAXTUBE_PANEL@@";
    private static final String SIGN_IN = "@@SIGNIN@@";
    private static final String[] FREE = "@@FREE@@".split(",");
    static final boolean TV = "@@TV@@".equals("true");
    private static final String PREFS = "maxtube_license";
    private static final long REFRESH_MS = 15 * 60_000L;
    private static final long TICK_MS = 15_000L;
    private static final long OFF_TRUST_MS = 3L * 24 * 60 * 60_000L;
    private static final long CLOCK_SLACK_MS = 10 * 60_000L;
    private static final Pattern EMAIL = Pattern.compile("[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\\.[A-Za-z]{2,}");
    private static long sLastRefreshEl = -1;
    private static boolean sWasAllowed;
    private static final Handler MAIN = new Handler(Looper.getMainLooper());
    private static Application sApp;
    private static Activity sTop;
    private static volatile boolean sBusy;
    /** Callbacks of refresh() calls that came while one was running: they run when it ends (owner 2026-12-11). */
    private static final java.util.List<Runnable> sWaiting = new java.util.ArrayList<>();

    private MaxTubeLicense() {
    }

    public static void init(Application app) {
        try {
            if (sApp != null || BASE.startsWith("@@")) {
                return;
            }
            sApp = app;
            app.registerActivityLifecycleCallbacks(new Application.ActivityLifecycleCallbacks() {
                @Override public void onActivityResumed(Activity a) {
                    sTop = a;
                    check(a);
                }
                @Override public void onActivityPaused(Activity a) {
                    if (sTop == a) sTop = null;
                }
                @Override public void onActivityCreated(Activity a, Bundle b) { }
                @Override public void onActivityStarted(Activity a) { }
                @Override public void onActivityStopped(Activity a) { }
                @Override public void onActivitySaveInstanceState(Activity a, Bundle b) { }
                @Override public void onActivityDestroyed(Activity a) { }
            });
            MAIN.postDelayed(MaxTubeLicense::tick, TICK_MS);
        } catch (Throwable ignored) {
        }
    }

    private static SharedPreferences prefs(Context c) {
        return c.getSharedPreferences(PREFS, Context.MODE_PRIVATE);
    }

    /** The Google account signed in to MaxTube (its email, lower case), or null. */
    static String account() {
        try {
            com.liskovsoft.mediaserviceinterfaces.oauth.Account a =
                    com.liskovsoft.smartyoutubetv2.common.misc.MediaServiceManager.instance().getSelectedAccount();
            String e = a != null ? a.getEmail() : null;
            e = e != null ? e.trim() : "";
            Matcher m = EMAIL.matcher(e); // YouTube's account line; take the Gmail address in it when there is one
            if (m.find()) e = m.group();
            e = e.toLowerCase(Locale.ROOT);
            return e.length() >= 3 ? e : null;
        } catch (Throwable t) {
            return null;
        }
    }

    static int bootCount(Context c) {
        try {
            return Settings.Global.getInt(c.getContentResolver(), Settings.Global.BOOT_COUNT, -1);
        } catch (Throwable t) {
            return -1;
        }
    }

    /** Stores what the panel said: {@code untilServer}/{@code nowServer} on the panel's clock (0 = no time left). */
    static void store(Context c, boolean on, String buy, String acc, long untilServer, long nowServer) {
        long now = System.currentTimeMillis();
        long el = SystemClock.elapsedRealtime();
        long left = untilServer > 0 ? untilServer - nowServer : 0;
        SharedPreferences.Editor e = prefs(c).edit()
                .putBoolean("on", on)
                .putString("acct", acc)
                .putLong("until", untilServer > 0 ? now + left : 0)
                .putLong("el", el + Math.max(left, 0))
                .putLong("elat", el)
                .putInt("boot", bootCount(c))
                .putLong("maxw", now)
                .putLong("at", now);
        if (buy != null) e.putString("buy", buy);
        e.apply();
        sLastRefreshEl = el;
    }

    static boolean allowed(Context c) {
        SharedPreferences p = prefs(c);
        long now = System.currentTimeMillis();
        long maxw = p.getLong("maxw", 0);
        if (now > maxw + 60_000L) {
            p.edit().putLong("maxw", now).apply();
        }
        if (now < maxw - CLOCK_SLACK_MS) {
            return false; // the clock went backwards: wait for the panel to confirm
        }
        if (!p.contains("on")) {
            return false; // the panel never answered yet
        }
        if (!p.getBoolean("on", true)) {
            return Math.abs(now - p.getLong("at", 0)) < OFF_TRUST_MS;
        }
        String acc = account();
        if (acc == null || !acc.equals(p.getString("acct", null)) || p.getLong("until", 0) <= now) {
            return false;
        }
        long el = SystemClock.elapsedRealtime();
        int boot = bootCount(c);
        boolean sameBoot = boot >= 0 ? boot == p.getInt("boot", -2) : el >= p.getLong("elat", Long.MAX_VALUE);
        return !sameBoot || el < p.getLong("el", 0);
    }

    /** Every 15 s: the code screen comes up the moment the time is over, also during a video. */
    private static void tick() {
        try {
            Application app = sApp;
            if (app != null) {
                boolean ok = allowed(app);
                Activity top = sTop;
                if (top instanceof Gate) {
                    Gate g = (Gate) top;
                    String acc = account();
                    if (ok) {
                        g.openApp(); // the time left was confirmed after the code screen came up
                    } else if (acc != null && !acc.equals(prefs(app).getString("acct", null))) {
                        refresh(app, () -> {
                            if (sTop == g && !g.isFinishing() && allowed(g)) g.openApp(); else if (sTop == g) g.build();
                        });
                    }
                }
                if (top != null && !free(top)) {
                    if (ok) {
                        sWasAllowed = true;
                    } else {
                        openGate(top);
                    }
                } else if (!ok && sWasAllowed && top == null) {
                    sWasAllowed = false;
                    stopPlayback(app); // the time ran out while playing in the background
                }
                long el = SystemClock.elapsedRealtime();
                if (top != null && !(top instanceof Gate) && (sLastRefreshEl < 0 || el - sLastRefreshEl > REFRESH_MS)) {
                    sLastRefreshEl = el;
                    refresh(app, null);
                }
            }
        } catch (Throwable ignored) {
        }
        MAIN.postDelayed(MaxTubeLicense::tick, TICK_MS);
    }

    /** Stops MaxTube's own playback / cast / download services (never sign-in or updates). */
    static void stopPlayback(Context c) {
        try {
            PackageInfo pi = c.getPackageManager().getPackageInfo(c.getPackageName(), PackageManager.GET_SERVICES);
            if (pi.services == null) return;
            for (ServiceInfo s : pi.services) {
                String n = s.name;
                String l = n.toLowerCase(Locale.ROOT);
                if (n.startsWith("androidx.") || n.startsWith("com.google.") || n.startsWith("com.maxtube.")
                        || l.contains("signin") || l.contains("update") || l.contains("keepalive")) {
                    continue;
                }
                try {
                    c.stopService(new Intent().setComponent(new ComponentName(c.getPackageName(), n)));
                } catch (Throwable ignored) {
                }
            }
        } catch (Throwable ignored) {
        }
    }

    private static boolean free(Activity a) {
        if (a instanceof Gate) {
            return true;
        }
        String n = a.getClass().getName();
        for (String f : FREE) {
            if (!f.isEmpty() && n.startsWith(f)) return true;
        }
        return false;
    }

    private static void check(Activity a) {
        try {
            if (free(a)) {
                return;
            }
            if (!allowed(a)) {
                openGate(a);
            } else {
                sWasAllowed = true;
            }
            SharedPreferences p = prefs(a);
            String acc = account();
            boolean changed = acc != null && !acc.equals(p.getString("acct", null));
            long el = SystemClock.elapsedRealtime();
            if (changed || sLastRefreshEl < 0 || el - sLastRefreshEl > REFRESH_MS
                    || Math.abs(System.currentTimeMillis() - p.getLong("at", 0)) > REFRESH_MS) {
                refresh(a.getApplicationContext(), () -> {
                    Activity top = sTop;
                    if (top != null && !free(top) && !allowed(top)) openGate(top);
                });
            }
        } catch (Throwable ignored) {
        }
    }

    private static void openGate(Activity a) {
        if (Gate.sShowing) {
            return;
        }
        Gate.sShowing = true;
        sWasAllowed = false;
        try {
            // A fresh task: the player and every other MaxTube screen close, nothing keeps playing behind the code screen
            a.startActivity(new Intent(a, Gate.class).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_CLEAR_TASK));
            a.overridePendingTransition(0, 0);
        } catch (Throwable t) {
            Gate.sShowing = false;
        }
        stopPlayback(a.getApplicationContext());
    }

    /** Asks the panel how long the signed-in account may use MaxTube; {@code done} runs on the main thread. */
    static void refresh(Context c, Runnable done) {
        synchronized (sWaiting) {
            if (done != null) sWaiting.add(done);
            if (sBusy) {
                return; // the running check calls done too (a code screen used to wait for nothing)
            }
            sBusy = true;
        }
        String acc = account();
        new Thread(() -> {
            try {
                JSONObject body = new JSONObject().put("account", acc != null ? acc : "");
                JSONObject r = post("/api/app/license", body);
                if (r != null && r.has("on") && r.has("now")) {
                    store(c, r.optBoolean("on", true), r.optString("buy_url", ""), acc,
                            r.optLong("until", 0), r.optLong("now"));
                }
            } catch (Throwable ignored) {
            } finally {
                java.util.List<Runnable> run;
                synchronized (sWaiting) {
                    sBusy = false;
                    run = new java.util.ArrayList<>(sWaiting);
                    sWaiting.clear();
                }
                String now = account();
                if (now != null && !now.equals(acc)) {
                    // signed in (or switched) while the panel was asked: ask again for this account
                    synchronized (sWaiting) {
                        sWaiting.addAll(run);
                    }
                    MAIN.post(() -> refresh(c, null));
                } else {
                    for (Runnable r : run) MAIN.post(r);
                }
            }
        }, "maxtube-license").start();
    }

    static JSONObject post(String path, JSONObject body) throws Exception {
        HttpURLConnection conn = (HttpURLConnection) new URL(BASE + path).openConnection();
        try {
            conn.setConnectTimeout(10_000);
            conn.setReadTimeout(15_000);
            conn.setRequestMethod("POST");
            conn.setDoOutput(true);
            conn.setRequestProperty("Content-Type", "application/json");
            try (OutputStream out = conn.getOutputStream()) {
                out.write(body.toString().getBytes(StandardCharsets.UTF_8));
            }
            int code = conn.getResponseCode();
            InputStream in = code >= 400 ? conn.getErrorStream() : conn.getInputStream();
            if (in == null) return null;
            ByteArrayOutputStream buf = new ByteArrayOutputStream();
            byte[] b = new byte[4096];
            int n;
            while ((n = in.read(b)) > 0) buf.write(b, 0, n);
            in.close();
            return new JSONObject(buf.toString("UTF-8"));
        } finally {
            conn.disconnect();
        }
    }

    static String date(long t) {
        SimpleDateFormat f = new SimpleDateFormat("d MMMM yyyy", new Locale("bn", "BD"));
        f.setTimeZone(TimeZone.getTimeZone("Asia/Dhaka"));
        return f.format(new Date(t));
    }

    /** The code screen: sign in, enter a code, or Buy Now. Back leaves the app (it stays locked). */
    public static final class Gate extends Activity {
        static volatile boolean sShowing;
        private LinearLayout mBox;
        private TextView mStatus;
        private EditText mCode;
        private Button mGo;
        private boolean mSending;

        private int dp(float v) {
            return Math.round(TypedValue.applyDimension(TypedValue.COMPLEX_UNIT_DIP, v, getResources().getDisplayMetrics()));
        }

        @Override
        protected void onCreate(Bundle b) {
            super.onCreate(b);
            sShowing = true;
            ScrollView scroll = new ScrollView(this);
            scroll.setFillViewport(true);
            scroll.setBackgroundColor(0xFF0F0F0F);
            mBox = new LinearLayout(this);
            mBox.setOrientation(LinearLayout.VERTICAL);
            mBox.setGravity(Gravity.CENTER_HORIZONTAL);
            int pad = dp(TV ? 48 : 24);
            mBox.setPadding(pad, dp(56), pad, dp(32));
            scroll.addView(mBox, new ViewGroup.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));
            setContentView(scroll);
            build();
        }

        @Override
        protected void onResume() {
            super.onResume();
            build();
            refresh(getApplicationContext(), () -> {
                if (isFinishing()) return;
                if (allowed(this)) {
                    openApp();
                } else {
                    build();
                }
            });
        }

        @Override
        protected void onDestroy() {
            super.onDestroy();
            sShowing = false;
        }

        @Override
        @SuppressWarnings("deprecation")
        public void onBackPressed() {
            moveTaskToBack(true);
        }

        private TextView text(String s, float sp, int color, boolean bold) {
            TextView t = new TextView(this);
            t.setText(s);
            t.setTextSize(TypedValue.COMPLEX_UNIT_SP, sp);
            t.setTextColor(color);
            t.setGravity(Gravity.CENTER);
            t.setLineSpacing(0, 1.15f);
            if (bold) t.setTypeface(Typeface.DEFAULT_BOLD);
            LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
            lp.topMargin = dp(10);
            mBox.addView(t, lp);
            return t;
        }

        private Button button(String s, int bg, int fg, View.OnClickListener l) {
            Button btn = new Button(this);
            btn.setText(s);
            btn.setAllCaps(false);
            btn.setTextSize(TypedValue.COMPLEX_UNIT_SP, 16);
            btn.setTextColor(fg);
            btn.setTypeface(Typeface.DEFAULT_BOLD);
            GradientDrawable d = new GradientDrawable();
            d.setColor(bg);
            d.setCornerRadius(dp(26));
            btn.setBackground(d);
            btn.setOnClickListener(l);
            btn.setOnFocusChangeListener((v, f) -> v.setAlpha(f || !TV ? 1f : 0.75f));
            LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, dp(52));
            lp.topMargin = dp(14);
            mBox.addView(btn, lp);
            return btn;
        }

        void build() {
            if (mBox == null || mSending) return;
            mBox.removeAllViews();
            SharedPreferences p = prefs(this);
            String acc = account();
            long until = p.getLong("until", 0);
            String buy = p.getString("buy", "");

            TextView logo = text("MaxTube", 34, Color.WHITE, true);
            logo.setTextColor(0xFFFF2D3C);
            text("MaxTube Premium", 20, Color.WHITE, true);

            if (acc == null) {
                text("MaxTube ব্যবহার করতে অনুগ্রহ করে প্রথমে আপনার Google অ্যাকাউন্ট দিয়ে সাইন ইন করুন। "
                        + "যে Gmail দিয়ে সাইন ইন করবেন, কোড সেই Gmail-এ চালু হবে।", 15, 0xFFBDBDBD, false);
                button("Google দিয়ে সাইন ইন করুন", 0xFFFF2D3C, Color.WHITE, v -> openSignIn()).requestFocus();
            } else {
                text("সাইন ইন: " + acc, 14, 0xFF9E9E9E, false);
                if (!p.contains("on") || !acc.equals(p.getString("acct", null))
                        || until > System.currentTimeMillis()) {
                    // never checked yet, or time is left but the phone's clock / restart needs a fresh check
                    text("আপনার মেয়াদ যাচাই করা হচ্ছে… অনুগ্রহ করে ইন্টারনেট সংযোগ চালু রাখুন। মেয়াদ থাকলে MaxTube নিজে থেকেই খুলে যাবে।", 15, 0xFFBDBDBD, false);
                } else if (acc.equals(p.getString("acct", null)) && until > 0 && until <= System.currentTimeMillis()) {
                    text("আপনার মেয়াদ " + date(until) + " তারিখে শেষ হয়েছে। অনুগ্রহ করে নতুন কোড কিনে চালু করুন।", 15, 0xFFFFB4AB, false);
                } else {
                    text("অনুগ্রহ করে আপনার কোডটি লিখুন। কোড না থাকলে নিচের Buy Now থেকে bKash বা Nagad-এ কিনে নিতে পারেন।", 15, 0xFFBDBDBD, false);
                }
                mCode = new EditText(this);
                mCode.setHint("MT-XXXXX-XXXXX");
                mCode.setHintTextColor(0xFF6E6E6E);
                mCode.setTextColor(Color.WHITE);
                mCode.setTextSize(TypedValue.COMPLEX_UNIT_SP, 20);
                mCode.setGravity(Gravity.CENTER);
                mCode.setSingleLine(true);
                mCode.setInputType(InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_FLAG_CAP_CHARACTERS | InputType.TYPE_TEXT_FLAG_NO_SUGGESTIONS);
                mCode.setImeOptions(EditorInfo.IME_ACTION_DONE);
                mCode.setOnEditorActionListener((v, id, e) -> {
                    redeem();
                    return true;
                });
                GradientDrawable d = new GradientDrawable();
                d.setColor(0xFF1E1E1E);
                d.setStroke(dp(1), 0xFF3A3A3A);
                d.setCornerRadius(dp(16));
                mCode.setBackground(d);
                mCode.setPadding(dp(14), dp(12), dp(14), dp(12));
                LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
                lp.topMargin = dp(22);
                mBox.addView(mCode, lp);
                mGo = button("চালু করুন", 0xFFFF2D3C, Color.WHITE, v -> redeem());
                mStatus = text("", 14, 0xFFFFB4AB, false);
                button("Buy Now — bKash / Nagad", 0xFF2A2A2A, Color.WHITE, v -> openBuy(buy));
                if (TV && buy != null && !buy.isEmpty()) {
                    text("ফোন থেকে কিনতে এই লিংকটি খুলুন:\n" + buy.replaceFirst("^https://", ""), 14, 0xFF9E9E9E, false);
                }
                button("অন্য Google অ্যাকাউন্টে সাইন ইন", 0x00000000, 0xFFBDBDBD, v -> openSignIn());
                if (!TV) mCode.requestFocus();
                else mGo.requestFocus();
            }
        }

        /** Back to MaxTube's main screen (the code screen replaced the whole task). */
        void openApp() {
            if (isFinishing()) return;
            try {
                if (isTaskRoot()) {
                    Intent i = getPackageManager().getLaunchIntentForPackage(getPackageName());
                    if (i == null) i = getPackageManager().getLeanbackLaunchIntentForPackage(getPackageName());
                    if (i != null) startActivity(i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));
                }
            } catch (Throwable ignored) {
            }
            finish();
            overridePendingTransition(0, 0);
        }

        private void openSignIn() {
            try {
                startActivity(new Intent(this, Class.forName(SIGN_IN)));
            } catch (Throwable t) {
                Toast.makeText(this, "দুঃখিত, সাইন ইন খোলা যায়নি।", Toast.LENGTH_LONG).show();
            }
        }

        private void openBuy(String buy) {
            if (buy == null || buy.isEmpty()) {
                Toast.makeText(this, "দুঃখিত, এই মুহূর্তে কেনার লিংক পাওয়া যাচ্ছে না। অনুগ্রহ করে কিছুক্ষণ পর আবার চেষ্টা করুন।", Toast.LENGTH_LONG).show();
                return;
            }
            try {
                startActivity(new Intent(Intent.ACTION_VIEW, Uri.parse(buy)).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));
            } catch (Throwable t) {
                Toast.makeText(this, buy, Toast.LENGTH_LONG).show();
            }
        }

        private void redeem() {
            if (mSending || mCode == null) return;
            String acc = account();
            String code = mCode.getText().toString().trim();
            if (acc == null) {
                build();
                return;
            }
            if (code.replaceAll("[^A-Za-z0-9]", "").length() < 12) {
                mStatus.setText("অনুগ্রহ করে পুরো কোডটি লিখুন।");
                return;
            }
            mSending = true;
            mGo.setEnabled(false);
            mStatus.setTextColor(0xFFBDBDBD);
            mStatus.setText("যাচাই করা হচ্ছে…");
            Context app = getApplicationContext();
            new Thread(() -> {
                String msg;
                boolean ok = false;
                try {
                    JSONObject r = post("/api/app/redeem", new JSONObject().put("account", acc).put("code", code));
                    if (r != null && r.optBoolean("ok") && r.has("now")) {
                        store(app, true, null, acc, r.optLong("until"), r.optLong("now"));
                        ok = true;
                        msg = "ধন্যবাদ! MaxTube চালু হয়েছে — " + date(prefs(app).getLong("until", 0)) + " পর্যন্ত।";
                    } else {
                        String e = r != null ? r.optString("error") : "";
                        if ("used".equals(e)) msg = "দুঃখিত, এই কোডটি আগেই ব্যবহার করা হয়েছে।";
                        else if ("locked".equals(e)) msg = "অনেকবার ভুল কোড দেওয়া হয়েছে। অনুগ্রহ করে " + r.optInt("minutes", 30) + " মিনিট পর আবার চেষ্টা করুন।";
                        else if ("wrong".equals(e)) msg = "দুঃখিত, কোডটি সঠিক নয়। অনুগ্রহ করে আবার দেখে লিখুন।";
                        else msg = "দুঃখিত, এখন চালু করা যায়নি। অনুগ্রহ করে আবার চেষ্টা করুন।";
                    }
                } catch (Throwable t) {
                    msg = "ইন্টারনেট সংযোগ পরীক্ষা করে অনুগ্রহ করে আবার চেষ্টা করুন।";
                }
                boolean done = ok;
                String text = msg;
                MAIN.post(() -> {
                    mSending = false;
                    if (isFinishing()) return;
                    if (done) {
                        Toast.makeText(app, text, Toast.LENGTH_LONG).show();
                        openApp();
                    } else {
                        mGo.setEnabled(true);
                        mStatus.setTextColor(0xFFFFB4AB);
                        mStatus.setText(text);
                    }
                });
            }, "maxtube-redeem").start();
        }
    }
}
