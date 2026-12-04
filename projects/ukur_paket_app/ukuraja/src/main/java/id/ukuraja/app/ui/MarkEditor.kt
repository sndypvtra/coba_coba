package id.ukuraja.app.ui

import androidx.compose.foundation.Canvas
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.gestures.awaitEachGesture
import androidx.compose.foundation.gestures.awaitFirstDown
import androidx.compose.foundation.gestures.calculateCentroid
import androidx.compose.foundation.gestures.calculatePan
import androidx.compose.foundation.gestures.calculateZoom
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableFloatStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberUpdatedState
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Rect
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.TransformOrigin
import androidx.compose.ui.graphics.asImageBitmap
import androidx.compose.ui.graphics.drawscope.DrawScope
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.graphics.drawscope.clipPath
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.hapticfeedback.HapticFeedbackType
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.layout.onSizeChanged
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.platform.LocalHapticFeedback
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.IntOffset
import androidx.compose.ui.unit.IntSize
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import id.ukurpaket.app.marker.MarkerSheet
import kotlin.math.abs
import kotlin.math.max
import kotlin.math.min

/** How a touch on the photo is read. */
enum class MarkMode(val label: String, val icon: String, val hint: String) {
    PICK("Pilih", "touch_app", "Ketuk paket untuk memilih. Hanya sebagian yang terpilih? Pakai Tambah atau Kotak."),
    ADD("Tambah", "add", "Ketuk bagian paket yang belum ikut terpilih."),
    REMOVE("Buang", "close", "Ketuk bagian yang bukan paket (lantai, marker) untuk membuangnya."),
    BOX("Kotak", "crop_free", "Geser pojok atau sisi kotak sampai seluruh paket masuk. Geser bagian tengah untuk memindah kotak."),
}

/** What a finger on the box grabbed. */
private sealed class Grab {
    data class Corner(val i: Int) : Grab()        // 0 TL, 1 TR, 2 BR, 3 BL
    data class Side(val i: Int) : Grab()          // 0 left, 1 top, 2 right, 3 bottom
    data object Move : Grab()
    data object New : Grab()
    data object Nothing : Grab()
}

/**
 * The photo as an editor: it never scrolls with the page, pinches to zoom (up to 5×) and pans with one finger when
 * zoomed. Pick, Tambah and Buang read a tap; Kotak shows the box with a handle on each corner and side (48 dp to touch,
 * white on a dark outline to be seen on any carton or floor), moved whole from its middle. While the box moves, the
 * cut-out follows it (PickActions.preview) and a loupe shows the corner under the finger; the size is measured when
 * the finger lifts. Every change can be taken back (Urungkan).
 */
