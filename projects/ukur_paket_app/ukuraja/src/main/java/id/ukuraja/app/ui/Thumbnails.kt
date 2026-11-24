package id.ukuraja.app.ui

import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.util.LruCache
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Box
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.produceState
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.asImageBitmap
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.unit.dp
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import java.io.File

/**
 * Evidence photos for the lists and the detail screen: decoded off the main thread, reduced on decode, and kept in one
 * memory-bounded cache. Before, every list row decoded its photo on the main thread while the screen was built, and the
 * home list built every row of the day at once: a long day of parcels meant seconds of frozen screen and hundreds of
 * megabytes of pictures.
 */
object Thumbnails {
    /** At most 24 MB of decoded pictures, oldest unused dropped first. */
    const val MAX_KB = 24 * 1024
    private val cache = object : LruCache<String, Bitmap>(MAX_KB) {
        override fun sizeOf(key: String, value: Bitmap) = (value.byteCount / 1024).coerceAtLeast(1)
    }

    private fun key(path: String, sample: Int) = "$sample|$path|${File(path).lastModified()}"

    fun cached(path: String?, sample: Int): Bitmap? = path?.let { cache.get(key(it, sample)) }

    /** [path] decoded at 1/[sample] (list thumbnails as RGB 565: a photo has no transparency, half the memory). */
    fun load(path: String, sample: Int): Bitmap? {
        val k = key(path, sample)
        cache.get(k)?.let { return it }
        val b = runCatching {
            BitmapFactory.decodeFile(path, BitmapFactory.Options().apply {
                inSampleSize = sample
                if (sample >= 4) inPreferredConfig = Bitmap.Config.RGB_565
            })
        }.getOrNull() ?: return null
        cache.put(k, b)
        return b
    }

    fun clear() = cache.evictAll()
    fun sizeKb() = cache.size()
}

/** An evidence photo from a file (decoded at 1/[sample], in the background), or a placeholder. */
@Composable
fun Photo(path: String?, modifier: Modifier, sample: Int = 2) {
    val bmp = if (LocalStill.current) remember(path, sample) { path?.let { Thumbnails.load(it, sample) } }   // screenshot tests: at once
    else {
        val b by produceState(Thumbnails.cached(path, sample), path, sample) {
            if (value == null && path != null) value = withContext(Dispatchers.IO) { Thumbnails.load(path, sample) }
        }
        b
    }
    if (bmp != null) Image(bmp.asImageBitmap(), null, modifier, contentScale = ContentScale.Crop)
    else Box(modifier.background(Color(0xFFE5E9F0)), contentAlignment = Alignment.Center) { Sym("photo_camera", 28.dp, C.t3) }
}
