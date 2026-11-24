package id.ukuraja.app.data

import android.app.ActivityManager
import android.app.ApplicationExitInfo
import android.content.Context
import android.os.Build
import id.ukuraja.app.Version
import java.io.File
import java.io.PrintWriter
import java.io.StringWriter
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale

/**
 * Why the app stopped, kept on the phone so a field report can be answered with facts:
 * - every uncaught exception, written to `files/diag/crash_*.txt` before the process ends;
 * - Android's own record of how the process ended (Android 11+, ApplicationExitInfo): a crash, a native crash, "not
 *   responding", killed for memory, and so on; read at the next start, the abnormal ones logged in `files/diag/exits.txt`;
 * - moments the system asked the app to free memory.
 * Nothing leaves the phone unless the user shares it (Pengaturan → Diagnostik).
 */
object Diagnostics {
    data class Exit(val atMs: Long, val reason: String, val description: String?, val pssKb: Long, val rssKb: Long, val abnormal: Boolean)

    private val stamp = SimpleDateFormat("yyyy-MM-dd HH:mm:ss", Locale.US)

    fun dir(ctx: Context) = File(ctx.filesDir, "diag").apply { mkdirs() }

    /** Records uncaught exceptions (any thread), then lets the platform end the process as usual. */
    fun install(ctx: Context) {
        val app = ctx.applicationContext
        val previous = Thread.getDefaultUncaughtExceptionHandler()
        Thread.setDefaultUncaughtExceptionHandler { t, e ->
            runCatching { writeCrash(app, t.name, e) }
            previous?.uncaughtException(t, e)
        }
    }

    fun writeCrash(ctx: Context, thread: String, e: Throwable, fatal: Boolean = true) {
        val sw = StringWriter(); e.printStackTrace(PrintWriter(sw))
        val now = System.currentTimeMillis()
        val text = buildString {
            appendLine(if (fatal) "UkurAja crash" else "UkurAja error (caught, app kept running)")
            appendLine("time: ${stamp.format(Date(now))}")
            appendLine("app: ${Version.NAME} · device: ${Build.MANUFACTURER} ${Build.MODEL} · Android ${Build.VERSION.RELEASE} (API ${Build.VERSION.SDK_INT})")
            appendLine("thread: $thread")
            appendLine(memoryLine(ctx))
            appendLine()
            append(sw.toString())
        }
        val f = File(dir(ctx), "${if (fatal) "crash" else "error"}_${SimpleDateFormat("yyyyMMdd_HHmmss_SSS", Locale.US).format(Date(now))}.txt")
        f.writeText(text)
        prune(ctx)
    }

    fun log(ctx: Context, line: String) = runCatching {
        File(dir(ctx), "events.txt").appendText("${stamp.format(Date())}  $line\n")
        trim(File(dir(ctx), "events.txt"))
    }

    fun memoryLine(ctx: Context): String {
        val rt = Runtime.getRuntime()
        val am = ctx.getSystemService(ActivityManager::class.java)
        val mi = ActivityManager.MemoryInfo().also { am?.getMemoryInfo(it) }
        return "memory: java ${(rt.totalMemory() - rt.freeMemory()) / 1_048_576}/${rt.maxMemory() / 1_048_576} MB · " +
            "native ${android.os.Debug.getNativeHeapAllocatedSize() / 1_048_576} MB · device free ${mi.availMem / 1_048_576}/${mi.totalMem / 1_048_576} MB" +
            if (mi.lowMemory) " · LOW" else ""
    }

    /**
     * How the process ended the last times (newest first), from Android 11 on; empty before. Exits already seen are
     * remembered in `exits_seen` so each is reported once.
     */
    fun newExits(ctx: Context): List<Exit> {
        if (Build.VERSION.SDK_INT < 30) return emptyList()
        val am = ctx.getSystemService(ActivityManager::class.java) ?: return emptyList()
        val all = runCatching { am.getHistoricalProcessExitReasons(ctx.packageName, 0, 10) }.getOrDefault(emptyList())
        val seenFile = File(dir(ctx), "exits_seen")
        val seen = runCatching { seenFile.readText().trim().toLong() }.getOrDefault(0L)
        val fresh = all.filter { it.timestamp > seen }.map { x ->
            Exit(x.timestamp, reasonName(x.reason), x.description, x.pss, x.rss, abnormal(x.reason))
        }
        if (all.isNotEmpty()) runCatching { seenFile.writeText(all.maxOf { it.timestamp }.toString()) }
        fresh.filter { it.abnormal }.forEach { e ->
            runCatching {
                File(dir(ctx), "exits.txt").appendText("${stamp.format(Date(e.atMs))}  ${e.reason}  ${e.description ?: ""}  pss ${e.pssKb / 1024} MB  rss ${e.rssKb / 1024} MB\n")
            }
        }
        return fresh
    }

