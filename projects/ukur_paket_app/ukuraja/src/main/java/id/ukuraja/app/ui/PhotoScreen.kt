package id.ukuraja.app.ui

import android.app.Activity
import android.graphics.SurfaceTexture
import android.os.Handler
import android.os.Looper
import android.view.TextureView
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.gestures.detectDragGestures
import androidx.compose.foundation.gestures.detectTapGestures
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.aspectRatio
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.safeDrawingPadding
import androidx.compose.foundation.layout.wrapContentSize
import androidx.compose.ui.layout.Layout
import androidx.compose.ui.unit.Constraints
import androidx.compose.ui.window.Dialog
import androidx.compose.ui.window.DialogProperties
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.LinearProgressIndicator
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.ui.draw.scale
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableLongStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.runtime.rememberUpdatedState
import androidx.compose.ui.hapticfeedback.HapticFeedbackType
import androidx.compose.ui.platform.LocalHapticFeedback
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.StrokeJoin
import androidx.compose.ui.graphics.asImageBitmap
import androidx.compose.ui.graphics.drawscope.DrawScope
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.layout.onSizeChanged
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.IntSize
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.compose.ui.viewinterop.AndroidView
import id.ukuraja.app.data.cm
import id.ukuraja.app.data.id
import id.ukurpaket.app.marker.MarkerSheet
import id.ukurpaket.app.photo.PhotoCamera
import id.ukurpaket.app.photo.PhotoFiles
import id.ukurpaket.app.photo.PhotoResult
import kotlinx.coroutines.delay
import kotlin.math.abs
import kotlin.math.max
import kotlin.math.min

/** The photo mode: camera -> photo -> tap the parcel -> size; more photos from other corners when wanted. */
@Composable
fun PhotoScreen(model: AppModel, activity: Activity) {
    CameraPermission(model, activity) {
        val f = model.photo
        val shot = f.shots.firstOrNull { it.index == f.current }
        val subtitle = (model.draft?.resi?.let { "Resi $it · " } ?: "") + if (f.shots.isEmpty()) "foto dari pojok paket" else "${f.shots.size} foto"
        if (shot == null) IdlePause(90_000L, f.capturing to f.shots.size, "Kamera dijeda supaya HP tidak panas dan baterai awet. Ketuk Lanjut untuk memotret.",
            onBack = { model.back() }) { LiveCamera(model, f, subtitle) }
        else ShotScreen(model, f, shot, subtitle)
    }
}

// ------------------------------------------------------------------ camera
@Composable
private fun LiveCamera(model: AppModel, f: PhotoFlow, subtitle: String) {
    val ctx = LocalContext.current
    val main = remember { Handler(Looper.getMainLooper()) }
    var live by remember { mutableStateOf<PhotoCamera.Live?>(null) }
    var marker by remember { mutableStateOf(LiveMarkerState.NONE) }
    var error by remember { mutableStateOf<String?>(null) }
    var now by remember { mutableLongStateOf(System.currentTimeMillis()) }
    LaunchedEffect(Unit) { while (true) { delay(250); now = System.currentTimeMillis() } }
    val cam = remember {
        PhotoCamera(ctx, object : PhotoCamera.Callback {
            override fun onLive(s: PhotoCamera.Live) { main.post { live = s } }
            override fun onError(msg: String) { main.post { error = msg; f.capturing = false } }
        })
    }
    val liveMarker = remember { LiveMarker { s -> main.post { marker = s } } }
    DisposableEffect(Unit) {
        cam.preview = liveMarker
        onDispose { cam.preview = null; liveMarker.close(); cam.close() }
    }
    // a sheet seen in the last 0,8 s counts as in view
    val seen = marker.takeIf { it.id != null && now - it.atMs < 800 }
    PhotoCameraChrome("Ukur paket", subtitle, live, seen, f.capturing, error, f.shots,
        onBack = { model.back() },
        onGuide = { model.go(Screen.Guide(GuidePages.PHOTO)) },
        onShutter = {
            if (!f.capturing && error == null) {
                f.capturing = true
                cam.capture(sweepIf = { s -> f.wantsSweep(s) }) { s -> main.post { f.onShot(s) } }
            }
        },
        onOpen = { f.current = it }) {
        AndroidView(factory = { c ->
            TextureView(c).apply {
                surfaceTextureListener = object : TextureView.SurfaceTextureListener {
                    override fun onSurfaceTextureAvailable(st: SurfaceTexture, w: Int, h: Int) { cam.open(st) }
                    override fun onSurfaceTextureSizeChanged(st: SurfaceTexture, w: Int, h: Int) {}
                    override fun onSurfaceTextureDestroyed(st: SurfaceTexture) = true
                    override fun onSurfaceTextureUpdated(st: SurfaceTexture) {}
                }
            }
        }, modifier = Modifier.fillMaxSize())
    }
}

