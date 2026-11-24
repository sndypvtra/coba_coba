package id.ukuraja.app

import com.google.mlkit.vision.barcode.common.Barcode
import id.ukuraja.app.data.ResiRule
import id.ukuraja.app.data.Settings
import id.ukuraja.app.scan.Hint
import id.ukuraja.app.scan.ResiReader
import id.ukuraja.app.scan.Seen
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

/**
 * How the scanner turns barcodes seen frame by frame into one tracking number. The labels are the kind met in the field
 * trial: the resi (14 digits) next to a marketplace order number or an 18-digit order id; there, half of the numbers
 * saved were not the resi. (The numbers here are made up, in the same formats.)
 */
class ResiReaderTest {
    private val rule = ResiRule.of(Settings())!!          // the default: 14 digits

    /** A barcode centred at ([cx], [cy]) of the frame, 0.5 wide and 0.08 tall. */
    private fun code(raw: String, cx: Float = 0.5f, cy: Float = 0.5f, format: Int = Barcode.FORMAT_CODE_128) =
        Seen(raw, format, cx - 0.25f, cy - 0.04f, cx + 0.25f, cy + 0.04f)

    @Test fun theResiIsTakenEvenWhenTheOrderNumberIsInTheMiddle() {
        val r = ResiReader(rule = rule)
        // the order number sits in the window, the resi above it: the resi is the one that fits
        val s = r.offer(listOf(code("261124QWERTYU1", cy = 0.5f), code("11009876543210", cy = 0.25f)), 0)
        assertEquals("11009876543210", s.resi)
        assertEquals(Hint.DONE, s.hint)
        assertEquals("11009876543210", s.target!!.raw)
    }

    @Test fun onlyAnOrderNumberIsNeverTakenTheCourierIsAskedInstead() {
        val r = ResiReader(rule = rule)
        val first = r.offer(listOf(code("587200000012345678")), 0)
        assertNull(first.resi); assertEquals(Hint.HOLD, first.hint)
        // still none that fits after a moment: say so, and offer what was read with the reason
        val later = r.offer(listOf(code("587200000012345678")), 1300)
        assertNull(later.resi); assertEquals(Hint.NOT_RESI, later.hint)
        assertEquals(1, later.choices.size)
        assertFalse(later.choices[0].fits)
        assertEquals("18 karakter, resi 14 karakter", later.choices[0].why)
    }

    @Test fun twoNumbersThatFitAreAChoice() {
        val r = ResiReader(rule = rule)
        val s = r.offer(listOf(code("11009876543210", cy = 0.45f), code("51001234567890", cy = 0.6f), code("261124QWERTYU1", cy = 0.2f)), 0)
        assertNull(s.resi); assertEquals(Hint.CHOOSE, s.hint)
        assertEquals(listOf(true, true, false), s.choices.map { it.fits })      // the ones that fit first
        assertEquals(3, s.choices.size)
    }

    @Test fun barcodesSeenAMomentAgoStillCountForTheChoice() {
        val r = ResiReader(rule = rule)
        r.offer(listOf(code("11009876543210", cy = 0.45f)), 0).let { assertEquals("11009876543210", it.resi) }
        // a second resi-like code half a second later, while the first was just out of view: both known, so a choice
        val r2 = ResiReader(rule = rule)
        r2.offer(listOf(code("261124QWERTYU1")), 0)
        r2.offer(listOf(code("11009876543210"), code("51002468013579", cy = 0.7f)), 500).let { assertEquals(Hint.CHOOSE, it.hint) }
        // after two seconds a code no longer seen is forgotten
        val r3 = ResiReader(rule = rule)
        r3.offer(listOf(code("51002468013579")), 0)
        assertEquals("11009876543210", r3.offer(listOf(code("11009876543210")), 2600).resi)
    }

