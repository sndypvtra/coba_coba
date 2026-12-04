package id.ukuraja.app.ui

import android.app.Application
import android.graphics.Bitmap
import android.graphics.BitmapFactory
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateListOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import id.ukuraja.app.Version
import id.ukuraja.app.data.Settings
import id.ukuraja.app.data.Status
import id.ukurpaket.app.marker.Aruco
import id.ukurpaket.app.marker.Luma
import id.ukurpaket.app.marker.MarkerDetection
import id.ukurpaket.app.marker.MarkerObservation
import id.ukurpaket.app.marker.MarkerScale
import id.ukurpaket.app.marker.MarkerSheet
import id.ukurpaket.app.measure.Embedding
import id.ukurpaket.app.measure.Mask
import id.ukurpaket.app.measure.V3
import id.ukurpaket.app.photo.CalSample
import id.ukurpaket.app.photo.Calibration
import id.ukurpaket.app.photo.DepthMap
import id.ukurpaket.app.photo.DepthModel
import id.ukurpaket.app.photo.FocusCal
import id.ukurpaket.app.photo.FocusInfo
import id.ukurpaket.app.photo.Intrinsics
import id.ukurpaket.app.photo.PhotoCamera
import id.ukurpaket.app.photo.PhotoFailed
import id.ukurpaket.app.photo.PhotoFiles
import id.ukurpaket.app.photo.PhotoMeasure
import id.ukurpaket.app.photo.PhotoResult
import id.ukurpaket.app.photo.Sharpness
import id.ukurpaket.app.photo.ShotRecord
import id.ukurpaket.app.photo.Standing
import id.ukurpaket.app.photo.SweepData
import kotlinx.coroutines.CompletableDeferred
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.sync.Mutex
import kotlinx.coroutines.sync.withLock
import kotlinx.coroutines.withContext
import java.io.File
import kotlin.math.roundToInt

/** One photo as the screen shows it. Pick positions are in [picture] pixels (the 480-wide picture the models see). */
data class PhotoShotUi(
    val index: Int,
    val picture: Bitmap,
    val k: Intrinsics,
    val up: V3,
    val downDeg: Float,
    val still: Boolean,
    /** What is running on this photo now ("Memotong paket…"), null when nothing is. */
    val stage: String? = null,
    /** MobileSAM has read the photo: a tap or a box is answered at once. */
    val ready: Boolean = false,
    val tap: List<Float>? = null,
    val box: List<Float>? = null,
    val mask: Mask? = null,
    val tint: Bitmap? = null,
    /** The parcel's outline as fractions of the picture (x, y, x, y…), for drawing. */
    val outline: List<Float>? = null,
    val result: PhotoResult? = null,
    val error: String? = null,
    val focus: FocusInfo? = null,
    /** The full-resolution upright luma ([lumaW] x [lumaH]): sharpness and markers are read on it. */
    val luma: ByteArray? = null,
    val lumaW: Int = 0,
    val lumaH: Int = 0,
    val sweep: SweepData? = null,
    /** Printed markers found in the full-resolution picture. */
    val markers: List<MarkerDetection> = emptyList(),
    /** Counted in the parcel's size (the courier can leave a photo out, or keep only one). */
    val included: Boolean = true,
    /** Points added after the first tap: on a missing part of the parcel, or on what is not the parcel. */
    val extra: List<PickPoint> = emptyList(),
    /** The cut-out touches the photo's edge: the parcel is probably not all in the picture. */
    val edge: Boolean = false,
    /** The cut-out shown is a live preview while the box is moved (not measured yet). */
    val draft: Boolean = false,
) {
    /** Anything picked on this photo. */
    val picked: Boolean get() = tap != null || box != null || extra.isNotEmpty()

    /** Each marker's corners as fractions of the picture (x, y × 4), for drawing. */
    val markerFractions: List<List<Float>>
        get() = if (lumaW == 0) emptyList() else markers.map { d -> d.flat().mapIndexed { i, v -> if (i % 2 == 0) v / lumaW else v / lumaH } }
}

