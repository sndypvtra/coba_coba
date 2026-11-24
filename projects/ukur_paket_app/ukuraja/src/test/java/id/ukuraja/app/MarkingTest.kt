package id.ukuraja.app

import android.app.Application
import android.graphics.Bitmap
import id.ukuraja.app.data.Store
import id.ukuraja.app.scan.ScanCamera
import id.ukuraja.app.scan.Window
import id.ukuraja.app.ui.AppModel
import id.ukuraja.app.ui.LiveMarker
import id.ukuraja.app.ui.Models
import id.ukuraja.app.ui.PhotoFlow
import id.ukuraja.app.ui.PhotoShotUi
import id.ukuraja.app.ui.PickPoint
import id.ukuraja.app.ui.Prompt
import id.ukurpaket.app.marker.Aruco
import id.ukurpaket.app.marker.Luma
import id.ukurpaket.app.marker.MarkerSheet
import id.ukurpaket.app.measure.Mask
import id.ukurpaket.app.measure.PromptPoint
import kotlinx.coroutines.runBlocking
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Before
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.RuntimeEnvironment
import org.robolectric.annotation.Config
import org.robolectric.annotation.GraphicsMode
import org.robolectric.shadows.ShadowLooper
import java.io.File
import java.util.Locale

/**
 * Marking the parcel the way a courier corrects a cut-out that took only part of it: with a box from the cut-out
 * stretched over the rest, with a point on the missing part, with a point on what is not the parcel, and back with
 * Urungkan. Real MobileSAM-512 on the synthetic photo (a 40 x 30 x 20 cm carton and the A4 sheet).
 */
@RunWith(RobolectricTestRunner::class)
@GraphicsMode(GraphicsMode.Mode.NATIVE)
@Config(sdk = [35])
class MarkingTest {
    private val app: Application = RuntimeEnvironment.getApplication()
    private val scene = Scene()
    private val truth: Mask = scene.mask()

    @Before fun clean() { Store.flushAll(); File(app.filesDir, "ukuraja.json").delete() }

    private class Setup(val m: AppModel, val f: PhotoFlow, val markerCenter: Pair<Float, Float>)

    private fun setup(): Setup {
        val m = AppModel(app, preload = false)
        m.openResi("11009876543210")
        val f = m.photo
        val argb = scene.render()
        val half = scene.half(argb)
        val pic = Bitmap.createBitmap(half, scene.w / 2, scene.h / 2, Bitmap.Config.ARGB_8888)
        val sam = runBlocking { Models.sam(app) }!!
        val e = sam.embed(half, scene.w / 2, scene.h / 2)
        val det = Aruco.detect(Luma(scene.w, scene.h, scene.luma(argb)), MarkerSheet.IDS).first()
        val mc = det.corners.map { it.a }.average().toFloat() / 2 to det.corners.map { it.b }.average().toFloat() / 2
        f.seed(PhotoShotUi(0, pic, scene.k.scaled(scene.w / 2, scene.h / 2), scene.up, scene.down.toFloat(), true), e, scene.depth(1.3))
        return Setup(m, f, mc)
    }

    /** Runs the main looper until [done] or 30 s. */
    private fun until(done: () -> Boolean) {
        val t0 = System.currentTimeMillis()
        while (!done() && System.currentTimeMillis() - t0 < 30_000) { ShadowLooper.idleMainLooper(); Thread.sleep(10) }
        assertTrue("timed out", done())
    }

    private fun PhotoFlow.shot() = shots.first { it.index == 0 }
    private fun PhotoFlow.settled() = shot().let { it.stage == null && (it.result != null || it.error != null) }

    private fun iou(a: Mask) = a.iou(truth)
    private val tb = truth.bounds()!!.map { it.toFloat() }

    @Test fun aPartCutOutIsCompletedWithTheBoxOrAPointAndTakenBack() {
        val f = setup().f
        // a cut-out of only part of the parcel: a box over its left half
        val leftHalf = listOf(tb[0], tb[1], (tb[0] + tb[2]) / 2, tb[3])
        f.pick(0, Prompt(box = leftHalf))
        until { f.settled() }
        val partial = f.shot().mask!!
        println(String.format(Locale.US, "partial cut-out: IoU %.2f with the carton", iou(partial)))
        assertTrue(iou(partial) < 0.8)

        // Kotak: the box stretched over the whole parcel (with a small margin)
        val full = listOf(tb[0] - 4, tb[1] - 4, tb[2] + 4, tb[3] + 4)
        f.pick(0, Prompt(box = full))
        until { f.settled() }
        val boxed = f.shot().mask!!
        println(String.format(Locale.US, "box over the parcel: IoU %.2f; size %s", iou(boxed), f.shot().result?.let { "${it.lengthCm} x ${it.widthCm} x ${it.heightCm}" }))
        assertTrue("the box must cut out the carton", iou(boxed) > 0.8)
        assertNotNull(f.shot().result)

        // Urungkan: back to the half cut-out, then again to nothing more
        assertTrue(f.canUndo(0))
        f.undo(0)
        until { f.settled() }
        assertEquals(leftHalf, f.shot().box)
        assertEquals(partial.area.toDouble(), f.shot().mask!!.area.toDouble(), partial.area * 0.02)

        // Tambah bagian: a point on the missing right half
        val right = PickPoint((tb[0] + 3 * tb[2]) / 4, (tb[1] + tb[3]) / 2, true)
        f.pick(0, Prompt(box = null, tap = listOf((3 * tb[0] + tb[2]) / 4, (tb[1] + tb[3]) / 2), extra = listOf(right)))
        until { f.settled() }
        println(String.format(Locale.US, "tap + point on the missing part: IoU %.2f", iou(f.shot().mask!!)))
        assertTrue(iou(f.shot().mask!!) > iou(partial))
    }