/** The camera screen around its preview (also drawn by the screenshot test with a still picture). */
@Composable
internal fun PhotoCameraChrome(title: String, subtitle: String, live: PhotoCamera.Live?, marker: LiveMarkerState?, capturing: Boolean, error: String?,
                               shots: List<PhotoShotUi>, onBack: () -> Unit, onGuide: () -> Unit, onShutter: () -> Unit, onOpen: (Int) -> Unit,
                               preview: @Composable () -> Unit) {
    BoxWithConstraints(Modifier.fillMaxSize()) {
    // a short screen (DT50): no thumbnails under the picture (Kembali ke hasil shows them), so the preview stays big
    val compact = maxHeight < 720.dp
    Column(Modifier.fillMaxSize()) {
        TopBar(title, subtitle, onBack = onBack) {
            Box(Modifier.size(44.dp).clip(RoundedCornerShape(22.dp)).clickable(onClick = onGuide), contentAlignment = Alignment.Center) { Sym("help", 22.dp, C.ink) }
        }
        BoxWithConstraints(Modifier.weight(1f).fillMaxWidth().background(Color.Black), contentAlignment = Alignment.Center) {
            val pw = min(maxWidth.value, maxHeight.value * 3f / 4f).dp
            Box(Modifier.size(pw, (pw.value * 4f / 3f).dp)) {
                preview()
                Canvas(Modifier.fillMaxSize()) {
                    // where the autofocus measures (best on the parcel), and the frame's corners
                    val cx = size.width / 2; val cy = size.height / 2; val r = size.width * 0.035f
                    val wc = Color.White.copy(alpha = 0.8f)
                    drawCircle(wc, r, Offset(cx, cy), style = Stroke(2.dp.toPx()))
                    drawLine(wc, Offset(cx - 2 * r, cy), Offset(cx - r, cy), 2.dp.toPx()); drawLine(wc, Offset(cx + r, cy), Offset(cx + 2 * r, cy), 2.dp.toPx())
                    drawLine(wc, Offset(cx, cy - 2 * r), Offset(cx, cy - r), 2.dp.toPx()); drawLine(wc, Offset(cx, cy + r), Offset(cx, cy + 2 * r), 2.dp.toPx())
                    val m = size.width * 0.12f; val c = Color.White.copy(alpha = 0.55f); val l = size.width * 0.07f; val sw = 2.5.dp.toPx()
                    for ((x, y, dx, dy) in listOf(listOf(m, m * 1.4f, 1f, 1f), listOf(size.width - m, m * 1.4f, -1f, 1f),
                            listOf(m, size.height - m * 1.4f, 1f, -1f), listOf(size.width - m, size.height - m * 1.4f, -1f, -1f))) {
                        drawLine(c, Offset(x, y), Offset(x + dx * l, y), sw); drawLine(c, Offset(x, y), Offset(x, y + dy * l), sw)
                    }
                    // the sheet as the live check sees it
                    marker?.corners?.let { q -> drawQuad(q, size.width, size.height, if (marker.big) C.yellow else C.warn, 3.dp.toPx()) }
                }
                if ((live?.brightness ?: 128.0) < 55) Box(Modifier.align(Alignment.TopStart).padding(8.dp)) { Chip("Terlalu gelap: tambah cahaya", Tone.RED, "light_mode") }
            }
        }
        Column(Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 12.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
            if (error != null) Banner(error, C.redL, C.red, "error")
            // below the picture, so it never hides the parcel or the sheet
            if (error == null) Readiness(live, marker, Modifier)
            if (shots.isNotEmpty() && !compact) ShotStrip(shots, null, onOpen, onAdd = null)
            // all three checks green: the button breathes, the courier knows it is the moment
            val ready = !capturing && error == null && ready(live) && marker?.big == true
            val t = loopClock(1400, still = 0f)
            val pulse = if (ready) 1f + 0.025f * kotlin.math.sin(t * 2 * Math.PI.toFloat()) else 1f
            PrimaryButton(when {
                    capturing && marker?.big == true -> "Tahan diam…"
                    capturing -> "Tahan diam, mengukur jarak…"
                    marker?.big != true -> "Ambil foto tanpa marker"
                    else -> "Ambil foto"
                }, if (capturing) "timer" else "photo_camera", Modifier.fillMaxWidth().scale(pulse), enabled = !capturing && error == null,
                short = if (capturing) "Tahan diam…" else if (marker?.big != true) "Foto tanpa marker" else null) { onShutter() }
            if (shots.isNotEmpty()) SecondaryButton("Kembali ke hasil (${shots.size} foto)", "arrow_back", Modifier.fillMaxWidth(), short = "Kembali ke hasil") {
                onOpen(shots.last().index)
            }
        }
    }
    }
}

// ------------------------------------------------------------------ one photo: pick and result
@Composable
private fun ShotScreen(model: AppModel, f: PhotoFlow, shot: PhotoShotUi, subtitle: String) {
    val settings by model.store.settings.collectAsState()
    var hub by remember { mutableStateOf(false) }
    PhotoShotView(shot, f.shots, f.combined, subtitle, settings.divisor, f.combined?.let { f.scaleSource(it) }, f,
        onBack = { model.back() },
        onOpen = { f.current = it },
        onAdd = { f.current = null },
        onRetake = { f.remove(shot.index); f.current = null },
        onUse = { f.use() },
        onHub = { hub = true },
        onRemove = { i -> f.remove(i) },
        onInclude = { i, on -> f.setIncluded(i, on) },
        onOnly = { i -> f.only(i) },
        saving = f.saving)
    if (hub) HubDialog(onDismiss = { hub = false }) { reason -> hub = false; model.markHub(reason) }
}

