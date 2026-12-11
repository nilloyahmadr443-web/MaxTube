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

    static final String EXTRA_EMAIL = "maxtube_email";

    /** Google's sign-in page with the Gmail picked from the phone's accounts already filled in. */
    public static String withHint(Intent intent, String url) {
        try {
            String email = intent != null ? intent.getStringExtra(EXTRA_EMAIL) : null;
            if (email == null || !email.contains("@")) {
                return url;
            }
            String e = java.net.URLEncoder.encode(email, "UTF-8");
            return url + "&Email=" + e + "&login_hint=" + e;
        } catch (Throwable ignored) {
            return url;
        }
    }

    /**
     * The phone's own Google accounts list (Android's account chooser, no permission needed), then Google's page
     * with that Gmail filled in. Google lets only Chrome reuse the phone's sign-in, so its page still asks once to
     * confirm (password or "Yes" on the phone).
     */
    public static class Pick extends Activity {
        private static final int REQ = 7301;

        @Override
        protected void onCreate(android.os.Bundle state) {
            super.onCreate(state);
            if (state != null) {
                return;
            }
            try {
                Intent choose = android.os.Build.VERSION.SDK_INT >= 26
                        ? android.accounts.AccountManager.newChooseAccountIntent(null, null, new String[]{"com.google"},
                                null, null, null, null)
                        : android.accounts.AccountManager.newChooseAccountIntent(null, null, new String[]{"com.google"},
                                false, null, null, null, null);
                startActivityForResult(choose, REQ);
            } catch (Throwable e) {
                open(null);
            }
        }

        @Override
        protected void onActivityResult(int request, int result, Intent data) {
            super.onActivityResult(request, result, data);
            if (request != REQ) {
                return;
            }
            if (result == RESULT_OK && data != null) {
                open(data.getStringExtra(android.accounts.AccountManager.KEY_ACCOUNT_NAME));
            } else {
                finish(); // cancelled: nothing happens
            }
        }

        private void open(String email) {
            try {
                Intent web = new Intent(this, com.newtube.mobile.ui.signin.MobileWebSignInActivity.class);
                if (getIntent().getExtras() != null) {
                    web.putExtras(getIntent().getExtras()); // the TV code page to open after it (one sign-in)
                }
                startActivity(web.putExtra(EXTRA_EMAIL, email));
            } catch (Throwable ignored) {
            }
            finish();
        }
    }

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
            // one sign-in: asked only when YouTube did not take the app's own sign-in for its website feed
            if (!com.maxtube.web.MaxtubeWeb.needsWebSignIn()) {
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
                    .setPositiveButton("সাইন ইন করুন", (d, w) -> activity.startActivity(new Intent(activity, Pick.class)))
                    .setNegativeButton("পরে", (d, w) -> prefs.edit().putLong("later_at", System.currentTimeMillis()).apply())
                    .show();
        } catch (Throwable e) {
            android.util.Log.w("MaxTube", "web prompt: " + e);
        }
    }
}
