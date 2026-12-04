package id.ukuraja.app

import android.app.Activity
import android.app.Application
import android.graphics.Bitmap
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.asImageBitmap
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.unit.Density
import com.github.takahirom.roborazzi.captureRoboImage
import id.ukuraja.app.data.Measurement
import id.ukuraja.app.data.Status
import id.ukuraja.app.ui.App
import id.ukuraja.app.ui.AppModel
import id.ukuraja.app.ui.C
import id.ukuraja.app.ui.Draft
import id.ukuraja.app.ui.GuideScreen
import id.ukuraja.app.ui.GuidePages
import id.ukuraja.app.ui.LiveMarkerState
import id.ukuraja.app.ui.LocalStill
import id.ukuraja.app.ui.PhotoCameraChrome
import id.ukuraja.app.ui.PhotoFlow
import id.ukuraja.app.ui.PhotoOutcome
import id.ukuraja.app.ui.PhotoShotUi
import id.ukuraja.app.ui.PhotoShotView
import id.ukuraja.app.ui.PickActions
import id.ukuraja.app.ui.PickPoint
import id.ukuraja.app.ui.MarkMode
import id.ukuraja.app.ui.MarkFullScreen
import id.ukuraja.app.scan.ScanCamera
import id.ukurpaket.app.measure.Mask
import id.ukuraja.app.ui.ScanChrome
import id.ukuraja.app.ui.ExcelChoices
import id.ukuraja.app.ui.T
import id.ukuraja.app.data.Period
import id.ukuraja.app.data.Report
import id.ukuraja.app.data.ReportInfo
import id.ukuraja.app.data.Thumbs
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.ui.draw.clip
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import id.ukuraja.app.scan.Hint
import id.ukuraja.app.scan.ResiReader
import id.ukuraja.app.scan.ScanStep
import id.ukuraja.app.scan.Seen
import com.google.mlkit.vision.barcode.common.Barcode
import com.google.zxing.BarcodeFormat
import com.google.zxing.MultiFormatWriter
import android.graphics.Canvas
import android.graphics.Paint
import android.graphics.Typeface
import id.ukuraja.app.ui.Screen
import id.ukuraja.app.ui.UkurAjaTheme
import id.ukurpaket.app.marker.Aruco
import id.ukurpaket.app.marker.Luma
import id.ukurpaket.app.marker.MarkerObservation
import id.ukurpaket.app.marker.MarkerSheet
import id.ukurpaket.app.photo.DepthModel
import id.ukurpaket.app.photo.PhotoCamera
import id.ukurpaket.app.photo.PhotoFiles
import id.ukurpaket.app.photo.PhotoMeasure
import id.ukurpaket.app.photo.PhotoResult
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.RuntimeEnvironment
import org.robolectric.annotation.Config
import org.robolectric.annotation.GraphicsMode
import java.io.File
import java.util.Locale

/**
 * Every UkurAja screen rendered on the JVM (phone 412 x 892 dp at 3x) into ukuraja/screenshots/. The photo screens show
 * what the real engine makes of a synthetic photo (Scene: a 40 x 30 x 20 cm carton and the A4 marker, the depth model's
 * height 30 % off): the marker found by Aruco, the size by PhotoMeasure, as on the phone.
 */
@RunWith(RobolectricTestRunner::class)
@GraphicsMode(GraphicsMode.Mode.NATIVE)
@Config(sdk = [35], qualifiers = "w412dp-h892dp-xxhdpi")
open class ScreenshotTest {
    private val app: Application = RuntimeEnvironment.getApplication()
    /** Where the pictures go, and the system font size they are drawn at (the subclasses: a small phone, a big font). */
    protected open val out = "screenshots"
    protected open val fontScale = 1f

    private fun shot(name: String, content: @Composable () -> Unit) =
        captureRoboImage("$out/$name.png") {
            val d = LocalDensity.current
            CompositionLocalProvider(LocalStill provides true, LocalDensity provides Density(d.density, fontScale)) {
                UkurAjaTheme { Box(Modifier.fillMaxSize().background(C.bg)) { content() } }
            }
        }

