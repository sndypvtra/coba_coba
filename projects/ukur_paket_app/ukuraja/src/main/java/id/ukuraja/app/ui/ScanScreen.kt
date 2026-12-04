package id.ukuraja.app.ui

import android.app.Activity
import android.media.AudioManager
import android.media.ToneGenerator
import android.os.Handler
import android.os.Looper
import android.view.HapticFeedbackConstants
import androidx.camera.view.PreviewView
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.verticalScroll
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.layout.aspectRatio
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Rect
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.PathFillType
import androidx.compose.ui.graphics.drawscope.DrawScope
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalView
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.compose.ui.viewinterop.AndroidView
import androidx.lifecycle.compose.LocalLifecycleOwner
import id.ukuraja.app.scan.Hint
import id.ukuraja.app.scan.Choice
import id.ukuraja.app.data.ResiRule
import androidx.compose.foundation.border
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.TextButton
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.height
import id.ukuraja.app.scan.ResiReader
import id.ukuraja.app.scan.ScanCamera
import id.ukuraja.app.scan.ScanStep
import id.ukuraja.app.scan.Seen
import id.ukuraja.app.scan.Window
import kotlinx.coroutines.delay
import kotlin.math.min

/** The label scanner: point the window at the resi's barcode; it is read, confirmed with a beep, and measuring starts. */
@Composable
fun ScanScreen(model: AppModel, activity: Activity) {
    CameraPermission(model, activity) {
        IdlePause(SCAN_IDLE_MS, null, "Scan dijeda supaya HP tidak panas dan baterai awet. Ketuk Lanjut untuk scan lagi.", onBack = { model.back() }) {
            LiveScanner(model)
        }
    }
}

@Composable
private fun LiveScanner(model: AppModel) {
    val ctx = LocalContext.current
    val owner = LocalLifecycleOwner.current
    val view = LocalView.current
    val stepState = remember { mutableStateOf(ScanStep(null, null, emptyList(), Hint.AIM)) }
    val step by stepState
    var ready by remember { mutableStateOf(false) }
    var torchAvailable by remember { mutableStateOf(false) }
    var torch by remember { mutableStateOf(false) }
    val darkState = remember { mutableStateOf(false) }
    val dark by darkState
    var error by remember { mutableStateOf<String?>(null) }
    var typing by remember { mutableStateOf(false) }
    // the label's numbers to choose from (several fit the resi format, or none does), the camera paused meanwhile
    var choosing by remember { mutableStateOf<List<Choice>?>(null) }
    val rule = remember { ResiRule.of(model.store.settings.value) }
    val cam = remember {
        ScanCamera(ctx, ResiReader(window = Window.ALL, rule = rule), object : ScanCamera.Callback {
            override fun onReady(hasTorch: Boolean) { ready = true; torchAvailable = hasTorch }
            override fun onStep(step: ScanStep) { stepState.value = step }
            override fun onChoose(choices: List<Choice>) { choosing = choices }
            override fun onDark(dark: Boolean) { darkState.value = dark }
            override fun onError(msg: String) { error = msg }
        })
    }
    DisposableEffect(Unit) { onDispose { cam.close() } }
    val resi = step.resi
    // read: a beep and a buzz, the number shown for a moment, then the parcel opens
    LaunchedEffect(resi) {
        if (resi == null) return@LaunchedEffect
        view.performHapticFeedback(HapticFeedbackConstants.LONG_PRESS)
        beep()
        if (torch) cam.torch(false)
        delay(450)
        cam.close()
        model.openResi(resi)
    }
    fun take(value: String) {
        choosing = null
        view.performHapticFeedback(HapticFeedbackConstants.LONG_PRESS); beep()
        cam.close(); model.openResi(value)
    }
    ScanChrome(step, ready, torchAvailable, torch, dark, error, rule,
        onBack = { model.back() },
        onTorch = { torch = !torch; cam.torch(torch) },
        onType = { typing = true },
        onGuide = { model.go(Screen.Guide(GuidePages.SCAN)) },
        onChoose = { cam.stop(); choosing = step.choices }) {
        AndroidView(factory = { c ->
            PreviewView(c).apply {
                scaleType = PreviewView.ScaleType.FILL_CENTER          // the strip: the middle band of the frame
                implementationMode = PreviewView.ImplementationMode.COMPATIBLE
                cam.bind(owner, this)
            }
        }, modifier = Modifier.fillMaxSize())
    }
    if (typing) ResiDialog(rule, onDismiss = { typing = false }) { typing = false; cam.close(); model.openResi(it) }
    choosing?.let { list -> ResiChoiceDialog(list, rule, onPick = ::take, onRescan = { choosing = null; cam.resume() }) }
}

