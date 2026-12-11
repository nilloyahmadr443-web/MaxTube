package com.maxtube.remote;

import android.app.Activity;
import android.content.Intent;
import android.content.SharedPreferences;

/**
 * MAXTUBE(phone YouTube feed, owner 2026-12-11): Home, Music and Live come from the YouTube phone app's own feed only
 * with the YouTube web sign-in (MaxTube's Gmail sign-in happens in the phone's browser and does not make one).
 * Signed in, without the web sign-in, Home asks once - again after a day when "পরে" was chosen.
 */
public final class MaxTubeWebPrompt {
    private static final String PREFS = "maxtube_web_prompt";
    private static final long AGAIN_MS = 24L * 60 * 60 * 1000;
    private static boolean sShownThisRun;

    private MaxTubeWebPrompt() {}

    public static void maybe(Activity activity) {
        try {
            if (sShownThisRun || activity == null || activity.isFinishing() || activity.isDestroyed()) {
                return;
            }
            if (com.newtube.mobile.ui.signin.WebSignInState.isSignedIn(activity)) {
                return;
            }
            if (!com.liskovsoft.youtubeapi.service.YouTubeSignInService.instance().isSigned()) {
                return;
            }
            SharedPreferences prefs = activity.getSharedPreferences(PREFS, Activity.MODE_PRIVATE);
            long now = System.currentTimeMillis();
            if (now - prefs.getLong("later_at", 0) < AGAIN_MS) {
                return;
            }
            sShownThisRun = true;
            new android.app.AlertDialog.Builder(activity)
                    .setTitle("YouTube-এর মতো সাজেশন চালু করুন")
                    .setMessage("আপনার Home, Music ও Live-এ ঠিক YouTube অ্যাপের মতো ভিডিও পেতে একবার YouTube-এ সাইন ইন করুন।\n\n"
                            + "অনুগ্রহ করে একই Gmail বেছে নিন। এটি একবারই করতে হবে।")
                    .setPositiveButton("সাইন ইন করুন", (d, w) -> activity.startActivity(
                            new Intent(activity, com.newtube.mobile.ui.signin.MobileWebSignInActivity.class)))
                    .setNegativeButton("পরে", (d, w) -> prefs.edit().putLong("later_at", System.currentTimeMillis()).apply())
                    .show();
        } catch (Throwable e) {
            android.util.Log.w("MaxTube", "web prompt: " + e);
        }
    }
}
