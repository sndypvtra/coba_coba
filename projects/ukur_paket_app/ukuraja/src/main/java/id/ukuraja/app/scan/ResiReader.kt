package id.ukuraja.app.scan

import com.google.mlkit.vision.barcode.common.Barcode
import id.ukuraja.app.data.ResiRule
import id.ukurpaket.app.scan.HardwareScanner
import kotlin.math.hypot

/**
 * One barcode found in a camera frame: its text, its ML Kit format and its box, all as fractions (0..1) of the upright
 * frame, which is also the preview on screen.
 */
data class Seen(val raw: String, val format: Int, val left: Float, val top: Float, val right: Float, val bottom: Float) {
    val cx get() = (left + right) / 2
    val cy get() = (top + bottom) / 2
}

/** The scan window, as fractions of the upright frame. */
data class Window(val left: Float, val top: Float, val right: Float, val bottom: Float) {
    val cx get() = (left + right) / 2
    val cy get() = (top + bottom) / 2
    operator fun contains(s: Seen) = s.cx in left..right && s.cy in top..bottom

    companion object {
        /** A wide band across the middle of the 3:4 preview: a label's barcode is wider than tall. */
        val DEFAULT = Window(0.08f, 0.35f, 0.92f, 0.65f)

        /** All of the picture: the scanner reads only its strip (ScanCamera), so everything in it is in the window. */
        val ALL = Window(0f, 0f, 1f, 1f)
    }
}

/** A number the courier can choose when the label's barcodes leave it open. */
data class Choice(val value: String, val format: Int, val fits: Boolean, val why: String?)

/** What one frame told the scanner. */
data class ScanStep(
    /** The label's number, once it is read for certain: the scan is done. */
    val resi: String?,
    /** The barcode the scanner is reading (the resi, or inside the window nearest its middle), outlined on the preview. */
    val target: Seen?,
    /** The other barcodes in view, outlined thinner. */
    val others: List<Seen>,
    val hint: Hint,
    /** The numbers read so far, the resi-like first: offered when [hint] is CHOOSE or NOT_RESI. */
    val choices: List<Choice> = emptyList(),
)

enum class Hint { AIM, MOVE_INTO_WINDOW, HOLD, DONE, CHOOSE, NOT_RESI }

/**
 * Turns the barcodes found frame by frame into one tracking number, without taking the wrong one. A label carries the
 * resi next to the marketplace's order number and sorting codes; in the field trial half the numbers saved were not resi.
 * - Every barcode seen in the last moments is remembered (value, format, where), so all of the label's codes are known,
 *   not only the one nearest the middle.
 * - With a resi format ([rule]): exactly one code that fits is taken at once, wherever it is in the picture. Several
 *   that fit: the courier chooses. None that fits after [notResiMs]: the scanner says so and offers the codes read.
 * - Without a format: the code in the window is taken after [settleMs] (a moment for the label's other codes to show);
 *   two or more in the window: the courier chooses.
 * - Codes with a check character (Code 128, Code 93, EAN, UPC) count on the first read; codes without one (Code 39,
 *   Codabar, ITF), whose partial reads look valid, must read the same twice within [confirmMs].
 * - QR content and text too short for a number are never taken.
 */