/** A point the courier put on the photo, in picture pixels: on the parcel ([positive]) or on what is not the parcel. */
data class PickPoint(val x: Float, val y: Float, val positive: Boolean)

/** What one photo's selection is: the first tap, the points added since, the box. */
data class Prompt(val tap: List<Float>? = null, val box: List<Float>? = null, val extra: List<PickPoint> = emptyList()) {
    val empty: Boolean get() = tap == null && box == null && extra.isEmpty()
}

/** What the photo screen asks of the photo flow (the screenshot tests pass a stand-in). */
interface PickActions {
    /** A new selection on photo [index], cut out and measured. */
    fun pick(index: Int, p: Prompt) {}
    /** The box being moved: the cut-out follows, not measured until [pick]. */
    fun preview(index: Int, p: Prompt) {}
    fun undo(index: Int) {}
    fun canUndo(index: Int): Boolean = false

    companion object { val NONE = object : PickActions {} }
}

/**
 * The photo mode's state and work: photos of one parcel, each cut out by MobileSAM-512 and measured by the engine
 * (PhotoMeasure) with the camera height from the printed marker when one lies next to the parcel, else from the depth
 * model with what earlier marker photos taught (factor, standing height, focus). Several photos are combined (median).
 */
class PhotoFlow(private val model: AppModel) : PickActions {
    private val app get() = model.getApplication<Application>()
    var dir: File? = null; private set
    val shots = mutableStateListOf<PhotoShotUi>()
    /** The photo shown, or null for the camera. */
    var current by mutableStateOf<Int?>(null)
    var capturing by mutableStateOf(false)
    /** "Pakai ukuran ini" is writing the evidence photo: a second tap is ignored (it decoded the full photo again and wrote the same file). */
    var saving by mutableStateOf(false); private set
    var depthState by mutableStateOf(ModelState.LOADING); private set

    private val embeddings = java.util.concurrent.ConcurrentHashMap<Int, Embedding>()
    private val depths = java.util.concurrent.ConcurrentHashMap<Int, CompletableDeferred<Pair<DepthMap, Long>?>>()
    private val records = java.util.concurrent.ConcurrentHashMap<Int, ShotRecord>()
    private val pendingPick = java.util.concurrent.ConcurrentHashMap<Int, Prompt>()
    private val learned = java.util.Collections.synchronizedSet(HashSet<Int>())
    private var next = 0
    /** One model at a time: on a phone CPU two at once are each slower than both in turn. */
    private val inference = Mutex()

    /** Depth Anything V2: one for the whole process (Models). */
    val depthModel: DepthModel? get() = Models.depth

    suspend fun depthNow(): DepthModel? = Models.depth(app).also { depthState = if (it != null) ModelState.READY else ModelState.FAILED }

    private val settings: Settings get() = model.store.settings.value
    /** What earlier marker photos taught this phone (with the depth model in use). */
    val samples: List<CalSample> get() = Calibration.current(settings.photoCal)
    val scale: Double get() = Calibration.factor(samples) ?: DepthModel.DEFAULT_SCALE.toDouble()
    val calibrated: Boolean get() = samples.isNotEmpty()
    fun focusCal(lens: FocusInfo?): FocusCal? = Calibration.focus(samples, lens)
    val standing: Standing? get() = Calibration.standing(samples)

    /** The photos counted in the size: ticked, and measured. */
    val counted: List<PhotoShotUi> get() = shots.filter { it.included && it.result != null }

    /** The size from the photos counted (median of each side when there are several). */
    val combined: PhotoResult? get() = counted.map { it.result!! }.takeIf { it.isNotEmpty() }?.let { PhotoMeasure.combine(it) }

    /** Photo [index] counted in the size or not. */
    fun setIncluded(index: Int, on: Boolean) = update(index) { it.copy(included = on) }

    /** Only photo [index] counts (the one whose size is right); the others stay, unticked. */
    fun only(index: Int) { shots.toList().forEach { s -> update(s.index) { it.copy(included = it.index == index) } } }

