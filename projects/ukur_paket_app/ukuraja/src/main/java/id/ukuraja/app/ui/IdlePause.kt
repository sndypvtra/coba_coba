package id.ukuraja.app.ui

import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.key
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableLongStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.input.pointer.PointerEventPass
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import kotlinx.coroutines.delay

/**
 * A camera screen that stops itself when left alone: after [timeoutMs] with no touch and no change of [activity], the
 * camera (and the AI reading its frames) is closed and a card asks for a tap to go on. Left open while the courier
 * walks to the next parcel, the camera kept the phone's CPU busy and warm for as long as it stayed on screen.
 */
@Composable
fun IdlePause(timeoutMs: Long, activity: Any?, message: String, onBack: () -> Unit, content: @Composable () -> Unit) {
    var session by remember { mutableIntStateOf(0) }
    var paused by remember { mutableStateOf(false) }
    var touchedAt by remember { mutableLongStateOf(System.currentTimeMillis()) }
    val still = LocalStill.current
    LaunchedEffect(session, activity, touchedAt, paused) {
        if (paused || still) return@LaunchedEffect
        delay(timeoutMs)
        paused = true
    }
    Box(Modifier.fillMaxSize().pointerInput(Unit) {
        // every touch counts as use; nothing is consumed, the screen below gets it as before
        awaitPointerEventScope { while (true) { awaitPointerEvent(PointerEventPass.Initial); touchedAt = System.currentTimeMillis() } }
    }) {
        if (!paused) key(session) { content() }
        else Column(Modifier.fillMaxSize().background(C.ink).clickable { paused = false; session++; touchedAt = System.currentTimeMillis() }.padding(32.dp),
            verticalArrangement = Arrangement.Center, horizontalAlignment = Alignment.CenterHorizontally) {
            Sym("photo_camera", 56.dp, androidx.compose.ui.graphics.Color.White)
            T("Kamera dijeda", 20.sp, FontWeight.Bold, androidx.compose.ui.graphics.Color.White, modifier = Modifier.padding(top = 12.dp))
            T(message, 14.sp, color = androidx.compose.ui.graphics.Color.White.copy(alpha = 0.8f), modifier = Modifier.padding(top = 6.dp))
            Box(Modifier.padding(top = 20.dp).fillMaxWidth()) { PrimaryButton("Lanjut", "photo_camera", Modifier.fillMaxWidth()) { paused = false; session++ } }
            Box(Modifier.padding(top = 10.dp).fillMaxWidth()) { SecondaryButton("Kembali", "arrow_back", Modifier.fillMaxWidth(), onClick = onBack) }
        }
    }
}