class ResiReader(
    private val window: Window = Window.DEFAULT,
    private val confirmMs: Long = 1500,
    val rule: ResiRule? = null,
    private val settleMs: Long = 400,
    private val notResiMs: Long = 1200,
    private val forgetMs: Long = 2000,
) {
    private class Cand(val value: String, val format: Int, var box: Seen, var lastAt: Long, var reads: Int)
    private val cands = LinkedHashMap<String, Cand>()
    private var firstAt = -1L

    private fun sure(c: Cand) = c.format in CHECKED || c.reads >= 2

    fun offer(seen: List<Seen>, nowMs: Long): ScanStep {
        val usable = seen.mapNotNull { s -> clean(s.raw)?.let { s.copy(raw = it) } }
        for (s in usable) {
            val c = cands[s.raw]
            if (c == null) cands[s.raw] = Cand(s.raw, s.format, s, nowMs, 1)
            else { c.reads = if (nowMs - c.lastAt > confirmMs) 1 else c.reads + 1; c.lastAt = nowMs; c.box = s }
        }
        cands.values.removeAll { nowMs - it.lastAt > forgetMs }
        if (cands.isEmpty()) firstAt = -1L else if (firstAt < 0) firstAt = nowMs

        val inWindow = usable.filter { it in window }.sortedBy { hypot(it.cx - window.cx, (it.cy - window.cy) * 2) }
        val known = cands.values.filter(::sure)
        val choices = known.map { c -> Choice(c.value, c.format, rule?.matches(c.value) ?: true, rule?.why(c.value)) }
            .sortedWith(compareByDescending<Choice> { it.fits }.thenBy { ch -> cands[ch.value]?.box?.let { b -> if (b in window) 0 else 1 } ?: 2 })

        fun step(resi: String?, target: Seen?, hint: Hint) = ScanStep(resi, target, usable.filter { it.raw != target?.raw }, hint, choices)

        if (rule != null) {
            val fit = known.filter { rule.matches(it.value) }
            return when {
                fit.size == 1 -> step(fit[0].value, fit[0].box, Hint.DONE)
                fit.size > 1 -> step(null, null, Hint.CHOOSE)
                known.isNotEmpty() && nowMs - firstAt >= notResiMs -> step(null, inWindow.firstOrNull(), Hint.NOT_RESI)
                inWindow.isNotEmpty() -> step(null, inWindow.first(), Hint.HOLD)
                usable.isNotEmpty() -> step(null, null, Hint.MOVE_INTO_WINDOW)
                else -> step(null, null, Hint.AIM)
            }
        }
        val sureInWindow = inWindow.filter { s -> cands[s.raw]?.let(::sure) == true }.distinctBy { it.raw }
        return when {
            sureInWindow.size > 1 -> step(null, null, Hint.CHOOSE)
            inWindow.isEmpty() -> step(null, null, if (usable.isEmpty()) Hint.AIM else Hint.MOVE_INTO_WINDOW)
            sureInWindow.isEmpty() || nowMs - firstAt < settleMs -> step(null, inWindow.first(), Hint.HOLD)
            else -> step(sureInWindow[0].raw, sureInWindow[0], Hint.DONE)
        }
    }

    fun reset() { cands.clear(); firstAt = -1L }

    companion object {
        /** Linear formats only: the label's QR codes are never picked up. */
        val FORMATS = listOf(
            Barcode.FORMAT_CODE_128, Barcode.FORMAT_CODE_39, Barcode.FORMAT_CODE_93, Barcode.FORMAT_CODABAR,
            Barcode.FORMAT_EAN_13, Barcode.FORMAT_EAN_8, Barcode.FORMAT_ITF, Barcode.FORMAT_UPC_A, Barcode.FORMAT_UPC_E,
        )

        /** Formats whose check character makes a misread or a partial read fail to decode at all. */
        val CHECKED = setOf(Barcode.FORMAT_CODE_128, Barcode.FORMAT_CODE_93, Barcode.FORMAT_EAN_13, Barcode.FORMAT_EAN_8,
            Barcode.FORMAT_UPC_A, Barcode.FORMAT_UPC_E)

        fun formatName(f: Int): String = when (f) {
            Barcode.FORMAT_CODE_128 -> "Code 128"; Barcode.FORMAT_CODE_39 -> "Code 39"; Barcode.FORMAT_CODE_93 -> "Code 93"
            Barcode.FORMAT_CODABAR -> "Codabar"; Barcode.FORMAT_EAN_13 -> "EAN-13"; Barcode.FORMAT_EAN_8 -> "EAN-8"
            Barcode.FORMAT_ITF -> "ITF"; Barcode.FORMAT_UPC_A -> "UPC-A"; Barcode.FORMAT_UPC_E -> "UPC-E"; else -> "barcode"
        }

        /**
         * The text as a tracking number: control characters (Code 128's FNC1 arrives as a group separator) and spaces
         * at the ends removed; null for QR-like content or fewer than 4 characters.
         */
        fun clean(raw: String?): String? {
            if (raw == null || HardwareScanner.looksLikeQr(raw)) return null
            val s = raw.filter { it >= ' ' && it != '\u007F' }.trim()
            return s.takeIf { it.length >= 4 }
        }
    }
}