    /**
     * The newest pick of each photo. A pick still running when the courier taps again must not overwrite the newer one
     * when it finishes: before, a slow first pick could land after the second and put the old selection back.
     */
    private val picks = java.util.concurrent.ConcurrentHashMap<Int, Int>()
    /** Each photo's earlier selections, newest last (Urungkan), at most [UNDO_STEPS]. */
    private val history = java.util.concurrent.ConcurrentHashMap<Int, ArrayDeque<Prompt>>()
    /** The newest box asked for while one live preview is still running: run next, older ones are dropped. */
    private val previewNext = java.util.concurrent.ConcurrentHashMap<Int, Prompt>()
    private val previewing = java.util.Collections.synchronizedSet(HashSet<Int>())

    fun start() {
        dir = PhotoFiles.newDir(model.store.photoSessionsDir)
        clearShots()
        // the models load (once per process) while the courier frames the first photo; not in tests without models
        if (model.preload) model.launchSafe { model.samNow(); depthNow() }
    }

    private fun clearShots() {
        shots.clear(); embeddings.clear(); depths.clear(); records.clear(); pendingPick.clear(); learned.clear(); picks.clear(); next = 0
        history.clear(); previewNext.clear(); previewing.clear()
        current = null; capturing = false; seen = null
    }

    /**
     * The photos of the parcel are no longer needed (its size is used, or the courier left): pictures, cut-outs,
     * embeddings and full-size luma are dropped from memory. The models stay loaded for the next parcel.
     */
    fun release() { clearShots(); dir = null; saving = false }

    private fun rec(index: Int, f: (ShotRecord) -> ShotRecord) { records[index]?.let { records[index] = f(it) } }

    private fun update(index: Int, f: (PhotoShotUi) -> PhotoShotUi) {
        val i = shots.indexOfFirst { it.index == index }
        if (i >= 0) shots[i] = f(shots[i])
    }

    // ------------------------------------------------------------------ the photo and its markers
    /** What the camera thread found with the photo (it decides on the focus sweep): handed to [onShot]. */
    private class Seen(val timeMs: Long, val luma: ByteArray, val w: Int, val h: Int, val markers: List<MarkerDetection>)
    @Volatile private var seen: Seen? = null

    /**
     * Asked by the camera with the photo, before its focus sweep (on the camera's thread, ~0,1–0,2 s): the markers in
     * the full picture. A sheet big enough to give the distance makes the sweep (up to 6 s of holding still) unneeded.
     */
    fun wantsSweep(s: PhotoCamera.Shot): Boolean {
        val rot = ((s.rotation % 360) + 360) % 360
        val uw = if (rot == 90 || rot == 270) s.sh else s.sw; val uh = if (rot == 90 || rot == 270) s.sw else s.sh
        val luma = PhotoFiles.uprightLuma(s.nv21, s.sw, s.sh, s.rotation)
        val found = runCatching { Aruco.detect(Luma(uw, uh, luma), MarkerSheet.IDS) }.getOrDefault(emptyList())
        seen = Seen(s.timeMs, luma, uw, uh, found)
        val enough = MarkerScale.MIN_SIDE_PX * 1.3 * uw / 480.0
        return found.none { it.sidePx >= enough && settings.markerSideM(it.id) != null }
    }

    /** The marker sheets of [found] as the engine reads them, in the 480-wide picture (sides as set in Settings). */
    private fun observations(found: List<MarkerDetection>, s: Float): List<MarkerObservation> =
        found.mapNotNull { d -> settings.markerSideM(d.id)?.let { MarkerObservation.of(d, it, s) } }

