package id.ukuraja.app

import android.app.ActivityManager
import android.app.Application
import android.app.ApplicationExitInfo
import android.graphics.Bitmap
import id.ukuraja.app.data.Diagnostics
import id.ukuraja.app.data.Housekeeping
import id.ukuraja.app.data.Measurement
import id.ukuraja.app.data.Status
import id.ukuraja.app.data.Store
import id.ukuraja.app.ui.AppModel
import id.ukuraja.app.ui.Thumbnails
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertSame
import org.junit.Assert.assertTrue
import org.junit.Before
import org.junit.Test
import kotlinx.coroutines.async
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.RuntimeEnvironment
import org.robolectric.Shadows.shadowOf
import org.robolectric.annotation.Config
import org.robolectric.annotation.GraphicsMode
import org.robolectric.shadows.ShadowActivityManager
import org.robolectric.shadows.ShadowLooper
import java.io.File

/** Long use on a PDA: errors that must not end the app, memory that must not grow, a disk that must not fill. */
@RunWith(RobolectricTestRunner::class)
@GraphicsMode(GraphicsMode.Mode.NATIVE)
@Config(sdk = [35])
class StabilityTest {
    private val app: Application = RuntimeEnvironment.getApplication()

    @Before fun clean() {
        Store.flushAll(); File(app.filesDir, "ukuraja.json").delete()
        Diagnostics.dir(app).deleteRecursively()
        File(app.filesDir, "photo_sessions").deleteRecursively()
    }

    @Test fun anErrorInTheBackgroundIsRecordedAndTheAppGoesOn() {
        val m = AppModel(app, preload = false)
        val job = m.launchSafe { throw IllegalStateException("boom in a measurement") }
        ShadowLooper.idleMainLooper()
        assertTrue(job.isCompleted)
        val f = Diagnostics.files(app).first { it.name.startsWith("error_") }
        assertTrue(f.readText().contains("boom in a measurement"))
        assertTrue(f.readText().contains("caught, app kept running"))
        assertTrue(m.message!!.startsWith("Terjadi kesalahan"))
        // running out of memory is told in the courier's words and frees the thumbnails
        m.launchSafe { throw OutOfMemoryError("test") }
        ShadowLooper.idleMainLooper()
        assertEquals("Memori HP penuh: ulangi foto.", m.message)
    }

    @Test fun theModelsAreLoadedOnceEvenWhenAskedFromSeveralPlacesAtOnce() = kotlinx.coroutines.runBlocking {
        // the situation of the native crash (SIGSEGV in ONNX Runtime's createSession): several loads at the same time
        val sams = (1..3).map { async(kotlinx.coroutines.Dispatchers.Default) { id.ukuraja.app.ui.Models.sam(app) } }
        val depths = (1..2).map { async(kotlinx.coroutines.Dispatchers.Default) { id.ukuraja.app.ui.Models.depth(app) } }
        val s = sams.map { it.await() }; val d = depths.map { it.await() }
        assertNotNull(s[0]); assertNotNull(d[0])
        assertTrue(s.all { it === s[0] }); assertTrue(d.all { it === d[0] })
        // a second AppModel (the app opened again) uses the same ones
        val m = AppModel(app, preload = false)
        assertSame(s[0], m.samNow()); assertSame(d[0], m.photo.depthNow())
    }

    @Test fun anUncaughtCrashLeavesItsRecordAndTheReportHasIt() {
        Diagnostics.writeCrash(app, "main", RuntimeException("camera died"))
        val report = Diagnostics.report(app)
        assertTrue(report.contains("UkurAja crash"))
        assertTrue(report.contains("camera died"))
        assertTrue(report.contains("memory: java"))
        // at most 20 crash files are kept
        repeat(25) { Diagnostics.writeCrash(app, "t$it", RuntimeException("e$it")); Thread.sleep(2) }
        assertTrue(Diagnostics.files(app).count { it.name.startsWith("crash_") } <= 20)
    }

    @Test fun howTheAppEndedIsReadOnceAndTheAbnormalOnesAreLogged() {
        val am = app.getSystemService(ActivityManager::class.java)
        val sam = shadowOf(am)
        sam.addApplicationExitInfo(ShadowActivityManager.ApplicationExitInfoBuilder.newBuilder()
            .setProcessName(app.packageName).setReason(ApplicationExitInfo.REASON_USER_REQUESTED).setTimestamp(1_000).build())
        sam.addApplicationExitInfo(ShadowActivityManager.ApplicationExitInfoBuilder.newBuilder()
            .setProcessName(app.packageName).setReason(ApplicationExitInfo.REASON_LOW_MEMORY).setTimestamp(2_000).setDescription("lmk").build())
        val first = Diagnostics.newExits(app)
        assertEquals(2, first.size)
        val low = first.first { it.abnormal }
        assertEquals("LOW_MEMORY", low.reason)
        assertEquals("memori HP penuh", Diagnostics.plain(low.reason))
        assertTrue(File(Diagnostics.dir(app), "exits.txt").readText().contains("LOW_MEMORY"))
        // the next start: nothing new
        assertTrue(Diagnostics.newExits(app).isEmpty())
    }