    @Test fun withoutAFormatTheWindowDecidesAfterAMoment() {
        val r = ResiReader()
        // in the window, read: a short moment for the label's other codes to show
        assertEquals(Hint.HOLD, r.offer(listOf(code("TSA-80745081104")), 0).hint)
        assertEquals("TSA-80745081104", r.offer(listOf(code("TSA-80745081104")), 450).resi)
        // outside the window: move
        assertEquals(Hint.MOVE_INTO_WINDOW, ResiReader().offer(listOf(code("TSA-80745081104", cy = 0.15f)), 0).hint)
        assertEquals(Hint.AIM, ResiReader().offer(emptyList(), 0).hint)
        // two in the window: a choice, never a guess
        assertEquals(Hint.CHOOSE, ResiReader().offer(listOf(code("ORD-99120034", cy = 0.45f), code("TSA-80745081104", cy = 0.55f)), 0).hint)
    }

    @Test fun codesWithoutACheckCharacterMustReadTheSameTwice() {
        val itf = ResiRule(10..10, emptyList(), true)
        val r = ResiReader(rule = itf)
        // ITF: a partial read decodes as a shorter valid code; Codabar and Code 39 likewise have no check digit
        val first = r.offer(listOf(code("8074508110", format = Barcode.FORMAT_ITF)), 0)
        assertNull(first.resi)
        assertEquals("8074508110", r.offer(listOf(code("8074508110", format = Barcode.FORMAT_ITF)), 100).resi)
        // the same value too far apart in time is not a confirmation
        val slow = ResiReader(confirmMs = 1500, rule = ResiRule(9..9, emptyList(), false))
        assertNull(slow.offer(listOf(code("A1234567B", format = Barcode.FORMAT_CODABAR)), 0).resi)
        assertNull(slow.offer(listOf(code("A1234567B", format = Barcode.FORMAT_CODABAR)), 1900).resi)
        assertEquals("A1234567B", slow.offer(listOf(code("A1234567B", format = Barcode.FORMAT_CODABAR)), 2500).resi)
    }

    @Test fun theTextIsCleaned() {
        // Code 128 FNC1 arrives as a group separator; spaces at the ends
        assertEquals("TSA80745081104", ResiReader.clean("\u001DTSA80745081104 "))
        assertNull(ResiReader.clean("https://anteraja.id/track/TSA80745081104"))
        assertNull(ResiReader.clean("12\n34567"))
        assertNull(ResiReader.clean("123"))
        assertNull(ResiReader.clean(null))
        assertEquals("11009876543210", ResiReader(rule = rule).offer(listOf(code("  \u001D11009876543210")), 0).resi)
    }

    @Test fun theFormatRule() {
        assertTrue(rule.matches("11009876543210"))
        assertEquals("ada huruf/simbol, resi hanya angka", rule.why("261124QWERTY31"))
        assertEquals("12 karakter, resi 14 karakter", rule.why("050100000001"))
        val withPrefix = ResiRule.of(Settings(resiLength = "12-16", resiPrefix = "11, 51"))!!
        assertTrue(withPrefix.matches("51001234567890"))
        assertEquals("awalan 50, resi diawali 11/51", withPrefix.why("503400000002"))
        assertEquals("12–16 karakter · hanya angka · awalan 11/51", withPrefix.describe())
        assertNull(ResiRule.of(Settings(resiCheck = false)))
        assertEquals(12..16, ResiRule.parseLength(" 12 – 16 "))
        assertNull(ResiRule.parseLength("abc")); assertFalse(ResiRule.validLength("16-12")); assertTrue(ResiRule.validLength(""))
        assertEquals(listOf("11", "51"), ResiRule.parsePrefixes("11, 51 ,11"))
    }

    @Test fun onlyLinearFormatsAreAsked() {
        val f = ResiReader.FORMATS.toSet()
        assertTrue(Barcode.FORMAT_CODE_128 in f && Barcode.FORMAT_EAN_13 in f && Barcode.FORMAT_ITF in f)
        listOf(Barcode.FORMAT_QR_CODE, Barcode.FORMAT_DATA_MATRIX, Barcode.FORMAT_PDF417, Barcode.FORMAT_AZTEC).forEach { assertFalse(it in f) }
        assertTrue(ResiReader.CHECKED.all { it in f })
    }
}