/**
 * One photo: the editor at the top (it never scrolls with the page: MarkEditor), the marking tools under it, and under
 * those a panel that scrolls with the size, the photos of the parcel and the hub link; the buttons stay at the bottom.
 * The photo is drawn as big as fits while the panel keeps room for the size (ShotLayout), so on a small phone such as the
 * DT50 the size is still readable under the tools; "Perbesar" opens the photo over the whole screen for careful marking.
 */
@Composable
internal fun PhotoShotView(
    shot: PhotoShotUi, shots: List<PhotoShotUi>, combined: PhotoResult?, subtitle: String, divisor: Int, scaleSource: String?,
    actions: PickActions, onBack: () -> Unit, onOpen: (Int) -> Unit, onAdd: () -> Unit, onRetake: () -> Unit,
    onUse: () -> Unit, onHub: () -> Unit, onRemove: (Int) -> Unit = {}, onInclude: (Int, Boolean) -> Unit = { _, _ -> }, onOnly: (Int) -> Unit = {},
    initialMode: MarkMode = MarkMode.PICK, saving: Boolean = false,
) {
    var mode by remember(shot.index) { mutableStateOf(if (shot.box != null && initialMode == MarkMode.PICK) MarkMode.BOX else initialMode) }
    var deleting by remember { mutableStateOf<Int?>(null) }
    var enlarged by remember(shot.index) { mutableStateOf(false) }
    val index = shot.index
    val counted = shots.filter { it.included && it.result != null }
    val aspect = shot.picture.width.toFloat() / shot.picture.height
    val scroll = rememberScrollState()
    BoxWithConstraints(Modifier.fillMaxSize()) {
        // a short screen (DT50: 648 dp between the bars): the tools on one line, their hint in the panel
        val compact = maxHeight < 720.dp
        ShotLayout(aspect,
            top = { TopBar("Ukur paket", subtitle, onBack = onBack) },
            editor = {
                Box(Modifier.fillMaxSize(), contentAlignment = Alignment.Center) {
                    Box(Modifier.fillMaxHeight().aspectRatio(aspect, matchHeightConstraintsFirst = true)) {
                        // one editor at a time: the full-screen one has the photo while it is open
                        if (!enlarged) MarkEditor(shot, mode, actions, Modifier.fillMaxSize())
                        else Box(Modifier.fillMaxSize().clip(RoundedCornerShape(12.dp)).background(Color.Black))
                        EnlargeButton(Modifier.align(Alignment.BottomEnd).padding(8.dp)) { enlarged = true }
                    }
                }
            },
            tools = {
                Box(Modifier.padding(horizontal = 16.dp, vertical = if (compact) 6.dp else 8.dp)) {
                    MarkToolbar(mode, { mode = it }, actions.canUndo(index), { actions.undo(index) }, shot.picked, { actions.pick(index, Prompt()) },
                        compact = compact)
                }
            },
            panel = {
                Column(Modifier.fillMaxSize().scrollHint(scroll).verticalScroll(scroll).padding(start = 16.dp, end = 16.dp, top = 2.dp, bottom = 12.dp),
                    verticalArrangement = Arrangement.spacedBy(12.dp)) {
                    if (compact) MarkHint(mode)
                    when {
                        shot.stage != null -> ProcessSteps(shot.stage, picked = shot.picked)
                        shot.error != null -> Banner(shot.error, C.redL, C.red, "error")
                        shot.draft -> Banner("Lepas jari untuk mengukur ulang dengan kotak ini.", C.brandL, C.brandD, "crop_free")
                        shot.mask == null -> T(if (mode == MarkMode.BOX) "Tarik kotak di sekeliling paket." else "Ketuk paketnya di foto.", 14.sp, FontWeight.SemiBold)
                    }
                    if (shot.edge) Banner("Paket menyentuh tepi foto: mungkin terpotong, ukuran bisa kurang. Ulangi foto dengan seluruh paket terlihat.", C.amberL, C.amber, "warning")
                    if (combined != null) ResultCard(combined, counted.map { s -> shots.indexOf(s) + 1 to s.result!! }, shots.count { it.result != null }, divisor, scaleSource)
                    if (shots.size > 1 || combined != null) PhotoList(shots, index, onOpen, onAdd, onInclude, onOnly, onDelete = { deleting = it })
                    TextButton(onClick = onHub) { T("Paket tidak bisa diukur? Tandai Ukur di Hub", 13.sp, color = C.t2) }
                }
            },
            bottom = { ShotActions(combined, shots.any { it.result != null }, saving, onRetake, onAdd, onUse) })
    }
    if (enlarged) Dialog(onDismissRequest = { enlarged = false }, properties = DialogProperties(usePlatformDefaultWidth = false)) {
        MarkFullScreen(shot, combined, mode, { mode = it }, actions) { enlarged = false }
    }
    deleting?.let { i ->
        val n = shots.indexOfFirst { it.index == i } + 1
        AlertDialog(onDismissRequest = { deleting = null },
            title = { T("Hapus foto $n?", 18.sp, FontWeight.SemiBold) },
            text = { T("Foto ini tidak dipakai lagi untuk ukuran paket. Foto lain tetap ada.", 14.sp, color = C.t2) },
            confirmButton = { TextButton(onClick = { deleting = null; onRemove(i) }) { T("Hapus", weight = FontWeight.SemiBold, color = C.red) } },
            dismissButton = { TextButton(onClick = { deleting = null }) { T("Batal", color = C.t2) } })
    }
}