    private fun model(): AppModel {
        id.ukuraja.app.data.Store.flushAll(); File(app.filesDir, "ukuraja.json").delete()
        return AppModel(app, preload = false)
    }

    private fun screen(name: String, m: AppModel, s: Screen) {
        m.stack.clear(); m.stack.add(Screen.Home); if (s != Screen.Home) m.stack.add(s)
        shot(name) { App(m, LocalContext.current as Activity) }
    }

    /**
     * A parcel label held up to the scanner (the preview, 3:4): the resi's Code 128 in the window, the order number's
     * barcode above it and a QR code beside. Returns the picture and the two barcodes' boxes as fractions.
     */
    private fun labelPhoto(withResi: Boolean = true): Triple<Bitmap, Seen, Seen> {
        val w = 960; val h = 1280
        val bmp = Bitmap.createBitmap(w, h, Bitmap.Config.ARGB_8888)
        val c = Canvas(bmp)
        c.drawColor(0xFFB98B5A.toInt())                                   // carton
        val p = Paint(Paint.ANTI_ALIAS_FLAG)
        p.color = 0xFFFCFCF8.toInt(); c.drawRect(40f, 150f, 920f, 1180f, p)  // the label
        fun bars(text: String, x: Float, y: Float, bw: Float, bh: Float): Seen {
            val m = MultiFormatWriter().encode(text, BarcodeFormat.CODE_128, 0, 1)
            val unit = bw / m.width
            p.color = 0xFF111111.toInt()
            for (i in 0 until m.width) if (m.get(i, 0)) c.drawRect(x + i * unit, y, x + (i + 1) * unit, y + bh, p)
            return Seen(text, Barcode.FORMAT_CODE_128, x / w, y / h, (x + bw) / w, (y + bh) / h)
        }
        val order = bars("261124QWERTYU1", 90f, 205f, 420f, 90f)
        p.typeface = Typeface.DEFAULT_BOLD; p.textSize = 30f; c.drawText("No. Pesanan 261124QWERTYU1", 90f, 335f, p)
        val qr = MultiFormatWriter().encode("https://anteraja.id", BarcodeFormat.QR_CODE, 0, 0)
        val qs = 200f / qr.width
        for (y in 0 until qr.height) for (x in 0 until qr.width) if (qr.get(x, y)) c.drawRect(680 + x * qs, 170 + y * qs, 680 + (x + 1) * qs, 170 + (y + 1) * qs, p)
        // the label's middle: the resi, or (a label read the wrong way round) another order number
        val mid = if (withResi) "11009876543210" else "587200000012345678"
        val resi = bars(mid, 110f, 520f, 740f, 190f)
        p.textSize = 44f; c.drawText(mid, if (withResi) 300f else 250f, 770f, p)
        p.typeface = Typeface.DEFAULT; p.textSize = 30f; p.color = 0xFF333333.toInt()
        listOf("Penerima: Budi S.", "Jl. Melati No. 12, Bekasi Timur", "Berat: 2,4 kg · REG").forEachIndexed { i, t -> c.drawText(t, 90f, 880f + i * 50, p) }
        return Triple(bmp, order, resi)
    }

    /** What the scanner's window shows of the 3:4 picture: the full width, the band round the strip. */
    private fun window(full: Bitmap): Bitmap {
        val band = 3f / (4f * ScanCamera.STRIP_ASPECT); val top = ((0.5f - band / 2) * full.height).toInt()
        return Bitmap.createBitmap(full, 0, top, full.width, (band * full.height).toInt())
    }

    /** A barcode's box as ML Kit gives it from the strip it reads: fractions of the strip. */
    private fun inStrip(s: Seen): Seen {
        val st = ScanCamera.STRIP
        val fx = { v: Float -> (v - st.left) / (st.right - st.left) }
        val fy = { v: Float -> (v - st.top) / (st.bottom - st.top) }
        return s.copy(left = fx(s.left), top = fy(s.top), right = fx(s.right), bottom = fy(s.bottom))
    }

