// 根据安卓生命周期与内存回调安排温度采样和缓存回收。
// Schedule thermal sampling and cache trims from Android lifecycle and memory callbacks.
package com.xiaoboluo.d2r;

import android.app.ActivityManager;
import android.app.ApplicationExitInfo;
import android.content.ComponentCallbacks2;
import android.content.Context;
import android.os.Handler;
import android.os.Looper;
import android.util.Log;
import java.util.List;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.atomic.AtomicBoolean;

final class ResourcePolicy {
    private static final ExecutorService worker = Executors.newSingleThreadExecutor();
    private static final AtomicBoolean trimQueued = new AtomicBoolean();
    private static final AtomicBoolean checkedExit = new AtomicBoolean();
    private final Context app;
    private final Handler handler = new Handler(Looper.getMainLooper());
    private boolean active;
    private final Runnable sample = new Runnable() {
        @Override public void run() {
            if (!active) return;
            nativeSample();
            handler.postDelayed(this, 11000);
        }
    };

    ResourcePolicy(Context context) { app = context.getApplicationContext(); }

    void resume() {
        if (active) return;
        active = true;
        nativeResume();
        sample.run();
        if (checkedExit.compareAndSet(false, true)) worker.execute(() -> logPreviousExit(app));
    }

    private static void logPreviousExit(Context app) {
        ActivityManager am = app.getSystemService(ActivityManager.class);
        if (am == null) return;
        try {
            List<ApplicationExitInfo> exits = am.getHistoricalProcessExitReasons(null, 0, 4);
            for (ApplicationExitInfo exit : exits) {
                if (!app.getPackageName().equals(exit.getProcessName())) continue;
                Log.i("dm", "Previous game exit reason=" + exit.getReason() + " pssKiB="
                        + exit.getPss() + " rssKiB=" + exit.getRss());
                break;
            }
        } catch (RuntimeException e) {
            Log.d("dm", "Previous game exit unavailable", e);
        }
    }

    void pause() {
        if (!active) return;
        active = false;
        handler.removeCallbacks(sample);
        nativePause();
    }

    void trim(int level) {
        boolean foregroundPressure = level >= ComponentCallbacks2.TRIM_MEMORY_RUNNING_LOW
                && level <= ComponentCallbacks2.TRIM_MEMORY_RUNNING_CRITICAL;
        if (!foregroundPressure && level < ComponentCallbacks2.TRIM_MEMORY_UI_HIDDEN) return;
        if (!trimQueued.compareAndSet(false, true)) return;
        worker.execute(() -> {
            try { nativeTrim(); }
            finally { trimQueued.set(false); }
        });
    }

    private static native void nativeResume();
    private static native void nativeSample();
    private static native void nativePause();
    private static native void nativeTrim();
}