/**
 * The photo screen's parts, top to bottom. The bar, the tools and the buttons take what they need; the photo then takes
 * as much as fits (the full width, at most 46 % of the height) but leaves the panel under it at least [MIN_PANEL], and
 * the panel gets the rest. A fixed share of the height (the old way) left the DT50's panel 34 dp: one line of the size.
 */
@Composable
private fun ShotLayout(aspect: Float, top: @Composable () -> Unit, editor: @Composable () -> Unit, tools: @Composable () -> Unit,
                       panel: @Composable () -> Unit, bottom: @Composable () -> Unit) {
    Layout(contents = listOf(top, editor, tools, panel, bottom)) { m, c ->
        val w = c.maxWidth
        val h = if (c.hasBoundedHeight) c.maxHeight else 892.dp.roundToPx()
        val loose = Constraints(maxWidth = w, maxHeight = h)
        val t = m[0].map { it.measure(loose) }
        val tb = m[2].map { it.measure(loose) }
        val b = m[4].map { it.measure(loose) }
        val rest = (h - (t + tb + b).sumOf { it.height }).coerceAtLeast(0)
        val most = min(((w - 32.dp.toPx()) / aspect).toInt(), (h * 0.46f).toInt())
        val ed = min(most, max(rest - MIN_PANEL.roundToPx(), min(MIN_EDITOR.roundToPx(), rest / 2))).coerceAtLeast(0)
        val e = m[1].map { it.measure(Constraints.fixed(w, ed)) }
        val p = m[3].map { it.measure(Constraints.fixed(w, rest - ed)) }
        layout(w, h) {
            var y = 0
            for (part in listOf(t, e, tb, p, b)) part.forEach { it.place(0, y); y += it.height }
        }
    }
}

private val MIN_PANEL = 176.dp
private val MIN_EDITOR = 180.dp

/** The buttons under the panel. With a size: Ulangi and Tambah as small tiles beside the main button, all on one line. */
@Composable
private fun ShotActions(combined: PhotoResult?, anyMeasured: Boolean, saving: Boolean, onRetake: () -> Unit, onAdd: () -> Unit, onUse: () -> Unit) {
    Column(Modifier.fillMaxWidth().background(C.bg).padding(horizontal = 16.dp, vertical = 8.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
        when {
            // a size from blurred photos only is not used: its distance is not known
            combined != null && combined.blurred() -> Row(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalAlignment = Alignment.CenterVertically) {
                TileAction("Tambah", "add", Modifier.width(72.dp)) { onAdd() }
                PrimaryButton("Foto buram: ulangi foto", "refresh", Modifier.weight(1f), short = "Ulangi foto") { onRetake() }
            }
            combined != null -> Row(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalAlignment = Alignment.CenterVertically) {
                TileAction("Ulangi", "refresh", Modifier.width(64.dp), enabled = !saving) { onRetake() }
                TileAction("Tambah", "add", Modifier.width(64.dp), enabled = !saving) { onAdd() }
                PrimaryButton(if (saving) "Menyimpan…" else "Pakai ukuran ini", if (saving) "timer" else "arrow_forward", Modifier.weight(1f),
                    enabled = !saving, short = if (saving) null else "Pakai ukuran") { onUse() }
            }
            else -> {
                if (anyMeasured) Banner("Belum ada foto yang dicentang: centang foto yang ukurannya sesuai.", C.amberL, C.amber, "warning")
                Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                    SmallAction("Ulangi foto", "refresh", Modifier.weight(1f), short = "Ulangi") { onRetake() }
                    SmallAction("Tambah foto", "add", Modifier.weight(1f), short = "Tambah") { onAdd() }
                }
            }
        }
    }
}

/** The round button on the photo that opens it over the whole screen. */
@Composable
private fun EnlargeButton(modifier: Modifier, onClick: () -> Unit) {
    Row(modifier.clip(RoundedCornerShape(50)).background(C.glass).clickable(onClick = onClick).padding(horizontal = 10.dp, vertical = 7.dp),
        verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(4.dp)) {
        Sym("open_in_full", 16.dp, Color.White)
        T("Perbesar", 12.sp, FontWeight.SemiBold, Color.White, maxLines = 1)
    }
}

/**
 * The photo over the whole screen, for careful marking on a small phone: the same photo, tools and Urungkan as the
 * screen under it (every change is the photo's own), the size or the step under the tools, Selesai to go back.
 */
