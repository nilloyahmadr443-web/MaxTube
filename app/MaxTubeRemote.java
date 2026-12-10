package com.maxtube.remote;

import android.app.Activity;
import android.app.AlertDialog;
import android.app.Application;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;

import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.InputStream;
import java.io.OutputStream;
import java.lang.reflect.Method;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.util.Locale;
import java.util.UUID;

/**
 * MAXTUBE: the link to MaxTube's admin panel.
 *
 * - On start and every few minutes while the app is on screen it says "hello" to the panel with an
 *   anonymous install id (a random UUID made on this phone), the app version, Android version,
 *   phone model and language. No account, name, email, history or anything watched is ever sent.
 * - The answer carries the panel's settings. Each setting has a "rev"; a setting is applied once
 *   when its rev is newer than the one this phone applied (a new install applies them all once),
 *   so the owner can set defaults, or push a change to every phone, and users can still change it.
 * - It can also carry a notice (title, text, optional link) shown once, or on every start.
 * Everything runs off the main thread, fails silently and never blocks the app. Settings are
 * changed through MeeTube's own setters by reflection, so a renamed class only disables that one
 * setting instead of breaking the build.
 */
public final class MaxTubeRemote {
    private static final String BASE = "@@MAXTUBE_PANEL@@";
    private static final String PREFS = "maxtube_remote";
    private static final long MIN_GAP_MS = 60_000L;
    private static volatile long sLastHello;
    private static volatile long sGapMs = 10 * 60_000L;
    private static volatile boolean sBusy;
    private static Application sApp;
    private static final Handler MAIN = new Handler(Looper.getMainLooper());

    private MaxTubeRemote() {
    }

    public static void init(Application app) {
        try {
            if (sApp != null || BASE.startsWith("@@")) {
                return;
            }
            sApp = app;
            app.registerActivityLifecycleCallbacks(new Application.ActivityLifecycleCallbacks() {
                @Override public void onActivityResumed(Activity activity) {
                    sTop = new java.lang.ref.WeakReference<>(activity);
                    hello(false);
                    if (!maybeApplyProfile(activity)) {
                        showNoticeIfAny(activity);
                    }
                }
                @Override public void onActivityCreated(Activity a, Bundle b) { }
                @Override public void onActivityStarted(Activity a) { }
                @Override public void onActivityPaused(Activity a) {
                    if (sTop != null && sTop.get() == a) {
                        sTop = null;
                    }
                }
                @Override public void onActivityStopped(Activity a) { }
                @Override public void onActivitySaveInstanceState(Activity a, Bundle b) { }
                @Override public void onActivityDestroyed(Activity a) { }
            });
            hello(true);
        } catch (Throwable ignored) {
        }
    }

    private static SharedPreferences prefs() {
        return sApp.getSharedPreferences(PREFS, Context.MODE_PRIVATE);
    }

    private static String installId() {
        String id = prefs().getString("id", null);
        if (id == null) {
            id = UUID.randomUUID().toString();
            prefs().edit().putString("id", id).apply();
        }
        return id;
    }

    private static void hello(boolean start) {
        long now = System.currentTimeMillis();
        if (sBusy || (!start && now - sLastHello < Math.max(MIN_GAP_MS, sGapMs))) {
            return;
        }
        sBusy = true;
        sLastHello = now;
        new Thread(() -> {
            try {
                JSONObject body = new JSONObject();
                body.put("id", installId());
                body.put("vc", versionCode());
                body.put("vn", versionName());
                body.put("sdk", Build.VERSION.SDK_INT);
                body.put("model", (Build.MANUFACTURER + " " + Build.MODEL).trim());
                body.put("lang", Locale.getDefault().toLanguageTag());
                body.put("start", start);
                String reply = post(BASE + "/api/app/hello", body.toString());
                if (reply != null) {
                    JSONObject config = new JSONObject(reply);
                    boolean first = !prefs().contains("config");
                    prefs().edit().putString("config", reply).apply();
                    // first answer ever: a new install takes the panel's defaults; an existing
                    // install (updated from an older MaxTube) keeps the user's own choices
                    final boolean takeDefaults = first && freshInstall();
                    if (first && !takeDefaults) {
                        markAllApplied(config);
                    }
                    JSONObject profile = config.optJSONObject("profile");
                    if (first && profile != null) {
                        // a new install takes the panel's full settings file once; an update keeps its own
                        prefs().edit().putBoolean("profile_default", takeDefaults)
                                .putInt("rev_profile", takeDefaults ? 0 : profile.optInt("rev", 0)).apply();
                    }
                    int minutes = config.optInt("ping_minutes", 10);
                    sGapMs = Math.max(1, Math.min(minutes, 120)) * 60_000L;
                    MAIN.post(() -> {
                        apply(config, takeDefaults);
                        Activity top = sTop != null ? sTop.get() : null;
                        if (top != null) {
                            maybeApplyProfile(top);
                        }
                    });
                }
            } catch (Throwable ignored) {
            } finally {
                sBusy = false;
            }
        }, "maxtube-remote").start();
    }

