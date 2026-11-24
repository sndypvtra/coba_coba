package id.ukuraja.app

import android.app.Application
import android.content.ComponentCallbacks2
import id.ukuraja.app.data.Diagnostics
import id.ukuraja.app.ui.Thumbnails

/** The process: crash records from the first moment on, and memory given back when the system asks. */
class UkurAjaApp : Application() {
    override fun onCreate() {
        super.onCreate()
        Diagnostics.install(this)
    }

    @Suppress("DEPRECATION")
    override fun onTrimMemory(level: Int) {
        super.onTrimMemory(level)
        if (level >= ComponentCallbacks2.TRIM_MEMORY_RUNNING_LOW) {
            Thumbnails.clear()
            if (level >= ComponentCallbacks2.TRIM_MEMORY_RUNNING_CRITICAL && level < ComponentCallbacks2.TRIM_MEMORY_UI_HIDDEN)
                Diagnostics.log(this, "system asked to free memory (level $level) · ${Diagnostics.memoryLine(this)}")
        }
    }
}