    /** A still from the camera: kept, shown, and read by both models in the background. */
    fun onShot(s: PhotoCamera.Shot) {
        val d = dir ?: return
        val index = next++
        val pre = seen?.takeIf { it.timeMs == s.timeMs }
        seen = null
        model.launchSafe {
            val rot = ((s.rotation % 360) + 360) % 360
            val uw = if (rot == 90 || rot == 270) s.sh else s.sw; val uh = if (rot == 90 || rot == 270) s.sw else s.sh
            val ow = 480; val oh = (480f * uh / uw).roundToInt()
            val (small, pic) = withContext(Dispatchers.Default) {
                val a = PhotoFiles.uprightArgb(s.nv21, s.sw, s.sh, s.rotation, ow, oh)
                a to PhotoFiles.bitmap(a, ow, oh)
            }
            val luma = pre?.luma ?: withContext(Dispatchers.Default) { PhotoFiles.uprightLuma(s.nv21, s.sw, s.sh, s.rotation) }
            val markers = pre?.markers ?: withContext(Dispatchers.Default) {
                runCatching { Aruco.detect(Luma(uw, uh, luma), MarkerSheet.IDS) }.getOrDefault(emptyList())
            }
            val kSmall = s.k.scaled(ow, oh)
            val up = Intrinsics.upFromAccel(s.accel[0], s.accel[1], s.accel[2])
            val down = PhotoCamera.downDeg(s.accel)
            shots.add(PhotoShotUi(index, pic, kSmall, up, down, s.still, stage = "Membaca foto…", focus = s.focus, luma = luma, lumaW = uw, lumaH = uh,
                sweep = s.sweep, markers = markers))
            current = index; capturing = false
            records[index] = ShotRecord(index, s.timeMs, listOf(s.sw, s.sh), s.rotation, s.k, kSmall, s.accel.toList(), s.accelSpread, s.still, down,
                focus = s.focus, app = "UkurAja ${Version.NAME}",
                sweepDiopters = s.sweep?.frames?.map { it.diopters }, sweepSize = s.sweep?.let { listOf(it.w / 2, it.h / 2) },
                markers = observations(markers, 1f))
            s.sweep?.let { sw -> launch(Dispatchers.IO) { runCatching { PhotoFiles.saveSweep(sw, PhotoFiles.sweep(d, index)) } } }
            val depthDone = CompletableDeferred<Pair<DepthMap, Long>?>()
            depths[index] = depthDone
            // the full photo is the record's evidence; written while the models work
            launch(Dispatchers.IO) {
                runCatching { PhotoFiles.saveJpeg(PhotoFiles.bitmap(PhotoFiles.uprightArgb(s.nv21, s.sw, s.sh, s.rotation, uw, uh), uw, uh), PhotoFiles.photo(d, index)) }
                writeRecord(index)
            }
            val sam = model.samNow()
            if (sam == null) { update(index) { it.copy(stage = null, error = "Model pemotong paket tidak bisa dimuat") }; depthDone.complete(null); return@launchSafe }
            val t0 = System.nanoTime()
            val e = runCatching { inference.withLock { withContext(Dispatchers.Default) { sam.embed(small, ow, oh) } } }.getOrNull()
            if (e == null) { update(index) { it.copy(stage = null, error = "Foto tidak bisa dibaca: ulangi foto") }; depthDone.complete(null); return@launchSafe }
            embeddings[index] = e
            rec(index) { it.copy(samMs = (System.nanoTime() - t0) / 1_000_000) }
            update(index) { it.copy(ready = true, stage = if (it.tap == null && it.box == null) null else it.stage) }
            pendingPick.remove(index)?.let { p -> pick(index, p, record = false) }
            val dm = depthNow()
            val t1 = System.nanoTime()
            val depth = dm?.let { m -> runCatching { inference.withLock { withContext(Dispatchers.Default) { m.run(small, ow, oh) } } }.getOrNull() }
            depthDone.complete(depth?.let { it to (System.nanoTime() - t1) / 1_000_000 })
            if (depth != null) launch(Dispatchers.IO) { runCatching { PhotoFiles.saveDepth(depth, PhotoFiles.depth(d, index)) } }
            else update(index) { it.copy(error = it.error ?: "Model jarak tidak bisa dijalankan di HP ini") }
        }
    }

    /** The parcel picked on photo [index]: [tap] (x, y) or [box] (x0, y0, x1, y1) in picture pixels. */
    fun pick(index: Int, tap: List<Float>?, box: List<Float>?) = pick(index, Prompt(tap, box))