    private static String post(String url, String json) {
        HttpURLConnection c = null;
        try {
            c = (HttpURLConnection) new URL(url).openConnection();
            c.setConnectTimeout(8000);
            c.setReadTimeout(8000);
            c.setRequestMethod("POST");
            c.setDoOutput(true);
            c.setRequestProperty("Content-Type", "application/json");
            try (OutputStream out = c.getOutputStream()) {
                out.write(json.getBytes(StandardCharsets.UTF_8));
            }
            if (c.getResponseCode() != 200) {
                return null;
            }
            try (InputStream in = c.getInputStream()) {
                ByteArrayOutputStream buf = new ByteArrayOutputStream();
                byte[] b = new byte[4096];
                int n;
                while ((n = in.read(b)) > 0 && buf.size() < 256 * 1024) {
                    buf.write(b, 0, n);
                }
                return buf.toString("UTF-8");
            }
        } catch (Throwable e) {
            return null;
        } finally {
            if (c != null) {
                c.disconnect();
            }
        }
    }

    private static int versionCode() {
        try {
            return sApp.getPackageManager().getPackageInfo(sApp.getPackageName(), 0).versionCode;
        } catch (Throwable e) {
            return 0;
        }
    }

    private static String versionName() {
        try {
            return sApp.getPackageManager().getPackageInfo(sApp.getPackageName(), 0).versionName;
        } catch (Throwable e) {
            return "";
        }
    }

    // ---- settings ----

    private static boolean freshInstall() {
        try {
            android.content.pm.PackageInfo i = sApp.getPackageManager().getPackageInfo(sApp.getPackageName(), 0);
            return i.firstInstallTime == i.lastUpdateTime;
        } catch (Throwable e) {
            return false;
        }
    }

    private static void markAllApplied(JSONObject config) {
        JSONObject settings = config.optJSONObject("settings");
        if (settings == null) {
            return;
        }
        SharedPreferences.Editor e = prefs().edit();
        java.util.Iterator<String> keys = settings.keys();
        while (keys.hasNext()) {
            String key = keys.next();
            JSONObject s = settings.optJSONObject(key);
            if (s != null) {
                e.putInt("rev_" + key, s.optInt("rev", 0));
            }
        }
        e.apply();
    }

    private static void apply(JSONObject config, boolean takeDefaults) {
        JSONObject settings = config.optJSONObject("settings");
        if (settings == null) {
            return;
        }
        SharedPreferences p = prefs();
        java.util.Iterator<String> keys = settings.keys();
        while (keys.hasNext()) {
            String key = keys.next();
            JSONObject s = settings.optJSONObject(key);
            if (s == null) {
                continue;
            }
            int rev = s.optInt("rev", 0);
            if (!s.has("v") || (!takeDefaults && rev <= p.getInt("rev_" + key, 0))) {
                continue;
            }
            boolean done;
            try {
                done = applyOne(key, s.opt("v"));
            } catch (Throwable e) {
                done = false;
            }
            if (done) {
                p.edit().putInt("rev_" + key, rev).apply();
            }
        }
    }