    private fun records(dir: File, evidence: File?): List<Measurement> {
        val now = System.currentTimeMillis()
        return listOf(
            Measurement(resi = "11009876543210", lengthCm = 40.1, widthCm = 30.0, heightCm = 20.0, scaleKg = 2.35, status = Status.OK, confidence = 100,
                photo = evidence?.path, scaleSource = "Marker A4", cameraM = 1.30, createdAt = now - 60_000, lat = -6.2384, lon = 106.9756, gpsM = 8f, operator = "Andi"),
            Measurement(resi = "51001234567890", lengthCm = 62.0, widthCm = 41.5, heightCm = 35.0, scaleKg = 8.4, status = Status.OK, confidence = 94,
                photo = evidence?.path, scaleSource = "Marker A3", cameraM = 1.42, createdAt = now - 25 * 60_000, operator = "Andi"),
            Measurement(resi = "11005556667778", lengthCm = 0.0, widthCm = 0.0, heightCm = 0.0, status = Status.HUB, confidence = 0,
                note = "Bentuk tidak beraturan / lunak", createdAt = now - 50 * 60_000, operator = "Andi"),
            Measurement(resi = "51002468013579", lengthCm = 25.4, widthCm = 18.2, heightCm = 9.6, scaleKg = 0.8, status = Status.CHECK, confidence = 60,
                photo = evidence?.path, scaleSource = "AI + skala dari 6 foto marker", cameraM = 1.24, createdAt = now - 80 * 60_000, operator = "Andi"),
        ).also { dir.mkdirs() }
    }

