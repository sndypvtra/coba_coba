package id.ukuraja.app.ui

import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.ScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.ui.draw.drawWithContent
import androidx.compose.ui.geometry.CornerRadius
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.text.rememberTextMeasurer
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ColumnScope
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.RowScope
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.Text
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.staticCompositionLocalOf
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.Font
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.TextUnit
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import id.ukuraja.app.R

/** True in screenshot tests: endless animations are drawn still so the renderer can settle. */
val LocalStill = staticCompositionLocalOf { false }

object C {
    val ink = Color(0xFF0F172A)
    val t2 = Color(0xFF475569)
    val t3 = Color(0xFF94A3B8)
    val line = Color(0xFFE2E8F0)
    val bg = Color(0xFFF3F5F8)
    val card = Color.White
    // AnterAja brand: magenta #ED0677 (anteraja.id buttons and logo), yellow #FFCB08 (logo)
    val brand = Color(0xFFED0677)
    val brandL = Color(0xFFFDE8F2)
    val brandD = Color(0xFFB0005A)
    val yellow = Color(0xFFFFCB08)
    val yellowL = Color(0xFFFFF6D6)
    val onYellow = Color(0xFF3A2C00)
    val green = Color(0xFF16A34A)
    val greenL = Color(0xFFECFDF3)
    val live = Color(0xFF22C55E)
    // warnings stay orange, apart from the brand yellow
    val amber = Color(0xFFC2410C)
    val amberL = Color(0xFFFFF1E6)
    val warn = Color(0xFFF97316)
    val red = Color(0xFFDC2626)
    val redL = Color(0xFFFEF2F2)
    val glass = Color(0xA80F172A)
}

val Inter = FontFamily(
    Font(R.font.inter_regular, FontWeight.Normal),
    Font(R.font.inter_medium, FontWeight.Medium),
    Font(R.font.inter_semibold, FontWeight.SemiBold),
    Font(R.font.inter_bold, FontWeight.Bold),
)
private val SymLine = FontFamily(Font(R.font.msym_line))
private val SymFill = FontFamily(Font(R.font.msym_fill))

@Composable
fun UkurAjaTheme(content: @Composable () -> Unit) {
    MaterialTheme(
        colorScheme = lightColorScheme(
            primary = C.brand, onPrimary = Color.White, secondary = C.yellow, onSecondary = C.onYellow,
            background = C.bg, surface = C.card, onSurface = C.ink, error = C.red,
            // dialogs, menus and switches: neutral surfaces, not Material's default lilac
            surfaceContainerLowest = Color.White, surfaceContainerLow = Color.White, surfaceContainer = Color.White,
            surfaceContainerHigh = Color.White, surfaceContainerHighest = Color(0xFFE9EDF2), surfaceVariant = Color(0xFFE9EDF2),
            outline = Color(0xFF94A3B8), outlineVariant = C.line,
        ),
        typography = MaterialTheme.typography.let { t ->
            t.copy(
                bodyLarge = t.bodyLarge.copy(fontFamily = Inter),
                bodyMedium = t.bodyMedium.copy(fontFamily = Inter),
                labelLarge = t.labelLarge.copy(fontFamily = Inter),
                titleLarge = t.titleLarge.copy(fontFamily = Inter),
            )
        },
        content = content,
    )
}

/** Material Symbols icon by name (ligature), from the bundled subset. */
@Composable
fun Sym(name: String, size: Dp = 20.dp, color: Color = Color.Unspecified, filled: Boolean = false, modifier: Modifier = Modifier) {
    Text(name, modifier = modifier, color = color,
        style = TextStyle(fontFamily = if (filled) SymFill else SymLine, fontSize = (size.value).sp, lineHeight = (size.value).sp,
            fontFeatureSettings = "liga"))
}

/** Text in Inter. A text held to a few lines ends with "…" where it is cut, never mid-letter. */
@Composable
fun T(text: String, size: TextUnit = 14.sp, weight: FontWeight = FontWeight.Normal, color: Color = C.ink, modifier: Modifier = Modifier,
      lineHeight: TextUnit = TextUnit.Unspecified, maxLines: Int = Int.MAX_VALUE) {
    Text(text, modifier = modifier, color = color, maxLines = maxLines, overflow = if (maxLines == Int.MAX_VALUE) TextOverflow.Clip else TextOverflow.Ellipsis,
        style = TextStyle(fontFamily = Inter, fontSize = size, fontWeight = weight, lineHeight = lineHeight))
}

