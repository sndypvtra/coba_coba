package id.ukuraja.app.ui

import android.app.Application
import id.ukuraja.app.data.Diagnostics
import id.ukurpaket.app.measure.Segmenter
import id.ukurpaket.app.photo.DepthModel
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.sync.Mutex
import kotlinx.coroutines.sync.withLock
import kotlinx.coroutines.withContext

/**
 * The two AI models (MobileSAM-512 and Depth Anything V2), one of each for the whole process, loaded one at a time
 * and never closed while the app lives.
 *
 * Before, every AppModel loaded its own and closed them 3 s after it was cleared. Leaving the app with Back and
 * opening it again then loaded a second pair (another ~100 MB of native memory) while the first could still be
 * loading. And ONNX Runtime crashes natively (SIGSEGV in createSession, seen in this project's tests with three
 * sessions created at once), which no Java handler can catch: the process simply ends. A model closed while a
 * measurement still ran on it ends the same way. One lock and no close remove both.
 */
object Models {
    private val lock = Mutex()
    @Volatile var sam: Segmenter? = null; private set
    @Volatile var depth: DepthModel? = null; private set

    suspend fun sam(app: Application): Segmenter? = lock.withLock {
        sam ?: withContext(Dispatchers.Default) {
            runCatching {
                val am = app.assets
                val threads = (Runtime.getRuntime().availableProcessors() / 2).coerceIn(2, 4)
                Segmenter(am.open("sam/encoder512.onnx").use { it.readBytes() }, am.open("sam/decoder512.onnx").use { it.readBytes() }, threads = threads)
            }.onFailure { Diagnostics.writeCrash(app, "models", it, fatal = false) }.getOrNull()
        }.also { sam = it }
    }

    suspend fun depth(app: Application): DepthModel? = lock.withLock {
        depth ?: withContext(Dispatchers.Default) {
            runCatching {
                val threads = Runtime.getRuntime().availableProcessors().coerceIn(2, 4)
                DepthModel(app.assets.open(DepthModel.ASSET).use { it.readBytes() }, threads)
            }.onFailure { Diagnostics.writeCrash(app, "models", it, fatal = false) }.getOrNull()
        }.also { depth = it }
    }
}