    override fun pick(index: Int, p: Prompt) = pick(index, p, record = true)

    override fun canUndo(index: Int) = history[index]?.isNotEmpty() == true

    /** Back to the selection before the last change (Urungkan). */
    override fun undo(index: Int) {
        val prev = history[index]?.removeLastOrNull() ?: return
        pick(index, prev, record = false)
    }

    private fun promptOf(s: PhotoShotUi) = Prompt(s.tap, s.box, s.extra)

    /** The cut-out for a selection: a lone tap firmed up by its own box (tapRefined), a lone box, or all of it together. */
    private fun cut(sam: id.ukurpaket.app.measure.Segmenter, e: Embedding, p: Prompt): Mask? = runCatching {
        val m = when {
            p.extra.isEmpty() && p.box == null -> sam.tapRefined(e, p.tap!![0], p.tap[1]).maxBy { it.score }
            p.extra.isEmpty() && p.tap == null -> sam.box(e, p.box!![0], p.box[1], p.box[2], p.box[3])
            else -> sam.prompt(e, listOfNotNull(p.tap?.let { id.ukurpaket.app.measure.PromptPoint(it[0], it[1], true) }) +
                p.extra.map { id.ukurpaket.app.measure.PromptPoint(it.x, it.y, it.positive) }, p.box?.toFloatArray()).first()
        }
        m.largestPart()
    }.getOrNull()

    /**
     * The selection [p] on photo [index]: cut out, then measured. [record]: the selection before is kept for Urungkan.
     * The newest selection always wins: one still running when the courier changes it is dropped when it finishes.
     */
    fun pick(index: Int, p: Prompt, record: Boolean) {
        val shot = shots.firstOrNull { it.index == index } ?: return
        val e = embeddings[index]
        val gen = picks.merge(index, 1, Int::plus)!!
        fun newest() = picks[index] == gen && shots.any { it.index == index }
        if (record) {
            val before = promptOf(shot)
            if (before != p) history.getOrPut(index) { ArrayDeque() }.apply { addLast(before); while (size > UNDO_STEPS) removeFirst() }
        }
        previewNext.remove(index)
        if (p.empty) {                              // Hapus pilihan: the photo waits for a new tap or box
            pendingPick.remove(index)
            update(index) { it.copy(tap = null, box = null, extra = emptyList(), mask = null, tint = null, outline = null, result = null, error = null,
                stage = null, edge = false, draft = false) }
            rec(index) { it.copy(result = null, error = null) }
            return
        }
        update(index) { it.copy(tap = p.tap, box = p.box, extra = p.extra, result = null, error = null, stage = "Memotong paket…", draft = false) }
        if (e == null) { pendingPick[index] = p; return }
        model.launchSafe {
            val sam = model.samNow() ?: return@launchSafe
            val m = withContext(Dispatchers.Default) { cut(sam, e, p) }
            if (!newest()) return@launchSafe
            if (m == null || m.area < 30) {
                update(index) { it.copy(stage = null, mask = null, tint = null, outline = null, error = "Paket tidak terpotong: ketuk tepat di paketnya, atau pakai Kotak") }
                return@launchSafe
            }
            val tint = withContext(Dispatchers.Default) { tint(m) }
            if (!newest()) return@launchSafe
            val outline = m.outline().flatMap { listOf(it.a / m.w, it.b / m.h) }
            update(index) { it.copy(mask = m, tint = tint, outline = outline, stage = "Mengukur…", edge = touchesEdge(m)) }
            rec(index) { it.copy(pickMode = when { p.box != null -> "box"; p.extra.isNotEmpty() -> "points"; else -> "tap" }, tap = p.tap, box = p.box, maskScore = m.score) }
            dir?.let { d -> launch(Dispatchers.IO) { runCatching { PhotoFiles.saveMask(m, PhotoFiles.mask(d, index)) } } }
            val dep = depths[index]?.await()
            if (!newest()) return@launchSafe
            if (dep == null) { update(index) { it.copy(stage = null, error = "Jarak tidak terbaca: ulangi foto") }; return@launchSafe }
            rec(index) { it.copy(depthMs = dep.second, depthSize = listOf(dep.first.w, dep.first.h)) }
            val obs = if (shot.lumaW > 0) observations(shot.markers, shot.k.w.toFloat() / shot.lumaW) else emptyList()
            val r = withContext(Dispatchers.Default) {
                val sharp = shot.luma?.let { Sharpness.atOutline(it, shot.lumaW, shot.lumaH, m) }
                rec(index) { it.copy(sharpness = sharp) }
                runCatching { PhotoMeasure.measure(m, shot.k, shot.up, dep.first, scale.toFloat(), calibrated, standing, shot.focus, focusCal(shot.focus), sharp, shot.sweep, obs) }
            }
            if (!newest()) return@launchSafe
            r.onSuccess { res -> update(index) { it.copy(stage = null, result = res) }; rec(index) { it.copy(result = res, error = null) }; learn(index, res) }
                .onFailure { t ->
                    val msg = (t as? PhotoFailed)?.message ?: "Gagal mengukur: ${t.message ?: t.javaClass.simpleName}"
                    update(index) { it.copy(stage = null, error = msg) }; rec(index) { it.copy(result = null, error = msg) }
                }
            writeRecord(index)
        }
    }

