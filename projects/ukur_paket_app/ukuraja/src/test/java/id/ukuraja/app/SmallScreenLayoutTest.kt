package id.ukuraja.app

import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.asImageBitmap
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.layout.boundsInWindow
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.semantics.SemanticsActions
import androidx.compose.ui.semantics.getOrNull
import androidx.compose.ui.test.junit4.createComposeRule
import androidx.compose.ui.test.onAllNodesWithText
import androidx.compose.ui.text.TextLayoutResult
import androidx.compose.ui.unit.Density
import id.ukuraja.app.data.cm
import id.ukuraja.app.ui.C
import id.ukuraja.app.ui.LocalStill
import id.ukuraja.app.ui.PhotoCameraChrome
import id.ukuraja.app.ui.PhotoShotView
import id.ukuraja.app.ui.PickActions
import id.ukuraja.app.ui.UkurAjaTheme
import id.ukurpaket.app.photo.PhotoCamera
import org.junit.Assert.assertTrue
import org.junit.Rule
import org.junit.Test
import org.junit.runner.RunWith
import org.robolectric.RobolectricTestRunner
import org.robolectric.annotation.Config
import org.robolectric.annotation.GraphicsMode

/**
 * The field phone (Urovo DT50, 360 x 648 dp between the bars), at the normal font and at Android's large one: what the
 * courier must see on the photo screens is on the screen whole, not cut off, not pushed out by the photo. Build 6 left
 * the size a 34 dp strip under the photo on this phone.
 */
@RunWith(RobolectricTestRunner::class)
@GraphicsMode(GraphicsMode.Mode.NATIVE)
@Config(sdk = [35], qualifiers = "w360dp-h648dp-xhdpi")
class SmallScreenLayoutTest {
    @get:Rule val rule = createComposeRule()

    private fun show(fontScale: Float, content: @Composable () -> Unit) = rule.setContent {
        val d = LocalDensity.current
        CompositionLocalProvider(LocalStill provides true, LocalDensity provides Density(d.density, fontScale)) {
            UkurAjaTheme { Box(Modifier.fillMaxSize().background(C.bg)) { content() } }
        }
    }

    /**
     * The text is on the screen in full: not clipped by the panel it scrolls in or the screen's edge, not cut with "…",
     * on one line (a size broken over two lines is hard to read).
     */
    private fun assertWhole(text: String, substring: Boolean = false) {
        val nodes = rule.onAllNodesWithText(text, substring = substring, useUnmergedTree = true).fetchSemanticsNodes()
        assertTrue("\"$text\" is on the screen", nodes.isNotEmpty())
        val n = nodes.first()
        val full = n.size                                                       // its own size
        val seen = n.layoutInfo.coordinates.boundsInWindow()                   // what of it shows: clipped by every parent
        assertTrue("\"$text\" is not clipped: $full shown as $seen", full.height > 0 && seen.height >= full.height - 1f && seen.width >= full.width - 1f)
        val layouts = mutableListOf<TextLayoutResult>()
        n.config.getOrNull(SemanticsActions.GetTextLayoutResult)?.action?.invoke(layouts)
        layouts.firstOrNull()?.let { l ->
            assertTrue("\"$text\" is whole on one line (lines ${l.lineCount}, ellipsis ${l.isLineEllipsized(l.lineCount - 1)})",
                l.lineCount == 1 && !l.isLineEllipsized(0))
        }
    }

    @Test fun photoResultFits() = photoResult(1f)
    @Test fun photoResultFitsBigFont() = photoResult(1.3f)

    private fun photoResult(fs: Float) {
        val m = measure(Scene())
        val r = m.result
        show(fs) { PhotoShotView(m.shot, listOf(m.shot), r, "Resi 11009876543210 · 1 foto", 6000, "Marker A4", PickActions.NONE, {}, {}, {}, {}, {}, {}) }
        rule.waitForIdle()
        assertWhole("${r.lengthCm.cm()} × ${r.widthCm.cm()} × ${r.heightCm.cm()} cm")      // the size, under the tools
        assertWhole("Akurat", substring = true)                                               // its status
        assertWhole("Pakai ukuran", substring = true)                                         // and the button that takes it
        assertWhole("Ulangi"); assertWhole("Tambah")                          // the add-photo tile
        assertWhole("Urungkan"); assertWhole("Area"); assertWhole("Kecualikan"); assertWhole("Hapus"); assertWhole("Perbesar")
        assertTrue("no Tambah mode", rule.onAllNodesWithText("Tambah", useUnmergedTree = true).fetchSemanticsNodes().size == 1)   // only the add-photo tile
    }

    @Test fun cameraWithPhotosFits() = camera(1f)
    @Test fun cameraWithPhotosFitsBigFont() = camera(1.3f)

    private fun camera(fs: Float) {
        val m = measure(Scene())
        val det = m.shot.markers.first()
        val lm = id.ukuraja.app.ui.LiveMarkerState(det.id, det.sidePx, m.shot.markerFractions.first(), 0L, big = true)
        show(fs) {
            PhotoCameraChrome("Ukur paket", "Resi 11009876543210 · 2 foto", PhotoCamera.Live(45f, true, 120.0, "1280×960"), lm, false, null,
                listOf(m.shot, m.shot.copy(index = 1)), {}, {}, {}, {}) {
                Image(m.pic.asImageBitmap(), null, Modifier.fillMaxSize(), contentScale = ContentScale.Crop)
            }
        }
        rule.waitForIdle()
        assertWhole("Ambil foto"); assertWhole("Kembali ke hasil", substring = true); assertWhole("Marker A4")
    }
}