@OptIn(ExperimentalLayoutApi::class)
@Composable
internal fun MarkEditor(shot: PhotoShotUi, mode: MarkMode, actions: PickActions, modifier: Modifier, onInteracting: (Boolean) -> Unit = {}) {
    val pic = shot.picture
    var view by remember { mutableStateOf(IntSize(1, 1)) }
    var scale by remember(shot.index) { mutableFloatStateOf(1f) }
    var offset by remember(shot.index) { mutableStateOf(Offset.Zero) }
    // the box while a finger moves it (picture pixels); the photo's own box otherwise
    var dragBox by remember(shot.index) { mutableStateOf<FloatArray?>(null) }
    var loupe by remember { mutableStateOf<Offset?>(null) }
    val haptic = LocalHapticFeedback.current
    val shotNow by rememberUpdatedState(shot)
    val actionsNow by rememberUpdatedState(actions)
    val modeNow by rememberUpdatedState(mode)
    val box = dragBox ?: shot.box?.toFloatArray()

    // Kotak on a partial cut-out: the box starts round what is already cut, applied at once (Urungkan takes it back)
    LaunchedEffect(shot.index, mode) {
        if (mode == MarkMode.BOX && shot.box == null && shot.mask != null) {
            shot.mask.bounds()?.let { b ->
                val mx = 0.04f * (b[2] - b[0]) + 3; val my = 0.04f * (b[3] - b[1]) + 3
                val nb = listOf(max(0f, b[0] - mx), max(0f, b[1] - my), min(pic.width - 1f, b[2] + mx), min(pic.height - 1f, b[3] + my))
                actions.pick(shot.index, Prompt(shot.tap, nb, shot.extra))
            }
        }
    }

    Box(modifier.clip(RoundedCornerShape(12.dp)).background(Color.Black).onSizeChanged { view = it }
        .pointerInput(shot.index, pic.width, view) {
            val kPic = pic.width.toFloat() / max(1, view.width)                       // picture px per view px at 1×
            fun toPic(p: Offset) = Offset((p.x - offset.x) / scale * kPic, (p.y - offset.y) / scale * kPic)
            fun toView(q: Offset) = Offset(q.x / kPic * scale + offset.x, q.y / kPic * scale + offset.y)
            fun clampOffset(o: Offset, s: Float): Offset {
                val maxX = 0f; val minX = view.width - view.width * s; val maxY = 0f; val minY = view.height - view.height * s
                return Offset(o.x.coerceIn(minX, maxX), o.y.coerceIn(minY, maxY))
            }
            val reach = 24.dp.toPx()
            awaitEachGesture {
                val down = awaitFirstDown(requireUnconsumed = false)
                onInteracting(true)
                val m = modeNow
                val start = shotNow.box?.toFloatArray()
                val grab: Grab = if (m != MarkMode.BOX) Grab.Nothing else start?.let { b ->
                    val c = listOf(Offset(b[0], b[1]), Offset(b[2], b[1]), Offset(b[2], b[3]), Offset(b[0], b[3])).map(::toView)
                    val ci = c.indices.minByOrNull { (c[it] - down.position).getDistance() }!!
                    val p = down.position
                    val r = Rect(c[0], c[2])
                    when {
                        (c[ci] - p).getDistance() < reach * 1.2f -> Grab.Corner(ci)
                        abs(p.x - r.left) < reach && p.y in r.top..r.bottom -> Grab.Side(0)
                        abs(p.y - r.top) < reach && p.x in r.left..r.right -> Grab.Side(1)
                        abs(p.x - r.right) < reach && p.y in r.top..r.bottom -> Grab.Side(2)
                        abs(p.y - r.bottom) < reach && p.x in r.left..r.right -> Grab.Side(3)
                        r.contains(p) -> Grab.Move
                        else -> Grab.Nothing
                    }
                } ?: Grab.New
                val p0 = toPic(down.position)
                var dragging = false; var zoomed = false; var last = down.position
                do {
                    val ev = awaitPointerEvent()
                    val pressed = ev.changes.filter { it.pressed }
                    if (pressed.size >= 2) {                                   // two fingers: zoom and pan the photo
                        zoomed = true; loupe = null; dragBox = null
                        val z = ev.calculateZoom(); val pan = ev.calculatePan(); val cen = ev.calculateCentroid()
                        val ns = (scale * z).coerceIn(1f, 5f)
                        offset = clampOffset(cen - (cen - offset) * (ns / scale) + pan, ns)
                        scale = ns
                        ev.changes.forEach { it.consume() }
                    } else if (!zoomed && pressed.size == 1) {
                        val ch = pressed[0]
                        if (!dragging && (ch.position - down.position).getDistance() > viewConfiguration.touchSlop) dragging = true
                        if (dragging) {
                            val q = toPic(ch.position)
                            val cx = { v: Float -> v.coerceIn(0f, pic.width - 1f) }
                            val cy = { v: Float -> v.coerceIn(0f, pic.height - 1f) }
                            val nb: FloatArray? = when (grab) {
                                is Grab.Corner -> start!!.copyOf().also { b ->
                                    when (grab.i) { 0 -> { b[0] = cx(q.x); b[1] = cy(q.y) }; 1 -> { b[2] = cx(q.x); b[1] = cy(q.y) }
                                        2 -> { b[2] = cx(q.x); b[3] = cy(q.y) }; else -> { b[0] = cx(q.x); b[3] = cy(q.y) } }
                                }
                                is Grab.Side -> start!!.copyOf().also { b -> when (grab.i) { 0 -> b[0] = cx(q.x); 1 -> b[1] = cy(q.y); 2 -> b[2] = cx(q.x); else -> b[3] = cy(q.y) } }
                                Grab.Move -> start!!.let { b ->
                                    val dx = (q.x - p0.x).coerceIn(-b[0], pic.width - 1f - b[2]); val dy = (q.y - p0.y).coerceIn(-b[1], pic.height - 1f - b[3])
                                    floatArrayOf(b[0] + dx, b[1] + dy, b[2] + dx, b[3] + dy)
                                }
                                Grab.New -> floatArrayOf(cx(p0.x), cy(p0.y), cx(q.x), cy(q.y))
                                Grab.Nothing -> null
                            }
                            if (nb != null) {
                                val norm = floatArrayOf(min(nb[0], nb[2]), min(nb[1], nb[3]), max(nb[0], nb[2]), max(nb[1], nb[3]))
                                dragBox = norm; loupe = ch.position
                                if (norm[2] - norm[0] > 12 && norm[3] - norm[1] > 12) actionsNow.preview(shotNow.index, Prompt(shotNow.tap, norm.toList(), shotNow.extra))
                            } else if (scale > 1f) offset = clampOffset(offset + (ch.position - last), scale)   // one finger pans a zoomed photo
                            ch.consume()
                        }
                        last = ch.position
                    }
                } while (ev.changes.any { it.pressed })
                loupe = null
                val s = shotNow
                when {
                    zoomed -> Unit
                    dragging -> dragBox?.let { b ->
                        dragBox = null
                        if (b[2] - b[0] > 12 && b[3] - b[1] > 12) {
                            haptic.performHapticFeedback(HapticFeedbackType.LongPress)
                            actionsNow.pick(s.index, Prompt(s.tap, b.toList(), s.extra))
                        }
                    }
                    else -> {                                                  // a tap
                        val q = toPic(down.position)
                        if (q.x in 0f..pic.width - 1f && q.y in 0f..pic.height - 1f) {
                            haptic.performHapticFeedback(HapticFeedbackType.TextHandleMove)
                            when (m) {
                                MarkMode.PICK -> actionsNow.pick(s.index, Prompt(tap = listOf(q.x, q.y)))
                                MarkMode.ADD -> actionsNow.pick(s.index, if (!s.picked) Prompt(tap = listOf(q.x, q.y)) else Prompt(s.tap, s.box, s.extra + PickPoint(q.x, q.y, true)))
                                MarkMode.REMOVE -> if (s.picked) actionsNow.pick(s.index, Prompt(s.tap, s.box, s.extra + PickPoint(q.x, q.y, false)))
                                MarkMode.BOX -> Unit
                            }
                        }
                    }
                }
                onInteracting(false)
            }
        }) {
        // the photo and what is drawn on it, zoomed together
        Box(Modifier.fillMaxSize().graphicsLayer { scaleX = scale; scaleY = scale; translationX = offset.x; translationY = offset.y; transformOrigin = TransformOrigin(0f, 0f) }) {
            Image(pic.asImageBitmap(), null, Modifier.fillMaxSize(), contentScale = ContentScale.FillBounds)
            shot.tint?.let { Image(it.asImageBitmap(), null, Modifier.fillMaxSize(), contentScale = ContentScale.FillBounds, alpha = if (shot.draft) 0.75f else 1f) }
            Canvas(Modifier.fillMaxSize()) {
                shot.markerFractions.forEach { drawQuad(it, size.width, size.height, C.yellow, 2.5.dp.toPx() / scale) }
                shot.outline?.takeIf { it.size >= 6 }?.let { o ->
                    val path = Path().apply { moveTo(o[0] * size.width, o[1] * size.height); var i = 2; while (i + 1 < o.size) { lineTo(o[i] * size.width, o[i + 1] * size.height); i += 2 }; close() }
                    drawPath(path, C.brand, style = Stroke(2.5f * density / scale))
                }
                if (!shot.draft) shot.result?.corners?.let { drawResultBox(it, size.width, size.height, 2.5f * density / scale) }
            }
        }
        // handles, points and the loupe: drawn at screen size whatever the zoom
        Canvas(Modifier.fillMaxSize()) {
            val kPic = pic.width.toFloat() / max(1f, size.width)
            fun toView(x: Float, y: Float) = Offset(x / kPic * scale + offset.x, y / kPic * scale + offset.y)
            shot.tap?.let { t -> if (shot.result == null || shot.extra.isNotEmpty() || mode != MarkMode.PICK) point(toView(t[0], t[1]), C.brand, null) }
            shot.extra.forEach { e -> point(toView(e.x, e.y), if (e.positive) C.green else C.red, if (e.positive) "+" else "−") }
            box?.let { b -> boxWithHandles(toView(b[0], b[1]), toView(b[2], b[3]), handles = mode == MarkMode.BOX) }
            loupe?.let { p -> loupe(pic, shot.tint, p, box, kPic, scale, offset) }
        }
        // wrapped onto more lines on a narrow photo instead of running off its edge
        // a narrow photo (a short screen, a big font): the short words
        val narrow = with(LocalDensity.current) { view.width.toDp() } < 200.dp
        FlowRow(Modifier.align(Alignment.TopStart).padding(8.dp), horizontalArrangement = Arrangement.spacedBy(6.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
            Chip(if (narrow) "${shot.downDeg.toInt()}°" else "Foto ${shot.index + 1} · ${shot.downDeg.toInt()}°", Tone.GREY, "photo_camera")
            if (shot.markers.isNotEmpty()) Chip((if (narrow) "" else "Marker ") + shot.markers.joinToString("+") { MarkerSheet.of(it.id)?.label ?: "?" }, Tone.ACCENT, "qr_code_2")
            if (!shot.still) Chip("HP bergoyang", Tone.WARN, "warning")
        }
        // bottom left: the top holds the chips, the bottom right the Perbesar button
        if (scale > 1.01f) Box(Modifier.align(Alignment.BottomStart).padding(8.dp)) {
            Chip(String.format(java.util.Locale.ROOT, "%.1f× · ketuk untuk 1×", scale).replace('.', ','), Tone.GREY, "search") { scale = 1f; offset = Offset.Zero }
        }
    }
}

/** A point put on the photo: a dot with a white ring, and + or − for Tambah / Buang. */
private fun DrawScope.point(c: Offset, color: Color, sign: String?) {
    drawCircle(Color.Black.copy(alpha = 0.35f), 12.dp.toPx(), c)
    drawCircle(Color.White, 10.dp.toPx(), c)
    drawCircle(color, 7.5.dp.toPx(), c)
    if (sign != null) {
        val w = 4.dp.toPx(); val t = 1.6.dp.toPx()
        drawLine(Color.White, Offset(c.x - w, c.y), Offset(c.x + w, c.y), t)
        if (sign == "+") drawLine(Color.White, Offset(c.x, c.y - w), Offset(c.x, c.y + w), t)
    }
}

/** The box: a white line on a dark one (seen on any background), and its eight handles when it can be moved. */
private fun DrawScope.boxWithHandles(a: Offset, b: Offset, handles: Boolean) {
    val tl = Offset(min(a.x, b.x), min(a.y, b.y)); val br = Offset(max(a.x, b.x), max(a.y, b.y))
    val sz = Size(br.x - tl.x, br.y - tl.y)
    drawRect(Color.Black.copy(alpha = 0.55f), tl, sz, style = Stroke(4.5.dp.toPx()))
    drawRect(Color.White, tl, sz, style = Stroke(2.dp.toPx()))
    if (!handles) return
    val r = 9.dp.toPx()
    for (c in listOf(tl, Offset(br.x, tl.y), br, Offset(tl.x, br.y))) {
        drawCircle(Color.Black.copy(alpha = 0.55f), r + 2.dp.toPx(), c); drawCircle(Color.White, r, c); drawCircle(C.brand, r * 0.45f, c)
    }
    val mid = listOf(Offset(tl.x, (tl.y + br.y) / 2), Offset((tl.x + br.x) / 2, tl.y), Offset(br.x, (tl.y + br.y) / 2), Offset((tl.x + br.x) / 2, br.y))
    mid.forEachIndexed { i, c ->
        val vertical = i % 2 == 0
        val hs = if (vertical) Size(8.dp.toPx(), 26.dp.toPx()) else Size(26.dp.toPx(), 8.dp.toPx())
        val o = Offset(c.x - hs.width / 2, c.y - hs.height / 2)
        drawRoundRect(Color.Black.copy(alpha = 0.55f), o - Offset(2.dp.toPx(), 2.dp.toPx()), Size(hs.width + 4.dp.toPx(), hs.height + 4.dp.toPx()),
            androidx.compose.ui.geometry.CornerRadius(6.dp.toPx()))
        drawRoundRect(Color.White, o, hs, androidx.compose.ui.geometry.CornerRadius(4.dp.toPx()))
    }
}

/**
 * The loupe: the photo under the finger at 2,5× the size shown, in a circle placed in the corner away from the finger,
 * with the cut-out, the box's lines and a cross on the exact point.
 */
private fun DrawScope.loupe(pic: android.graphics.Bitmap, tint: android.graphics.Bitmap?, finger: Offset, box: FloatArray?, kPic: Float, scale: Float, offset: Offset) {
    val r = 58.dp.toPx(); val margin = 10.dp.toPx(); val mag = 2.5f
    val center = Offset(if (finger.x > size.width / 2) margin + r else size.width - margin - r, margin + r + 36.dp.toPx())
    val viewPerPic = scale / kPic
    val px = (finger.x - offset.x) / viewPerPic; val py = (finger.y - offset.y) / viewPerPic      // picture px under the finger
    val half = r / (viewPerPic * mag)
    val sx = px.coerceIn(half, pic.width - half); val sy = py.coerceIn(half, pic.height - half)
    val src = IntOffset((sx - half).toInt().coerceAtLeast(0), (sy - half).toInt().coerceAtLeast(0))
    val srcSize = IntSize((2 * half).toInt().coerceAtMost(pic.width), (2 * half).toInt().coerceAtMost(pic.height))
    val dst = IntOffset((center.x - r).toInt(), (center.y - r).toInt()); val dstSize = IntSize((2 * r).toInt(), (2 * r).toInt())
    drawCircle(Color.Black.copy(alpha = 0.4f), r + 4.dp.toPx(), center)
    clipPath(Path().apply { addOval(Rect(center, r)) }) {
        drawImage(pic.asImageBitmap(), src, srcSize, dst, dstSize)
        tint?.let { drawImage(it.asImageBitmap(), src, srcSize, dst, dstSize) }
        val k = dstSize.width.toFloat() / srcSize.width
        fun map(x: Float, y: Float) = Offset(dst.x + (x - src.x) * k, dst.y + (y - src.y) * k)
        box?.let { b ->
            val a = map(b[0], b[1]); val c = map(b[2], b[3])
            drawRect(Color.White, a, Size(c.x - a.x, c.y - a.y), style = Stroke(2.dp.toPx()))
        }
        val f = map(px, py); val l = 9.dp.toPx()
        drawLine(Color.White, Offset(f.x - l, f.y), Offset(f.x + l, f.y), 2.dp.toPx()); drawLine(Color.White, Offset(f.x, f.y - l), Offset(f.x, f.y + l), 2.dp.toPx())
        drawLine(C.brand, Offset(f.x - l, f.y), Offset(f.x + l, f.y), 1.dp.toPx()); drawLine(C.brand, Offset(f.x, f.y - l), Offset(f.x, f.y + l), 1.dp.toPx())
    }
    drawCircle(Color.White, r, center, style = Stroke(3.dp.toPx()))
}

/**
 * The modes as one switch, then Urungkan and Hapus pilihan; the mode's one-line instruction under them. [compact] (a
 * short screen): all on one line, the instruction shown by the caller in its panel (MarkHint).
 */
@Composable
internal fun MarkToolbar(mode: MarkMode, onMode: (MarkMode) -> Unit, canUndo: Boolean, onUndo: () -> Unit, canClear: Boolean, onClear: () -> Unit,
                         compact: Boolean = false) {
    val modes = @Composable { m: Modifier ->
        Row(m.clip(RoundedCornerShape(12.dp)).background(Color(0xFFE9EDF2)).padding(3.dp)) {
            MarkMode.entries.forEach { mm ->
                val on = mm == mode
                Column(Modifier.weight(1f).heightIn(min = 44.dp).clip(RoundedCornerShape(10.dp)).background(if (on) Color.White else Color.Transparent)
                    .clickable { onMode(mm) }.padding(vertical = if (compact) 4.dp else 6.dp), horizontalAlignment = Alignment.CenterHorizontally,
                    verticalArrangement = Arrangement.Center) {
                    Sym(mm.icon, if (compact) 18.dp else 20.dp, if (on) C.brand else C.t2, filled = on)
                    FitT(mm.label, if (compact) 11.sp else 12.sp, FontWeight.SemiBold, if (on) C.brandD else C.t2, min = 8.sp)
                }
            }
        }
    }
    if (compact) Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
        modes(Modifier.weight(1f))
        ToolButton("Urungkan", "replay", canUndo, onUndo, width = 58.dp)
        ToolButton("Hapus", "close", canClear, onClear, width = 52.dp)
    } else Column(Modifier.fillMaxWidth(), verticalArrangement = Arrangement.spacedBy(6.dp)) {
        modes(Modifier.fillMaxWidth())
        Row(verticalAlignment = Alignment.CenterVertically) {
            T(mode.hint, 12.sp, color = C.t2, modifier = Modifier.weight(1f), maxLines = 3)
            ToolButton("Urungkan", "replay", canUndo, onUndo)
            ToolButton("Hapus", "close", canClear, onClear)
        }
    }
}

/** The mode's instruction, where the compact toolbar has no room for it. */
@Composable
internal fun MarkHint(mode: MarkMode) {
    Row(verticalAlignment = Alignment.CenterVertically) {
        Sym("info", 16.dp, C.t3)
        T(mode.hint, 12.5.sp, color = C.t2, modifier = Modifier.padding(start = 6.dp))
    }
}

@Composable
private fun ToolButton(text: String, icon: String, enabled: Boolean, onClick: () -> Unit, width: androidx.compose.ui.unit.Dp = 64.dp) {
    Column(Modifier.padding(start = 4.dp).size(width = width, height = 48.dp).clip(RoundedCornerShape(10.dp))
        .border(1.dp, if (enabled) C.line else Color.Transparent, RoundedCornerShape(10.dp)).clickable(enabled = enabled, onClick = onClick),
        horizontalAlignment = Alignment.CenterHorizontally, verticalArrangement = Arrangement.Center) {
        Sym(icon, 18.dp, if (enabled) C.ink else C.line)
        FitT(text, 11.sp, FontWeight.Medium, if (enabled) C.ink else C.line, min = 8.sp)
    }
}