    /**
     * The box being moved on photo [index]: the cut-out follows (the decoder only, a few tens of ms), not measured.
     * One preview at a time per photo; while one runs only the newest box waits, older ones are dropped, so the
     * cut-out keeps up with the finger instead of falling behind it.
     */
    override fun preview(index: Int, p: Prompt) {
        val e = embeddings[index] ?: return
        if (p.empty) return
        previewNext[index] = p
        if (!previewing.add(index)) return
        val gen = picks[index] ?: 0
        model.launchSafe {
            try {
                val sam = model.samNow() ?: return@launchSafe
                while (true) {
                    val q = previewNext.remove(index) ?: break
                    val m = withContext(Dispatchers.Default) { cut(sam, e, q) } ?: continue
                    val tint = withContext(Dispatchers.Default) { tint(m) }
                    // a selection made meanwhile (the finger lifted) wins over a preview
                    if ((picks[index] ?: 0) != gen) break
                    update(index) { it.copy(box = q.box, tap = q.tap, extra = q.extra, mask = m, tint = tint, outline = m.outline().flatMap { o -> listOf(o.a / m.w, o.b / m.h) },
                        draft = true, edge = touchesEdge(m), error = null) }
                }
            } finally { previewing.remove(index) }
        }
    }

    /** For tests: a photo already read by MobileSAM (and the depth model), as onShot leaves it. */
    internal fun seed(shot: PhotoShotUi, e: Embedding, depth: DepthMap?) {
        shots.add(shot.copy(ready = true, stage = null)); embeddings[shot.index] = e
        depths[shot.index] = CompletableDeferred(depth?.let { it to 0L })
        next = maxOf(next, shot.index + 1)
    }

    /**
     * A photo whose scale a marker gave also teaches the phone (Settings → learnFromMarker): the depth model's factor,
     * the courier's standing height and the focus factor, so photos without a marker get better too. Once per photo,
     * and only when the depth model saw enough floor to have said something.
     */
    internal fun learn(index: Int, r: PhotoResult) {
        if (!settings.learnFromMarker || !r.markerUsed() || r.floorInliers < 300 || r.aiCameraM <= 0 || r.scale <= 0) return
        if (!learned.add(index)) return
        val sample = CalSample.fromMarker(r.aiCameraM / r.scale, r.markerCameraM, listOfNotNull(Calibration.focusFactorAt(r, r.markerCameraM)))
        model.store.update { st ->
            val (mk, other) = st.photoCal.partition { it.source == "marker" }
            st.copy(photoCal = other + (mk + sample).takeLast(Settings.MAX_MARKER_SAMPLES))
        }
    }