/** The numbers to choose from, with the reason each one is or is not a resi. */
@Composable
internal fun ResiChoiceList(choices: List<Choice>, rule: ResiRule?, onPick: (String) -> Unit) {
    Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
        T(if (choices.count { it.fits } > 1) "Ada beberapa nomor yang cocok format resi di label ini. Pilih yang sama dengan nomor resi di label."
          else "Barcode yang terbaca tidak cocok format resi" + (rule?.let { " (${it.describe()})" } ?: "") + ". Pilih jika memang resinya, atau scan ulang.",
            13.sp, color = C.t2)
        choices.forEach { c ->
            Row(Modifier.fillMaxWidth().clip(RoundedCornerShape(12.dp)).border(1.5.dp, if (c.fits) C.green else C.line, RoundedCornerShape(12.dp))
                .clickable { onPick(c.value) }.padding(12.dp), verticalAlignment = Alignment.CenterVertically) {
                Column(Modifier.weight(1f)) {
                    FitT(c.value, 16.sp, FontWeight.Bold, min = 11.sp)
                    T(ResiReader.formatName(c.format) + " · " + (if (c.fits) "cocok format resi" else (c.why ?: "bukan format resi")), 12.sp,
                        color = if (c.fits) C.green else C.amber)
                }
                Sym(if (c.fits) "check_circle" else "warning", 20.dp, if (c.fits) C.green else C.amber, filled = true)
            }
        }
    }
}

/**
 * The label's numbers, the ones that fit the resi format first, each with its barcode type and why it is not a resi
 * when it is not one. Tapping one takes it; Scan ulang goes back to the camera.
 */
@Composable
internal fun ResiChoiceDialog(choices: List<Choice>, rule: ResiRule?, onPick: (String) -> Unit, onRescan: () -> Unit) {
    AlertDialog(onDismissRequest = onRescan,
        title = { T("Pilih nomor resi", 18.sp, FontWeight.SemiBold) },
        text = { Box(Modifier.verticalScroll(rememberScrollState())) { ResiChoiceList(choices, rule, onPick) } },
        confirmButton = { TextButton(onClick = onRescan) { T("Scan ulang", weight = FontWeight.SemiBold, color = C.brand) } })
}

/** The scanner closes the camera after this long without a touch. */
const val SCAN_IDLE_MS = 60_000L

/** A short scanner beep; silent where the phone cannot make one. */
private fun beep() {
    runCatching {
        val tone = ToneGenerator(AudioManager.STREAM_NOTIFICATION, 80)
        tone.startTone(ToneGenerator.TONE_PROP_BEEP, 150)
        Handler(Looper.getMainLooper()).postDelayed({ tone.release() }, 400)
    }
}

/** The scanner screen around its preview (also drawn by the screenshot test with a still picture). */
@Composable
internal fun ScanChrome(step: ScanStep, ready: Boolean, hasTorch: Boolean, torch: Boolean, dark: Boolean, error: String?, rule: ResiRule?,
                        onBack: () -> Unit, onTorch: () -> Unit, onType: () -> Unit, onGuide: () -> Unit, onChoose: () -> Unit,
                        preview: @Composable () -> Unit) {
    Column(Modifier.fillMaxSize()) {
        TopBar("Scan resi", "Barcode garis di label paket", onBack = onBack) {
            Box(Modifier.size(44.dp).clip(RoundedCornerShape(22.dp)).clickable(onClick = onGuide), contentAlignment = Alignment.Center) { Sym("help", 22.dp, C.ink) }
            if (hasTorch) Box(Modifier.size(44.dp).clip(RoundedCornerShape(22.dp)).background(if (torch) C.yellow else Color.Transparent)
                .clickable(onClick = onTorch), contentAlignment = Alignment.Center) {
                Sym(if (torch) "flashlight_on" else "flashlight_off", 22.dp, if (torch) C.onYellow else C.ink, filled = torch)
            }
        }
        Column(Modifier.weight(1f).panelScroll().padding(horizontal = 16.dp), verticalArrangement = Arrangement.spacedBy(12.dp)) {
            Column {
                T("Arahkan kotak ke barcode resi", 17.sp, FontWeight.Bold)
                T("Hanya barcode di dalam kotak yang dibaca. Barcode pesanan dan QR di luar kotak tidak terbaca.", 12.5.sp, color = C.t2)
            }
            // the camera as a wide window round one barcode: what is outside it is neither shown nor read (ScanCamera.STRIP)
            Box(Modifier.fillMaxWidth().aspectRatio(ScanCamera.STRIP_ASPECT).clip(RoundedCornerShape(16.dp)).background(Color.Black)) {
                preview()
                val t = loopClock(2000, still = 0.25f)
                Canvas(Modifier.fillMaxSize()) { scanOverlay(step, ScanCamera.stripInWindow(), t) }
                if (dark && hasTorch && !torch) Box(Modifier.align(Alignment.TopStart).padding(6.dp)) {
                    Chip("Gelap: nyalakan senter", Tone.RED, "flashlight_on", onTorch)
                }
            }
            if (error != null) Banner(error, C.redL, C.red, "error") else ScanHint(step, ready, rule, onChoose)
            LabelGuide()
        }
        Box(Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 12.dp)) {
            SecondaryButton("Ketik resi", "keyboard", Modifier.fillMaxWidth(), onClick = onType)
        }
    }
}