    @Test fun everyScreen() {
        val withMarker = measure(Scene())
        val r = withMarker.result
        println(String.format(Locale.US, "engine on the synthetic photo: %.1f x %.1f x %.1f cm (truth 40 x 30 x 20), marker %b (%.3f m, sigma %.3f), score %d, ok %b, notes %s",
            r.lengthCm, r.widthCm, r.heightCm, r.markerUsed(), r.markerCameraM, r.markerSigma, r.confidence, r.ok, r.notes))
        assertTrue(r.markerUsed())
        assertEquals(40.0, r.lengthCm, 1.5); assertEquals(30.0, r.widthCm, 1.5); assertEquals(20.0, r.heightCm, 1.5)

        // the evidence photo as the app writes it: box, outline, marker labelled
        val dir = File(app.filesDir, "photo_sessions/demo").apply { mkdirs() }
        val ev = File(dir, "evidence.jpg")
        val q = withMarker.shot.markerFractions.first()
        PhotoFiles.evidence(withMarker.full, r.corners, withMarker.shot.outline, ev, q, "Marker A4 · 16 cm")
        File(out).mkdirs(); ev.copyTo(File("$out/bukti_foto.jpg"), overwrite = true)

        val m = model()
        records(dir, ev).forEach { m.store.save(it) }
        m.store.update { it.copy(operator = "Andi · Counter Bekasi") }
        screen("01_beranda", m, Screen.Home)
        // after the app stopped by itself: when, why (Android's own record), the log to send
        m.lastExit = id.ukuraja.app.data.Diagnostics.Exit(System.currentTimeMillis() - 3_600_000, "LOW_MEMORY", null, 0, 0, true)
        screen("01e_beranda_setelah_tertutup", m, Screen.Home)
        m.lastExit = null
        // the label scanner: only the strip is shown and read, so the order number's barcode above it never reaches ML Kit
        val (label, order, resiBox) = labelPhoto()
        val rule = id.ukuraja.app.data.ResiRule.of(id.ukuraja.app.data.Settings())
        val st = ScanCamera.STRIP
        assertFalse("the order number is outside the strip", order.top >= st.top && order.bottom <= st.bottom)
        assertTrue("the resi is inside it", resiBox.top >= st.top && resiBox.bottom <= st.bottom)
        val labelWindow = window(label)
        shot("01b_scan_resi") {
            ScanChrome(ScanStep(null, null, emptyList(), Hint.AIM), true, true, false, false, null, rule, {}, {}, {}, {}, {}) {
                Image(labelWindow.asImageBitmap(), null, Modifier.fillMaxSize(), contentScale = ContentScale.Crop)
            }
        }
        val read = ResiReader(window = id.ukuraja.app.scan.Window.ALL, rule = rule).offer(listOf(inStrip(resiBox)), 0)
        assertEquals("11009876543210", read.resi)
        shot("01c_scan_resi_terbaca") {
            ScanChrome(read, true, true, false, false, null, rule, {}, {}, {}, {}, {}) {
                Image(labelWindow.asImageBitmap(), null, Modifier.fillMaxSize(), contentScale = ContentScale.Crop)
            }
        }
        // a label read the wrong way round: the strip over another order number for a while (the phone passed over the
        // first one on the way): said so, with the codes read to choose from
        val (other, order2, mid2) = labelPhoto(withResi = false)
        val passing = order2.copy(top = 0.42f, bottom = 0.5f)              // the order barcode, while the strip went over it
        val onlyOrder = ResiReader(window = id.ukuraja.app.scan.Window.ALL, rule = rule).run {
            offer(listOf(inStrip(passing)), 0); offer(listOf(inStrip(mid2)), 600); offer(listOf(inStrip(mid2)), 1300)
        }
        assertEquals(Hint.NOT_RESI, onlyOrder.hint)
        assertEquals(2, onlyOrder.choices.size)
        shot("01d_scan_bukan_resi") {
            ScanChrome(onlyOrder, true, true, false, false, null, rule, {}, {}, {}, {}, {}) {
                Image(window(other).asImageBitmap(), null, Modifier.fillMaxSize(), contentScale = ContentScale.Crop)
            }
        }
        // the choice offered: the codes read, each with why it is not a resi
        shot("01f_scan_pilih_nomor") {
            Column(Modifier.padding(24.dp).fillMaxWidth().clip(RoundedCornerShape(28.dp)).background(androidx.compose.ui.graphics.Color.White).padding(20.dp)) {
                id.ukuraja.app.ui.ResiChoiceList(onlyOrder.choices, rule) {}
            }
        }
        listOf("siapkan", "scan", "taruh", "posisi", "foto", "ketuk", "hasil").forEachIndexed { i, n -> screen("02_panduan_ukur_${i + 1}_$n", m, Screen.Guide(i)) }
        shot("02_panduan_ukur_3_contoh_salah") { GuideScreen(m, LocalContext.current as Activity, GuidePages.PLACE, showWrong = true) }

        // the camera: marker in view and big enough / not in view
        val live = PhotoCamera.Live(45f, true, 120.0, "1280×960")
        val det = withMarker.shot.markers.first()
        val lm = LiveMarkerState(det.id, det.sidePx, q, 0L, big = true)
        shot("03_kamera_marker_terbaca") {
            PhotoCameraChrome("Ukur paket", "Resi 11009876543210 · foto dari pojok paket", live, lm, false, null, emptyList(), {}, {}, {}, {}) {
                Image(withMarker.pic.asImageBitmap(), null, Modifier.fillMaxSize(), contentScale = ContentScale.Crop)
            }
        }
        val noMarker = measure(Scene(marker = false))
        shot("04_kamera_belum_siap") {
            PhotoCameraChrome("Ukur paket", "Resi 11009876543210 · foto dari pojok paket", PhotoCamera.Live(18f, false, 120.0, "1280×960"), null, false, null, emptyList(), {}, {}, {}, {}) {
                Image(noMarker.pic.asImageBitmap(), null, Modifier.fillMaxSize(), contentScale = ContentScale.Crop)
            }
        }
        shot("05a_proses") {
            PhotoShotView(withMarker.shot.copy(result = null, mask = null, tint = null, outline = null, stage = "Memotong paket…"), listOf(withMarker.shot), null,
                "Resi 11009876543210 · 1 foto", 6000, null, PickActions.NONE, {}, {}, {}, {}, {}, {})
        }
        shot("05_hasil_dengan_marker") {
            PhotoShotView(withMarker.shot, listOf(withMarker.shot), r, "Resi 11009876543210 · 1 foto", 6000, "Marker A4", PickActions.NONE, {}, {}, {}, {}, {}, {})
        }
        val r0 = noMarker.result
        println(String.format(Locale.US, "without the marker: %.1f x %.1f x %.1f cm, score %d, ok %b", r0.lengthCm, r0.widthCm, r0.heightCm, r0.confidence, r0.ok))
        assertFalse(r0.markerUsed()); assertFalse(r0.ok)
        shot("06_hasil_tanpa_marker") {
            PhotoShotView(noMarker.shot, listOf(noMarker.shot), r0, "Resi 51001234567890 · 1 foto", 6000, "AI (tanpa marker)", PickActions.NONE, {}, {}, {}, {}, {}, {})
        }
        // two photos of the parcel: the second left out of the size (its tick off), the first shown
        val second = withMarker.shot.copy(index = 1, included = false, result = r.copy(lengthCm = 46.5, widthCm = 33.0, heightCm = 24.0, confidence = 60, ok = false))
        val shotsTwo = listOf(withMarker.shot, second)
        shot("05b_hasil_dua_foto") {
            PhotoShotView(withMarker.shot, shotsTwo, r, "Resi 11009876543210 · 2 foto", 6000, "Marker A4", PickActions.NONE, {}, {}, {}, {}, {}, {})
        }
        // the camera again for another photo of the same parcel
        shot("04b_kamera_foto_ketiga") {
            PhotoCameraChrome("Ukur paket", "Resi 11009876543210 · 2 foto", live, lm, false, null, shotsTwo, {}, {}, {}, {}) {
                Image(withMarker.pic.asImageBitmap(), null, Modifier.fillMaxSize(), contentScale = ContentScale.Crop)
            }
        }
        shot("05c_daftar_foto") {
            Column(Modifier.padding(16.dp)) { id.ukuraja.app.ui.PhotoList(shotsTwo, 0, {}, {}, { _, _ -> }, {}, {}) }
        }
        // marking: a tap that cut out only part of the carton, then put right with a point, and with the box
        val full = withMarker.shot.mask!!
        val fb = full.bounds()!!
        val midX = (fb[0] + fb[2]) / 2
        val part = Mask(full.w, full.h, BooleanArray(full.w * full.h) { i -> full.bits[i] && i % full.w < midX })
        fun cutOut(mk: Mask) = withMarker.shot.copy(mask = mk, tint = PhotoFlow.tint(mk), outline = mk.outline().flatMap { listOf(it.a / mk.w, it.b / mk.h) })
        val partial = cutOut(part).copy(tap = listOf((fb[0] + midX) / 2f, (fb[1] + fb[3]) / 2f), result = null)
        shot("05d_tandai_sebagian") {
            PhotoShotView(partial, listOf(partial), null, "Resi 11009876543210 · 1 foto", 6000, null, PickActions.NONE, {}, {}, {}, {}, {}, {})
        }
        // Kecualikan: a point on the floor next to the parcel, while the cut-out is measured again
        val added = partial.copy(extra = listOf(PickPoint(fb[2] + 30f, fb[3] + 40f, false)), stage = "Memotong paket…")
        shot("05e_tandai_kecualikan") {
            PhotoShotView(added, listOf(added), null, "Resi 11009876543210 · 1 foto", 6000, null, PickActions.NONE, {}, {}, {}, {}, {}, {}, initialMode = MarkMode.REMOVE)
        }
        val m4 = (fb[2] - fb[0]) * 0.04f
        val boxed = withMarker.shot.copy(tap = null, box = listOf(fb[0] - m4, fb[1] - m4, fb[2] + m4, fb[3] + m4))
        shot("05f_tandai_kotak") {
            PhotoShotView(boxed, listOf(boxed), r, "Resi 11009876543210 · 1 foto", 6000, "Marker A4", PickActions.NONE, {}, {}, {}, {}, {}, {}, initialMode = MarkMode.BOX)
        }
        // Perbesar: the photo over the whole screen for careful marking (Area, the box with its handles)
        shot("05h_tandai_layar_penuh") { MarkFullScreen(boxed, r, MarkMode.BOX, {}, PickActions.NONE) {} }
        // the box being dragged: the cut-out follows, the size comes when the finger lifts
        val dragging = cutOut(part).copy(tap = null, box = listOf(fb[0] - m4, fb[1] - m4, midX + 10f, fb[3] + m4), result = null, draft = true)
        shot("05g_tandai_kotak_digeser") {
            PhotoShotView(dragging, listOf(dragging), null, "Resi 11009876543210 · 1 foto", 6000, null, PickActions.NONE, {}, {}, {}, {}, {}, {}, initialMode = MarkMode.BOX)
        }
        m.draft = Draft("11009876543210", PhotoOutcome(r.lengthCm, r.widthCm, r.heightCm, r.confidence, Status.OK, ev.path, dir.path, "Marker A4", r.cameraHeightM, 1))
        screen("07_berat", m, Screen.Weight)
        screen("08_tersimpan", m, Screen.Saved(m.store.measurements.value.first().id))
        screen("09_riwayat", m, Screen.History)
        screen("10_detail", m, Screen.Detail(m.store.measurements.value.first().id))
        screen("11_pengaturan", m, Screen.Settings)
        // Pengaturan -> Ekspor Excel: the period dialog, and the file it makes from these records
        shot("12_ekspor_excel") {
            Column(Modifier.padding(24.dp).fillMaxWidth().clip(RoundedCornerShape(28.dp)).background(androidx.compose.ui.graphics.Color.White).padding(24.dp)) {
                T("Ekspor Excel", 18.sp, FontWeight.SemiBold); androidx.compose.foundation.layout.Spacer(Modifier.padding(6.dp))
                ExcelChoices(m.store.measurements.value, System.currentTimeMillis()) {}
            }
        }
        val info = ReportInfo(Period.ALL, System.currentTimeMillis(), "UkurAja 1.0.0", "Urovo DT50")
        Report.write(m.store.measurements.value, info, File("$out/contoh_laporan.xlsx")) { Thumbs.of(it.photo) }
    }
}