    /** Drops photo [index] (a bad one); the others stay. */
    fun remove(index: Int) {
        shots.removeAll { it.index == index }
        embeddings.remove(index); depths.remove(index); records.remove(index); pendingPick.remove(index); picks.remove(index)
        history.remove(index); previewNext.remove(index)
        dir?.let { d -> listOf(PhotoFiles.photo(d, index), PhotoFiles.mask(d, index), PhotoFiles.depth(d, index), PhotoFiles.record(d, index), PhotoFiles.sweep(d, index)).forEach { it.delete() } }
        current = shots.lastOrNull()?.index
    }

    private fun writeRecord(index: Int) {
        val d = dir ?: return
        val r = records[index] ?: return
        runCatching { PhotoFiles.record(d, index).writeText(PhotoFiles.json.encodeToString(ShotRecord.serializer(), r)) }
    }

    /** The first photo of this parcel (for a record without a size). */
    fun anyPhoto(): String? = dir?.let { d -> shots.firstOrNull()?.let { PhotoFiles.photo(d, it.index).takeIf { f -> f.exists() }?.path } }

    /** In plain words, where a result's scale came from. */
    fun scaleSource(r: PhotoResult): String = when {
        r.markerUsed() -> "Marker " + (MarkerSheet.of(r.markerId)?.label ?: "")
        calibrated -> "AI + skala dari ${samples.size} foto marker"
        else -> "AI (tanpa marker)"
    }.trim()

    /** The combined size for the parcel being measured, with the evidence photo; on to the weight screen. */
    fun use() {
        if (saving) return
        val r = combined ?: return
        val d = dir ?: return
        val used = counted
        val best = used.maxByOrNull { it.result!!.confidence } ?: return
        val res = best.result!!
        saving = true
        model.launchSafe {
          try {
            val ev = withContext(Dispatchers.IO) {
                runCatching {
                    val full = BitmapFactory.decodeFile(PhotoFiles.photo(d, best.index).path) ?: best.picture
                    val mk = if (res.markerUsed()) best.markers.indices.maxByOrNull { best.markers[it].sidePx } else null
                    val label = mk?.let { i -> val id = best.markers[i].id; "Marker ${MarkerSheet.of(id)?.label} · ${((settings.markerSideM(id) ?: 0.0) * 100).let { v -> if (v % 1.0 == 0.0) v.toInt().toString() else "%.1f".format(v) }} cm" }
                    PhotoFiles.evidence(full, res.corners, best.outline, PhotoFiles.evidence(d), mk?.let { best.markerFractions[it] }, label)
                    PhotoFiles.evidence(d).path
                }.getOrNull()
            }
            model.onMeasured(PhotoOutcome(r.lengthCm, r.widthCm, r.heightCm, r.confidence, if (r.ok) Status.OK else Status.CHECK, ev, d.path,
                scaleSource(r), r.cameraHeightM, used.size))
          } finally { saving = false }
        }
    }

    companion object {
        /** Selections kept for Urungkan, per photo. */
        const val UNDO_STEPS = 20

        /**
         * The cut-out reaches the photo's edge (2 px band on more than a sliver of it): the parcel is probably cut by the
         * picture, and its size would come out too small.
         */
        fun touchesEdge(m: Mask, band: Int = 2): Boolean {
            var n = 0
            for (x in 0 until m.w) for (y in 0 until band) { if (m.bits[y * m.w + x]) n++; if (m.bits[(m.h - 1 - y) * m.w + x]) n++ }
            for (y in 0 until m.h) for (x in 0 until band) { if (m.bits[y * m.w + x]) n++; if (m.bits[y * m.w + m.w - 1 - x]) n++ }
            return n > 2 * band * 8
        }

        /** The cut-out as a translucent magenta layer over the photo. */
        fun tint(m: Mask): Bitmap {
            val px = IntArray(m.w * m.h) { if (m.bits[it]) 0x66ED0677 else 0 }
            return Bitmap.createBitmap(px, m.w, m.h, Bitmap.Config.ARGB_8888)
        }
    }
}