/** Which barcode on a label is the resi: a small drawing of a label, the resi's barcode outlined, the others crossed. */
@Composable
private fun LabelGuide() {
    Row(Modifier.fillMaxWidth().clip(RoundedCornerShape(14.dp)).background(Color.White).border(1.dp, C.line, RoundedCornerShape(14.dp)).padding(12.dp),
        verticalAlignment = Alignment.CenterVertically) {
        Canvas(Modifier.size(96.dp, 120.dp)) {
            val w = size.width; val h = size.height
            drawRoundRect(Color(0xFFF8FAFC), Offset.Zero, size, androidx.compose.ui.geometry.CornerRadius(8.dp.toPx()))
            drawRoundRect(C.line, Offset.Zero, size, androidx.compose.ui.geometry.CornerRadius(8.dp.toPx()), style = Stroke(1.dp.toPx()))
            fun bars(x: Float, y: Float, bw: Float, bh: Float, c: Color) {
                var cx = x; var i = 0
                while (cx < x + bw) { val ww = if (i % 3 == 0) 2.5f else 1.2f; if (i % 2 == 0) drawRect(c, Offset(cx, y), Size(ww * density * 0.6f, bh)); cx += (ww + 1.4f) * density * 0.6f; i++ }
            }
            bars(w * 0.1f, h * 0.08f, w * 0.45f, h * 0.1f, C.t3)                         // the order number's barcode
            drawRect(C.t3, Offset(w * 0.66f, h * 0.06f), Size(w * 0.24f, w * 0.24f))      // the QR
            for ((x, y) in listOf(w * 0.1f to h * 0.08f, w * 0.66f to h * 0.06f)) {      // crossed: not read
                val sx = if (x < w / 2) w * 0.45f else w * 0.24f; val sy = if (x < w / 2) h * 0.1f else w * 0.24f
                drawLine(C.red, Offset(x - 2, y - 2), Offset(x + sx + 2, y + sy + 2), 2.dp.toPx())
            }
            bars(w * 0.12f, h * 0.38f, w * 0.76f, h * 0.2f, C.ink)                         // the resi's barcode
            drawRoundRect(C.green, Offset(w * 0.06f, h * 0.33f), Size(w * 0.88f, h * 0.36f), androidx.compose.ui.geometry.CornerRadius(4.dp.toPx()), style = Stroke(2.5.dp.toPx()))
            drawRect(C.t2, Offset(w * 0.28f, h * 0.62f), Size(w * 0.44f, h * 0.035f))      // its number
            for (i in 0 until 3) drawRect(C.line, Offset(w * 0.1f, h * (0.76f + i * 0.07f)), Size(w * (0.7f - i * 0.15f), h * 0.03f))
        }
        Column(Modifier.weight(1f).padding(start = 12.dp), verticalArrangement = Arrangement.spacedBy(4.dp)) {
            T("Barcode resi", 14.sp, FontWeight.SemiBold)
            T("Biasanya barcode paling besar, dengan nomor resi tercetak di bawahnya.", 12.5.sp, color = C.t2)
            T("Nomor pesanan, QR, dan kode sortir bukan resi.", 12.5.sp, color = C.t2)
        }
    }
}