    @Test fun aPointOnWhatIsNotTheParcelTakesItOut() {
        val s = setup(); val f = s.f
        // a box over the parcel and the sheet beside it: the cut-out takes in part of the sheet
        val (mx, my) = s.markerCenter
        val wide = listOf(minOf(tb[0], mx - 30), minOf(tb[1], my - 30), maxOf(tb[2], mx + 30), maxOf(tb[3], my + 30))
        f.pick(0, Prompt(box = wide))
        until { f.settled() }
        // Buang bagian: a point on the sheet
        f.pick(0, Prompt(box = wide, extra = listOf(PickPoint(mx, my, false))))
        until { f.settled() }
        assertFalse("the sheet's middle is out of the cut-out", f.shot().mask!![mx, my])
        assertEquals(1, f.shot().extra.size)
    }

    @Test fun theCutOutFollowsTheBoxWhileItMovesAndIsMeasuredWhenReleased() {
        val f = setup().f
        val box = listOf(tb[0] - 4, tb[1] - 4, tb[2] + 4, tb[3] + 4)
        // a few boxes while the finger moves: only the newest is cut out, nothing is measured
        for (d in listOf(40f, 25f, 10f, 0f)) f.preview(0, Prompt(box = listOf(box[0] + d, box[1], box[2], box[3])))
        until { f.shot().draft && f.shot().box == box }
        assertNull(f.shot().result)
        // the finger lifts: measured
        f.pick(0, Prompt(box = box))
        until { f.settled() }
        assertFalse(f.shot().draft)
        assertNotNull(f.shot().result)
    }

    @Test fun eachCorrectionIsQuickEnoughToFollowAFinger() {
        val sam = runBlocking { Models.sam(app) }!!
        val half = scene.half(scene.render())
        val e = sam.embed(half, scene.w / 2, scene.h / 2)
        val box = floatArrayOf(tb[0], tb[1], tb[2], tb[3])
        repeat(3) { sam.prompt(e, emptyList(), box) }                    // warm up
        val t0 = System.nanoTime(); val n = 20
        repeat(n) { i -> sam.prompt(e, listOf(PromptPoint(tb[0] + i, tb[1] + 20, true)), box).first().largestPart() }
        val ms = (System.nanoTime() - t0) / 1e6 / n
        println(String.format(Locale.US, "one correction (decoder + largest part) on this PC: %.1f ms", ms))
        assertTrue(ms < 500)
    }

    @Test fun aCutOutAtThePhotosEdgeIsFlagged() {
        val w = 100; val h = 80
        val inside = Mask(w, h, BooleanArray(w * h) { i -> val x = i % w; val y = i / w; x in 20..60 && y in 20..50 })
        val cut = Mask(w, h, BooleanArray(w * h) { i -> val x = i % w; val y = i / w; x in 70..99 && y in 20..60 })
        assertFalse(PhotoFlow.touchesEdge(inside))
        assertTrue(PhotoFlow.touchesEdge(cut))
    }

    @Test fun theScannersStripIsTheSameAreaOnScreenAndInTheFrame() {
        // the strip in the sensor's frame, turned upright again as the camera turns it, is the strip
        for (rot in listOf(0, 90, 180, 270)) {
            val sw = 1280; val sh = 960
            val r = ScanCamera.sensorRect(ScanCamera.STRIP, rot)
            val corners = listOf(r[0] to r[1], r[2] to r[1], r[2] to r[3], r[0] to r[3]).map { (fx, fy) -> LiveMarker.upright(fx * sw, fy * sh, sw, sh, rot) }
            val uw = if (rot % 180 == 0) sw else sh; val uh = if (rot % 180 == 0) sh else sw
            val us = corners.map { it.first / uw }; val vs = corners.map { it.second / uh }
            assertEquals("rot $rot left", ScanCamera.STRIP.left, us.min(), 1e-4f); assertEquals("rot $rot right", ScanCamera.STRIP.right, us.max(), 1e-4f)
            assertEquals("rot $rot top", ScanCamera.STRIP.top, vs.min(), 1e-4f); assertEquals("rot $rot bottom", ScanCamera.STRIP.bottom, vs.max(), 1e-4f)
        }
        // on screen the window shows a little more than the strip, all round, and the strip sits inside it
        val inWin: Window = ScanCamera.stripInWindow()
        assertTrue(inWin.left > 0f && inWin.top > 0f && inWin.right < 1f && inWin.bottom < 1f)
        assertEquals(inWin.left, inWin.top, 0.01f)
    }
}