@Composable
internal fun MarkFullScreen(shot: PhotoShotUi, combined: PhotoResult?, mode: MarkMode, onMode: (MarkMode) -> Unit, actions: PickActions, onClose: () -> Unit) {
    val aspect = shot.picture.width.toFloat() / shot.picture.height
    Column(Modifier.fillMaxSize().background(C.bg).safeDrawingPadding()) {
        TopBar("Tandai paket", "Foto ${shot.index + 1} · cubit untuk zoom", onBack = onClose)
        Box(Modifier.weight(1f).fillMaxWidth().padding(horizontal = 8.dp), contentAlignment = Alignment.Center) {
            Box(Modifier.fillMaxSize().wrapContentSize().aspectRatio(aspect)) { MarkEditor(shot, mode, actions, Modifier.fillMaxSize()) }
        }
        Column(Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 8.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
            MarkToolbar(mode, onMode, actions.canUndo(shot.index), { actions.undo(shot.index) }, shot.picked, { actions.pick(shot.index, Prompt()) })
            Row(Modifier.fillMaxWidth().heightIn(min = 24.dp), verticalAlignment = Alignment.CenterVertically) {
                val r = shot.result ?: combined
                when {
                    shot.stage != null -> T(shot.stage, 13.sp, FontWeight.SemiBold, C.brandD, maxLines = 1)
                    shot.error != null -> T(shot.error, 13.sp, FontWeight.SemiBold, C.red, maxLines = 2)
                    r != null && !r.blurred() -> FitT("Foto ini: ${r.lengthCm.cm()} × ${r.widthCm.cm()} × ${r.heightCm.cm()} cm", 15.sp, FontWeight.SemiBold, min = 12.sp)
                    else -> T(if (mode == MarkMode.BOX) "Tarik kotak di sekeliling paket." else "Ketuk paketnya di foto.", 13.sp, color = C.t2, maxLines = 1)
                }
            }
            PrimaryButton("Selesai", "check", Modifier.fillMaxWidth()) { onClose() }
        }
    }
}

/** The angle is right (30–60° is best; 25–72° is accepted) and the phone is held still. */
private fun ready(live: PhotoCamera.Live?) = live?.downDeg?.let { it in 25f..72f } == true && live.still

/**
 * The three things a good photo needs, as checks that turn green, and the one thing to do next: the angle, a still phone,
 * the marker in view and big enough. The marker is not required (the photo works without it) but is asked for.
 */