    private static boolean applyOne(String key, Object v) throws Exception {
        switch (key) {
            case "theme": {
                int mode = "light".equals(v) ? 1 : "dark".equals(v) ? 2 : 0;
                call("com.newtube.mobile.ui.common.ThemeMode", "set", new Class<?>[]{Context.class, int.class}, sApp, mode);
                return true;
            }
            case "accent": {
                int index = Integer.parseInt(String.valueOf(v));
                if (index < 0 || index > 7) {
                    return false;
                }
                call("com.newtube.mobile.ui.common.Accent", "set", new Class<?>[]{Context.class, int.class}, sApp, index);
                return true;
            }
            case "liquid":
                call("com.newtube.mobile.ui.common.Glass", "setLiquid", new Class<?>[]{Context.class, boolean.class},
                        sApp, Boolean.TRUE.equals(v) || "true".equals(String.valueOf(v)));
                return true;
            case "splash": {
                int style = Integer.parseInt(String.valueOf(v));
                call("com.newtube.mobile.ui.common.LaunchSplash", "setStyle", new Class<?>[]{Context.class, int.class}, sApp, style);
                return true;
            }
            case "buffer": {
                int type = "low".equals(v) ? 3 : "medium".equals(v) ? 0 : "high".equals(v) ? 1 : 2;
                Class<?> pd = Class.forName("com.liskovsoft.smartyoutubetv2.common.prefs.PlayerData");
                Object data = pd.getMethod("instance", Context.class).invoke(null, sApp);
                pd.getMethod("setVideoBufferType", int.class).invoke(data, type);
                pd.getMethod("persistNow").invoke(data);
                return true;
            }
            case "icon": {
                // MeeTube's own icon switch (Settings > Customization > App icon). With the app context it
                // only remembers the pick; MeeTube applies it once the app leaves the screen.
                String icon = String.valueOf(v);
                Class<?> ai = Class.forName("com.newtube.mobile.ui.common.AppIcon");
                if (!Boolean.TRUE.equals(ai.getMethod("exists", String.class).invoke(null, icon))) {
                    return false;
                }
                ai.getMethod("set", Context.class, String.class).invoke(null, sApp, icon);
                return true;
            }
            case "icon_bg": {
                String bg = String.valueOf(v);
                if (!java.util.Arrays.asList("", "White", "Red", "Glass").contains(bg)) {
                    return false;
                }
                Class<?> ai = Class.forName("com.newtube.mobile.ui.common.AppIcon");
                ai.getMethod("setBackground", Context.class, String.class).invoke(null, sApp, bg);
                return true;
            }
            default:
                return (key.startsWith("mm") || key.startsWith("mt")) && applyMusic(key, v);
        }
    }

    /**
     * MaxMusic (MeeTube's music side, "MeeTune") keeps its settings in the SharedPreferences file
     * "meetune". The panel's key prefix gives the type (mmb_ boolean, mmi_ int, mmf_ float, mms_ text)
     * and the rest is MeeTune's own preference name; mm_eq turns the Equalizer off (-1) or on a preset.
     */
    private static boolean applyMusic(String key, Object v) {
        // mm* = MaxMusic's file; mt* = MaxTube's own top bar (brand pill name: NavTabs, "meetube_nav_tabs").
        SharedPreferences mt = sApp.getSharedPreferences(key.startsWith("mt") ? "meetube_nav_tabs" : "meetune",
                Context.MODE_PRIVATE);
        if ("mm_eq".equals(key)) {
            int preset = Integer.parseInt(String.valueOf(v));
            if (preset < -1 || preset > 12) {
                return false;
            }
            SharedPreferences.Editor e = mt.edit().putBoolean("eq_enabled", preset >= 0);
            if (preset >= 0) {
                e.putInt("eq_mode", 1).putInt("eq_preset", preset);
            }
            e.commit();
            try {
                Method m = Class.forName("com.newtube.mobile.ui.meetune.MeeTuneEq").getDeclaredMethod("apply", Context.class);
                m.setAccessible(true);
                m.invoke(null, sApp);
            } catch (Throwable ignored) {
                // takes effect with the next song / start
            }
            return true;
        }
        int cut = key.indexOf('_');
        String name = cut > 0 ? key.substring(cut + 1) : "";
        if (!name.matches("[a-z0-9_]{2,40}")) {
            return false;
        }
        SharedPreferences.Editor e = mt.edit();
        String prefix = key.substring(0, cut);
        switch (prefix.length() == 3 ? "mm" + prefix.charAt(2) : "") {
            case "mmb":
                e.putBoolean(name, Boolean.TRUE.equals(v) || "true".equals(String.valueOf(v)));
                break;
            case "mmi":
                e.putInt(name, (int) Math.round(Double.parseDouble(String.valueOf(v))));
                break;
            case "mmf":
                e.putFloat(name, (float) Double.parseDouble(String.valueOf(v)));
                break;
            case "mms": {
                String s = String.valueOf(v == null || v == JSONObject.NULL ? "" : v).trim();
                if (s.length() > 15) {
                    return false;
                }
                e.putString(name, s);
                break;
            }
            default:
                return false;
        }
        e.commit();
        return true;
    }

    private static void call(String cls, String name, Class<?>[] types, Object... args) throws Exception {
        Method m = Class.forName(cls).getMethod(name, types);
        m.invoke(null, args);
    }

    // ---- full settings file (the app's own Settings > export format) ----

    private static volatile boolean sProfileBusy;
    private static volatile java.lang.ref.WeakReference<Activity> sTop;

