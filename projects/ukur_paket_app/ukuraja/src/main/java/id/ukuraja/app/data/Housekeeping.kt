package id.ukuraja.app.data

import java.io.File

/**
 * Keeps the photo folders from filling the phone over weeks of use. Each parcel leaves a folder (photos, masks, depth
 * maps, focus sweeps); before, every one stayed forever, including the folders of measurements that were started and
 * then abandoned. A full disk ends with records that cannot be written.
 * - A folder no record points to, older than [ORPHAN_AGE_MS]: deleted (an abandoned measurement).
 * - A record's folder older than [RAW_AGE_MS]: its raw analysis files (depth maps, masks, focus sweeps) deleted; the
 *   photos, the evidence and the shot records stay.
 * The folder being measured now ([keep]) is never touched.
 */
object Housekeeping {
    const val ORPHAN_AGE_MS = 24L * 3600_000
    const val RAW_AGE_MS = 30L * 24 * 3600_000
    /** Below this much free space the app warns. */
    const val LOW_SPACE_MB = 500L

    data class Result(val removedFolders: Int, val strippedFolders: Int, val freedBytes: Long)

    private val RAW = Regex("""(depth_\d+\.u16|mask_\d+\.png|sweep_\d+\.u8)""")

    fun run(root: File, used: Set<String>, keep: File?, now: Long = System.currentTimeMillis()): Result {
        var removed = 0; var stripped = 0; var freed = 0L
        val keepPath = keep?.canonicalPath
        val usedCanon = used.mapNotNull { runCatching { File(it).canonicalPath }.getOrNull() }.toSet()
        for (d in root.listFiles()?.filter { it.isDirectory }.orEmpty()) {
            val path = d.canonicalPath
            if (path == keepPath) continue
            val age = now - newest(d)
            if (path !in usedCanon) {
                if (age > ORPHAN_AGE_MS) { freed += size(d); if (d.deleteRecursively()) removed++ }
            } else if (age > RAW_AGE_MS) {
                var any = false
                d.listFiles()?.filter { it.isFile && RAW.matches(it.name) }?.forEach { f -> val n = f.length(); if (f.delete()) { freed += n; any = true } }
                if (any) stripped++
            }
        }
        return Result(removed, stripped, freed)
    }

    /** The folders the records use: their session folders and the folders of their evidence photos. */
    fun used(ms: List<Measurement>): Set<String> = buildSet {
        for (m in ms) { m.session?.let { add(it) }; m.photo?.let { p -> File(p).parentFile?.path?.let { add(it) } } }
    }

    private fun newest(d: File): Long = maxOf(d.lastModified(), d.listFiles()?.maxOfOrNull { it.lastModified() } ?: 0L)
    private fun size(d: File): Long = d.walkTopDown().filter { it.isFile }.sumOf { it.length() }

    /** The warning to show when the phone is nearly full, or null. */
    fun spaceWarning(dir: File): String? {
        val free = dir.usableSpace / 1_048_576
        return if (free in 0 until LOW_SPACE_MB) "Penyimpanan HP hampir penuh (sisa $free MB). Ekspor data lalu hapus paket lama di Riwayat." else null
    }
}