@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun Readiness(live: PhotoCamera.Live?, marker: LiveMarkerState?, modifier: Modifier) {
    val d = live?.downDeg
    val angleOk = d != null && d in 25f..72f
    val still = live?.still == true
    val mk = marker != null && marker.big
    val msg = when {
        d == null -> "Arahkan kamera ke paket"
        d < 25f -> "Miringkan HP ke bawah: sekarang ${d.toInt()}°, pas 30–60°"
        d > 72f -> "Terlalu tegak dari atas: mundur sedikit, miring 30–60°"
        marker == null -> "Marker belum terlihat: taruh rata di sebelah paket"
        !marker.big -> "Marker terlalu kecil: dekatkan HP atau pakai A3"
        !still -> "Tahan HP diam sebentar"
        else -> "Siap · lingkaran tengah di paket, tekan Ambil foto"
    }
    val all = angleOk && still && mk
    Column(modifier.fillMaxWidth().clip(RoundedCornerShape(14.dp)).background(if (all) C.greenL else Color.White)
        .border(1.dp, if (all) C.green.copy(alpha = 0.5f) else C.line, RoundedCornerShape(14.dp)).padding(10.dp),
        verticalArrangement = Arrangement.spacedBy(7.dp)) {
        // onto a second line with a big font instead of cutting the last check
        FlowRow(horizontalArrangement = Arrangement.spacedBy(6.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
            ReadyCheck(if (d != null) "Sudut ${d.toInt()}°" else "Sudut", angleOk)
            ReadyCheck("HP diam", still)
            ReadyCheck(if (marker?.id != null) "Marker ${MarkerSheet.of(marker.id)?.label ?: ""}" else "Marker", mk)
        }
        Row(verticalAlignment = Alignment.CenterVertically) {
            Sym(if (all) "check_circle" else "info", 18.dp, if (all) C.green else C.brand, filled = true)
            T(msg, 13.sp, FontWeight.SemiBold, if (all) C.green else C.ink, modifier = Modifier.padding(start = 6.dp))
        }
    }
}

@Composable
private fun ReadyCheck(text: String, ok: Boolean) {
    Row(Modifier.clip(RoundedCornerShape(50)).background(if (ok) Color.White else Color(0xFFEEF1F5)).border(1.dp, if (ok) C.green else Color.Transparent, RoundedCornerShape(50))
        .padding(horizontal = 8.dp, vertical = 4.dp), verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(4.dp)) {
        Sym(if (ok) "check_circle" else "radio_button_unchecked", 15.dp, if (ok) C.green else C.t3, filled = ok)
        T(text, 12.sp, FontWeight.SemiBold, if (ok) C.green else C.t2, maxLines = 1)
    }
}

/** What the phone is doing with the photo: read it, cut the parcel out, compute the size; done steps ticked. */
@Composable
private fun ProcessSteps(stage: String, picked: Boolean) {
    val idx = when (stage) { "Membaca foto…" -> 0; "Memotong paket…" -> 1; else -> 2 }
    val t = loopClock(1000, still = 1f)
    Column(Modifier.fillMaxWidth().clip(RoundedCornerShape(14.dp)).background(Color.White).border(1.dp, C.line, RoundedCornerShape(14.dp)).padding(12.dp),
        verticalArrangement = Arrangement.spacedBy(10.dp)) {
        Row(verticalAlignment = Alignment.Top) {
            listOf("Baca foto", "Potong paket", "Hitung ukuran").forEachIndexed { i, label ->
                val done = i < idx; val on = i == idx
                // a label may take two lines on a narrow phone ("Potong / paket") instead of being cut
                Row(Modifier.weight(1f), verticalAlignment = Alignment.CenterVertically) {
                    Box(Modifier.size(22.dp).clip(CircleShape).background(when { done -> C.green; on -> C.brand.copy(alpha = 0.55f + 0.45f * t); else -> C.line }),
                        contentAlignment = Alignment.Center) {
                        if (done) Sym("check", 15.dp, Color.White) else T("${i + 1}", 11.sp, FontWeight.Bold, if (on) Color.White else C.t3)
                    }
                    T(label, 12.sp, if (on) FontWeight.SemiBold else FontWeight.Normal, if (on) C.brandD else if (done) C.ink else C.t3,
                        modifier = Modifier.padding(start = 5.dp), maxLines = 2, lineHeight = 14.sp)
                }
            }
        }
        if (LocalStill.current) LinearProgressIndicator(progress = { (idx + 0.5f) / 3f }, modifier = Modifier.fillMaxWidth(), color = C.brand, trackColor = C.brandL,
            gapSize = 0.dp, drawStopIndicator = {})
        else LinearProgressIndicator(modifier = Modifier.fillMaxWidth(), color = C.brand, trackColor = C.brandL)
        if (idx == 0 && !picked) Row(verticalAlignment = Alignment.CenterVertically) {
            Sym("touch_app", 18.dp, C.brand, filled = true)
            T("Sambil menunggu, ketuk paketnya di foto.", 13.sp, FontWeight.SemiBold, C.brandD, modifier = Modifier.padding(start = 6.dp))
        }
    }
}

/** A quadrilateral given as fractions (x, y × 4). */
fun DrawScope.drawQuad(q: List<Float>, w: Float, h: Float, color: Color, width: Float) {
    if (q.size < 8) return
    val p = Path().apply { moveTo(q[0] * w, q[1] * h); for (i in 1 until 4) lineTo(q[2 * i] * w, q[2 * i + 1] * h); close() }
    drawPath(p, color, style = Stroke(width, join = StrokeJoin.Round))
}

/** The measured 3D box (corners as fractions), the edges that can be seen. */
internal fun DrawScope.drawResultBox(c: List<Float>, w: Float, h: Float, stroke: Float) {
    if (c.size != 16) return
    fun p(i: Int) = Offset(c[2 * i] * w, c[2 * i + 1] * h)
    for ((a, e) in PhotoFiles.EDGES) if (PhotoFiles.drawable(c, a) && PhotoFiles.drawable(c, e)) drawLine(Color(0xFF3CDC3C), p(a), p(e), strokeWidth = stroke)
}

/** The photos taken so far, the one shown outlined; the last tile takes another. */
@Composable
private fun ShotStrip(shots: List<PhotoShotUi>, current: Int?, onOpen: (Int) -> Unit, onAdd: (() -> Unit)?) {
    Row(Modifier.fillMaxWidth().horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
        shots.forEach { s ->
            Column(Modifier.width(66.dp).clip(RoundedCornerShape(10.dp)).border(if (s.index == current) 2.dp else 1.dp, if (s.index == current) C.brand else C.line, RoundedCornerShape(10.dp))
                .background(Color.White).clickable { onOpen(s.index) }.padding(3.dp), horizontalAlignment = Alignment.CenterHorizontally) {
                Image(s.picture.asImageBitmap(), null, Modifier.fillMaxWidth().aspectRatio(3f / 4f).clip(RoundedCornerShape(7.dp)), contentScale = ContentScale.Crop)
                FitT(s.result?.let { "${it.lengthCm.cm()}×${it.widthCm.cm()}×${it.heightCm.cm()}" } ?: if (s.error != null) "gagal" else "…",
                    10.sp, FontWeight.SemiBold, if (s.error != null) C.red else C.t2, min = 7.sp)
            }
        }
        if (onAdd != null) Column(Modifier.width(66.dp).aspectRatio(0.62f).clip(RoundedCornerShape(10.dp)).border(1.dp, C.line, RoundedCornerShape(10.dp))
            .background(C.brandL).clickable { onAdd() }, horizontalAlignment = Alignment.CenterHorizontally, verticalArrangement = Arrangement.Center) {
            Sym("add", 26.dp, C.brand); T("Foto lagi", 11.sp, FontWeight.SemiBold, C.brandD)
        }
    }
}

/**
 * The parcel's photos, each as a card: its picture (tap to open it), its own size and status, a tick for "counted in
 * the size", and a bin to delete it. Under the cards: which photos make the size, and "Pakai foto ini saja" for the
 * photo shown.
 */
@Composable
internal fun PhotoList(shots: List<PhotoShotUi>, current: Int, onOpen: (Int) -> Unit, onAdd: () -> Unit, onInclude: (Int, Boolean) -> Unit,
                       onOnly: (Int) -> Unit, onDelete: (Int) -> Unit) {
    val counted = shots.count { it.included && it.result != null }
    val measured = shots.count { it.result != null }
    Column(Modifier.fillMaxWidth().clip(RoundedCornerShape(14.dp)).background(Color.White).border(1.dp, C.line, RoundedCornerShape(14.dp)).padding(12.dp),
        verticalArrangement = Arrangement.spacedBy(10.dp)) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            T("Foto paket (${shots.size})", 14.5.sp, FontWeight.SemiBold, modifier = Modifier.weight(1f))
            T(if (measured > 1) "dihitung $counted dari $measured" else "", 12.sp, color = C.t2)
        }
        Row(Modifier.fillMaxWidth().horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            shots.forEachIndexed { n, s ->
                val on = s.index == current
                val r = s.result
                Column(Modifier.width(104.dp).clip(RoundedCornerShape(12.dp)).border(if (on) 2.dp else 1.dp, if (on) C.brand else C.line, RoundedCornerShape(12.dp))
                    .background(if (s.included || r == null) Color.White else Color(0xFFF1F5F9)).padding(4.dp)) {
                    Box(Modifier.fillMaxWidth().aspectRatio(3f / 4f).clip(RoundedCornerShape(9.dp)).clickable { onOpen(s.index) }) {
                        Image(s.picture.asImageBitmap(), null, Modifier.fillMaxSize(), contentScale = ContentScale.Crop,
                            alpha = if (s.included || r == null) 1f else 0.45f)
                        T("${n + 1}", 12.sp, FontWeight.Bold, Color.White, modifier = Modifier.align(Alignment.TopStart).padding(4.dp)
                            .clip(RoundedCornerShape(6.dp)).background(C.glass).padding(horizontal = 6.dp, vertical = 1.dp))
                        Box(Modifier.align(Alignment.TopEnd).padding(2.dp).size(30.dp).clip(RoundedCornerShape(15.dp)).background(C.glass).clickable { onDelete(s.index) },
                            contentAlignment = Alignment.Center) { Sym("delete", 17.dp, Color.White) }
                    }
                    T(r?.let { "${it.lengthCm.cm()}×${it.widthCm.cm()}×${it.heightCm.cm()}" } ?: if (s.error != null) "gagal" else if (s.stage != null) "diproses…" else "belum dipilih",
                        11.5.sp, FontWeight.SemiBold, if (s.error != null) C.red else C.ink, maxLines = 1, modifier = Modifier.padding(top = 4.dp, start = 2.dp))
                    if (r != null) {
                        T(if (r.ok) "Akurat · ${r.confidence}" else "Perlu Dicek · ${r.confidence}", 10.5.sp, color = if (r.ok) C.green else C.amber, modifier = Modifier.padding(start = 2.dp))
                        Row(Modifier.fillMaxWidth().padding(top = 2.dp).clip(RoundedCornerShape(8.dp)).clickable { onInclude(s.index, !s.included) }.padding(2.dp),
                            verticalAlignment = Alignment.CenterVertically) {
                            Sym(if (s.included) "check_box" else "check_box_outline_blank", 20.dp, if (s.included) C.brand else C.t3, filled = s.included)
                            T("Dihitung", 11.5.sp, FontWeight.Medium, if (s.included) C.ink else C.t3, modifier = Modifier.padding(start = 3.dp))
                        }
                    }
                }
            }
            Column(Modifier.width(80.dp).aspectRatio(0.55f).clip(RoundedCornerShape(12.dp)).border(1.dp, C.line, RoundedCornerShape(12.dp))
                .background(C.brandL).clickable { onAdd() }, horizontalAlignment = Alignment.CenterHorizontally, verticalArrangement = Arrangement.Center) {
                Sym("add", 26.dp, C.brand); T("Tambah foto", 11.sp, FontWeight.SemiBold, C.brandD)
            }
        }
        if (measured > 1) {
            T("Ukuran = gabungan foto yang dicentang. Hapus foto yang salah, atau pakai hanya foto yang ukurannya sesuai.", 12.sp, color = C.t2)
            if (shots.firstOrNull { it.index == current }?.result != null && !(counted == 1 && shots.first { it.index == current }.included))
                SecondaryButton("Pakai foto ${shots.indexOfFirst { it.index == current } + 1} saja", "check_circle", Modifier.fillMaxWidth()) { onOnly(current) }
        }
    }
}