/**
 * The same screens on the field phone (Urovo DT50: 720 x 1440 px at 2x, 360 x 720 dp, about 648 dp between the status
 * bar and the navigation buttons), and there with the font Android's "large" setting gives. What the phone shows must
 * fit there: the size, the buttons, nothing cut off.
 */
@Config(sdk = [35], qualifiers = "w360dp-h648dp-xhdpi")
class SmallScreenTest : ScreenshotTest() { override val out = "screenshots/kecil" }

@Config(sdk = [35], qualifiers = "w360dp-h648dp-xhdpi")
class SmallScreenBigFontTest : ScreenshotTest() { override val out = "screenshots/kecil_font130"; override val fontScale = 1.3f }

internal class Measured(val pic: Bitmap, val full: Bitmap, val shot: PhotoShotUi, val result: PhotoResult)

/** The scene through the engine, as PhotoFlow does it: markers on the full picture, the size on the 480 one. */
internal fun measure(scene: Scene): Measured {
    val argb = scene.render()
    val dets = Aruco.detect(Luma(scene.w, scene.h, scene.luma(argb)), MarkerSheet.IDS)
    val half = scene.half(argb)
    val pic = Bitmap.createBitmap(half, scene.w / 2, scene.h / 2, Bitmap.Config.ARGB_8888)
    val full = Bitmap.createBitmap(argb, scene.w, scene.h, Bitmap.Config.ARGB_8888)
    val mask = scene.mask()
    val k = scene.k.scaled(scene.w / 2, scene.h / 2)
    val obs = dets.map { MarkerObservation.of(it, 0.16, 0.5f) }
    val r = PhotoMeasure.measure(mask, k, scene.up, scene.depth(1.3), DepthModel.DEFAULT_SCALE, calibrated = false, markers = obs)
    val outline = mask.outline().flatMap { listOf(it.a / mask.w, it.b / mask.h) }
    val shot = PhotoShotUi(0, pic, k, scene.up, scene.down.toFloat(), true, ready = true, tap = listOf(270f, 300f), mask = mask,
        tint = PhotoFlow.tint(mask), outline = outline, result = r, lumaW = scene.w, lumaH = scene.h, markers = dets)
    return Measured(pic, full, shot, r)
}
