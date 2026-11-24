package id.ukuraja.app.data

/**
 * What a tracking number looks like (Pengaturan → Format nomor resi): its length, whether it is digits only, and its
 * possible first characters. A parcel label carries several barcodes (the resi, the marketplace's order number, a
 * sorting code); the scanner takes the one that fits, and asks when none or several do.
 */
data class ResiRule(val lengths: IntRange?, val prefixes: List<String>, val digitsOnly: Boolean) {
    fun matches(code: String): Boolean = why(code) == null

    /** Why [code] is not a resi, in the courier's words, or null when it is one. */
    fun why(code: String): String? {
        val c = code.trim()
        if (lengths != null && c.length !in lengths) return "${c.length} karakter, resi ${lengthText()}"
        if (digitsOnly && !c.all { it.isDigit() }) return "ada huruf/simbol, resi hanya angka"
        if (prefixes.isNotEmpty() && prefixes.none { c.startsWith(it, ignoreCase = true) }) return "awalan ${c.take(2)}, resi diawali ${prefixes.joinToString("/")}"
        return null
    }

    fun lengthText(): String = lengths?.let { if (it.first == it.last) "${it.first} karakter" else "${it.first}–${it.last} karakter" } ?: "panjang bebas"

    /** The rule in one line: "14 karakter · hanya angka · awalan 11/51". */
    fun describe(): String = listOfNotNull(lengthText(), if (digitsOnly) "hanya angka" else null,
        if (prefixes.isNotEmpty()) "awalan ${prefixes.joinToString("/")}" else null).joinToString(" · ")

    companion object {
        /** "14", "12-16" or "12–16"; blank = any; anything else = not valid (null, and [validLength] false). */
        fun parseLength(s: String): IntRange? {
            val t = s.trim().replace('–', '-').replace(" ", "")
            if (t.isEmpty()) return null
            val parts = t.split('-')
            val a = parts.getOrNull(0)?.toIntOrNull() ?: return null
            val b = if (parts.size == 2) parts[1].toIntOrNull() ?: return null else a
            if (parts.size > 2 || a < 4 || b < a || b > 40) return null
            return a..b
        }

        fun validLength(s: String) = s.isBlank() || parseLength(s) != null

        fun parsePrefixes(s: String): List<String> = s.split(',', ' ', ';', '/').map { it.trim().uppercase() }.filter { it.isNotEmpty() }.distinct()

        fun of(settings: Settings): ResiRule? =
            if (!settings.resiCheck) null else ResiRule(parseLength(settings.resiLength), parsePrefixes(settings.resiPrefix), settings.resiDigitsOnly)
    }
}