/** The size from the photos counted: P × L × T, volumetric weight, volume, where the scale came from, and the notes. */
@Composable
internal fun ResultCard(r: PhotoResult, each: List<Pair<Int, PhotoResult>>, measured: Int, divisor: Int, scaleSource: String?) {
    val volL = r.lengthCm * r.widthCm * r.heightCm / 1000
    val volKg = r.lengthCm * r.widthCm * r.heightCm / divisor
    Card(highlight = true) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            T("Ukuran", 15.sp, FontWeight.SemiBold, modifier = Modifier.weight(1f))
            when {
                r.blurred() -> Chip("Foto buram · ulangi", Tone.RED, "error")
                r.ok -> Chip("Akurat · skor ${r.confidence}", Tone.OK, "check_circle")
                else -> Chip("Perlu Dicek · skor ${r.confidence}", Tone.WARN, "warning")
            }
        }
        if (r.blurred()) {
            T("Jarak belum terbaca", 26.sp, FontWeight.Bold, C.red)
            T("Perkiraan AI saja: ${r.lengthCm.cm()} × ${r.widthCm.cm()} × ${r.heightCm.cm()} cm (tidak dipakai)", 13.sp, color = C.t2)
        } else T("${r.lengthCm.cm()} × ${r.widthCm.cm()} × ${r.heightCm.cm()} cm", 28.sp, FontWeight.Bold)
        if (!r.blurred()) Row(Modifier.fillMaxWidth().padding(top = 6.dp), horizontalArrangement = Arrangement.spacedBy(10.dp)) {
            Column(Modifier.weight(1f).clip(RoundedCornerShape(10.dp)).background(C.brandL).padding(10.dp)) {
                T("Berat volumetrik", 12.sp, color = C.brandD)
                T("${volKg.id(2)} kg", 22.sp, FontWeight.Bold, C.brandD)
                T("P × L × T ÷ ${divisor.toDouble().id(0)}", 11.sp, color = C.brandD)
            }
            Column(Modifier.weight(1f).clip(RoundedCornerShape(10.dp)).background(C.line).padding(10.dp)) {
                T("Volume", 12.sp, color = C.t2)
                T("${volL.id()} L", 22.sp, FontWeight.Bold)
                T("${(volL / 1000).id(3)} m³", 11.sp, color = C.t2)
            }
        }
        Spacer(Modifier.height(8.dp))
        // where the scale came from: the marker (a measurement) or the AI (an estimate)
        Row(Modifier.fillMaxWidth().clip(RoundedCornerShape(10.dp)).background(if (r.markerUsed()) C.yellowL else Color(0xFFEEF1F5)).padding(10.dp),
            verticalAlignment = Alignment.CenterVertically) {
            if (r.markerUsed()) MarkerGlyph(22.dp) else Sym("info", 20.dp, C.t2)
            Column(Modifier.padding(start = 10.dp)) {
                T("Skala: ${scaleSource ?: "-"}", 13.sp, FontWeight.SemiBold, if (r.markerUsed()) C.onYellow else C.ink)
                T("kamera ${r.cameraHeightM.id(2)} m di atas lantai" + (if (r.markerUsed()) " · ketelitian ±${(r.markerSigma * 100).id(1)}%" else "") +
                    " · sudut ${r.downDeg.toInt()}° · cocok siluet ${(r.iou * 100).toInt()}%", 12.sp, color = if (r.markerUsed()) C.onYellow else C.t2)
            }
        }
        if (measured > 1) {
            Spacer(Modifier.height(6.dp))
            T("Gabungan ${each.size} dari $measured foto" + if (each.size > 1) " (nilai tengah tiap sisi)" else "", 12.5.sp, FontWeight.SemiBold, C.t2)
            each.forEach { (n, e) -> T("Foto $n: ${e.lengthCm.cm()} × ${e.widthCm.cm()} × ${e.heightCm.cm()} cm" + (if (e.markerUsed()) " · marker" else "") +
                if (!e.boxLike) " · bukan kotak" else "", 12.5.sp, color = C.t2) }
        }
        if (r.notes.isNotEmpty()) Spacer(Modifier.height(6.dp))
        r.notes.forEach { T("• " + courierNote(it), 12.sp, color = C.amber) }
        if (!r.markerUsed()) T("Untuk hasil paling tepat, taruh marker A4/A3 di sebelah paket lalu foto ulang.", 12.sp, FontWeight.SemiBold, C.brandD,
            modifier = Modifier.padding(top = 4.dp))
    }
}