    /** The reasons that mean the app stopped without the user closing it. */
    fun abnormal(reason: Int): Boolean = reason in setOf(
        ApplicationExitInfo.REASON_CRASH, ApplicationExitInfo.REASON_CRASH_NATIVE, ApplicationExitInfo.REASON_ANR,
        ApplicationExitInfo.REASON_LOW_MEMORY, ApplicationExitInfo.REASON_EXCESSIVE_RESOURCE_USAGE,
        ApplicationExitInfo.REASON_INITIALIZATION_FAILURE, ApplicationExitInfo.REASON_SIGNALED,
    )

    fun reasonName(reason: Int): String = when (reason) {
        ApplicationExitInfo.REASON_CRASH -> "CRASH"
        ApplicationExitInfo.REASON_CRASH_NATIVE -> "CRASH_NATIVE"
        ApplicationExitInfo.REASON_ANR -> "ANR"
        ApplicationExitInfo.REASON_LOW_MEMORY -> "LOW_MEMORY"
        ApplicationExitInfo.REASON_EXCESSIVE_RESOURCE_USAGE -> "EXCESSIVE_RESOURCE_USAGE"
        ApplicationExitInfo.REASON_INITIALIZATION_FAILURE -> "INITIALIZATION_FAILURE"
        ApplicationExitInfo.REASON_SIGNALED -> "SIGNALED"
        ApplicationExitInfo.REASON_EXIT_SELF -> "EXIT_SELF"
        ApplicationExitInfo.REASON_USER_REQUESTED -> "USER_REQUESTED"
        ApplicationExitInfo.REASON_USER_STOPPED -> "USER_STOPPED"
        ApplicationExitInfo.REASON_PERMISSION_CHANGE -> "PERMISSION_CHANGE"
        ApplicationExitInfo.REASON_DEPENDENCY_DIED -> "DEPENDENCY_DIED"
        ApplicationExitInfo.REASON_OTHER -> "OTHER"
        else -> "UNKNOWN"
    }

    /** The reason in words for the courier. */
    fun plain(reason: String): String = when (reason) {
        "CRASH", "CRASH_NATIVE" -> "aplikasi mengalami error"
        "ANR" -> "aplikasi tidak merespons"
        "LOW_MEMORY" -> "memori HP penuh"
        "EXCESSIVE_RESOURCE_USAGE" -> "pemakaian daya/CPU berlebih"
        "INITIALIZATION_FAILURE" -> "gagal dibuka"
        "SIGNALED" -> "dihentikan sistem"
        else -> "alasan lain"
    }

    /** Everything in `files/diag` as one text, for sharing. */
    fun report(ctx: Context): String = buildString {
        appendLine("UkurAja ${Version.NAME} · ${Build.MANUFACTURER} ${Build.MODEL} · Android ${Build.VERSION.RELEASE}")
        appendLine(memoryLine(ctx))
        appendLine("storage free: ${ctx.filesDir.usableSpace / 1_048_576} MB")
        dir(ctx).listFiles()?.filter { it.isFile && it.name != "exits_seen" }?.sortedBy { it.name }?.forEach { f ->
            appendLine(); appendLine("===== ${f.name}"); append(runCatching { f.readText() }.getOrDefault(""))
        }
    }

    fun files(ctx: Context): List<File> = dir(ctx).listFiles()?.filter { it.isFile && it.name != "exits_seen" }.orEmpty()

    /** At most the 20 newest crash and error files. */
    private fun prune(ctx: Context) {
        dir(ctx).listFiles()?.filter { it.name.startsWith("crash_") || it.name.startsWith("error_") }?.sortedByDescending { it.name }?.drop(20)?.forEach { it.delete() }
    }

    /** A log file kept under 200 KB: the older half is dropped. */
    private fun trim(f: File) {
        if (f.length() < 200_000) return
        val lines = f.readLines(); f.writeText(lines.drop(lines.size / 2).joinToString("\n", postfix = "\n"))
    }
}