/**
 * One line of text as big as fits: [size] where there is room, smaller down to [min] on a narrow phone or with a big
 * system font (a size like 40,1 × 30,0 × 20,0 cm must not break over two lines), then cut with "…".
 */
@Composable
fun FitT(text: String, size: TextUnit, weight: FontWeight = FontWeight.Normal, color: Color = C.ink, modifier: Modifier = Modifier, min: TextUnit = 14.sp) {
    val tm = rememberTextMeasurer()
    BoxWithConstraints(modifier) {
        val w = constraints.maxWidth
        var s = size.value
        while (s > min.value && tm.measure(text, TextStyle(fontFamily = Inter, fontSize = s.sp, fontWeight = weight), maxLines = 1).size.width > w) s -= 1f
        T(text, s.sp, weight, color, maxLines = 1)
    }
}

/**
 * A button's icon and text on one line. Where they do not fit (a narrow phone, a big system font), the icon goes first,
 * then the short text is used, and only then is the text cut with "…".
 */
@Composable
private fun ButtonLabel(text: String, short: String?, icon: String?, color: Color, size: TextUnit = 16.sp) {
    val tm = rememberTextMeasurer()
    val style = TextStyle(fontFamily = Inter, fontSize = size, fontWeight = FontWeight.SemiBold)
    val iconW = with(LocalDensity.current) { 30.dp.roundToPx() }
    BoxWithConstraints(contentAlignment = Alignment.Center) {
        val max = constraints.maxWidth
        fun fits(s: String, withIcon: Boolean) = tm.measure(s, style, maxLines = 1).size.width + (if (withIcon && icon != null) iconW else 0) <= max
        val choices = listOfNotNull(text to true, text to false, short?.let { it to true }, short?.let { it to false })
        val (label, withIcon) = choices.firstOrNull { (s, i) -> fits(s, i) } ?: ((short ?: text) to false)
        Row(verticalAlignment = Alignment.CenterVertically) {
            if (withIcon && icon != null) { Sym(icon, 22.dp, color); Box(Modifier.size(8.dp)) }
            Text(label, color = color, maxLines = 1, overflow = TextOverflow.Ellipsis, style = style)
        }
    }
}

/** verticalScroll with its own state and the scroll hint: for the screens' panels between a top bar and fixed buttons. */
@Composable
fun Modifier.panelScroll(fade: Color = C.bg): Modifier {
    val s = androidx.compose.foundation.rememberScrollState()
    return this.scrollHint(s, fade).verticalScroll(s)
}

/**
 * The panel scrolls: a thin bar at the side shows where in it the courier is and how much more there is, and the last
 * line fades into [fade] while there is more below. Put it before verticalScroll(state).
 */
fun Modifier.scrollHint(state: ScrollState, fade: Color = C.bg): Modifier = drawWithContent {
    drawContent()
    val max = state.maxValue
    if (max <= 0 || max == Int.MAX_VALUE) return@drawWithContent
    val h = size.height
    if (state.value < max) {
        val f = 28.dp.toPx().coerceAtMost(h / 3)
        drawRect(Brush.verticalGradient(listOf(fade.copy(alpha = 0f), fade), startY = h - f, endY = h), Offset(0f, h - f), Size(size.width, f))
    }
    val bar = (h * h / (h + max)).coerceIn(28.dp.toPx(), h)
    val y = (h - bar) * state.value / max
    drawRoundRect(C.t3.copy(alpha = 0.7f), Offset(size.width - 4.dp.toPx(), y), Size(3.dp.toPx(), bar), CornerRadius(1.5.dp.toPx()))
}

@Composable
fun Card(modifier: Modifier = Modifier, highlight: Boolean = false, padding: Dp = 14.dp, onClick: (() -> Unit)? = null,
         content: @Composable ColumnScope.() -> Unit) {
    val shape = RoundedCornerShape(16.dp)
    Column(
        modifier
            .fillMaxWidth()
            .clip(shape)
            .background(C.card)
            .border(if (highlight) 1.5.dp else 1.dp, if (highlight) C.brand else C.line, shape)
            .let { if (onClick != null) it.clickable(onClick = onClick) else it }
            .padding(padding),
        content = content,
    )
}

enum class Tone { OK, WARN, BRAND, ACCENT, GREY, RED }

