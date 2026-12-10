package com.newtube.mobile.update;

import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.pm.PackageInstaller;
import android.os.Build;
import android.util.Log;

import androidx.core.app.NotificationCompat;
import androidx.core.app.NotificationManagerCompat;

import com.liskovsoft.smartyoutubetv2.tv.R;

import java.io.File;
import java.io.FileInputStream;
import java.io.InputStream;
import java.io.OutputStream;

/**
 * MAXTUBE(auto install): a downloaded update is installed by MaxTube itself through Android's
 * PackageInstaller, asking for no tap where Android allows it (Android 12+, once MaxTube is the app
 * that installed itself - so from the second update on). When Android still wants a confirmation
 * (the first time, or a phone that always asks), one notification "Tap to finish the update" opens it.
 */
public final class MaxTubeAutoInstall extends BroadcastReceiver {
    private static final String TAG = "MaxTubeAutoInstall";
    private static final String ACTION = "com.maxtube.app.AUTO_INSTALL_RESULT";
    private static final String CHANNEL_ID = "maxtube_auto_update";
    private static final int NOTIFICATION_ID = 0x4D5401;

    /** @return true when the install was handed to Android */
    public static boolean install(Context context, String apkPath) {
        File apk = apkPath != null ? new File(apkPath) : null;
        if (apk == null || !apk.isFile()) {
            return false;
        }
        PackageInstaller installer = context.getPackageManager().getPackageInstaller();
        PackageInstaller.SessionParams params = new PackageInstaller.SessionParams(PackageInstaller.SessionParams.MODE_FULL_INSTALL);
        params.setAppPackageName(context.getPackageName());
        params.setSize(apk.length());
        if (Build.VERSION.SDK_INT >= 31) {
            params.setRequireUserAction(PackageInstaller.SessionParams.USER_ACTION_NOT_REQUIRED);
        }
        if (Build.VERSION.SDK_INT >= 26) {
            params.setInstallReason(android.content.pm.PackageManager.INSTALL_REASON_USER);
        }
        int id = -1;
        try {
            id = installer.createSession(params);
            try (PackageInstaller.Session session = installer.openSession(id)) {
                try (InputStream in = new FileInputStream(apk);
                     OutputStream out = session.openWrite("base.apk", 0, apk.length())) {
                    byte[] buffer = new byte[64 * 1024];
                    int n;
                    while ((n = in.read(buffer)) > 0) {
                        out.write(buffer, 0, n);
                    }
                    session.fsync(out);
                }
                Intent result = new Intent(ACTION).setClass(context, MaxTubeAutoInstall.class);
                int flags = PendingIntent.FLAG_UPDATE_CURRENT | (Build.VERSION.SDK_INT >= 31 ? PendingIntent.FLAG_MUTABLE : 0);
                session.commit(PendingIntent.getBroadcast(context, id, result, flags).getIntentSender());
            }
            Log.d(TAG, "update handed to Android");
            return true;
        } catch (Exception e) {
            Log.e(TAG, "auto install failed: " + e);
            if (id != -1) {
                try {
                    installer.abandonSession(id);
                } catch (Exception ignored) {
                }
            }
            return false;
        }
    }

    @Override
    public void onReceive(Context context, Intent intent) {
        int status = intent.getIntExtra(PackageInstaller.EXTRA_STATUS, PackageInstaller.STATUS_FAILURE);
        if (status == PackageInstaller.STATUS_PENDING_USER_ACTION) {
            Intent confirm = intent.getParcelableExtra(Intent.EXTRA_INTENT);
            if (confirm == null) {
                return;
            }
            confirm.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
            if (com.liskovsoft.sharedutils.helpers.Helpers.isAppInForeground()) {
                try {
                    context.startActivity(confirm);
                    return;
                } catch (Exception e) {
                    Log.w(TAG, "confirm screen not opened: " + e);
                }
            }
            notifyConfirm(context, confirm);
        } else if (status != PackageInstaller.STATUS_SUCCESS) {
            Log.e(TAG, "install ended: " + status + " " + intent.getStringExtra(PackageInstaller.EXTRA_STATUS_MESSAGE));
        }
    }

    private static void notifyConfirm(Context context, Intent confirm) {
        NotificationManagerCompat manager = NotificationManagerCompat.from(context);
        if (!manager.areNotificationsEnabled()) {
            return;
        }
        if (Build.VERSION.SDK_INT >= 26) {
            NotificationChannel channel = new NotificationChannel(CHANNEL_ID,
                    context.getString(R.string.maxtube_auto_update_channel), NotificationManager.IMPORTANCE_HIGH);
            context.getSystemService(NotificationManager.class).createNotificationChannel(channel);
        }
        PendingIntent tap = PendingIntent.getActivity(context, NOTIFICATION_ID, confirm,
                PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
        try {
            manager.notify(NOTIFICATION_ID, new NotificationCompat.Builder(context, CHANNEL_ID)
                    .setSmallIcon(R.drawable.ic_mobile_update)
                    .setContentTitle(context.getString(R.string.maxtube_auto_update_title))
                    .setContentText(context.getString(R.string.maxtube_auto_update_text))
                    .setContentIntent(tap)
                    .setAutoCancel(true)
                    .build());
        } catch (SecurityException e) {
            Log.w(TAG, "no notification: " + e);
        }
    }
}