    /** True while a settings file is being fetched / applied (the app restarts right after). */
    private static boolean maybeApplyProfile(Activity activity) {
        try {
            String raw = prefs().getString("config", null);
            if (raw == null || sProfileBusy) {
                return sProfileBusy;
            }
            JSONObject profile = new JSONObject(raw).optJSONObject("profile");
            if (profile == null) {
                return false;
            }
            final int rev = profile.optInt("rev", 0);
            boolean wanted = prefs().getBoolean("profile_default", false) || rev > prefs().getInt("rev_profile", 0);
            if (!wanted) {
                return false;
            }
            sProfileBusy = true;
            new Thread(() -> {
                String file = get(BASE + "/api/app/profile");
                MAIN.post(() -> {
                    try {
                        if (file == null || activity.isFinishing() || activity.isDestroyed()) {
                            return;
                        }
                        Method apply = Class.forName("com.newtube.mobile.ui.settings.SettingsTransferActivity")
                                .getDeclaredMethod("apply", Activity.class, JSONObject.class);
                        apply.setAccessible(true);
                        apply.invoke(null, activity, new JSONObject(file));
                        // remembered on disk BEFORE the restart, so it is applied only once
                        prefs().edit().putInt("rev_profile", rev).putBoolean("profile_default", false).commit();
                        Context app = activity.getApplicationContext();
                        MAIN.postDelayed(() -> {
                            try {
                                Class.forName("com.liskovsoft.smartyoutubetv2.common.utils.Utils")
                                        .getMethod("restartTheAppAsStored", Context.class).invoke(null, app);
                            } catch (Throwable ignored) {
                            }
                        }, 600);
                    } catch (Throwable e) {
                        // a file this version cannot read: never try it again
                        prefs().edit().putInt("rev_profile", rev).putBoolean("profile_default", false).apply();
                    } finally {
                        sProfileBusy = false;
                    }
                });
            }, "maxtube-profile").start();
            return true;
        } catch (Throwable e) {
            sProfileBusy = false;
            return false;
        }
    }

    private static String get(String url) {
        HttpURLConnection c = null;
        try {
            c = (HttpURLConnection) new URL(url).openConnection();
            c.setConnectTimeout(8000);
            c.setReadTimeout(15000);
            if (c.getResponseCode() != 200) {
                return null;
            }
            try (InputStream in = c.getInputStream()) {
                ByteArrayOutputStream buf = new ByteArrayOutputStream();
                byte[] b = new byte[8192];
                int n;
                while ((n = in.read(b)) > 0) {
                    buf.write(b, 0, n);
                    if (buf.size() > 2 * 1024 * 1024) {
                        return null;
                    }
                }
                return buf.toString("UTF-8");
            }
        } catch (Throwable e) {
            return null;
        } finally {
            if (c != null) {
                c.disconnect();
            }
        }
    }

    // ---- notice ----

    private static void showNoticeIfAny(Activity activity) {
        try {
            String raw = prefs().getString("config", null);
            if (raw == null || activity.isFinishing()) {
                return;
            }
            JSONObject n = new JSONObject(raw).optJSONObject("notice");
            if (n == null || n.optString("text").isEmpty()) {
                return;
            }
            String id = n.optString("id");
            int maxVc = n.optInt("max_vc", 0);
            if (maxVc > 0 && versionCode() >= maxVc) {
                return;
            }
            boolean every = n.optBoolean("every_open", false);
            if (!every && id.equals(prefs().getString("notice_seen", ""))) {
                return;
            }
            if (every && id.equals(sShownThisRun)) {
                return;
            }
            sShownThisRun = id;
            prefs().edit().putString("notice_seen", id).apply();
            AlertDialog.Builder b = new AlertDialog.Builder(activity)
                    .setMessage(n.optString("text"))
                    .setCancelable(true);
            if (!n.optString("title").isEmpty()) {
                b.setTitle(n.optString("title"));
            }
            String url = n.optString("url");
            if (url.startsWith("https://")) {
                b.setPositiveButton(n.optString("button", "OK").isEmpty() ? "OK" : n.optString("button", "OK"), (d, w) -> {
                    try {
                        activity.startActivity(new Intent(Intent.ACTION_VIEW, Uri.parse(url)));
                    } catch (Throwable ignored) {
                    }
                });
                b.setNegativeButton(android.R.string.cancel, null);
            } else {
                b.setPositiveButton(android.R.string.ok, null);
            }
            b.show();
        } catch (Throwable ignored) {
        }
    }

    private static volatile String sShownThisRun = "";
}