@Composable
fun Chip(text: String, tone: Tone, icon: String? = null, onClick: (() -> Unit)? = null) {
    val (bg, fg) = when (tone) {
        Tone.OK -> C.greenL to C.green
        Tone.WARN -> C.amberL to C.amber
        Tone.BRAND -> C.brandL to C.brandD
        Tone.ACCENT -> C.yellow to C.onYellow
        Tone.GREY -> Color(0xFFEEF1F5) to C.t2
        Tone.RED -> C.redL to C.red
    }
    Row(
        Modifier.clip(RoundedCornerShape(50)).background(bg)
            .let { if (onClick != null) it.clickable(onClick = onClick) else it }
            .padding(horizontal = 10.dp, vertical = 4.dp),
        verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(5.dp),
    ) {
        if (icon != null) Sym(icon, 16.dp, fg, filled = true)
        T(text, 12.sp, FontWeight.SemiBold, fg, maxLines = 1)
    }
}

@Composable
fun IconTile(icon: String, tint: Color = C.brand, bg: Color = C.brandL, size: Dp = 40.dp) {
    Box(Modifier.size(size).clip(RoundedCornerShape(12.dp)).background(bg), contentAlignment = Alignment.Center) {
        Sym(icon, (size.value * 0.55f).dp, tint, filled = true)
    }
}

@Composable
fun PrimaryButton(text: String, icon: String? = null, modifier: Modifier = Modifier, color: Color = C.brand,
                  enabled: Boolean = true, short: String? = null, onClick: () -> Unit) {
    Button(
        onClick = onClick, enabled = enabled, modifier = modifier.heightIn(min = 54.dp),
        shape = RoundedCornerShape(14.dp), contentPadding = PaddingValues(horizontal = 14.dp),
        colors = ButtonDefaults.buttonColors(containerColor = color, disabledContainerColor = Color(0xFFCBD5E1), disabledContentColor = Color.White),
    ) { ButtonLabel(text, short, icon, Color.White) }
}

@Composable
fun SecondaryButton(text: String, icon: String? = null, modifier: Modifier = Modifier, short: String? = null, onClick: () -> Unit) {
    OutlinedButton(
        onClick = onClick, modifier = modifier.heightIn(min = 54.dp), shape = RoundedCornerShape(14.dp),
        border = BorderStroke(1.5.dp, C.line), contentPadding = PaddingValues(horizontal = 14.dp),
        colors = ButtonDefaults.outlinedButtonColors(containerColor = Color.White),
    ) { ButtonLabel(text, short, icon, C.ink) }
}

/** A smaller outlined button (48 dp) for the second-rank actions. */
@Composable
fun SmallAction(text: String, icon: String, modifier: Modifier, short: String? = null, onClick: () -> Unit) {
    OutlinedButton(onClick = onClick, modifier = modifier.heightIn(min = 48.dp), shape = RoundedCornerShape(12.dp), border = BorderStroke(1.5.dp, C.line),
        contentPadding = PaddingValues(horizontal = 6.dp), colors = ButtonDefaults.outlinedButtonColors(containerColor = Color.White)) {
        ButtonLabel(text, short, icon, C.ink, 14.sp)
    }
}

/** An action as an icon over a short word, for a row of buttons on a narrow screen (Ulangi, Tambah next to the main button). */
@Composable
fun TileAction(text: String, icon: String, modifier: Modifier = Modifier, enabled: Boolean = true, onClick: () -> Unit) {
    Column(modifier.heightIn(min = 54.dp).clip(RoundedCornerShape(14.dp)).background(Color.White)
        .border(1.5.dp, C.line, RoundedCornerShape(14.dp)).clickable(enabled = enabled, onClick = onClick).padding(horizontal = 4.dp, vertical = 5.dp),
        horizontalAlignment = Alignment.CenterHorizontally, verticalArrangement = Arrangement.Center) {
        Sym(icon, 21.dp, if (enabled) C.ink else C.line)
        FitT(text, 11.5.sp, FontWeight.SemiBold, if (enabled) C.ink else C.line, min = 8.sp)
    }
}

@Composable
fun TopBar(title: String, subtitle: String? = null, onBack: (() -> Unit)? = null, action: @Composable RowScope.() -> Unit = {}) {
    Row(Modifier.fillMaxWidth().height(64.dp).padding(horizontal = 8.dp), verticalAlignment = Alignment.CenterVertically) {
        if (onBack != null) {
            Box(Modifier.size(44.dp).clip(CircleShape).clickable(onClick = onBack), contentAlignment = Alignment.Center) {
                Sym("arrow_back", 24.dp, C.ink)
            }
        } else Box(Modifier.size(8.dp))
        Column(Modifier.weight(1f).padding(start = 6.dp)) {
            T(title, 18.sp, FontWeight.SemiBold)
            if (subtitle != null) T(subtitle, 12.5.sp, color = C.t2, maxLines = 1)
        }
        action()
    }
}