@Composable
private fun ScanHint(step: ScanStep, ready: Boolean, rule: ResiRule?, onChoose: () -> Unit) {
    val done = step.resi != null
    val notResi = step.hint == Hint.NOT_RESI
    val (icon, text) = when {
        done -> "check_circle" to "Terbaca: ${step.resi}"
        !ready -> "photo_camera" to "Menyalakan kamera…"
        notResi -> "warning" to "Barcode terbaca bukan format resi"
        step.hint == Hint.HOLD -> "timer" to "Tahan sebentar, membaca…"
        step.hint == Hint.MOVE_INTO_WINDOW -> "open_with" to "Geser HP: barcode resi harus di dalam kotak"
        else -> "barcode_scanner" to "Arahkan kotak ke barcode resi"
    }
    Row(Modifier.fillMaxWidth().clip(RoundedCornerShape(14.dp)).background(when { done -> C.greenL; notResi -> C.amberL; else -> Color.White }).padding(14.dp),
        verticalAlignment = Alignment.CenterVertically) {
        Sym(icon, 22.dp, when { done -> C.green; notResi -> C.amber; else -> C.brand }, filled = done || notResi)
        Column(Modifier.weight(1f).padding(start = 10.dp)) {
            T(text, 14.5.sp, FontWeight.SemiBold, when { done -> C.green; notResi -> C.amber; else -> C.ink }, maxLines = 2)
            when {
                done -> Unit
                notResi -> {
                    T("Resi: ${rule?.describe() ?: "-"}. Arahkan ke barcode resi, atau pilih dari yang terbaca.", 12.5.sp, color = C.t2)
                    Spacer(Modifier.height(6.dp))
                    Chip("Pilih dari ${step.choices.size} barcode terbaca", Tone.WARN, "touch_app", onChoose)
                }
                else -> T((rule?.let { "Resi: ${it.describe()}. " } ?: "") + "Jarak 10–25 cm. Kode QR tidak dibaca. Gelap? Nyalakan senter.", 12.5.sp, color = C.t2)
            }
        }
    }
}

/** The window (the rest dimmed), its corners, the moving scan line, and the barcodes found: the one being read in green. */
private fun DrawScope.scanOverlay(step: ScanStep, w: Window, t: Float) {
    val win = Rect(w.left * size.width, w.top * size.height, w.right * size.width, w.bottom * size.height)
    val dim = Path().apply {
        fillType = PathFillType.EvenOdd
        addRect(Rect(Offset.Zero, size))
        addRect(win)
    }
    drawPath(dim, Color.Black.copy(alpha = 0.6f))
    // green only for the number taken; a code being read is white, one that is not a resi orange
    val done = step.resi != null
    val found = done
    val corner = if (done) C.live else Color.White
    // the corners just outside the window's edge, so nothing of the dimmed area shows between them
    val l = 26.dp.toPx(); val sw = 4.dp.toPx(); val o = sw / 2
    for ((x, y, dx, dy) in listOf(listOf(win.left - o, win.top - o, 1f, 1f), listOf(win.right + o, win.top - o, -1f, 1f),
            listOf(win.left - o, win.bottom + o, 1f, -1f), listOf(win.right + o, win.bottom + o, -1f, -1f))) {
        drawLine(corner, Offset(x - dx * o, y), Offset(x + dx * l, y), sw); drawLine(corner, Offset(x, y - dy * o), Offset(x, y + dy * l), sw)
    }
    // the scan line sweeps the window while nothing is being read
    if (!found) {
        val p = if (t < 0.5f) t * 2 else 2 - t * 2
        val y = win.top + 10.dp.toPx() + p * (win.height - 20.dp.toPx())
        drawLine(C.brand.copy(alpha = 0.25f), Offset(win.left + 12.dp.toPx(), y), Offset(win.right - 12.dp.toPx(), y), 8.dp.toPx())
        drawLine(C.brand, Offset(win.left + 12.dp.toPx(), y), Offset(win.right - 12.dp.toPx(), y), 2.dp.toPx())
    }
    // the codes found, as fractions of the strip, drawn where the strip is in the window
    step.others.forEach { box(it, win, Color.White.copy(alpha = 0.7f), 2.dp.toPx()) }
    step.target?.let { box(it, win, when { done -> C.live; step.hint == Hint.NOT_RESI -> C.warn; else -> Color.White }, 3.dp.toPx()) }
}

private fun DrawScope.box(s: Seen, win: Rect, color: Color, width: Float) {
    drawRect(color, Offset(win.left + s.left * win.width, win.top + s.top * win.height),
        Size((s.right - s.left) * win.width, (s.bottom - s.top) * win.height), style = Stroke(width))
}