    @Test fun abandonedFoldersAreDeletedAndOldRawFilesTrimmed() {
        val root = File(app.filesDir, "photo_sessions").apply { mkdirs() }
        val now = System.currentTimeMillis()
        fun session(name: String, ageMs: Long, vararg files: String) = File(root, name).apply {
            mkdirs(); files.forEach { File(this, it).writeBytes(ByteArray(1000)) }
            listFiles()!!.forEach { it.setLastModified(now - ageMs) }; setLastModified(now - ageMs)
        }
        val abandonedOld = session("a_old", 2 * 24 * 3600_000L, "photo_0.jpg", "depth_0.u16")
        val abandonedNew = session("a_new", 3600_000L, "photo_0.jpg")
        val usedOld = session("u_old", 40L * 24 * 3600_000, "photo_0.jpg", "evidence.jpg", "depth_0.u16", "mask_0.png", "sweep_0.u8", "shot_0.json")
        val usedNew = session("u_new", 24 * 3600_000L, "evidence.jpg", "depth_0.u16")
        val current = session("current", 3 * 24 * 3600_000L, "photo_0.jpg")
        val ms = listOf(Measurement(resi = "1", lengthCm = 1.0, widthCm = 1.0, heightCm = 1.0, status = Status.OK, confidence = 100, session = usedOld.path,
            photo = File(usedOld, "evidence.jpg").path), Measurement(resi = "2", lengthCm = 1.0, widthCm = 1.0, heightCm = 1.0, status = Status.OK,
            confidence = 100, photo = File(usedNew, "evidence.jpg").path))
        val r = Housekeeping.run(root, Housekeeping.used(ms), current, now)
        assertFalse(abandonedOld.exists())                       // nobody's, two days old
        assertTrue(abandonedNew.exists())                        // nobody's yet, but maybe still being measured
        assertTrue(current.exists())                             // the one open now
        assertEquals(setOf("photo_0.jpg", "evidence.jpg", "shot_0.json"), usedOld.list()!!.toSet())   // raw files gone, the rest kept
        assertTrue(File(usedNew, "depth_0.u16").exists())        // a record younger than 30 days keeps everything
        assertEquals(1, r.removedFolders); assertEquals(1, r.strippedFolders)
        assertEquals(2000L + 3000L, r.freedBytes)
    }

    @Test fun thumbnailsAreDecodedOnceAndCanBeDropped() {
        val f = File(app.cacheDir, "thumb.jpg")
        Bitmap.createBitmap(960, 1280, Bitmap.Config.ARGB_8888).compress(Bitmap.CompressFormat.JPEG, 80, f.outputStream())
        Thumbnails.clear()
        val a = Thumbnails.load(f.path, 4)!!
        assertEquals(240, a.width); assertEquals(Bitmap.Config.RGB_565, a.config)
        assertSame(a, Thumbnails.load(f.path, 4))                // from the cache
        assertSame(a, Thumbnails.cached(f.path, 4))
        assertTrue(Thumbnails.sizeKb() in 1..Thumbnails.MAX_KB)
        Thumbnails.clear()
        assertNull(Thumbnails.cached(f.path, 4))
        assertNull(Thumbnails.load(File(app.cacheDir, "missing.jpg").path, 4))
    }

    @Test fun recordsAreWrittenInTheBackgroundAndAFailedWriteIsReported() {
        val s = Store(app)
        repeat(50) { s.save(Measurement(resi = "R$it", lengthCm = 1.0, widthCm = 1.0, heightCm = 1.0, status = Status.OK, confidence = 100)) }
        assertEquals(50, s.measurements.value.size)              // at once in memory
        Store.flushAll()
        assertEquals(50, Store(app).measurements.value.size)     // and in the file
        assertNull(s.writeError.value)
        // the file cannot be written (a directory where the temp file goes): reported, nothing thrown
        val tmp = File(app.filesDir, "ukuraja.json.tmp"); tmp.mkdirs(); File(tmp, "x").writeText("x")
        s.save(Measurement(resi = "R50", lengthCm = 1.0, widthCm = 1.0, heightCm = 1.0, status = Status.OK, confidence = 100))
        Store.flushAll()
        assertNotNull(s.writeError.value)
        assertEquals(51, s.measurements.value.size)
        tmp.deleteRecursively()
        s.save(Measurement(resi = "R51", lengthCm = 1.0, widthCm = 1.0, heightCm = 1.0, status = Status.OK, confidence = 100))
        Store.flushAll()
        assertNull(s.writeError.value)
        assertEquals(52, Store(app).measurements.value.size)
    }
}