/** The engine's notes in UkurAja's words: here the scale is learnt from marker photos, not a tape calibration. */
fun courierNote(n: String): String =
    if (n.startsWith("Mode foto belum dikalibrasi")) "Belum ada foto marker di HP ini: skala hanya dari tebakan AI, angka bisa meleset jauh" else n

@Composable
fun Banner(text: String, bg: Color, fg: Color, icon: String) {
    Row(Modifier.fillMaxWidth().clip(RoundedCornerShape(12.dp)).background(bg).padding(12.dp), verticalAlignment = Alignment.CenterVertically) {
        Sym(icon, 20.dp, fg, filled = true)
        T(text, 13.5.sp, FontWeight.Medium, fg, modifier = Modifier.padding(start = 10.dp))
    }
}

/** Why the parcel goes to the hub instead: the common reasons, one tap. */
@Composable
private fun HubDialog(onDismiss: () -> Unit, onPick: (String) -> Unit) {
    val reasons = listOf("Paket terlalu besar untuk difoto", "Bentuk tidak beraturan / lunak", "Plastik mengkilap, tidak terbaca", "Tempat terlalu gelap atau sempit", "Lainnya")
    AlertDialog(onDismissRequest = onDismiss,
        title = { T("Tandai Ukur di Hub", 18.sp, FontWeight.SemiBold) },
        text = {
            Column(Modifier.verticalScroll(rememberScrollState()), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                T("Paket disimpan tanpa ukuran, dengan foto, waktu, dan lokasi. Hub yang mengukur.", 13.sp, color = C.t2)
                reasons.forEach { r ->
                    Row(Modifier.fillMaxWidth().clip(RoundedCornerShape(10.dp)).border(1.dp, C.line, RoundedCornerShape(10.dp)).clickable { onPick(r) }.padding(12.dp)) {
                        T(r, 14.sp, FontWeight.Medium)
                    }
                }
            }
        },
        confirmButton = {}, dismissButton = { TextButton(onClick = onDismiss) { T("Batal", color = C.t2) } })
}
