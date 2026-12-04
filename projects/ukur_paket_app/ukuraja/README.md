# UkurAja: Android app (v1.0.0)

The field version of UkurPaket's photo mode. It has only what a courier or a counter needs:
- scan the label;
- measure the parcel from a photo;
- weigh it;
- save it with an evidence photo;
- export.

It runs **the same measuring engine** as UkurPaket (the shared `:core` module: MobileSAM-512, Depth Anything V2, box
fit, focus sweep). On top of that engine sits a **printed ArUco marker**. The marker gives the camera height,
which is the one number the photo mode had to guess. With a marker in the photo, the size is right without any
calibration.

Test APK: `../release/UkurAja-1.0.0.apk` (app id `id.ukuraja.app`, version 1.0.0 build 8, arm64-v8a + armeabi-v7a, minSdk 26). It is signed
with the debug key kept in the repo (`ukuraja/debug.keystore`), so every later build, from any machine, installs over it; use your own key
for Play. Builds 1–6 were signed with a debug key that is gone, so builds 7 and later do not install over them: export the data first
(Pengaturan → Ekspor), uninstall the old app once, then install. Marker sheets: `../marker/UkurAja_marker_A4.pdf` and
`UkurAja_marker_A3.pdf`; the app carries both and prints them through Android's print dialog.

| Beranda | Scan resi | Resi terbaca | Bukan format resi | Pilih nomor | Kamera: siap foto | Kamera: belum siap | Proses | Hasil dengan marker | Hasil tanpa marker |
|---|---|---|---|---|---|---|---|---|---|
| ![](docs/01_beranda.png) | ![](docs/01b_scan_resi.png) | ![](docs/01c_scan_resi_terbaca.png) | ![](docs/01d_scan_bukan_resi.png) | ![](docs/01f_scan_pilih_nomor.png) | ![](docs/03_kamera_marker_terbaca.png) | ![](docs/04_kamera_belum_siap.png) | ![](docs/05a_proses.png) | ![](docs/05_hasil_dengan_marker.png) | ![](docs/06_hasil_tanpa_marker.png) |

**Panduan ukur** (7 steps, from the label scan to the result, each with its own looping animation; swipe, tap a step number, or use Lanjut / Kembali):

| 1 Siapkan | 2 Scan | 3 Taruh | 3 Salah | 4 Posisi | 5 Foto | 6 Ketuk | 7 Hasil |
|---|---|---|---|---|---|---|---|
| ![](docs/02_panduan_ukur_1_siapkan.png) | ![](docs/02_panduan_ukur_2_scan.png) | ![](docs/02_panduan_ukur_3_taruh.png) | ![](docs/02_panduan_ukur_3_contoh_salah.png) | ![](docs/02_panduan_ukur_4_posisi.png) | ![](docs/02_panduan_ukur_5_foto.png) | ![](docs/02_panduan_ukur_6_ketuk.png) | ![](docs/02_panduan_ukur_7_hasil.png) |

The photo screens show the real engine's answer on a synthetic photo (`ScreenshotTest`). The scene is a
40 × 30 × 20 cm carton with the A4 sheet beside it, and the depth model's height is set 30 % off. With the marker
the result is 40,0 × 30,0 × 20,0 cm (Akurat, score 100). Without it the result is 43,0 × 32,2 × 21,5 cm (Perlu Dicek).

## What is in it

| Feature | How it works |
|---|---|
| **Scan Resi** | The app's own scanner (`ScanScreen`): the bundled ML Kit barcode model on a CameraX preview, so no Google Play services and no network. The camera shows only a **long narrow strip** (the width of the label, a quarter of the picture's height), and only that strip of each frame is given to ML Kit: the order number's barcode and the QR above or below it are neither shown nor read. A label carries several barcodes; the scanner keeps every one it saw in the last moments and takes the one that fits the **format nomor resi** (Pengaturan: length such as 14 or 12-16, digits only, optional first characters; default 14 digits). One that fits is taken at once. When several fit, the courier picks from a list. When none fits, the screen says so ("Barcode terbaca bukan format resi") and offers the codes read, each with the reason. With the format check off, the code in the strip is taken after a short moment, and two codes in the strip are a choice. Linear barcodes only (QR is never read). Codes without a check character (Code 39, Codabar, ITF) must read the same twice. The screen also has: a beep, a torch with a dark-picture hint, tap to focus, auto zoom up to 3×, **Ketik resi** (a number that does not fit is flagged, still allowed). The PDA's scan key works too; a number from it that does not fit is asked about ("Bukan format resi?") instead of being taken. A resi already measured opens its record. |
| **Ukur dengan foto** | Stand at a corner of the parcel, take the photo, tap the parcel, read the size. **Menandai** (the photo stays in place at the top, the page never scrolls under the finger; pinch to zoom up to 5×; **Perbesar** opens it over the whole screen): **Pilih** (tap the parcel), **Area** (a box that starts round what is already cut out, with a handle on each corner and side, moved whole from its middle; the cut-out follows the box while it moves, a loupe shows the corner under the finger, and the size is measured when the finger lifts), **Kecualikan** (tap what is not the parcel: floor, marker). **Urungkan** takes back the last change (20 steps), **Hapus** clears it. A cut-out that touches the photo's edge is flagged (the parcel is probably cut off). The newest change always wins, also while the previous one is still being measured. **Several photos** (**Tambah foto** from another corner): each photo has a card with its own size and status, a **Dihitung** tick, and a bin to delete it (with a question first). The size is the median of the ticked photos; **Pakai foto N saja** keeps only the photo whose size is right. **Ulangi foto** drops the photo shown and opens the camera. |
| **Panduan ukur** | Seven illustrated steps for field staff, each a short looping animation:<br>1. Print the sheet, with a ruler checking the black square (A4 / A3 switch, print or share the PDF).<br>2. Scan the resi: the scanner over a label, the scan line sweeping, the window turning green round the resi's barcode (not the order number's, not the QR), a beep, Terbaca. The points: 10–25 cm, check that Terbaca shows the resi and not the order number, the torch and Ketik resi, the PDA's scan key.<br>3. Place the sheet beside the parcel, with the 5 cm gap; a **Benar / Salah** switch cycles through four wrong ways: on the parcel, folded, parcel on a table with the sheet on the floor, covered.<br>4. Stand at the corner, phone at chest height tilting to 45°.<br>5. The camera's three checks turning green.<br>6. A tap on the parcel, its cut-out and the green box drawing itself.<br>7. What Akurat / Perlu Dicek / Ukur di Hub ask the courier to do, and at the end of the day: Pengaturan → Ekspor Excel, sent to the coordinator.<br>Opened from home (shown until gone through once), from Settings, from the scanner's **?** (at step 2) and from the camera's **?** (at step 5). The steps are typed (`GuideKind`), so the help buttons find their step by type, not by number. |
| **Kamera** | Below the picture, never over it, three checks turn green: **Sudut**, **HP diam** and **Marker A4/A3**, with the one thing to do next ("Miringkan HP ke bawah…", "Marker terlalu kecil: dekatkan HP atau pakai A3"…). When all three are green the panel turns green and the shutter breathes. Without a marker the button says **Ambil foto tanpa marker**. The sheet is outlined on the preview. With a sheet in the photo, the focus sweep (up to 6 s of holding still) is skipped. |
| **Proses** | Read photo, cut the parcel, compute the size: three numbered steps, done ones ticked, with a progress bar. The courier may tap the parcel while the photo is still being read. |
| **Hasil** | The result card says where the scale came from (**Skala: Marker A4**, with its precision) or **Skala: AI (tanpa marker)**, and what to do about a note. |
| **Belajar dari foto marker** | Every photo whose scale came from a marker also teaches the phone. It learns the depth model's factor, the courier's standing camera height and the focus factor (`CalSample.fromMarker`, the latest 20 kept). Photos *without* a marker get better too. There is no tape-measure calibration to do. |
| **Berat** | Berat aktual (typed, optional) against berat volumetrik (P × L × T ÷ 4.000 / 5.000 / 6.000); the larger is the **Berat Tagih**. |
| **Bukti** | Every record keeps an evidence photo. It shows the measured 3D box, the parcel's outline, and the marker outlined in yellow with its size (`docs/bukti_foto.jpg`). The record also keeps time, GPS (if allowed) and the operator's name. The numbers cannot be edited. |
| **Ukur di Hub** | For a parcel the photo cannot read: one tap with a reason. The record is saved without a size, and the hub measures it. |
| **Riwayat** | Search by resi; detail; delete; **Ukur ulang** replaces the record. |
| **Ekspor Excel** | Pengaturan → **Ekspor Excel (XLSX)**, for **Hari ini / 7 hari terakhir / 30 hari terakhir / Semua data** (each with its count; an empty one cannot be picked). One `.xlsx` file, shared like the others, with four sheets:<br>**Ringkasan**: the period, petugas, the time of export, the app and phone, the divisor; counts per status with shares; marker use; total weights (aktual, volumetrik, tagih); a table per day with totals.<br>**Data Ukur**: one row per parcel, under group bands. Identitas: no, resi, tanggal, jam, petugas. Ukuran: P, L, T, volume. Berat: aktual, pembagi, volumetrik, **tagih**, dasar tagih. Kualitas: status in colour, skor, sumber skala, tinggi kamera, jumlah foto, catatan. Lokasi: lat, lon, akurasi, a **Buka peta** link to Google Maps. Bukti: **the evidence photo in the cell** (at most 200 × 192 px, twice the cell, so it stays sharp when zoomed in).<br>**Ukur di Hub**: the hub's list with the reason and photo.<br>**Keterangan**: what every column and status means.<br>The header is frozen with a filter, and resi and Petugas stay in view. The resi is text, so a long numeric resi never turns into 8,07E+14. Numbers and dates are real numbers and dates. Every sheet prints one page wide, the data in landscape with its header on every page. The file is written by the app itself (`data/Xlsx.kt`, `data/Report.kt`): no spreadsheet library, so the APK does not grow. Sample: `docs/contoh_laporan.xlsx`, from the screenshots' records. |
| **Ekspor** | **CSV** (semicolon-separated with decimal commas, UTF-8 with BOM, so Excel and Sheets open it as columns). **ZIP**: the CSV plus every evidence photo, `foto/<resi>_<time>.jpg`, named in the CSV. **Data foto untuk analisis (ZIP)**: the raw photo sessions for a PC: photos, masks, depth maps, `shot_N.json` with the markers' corners. |
| **Pengaturan** | Operator name and volumetric divisor. The printed marker sides as measured with a ruler (a printer that shrinks the page is corrected here). Print or share the sheets. Learning from marker photos on/off, and reset. The **format nomor resi**. **Diagnostik**: how often the app stopped by itself, free storage, and the log to share. |

**Build 8 (still 1.0.0)**: the marking tools are **Pilih · Area · Kecualikan**, then Urungkan and Hapus as before. **Tambah**
(a point on a part left out) is taken out: a part cut-out is put right with **Area** (the box with handles, formerly *Kotak*).
**Kecualikan** (formerly *Buang*) marks what is not the parcel (floor, marker) so it is not measured.

| Pilih | Kecualikan | Area | Perbesar |
|---|---|---|---|
| ![](docs/dt50_05_hasil.png) | ![](docs/05e_tandai_kecualikan.png) | ![](docs/05f_tandai_kotak.png) | ![](docs/05h_tandai_layar_penuh.png) |

**Build 7 (still 1.0.0)**: every screen fits the DT50 (360 × 648 dp between the bars), also with Android's large font.

| Problem in the field | Cause | Build 7 |
|---|---|---|
| On the DT50 the size under the photo was a strip one line high that had to be scrolled | The photo took a fixed 46 % of the height, and the tools and two rows of buttons were fixed too: on 648 dp the panel with the size was left 34 dp | `ShotLayout` measures the bar, the tools and the buttons first, then gives the photo what fits while the panel keeps at least 176 dp: the size, its status and the volumetric weight show without scrolling. On a short screen the tools go on one line (their hint moves into the panel), and Ulangi / Tambah become small tiles beside **Pakai ukuran ini** (one row of buttons instead of two). **Perbesar** on the photo opens it over the whole screen for careful marking (same photo, tools and Urungkan). |
| A panel that scrolls did not look like it | No sign of more below | `scrollHint`: a thin bar at the side and the last line fading out while there is more, on every scrolling panel (photo, scan, weight, saved, detail, settings, guide) |
| With the large font, words were cut mid-letter: a resi in Riwayat broken over two lines, the second barcode in "Pilih nomor resi" cut (5872000000123456…), the size on Berat paket broken, "Tamb…", "Potong pa…", the camera's Marker check cut, the Awalan field's label in two lines | Fixed sizes and one-line texts with no plan for less room | Numbers that must be read whole (resi, sizes) shrink to fit one line (`FitT`); a button's text drops its icon, then uses its short form (`ButtonLabel`); the camera checks wrap to a second line; the step labels take two lines; the resi fields stack on a narrow phone; any text that is still cut ends with "…" |
| Thumbnails hid the camera picture when taking a second photo | The strip of photos sat under the preview | On a short screen the strip is left out ("Kembali ke hasil (2 foto)" shows them) |
| Two quick taps on Pakai ukuran ini decoded the full photo twice and wrote the evidence file twice at once | No guard | The button shows **Menyimpan…** and ignores taps until done |
| After "Jangan tanya lagi" the camera permission button did nothing | Android shows no dialog then | The button opens the app's settings page; back from there with the camera allowed, the screen opens by itself |
| Typing a resi needed a tap in the field first | No focus | The keyboard opens at once and its Done key takes the number |

Tested in `SmallScreenLayoutTest` on 360 × 648 dp at the normal and the large (130 %) font: the size, its status, Pakai ukuran ini,
Ulangi, Tambah (photo), Urungkan, the marking tools and Perbesar are on the screen whole (not clipped by the panel, not cut with "…", one line); the camera
with two photos shows Ambil foto and Kembali ke hasil whole. `SmallScreenTest` and `SmallScreenBigFontTest` draw every screen at that
size (`screenshots/kecil/`, `screenshots/kecil_font130/`). Not yet tried on the DT50 itself.

| DT50: hasil | DT50, font besar | DT50: Perbesar | DT50: foto berikutnya | DT50, font besar: Riwayat | DT50, font besar: Pilih nomor |
|---|---|---|---|---|---|
| ![](docs/dt50_05_hasil.png) | ![](docs/dt50_font130_05_hasil.png) | ![](docs/dt50_05h_tandai_layar_penuh.png) | ![](docs/dt50_04b_kamera_foto_ketiga.png) | ![](docs/dt50_font130_09_riwayat.png) | ![](docs/dt50_font130_01f_scan_pilih_nomor.png) |

**Build 6 (still 1.0.0)**: marking that can put a part cut-out right, and a scanner that reads only one barcode.

| Problem in the field | Build 6 |
|---|---|
| A tap cut out only part of the parcel, and the box that should replace it was hard to use (drawn from scratch, no handles, nothing to see until the size came, the page scrolling under the finger) | `MarkEditor`: the photo fixed above the tools and zoomable; four modes **Pilih / Tambah / Buang / Kotak**; the box starts round the part cut out and is stretched by its 8 handles (48 dp to touch, white on a dark outline); the cut-out follows the box live (MobileSAM's decoder only, about 25 ms per box on a PC; while one runs only the newest box waits, so it keeps up with the finger); a loupe; **Urungkan**. The prompts are combined in one decoder call (`Segmenter.prompt`: points + box). |
| The scanner read barcodes that are not the resi | The camera is a long strip over one barcode, and the frame is cut to that strip before ML Kit sees it (`ScanCamera`: the strip mapped to the sensor for each rotation, luma copied into an NV21 buffer reused frame after frame). A drawn label under the strip shows which barcode is the resi. The format rule and the choice from build 5 stay. |

Tested in `MarkingTest` with the real MobileSAM on the synthetic photo: a part cut-out (IoU 0,56 with the carton) is put right with the box (IoU 0,98, then measured) or with a Tambah point (IoU 0,97); Urungkan brings the part back; a Buang point takes the marker sheet out; boxes sent while the finger moves give a cut-out without a size, the size comes on release; a cut-out at the edge is flagged; the strip is the same area in the frame for every camera rotation. Not yet tried on the DT50 itself.

| Hanya sebagian terpilih | Kecualikan (build 8) | Area dengan pegangan | Area digeser | Scan: hanya strip | Resi terbaca |
|---|---|---|---|---|---|
| ![](docs/05d_tandai_sebagian.png) | ![](docs/05e_tandai_kecualikan.png) | ![](docs/05f_tandai_kotak.png) | ![](docs/05g_tandai_kotak_digeser.png) | ![](docs/01b_scan_resi.png) | ![](docs/01c_scan_resi_terbaca.png) |

**Build 5 (still 1.0.0)**: the fixes from field use on the DT50.

| Problem in the field | Cause found in the code | Fix |
|---|---|---|
| The app closed by itself after long use | Several things grew with use, and errors in the background were not caught: (1) the home list built every row of the day at once, decoding each evidence photo on the main thread (a long day: seconds of frozen screen and hundreds of MB of pictures); (2) the records file was written on the main thread and a failed write (full disk) threw; (3) an error in a measurement (also running out of memory) ended the app, silently on Android 11 for a first crash; (4) the photos of a parcel stayed in memory until the next parcel; (5) photo folders of abandoned measurements were never deleted; (6) the cameras stayed on while left alone, the preview's marker check allocating 1,2 MB per frame | (1) photos decoded in the background into one 24 MB cache, the home list lazy; (2) records written on their own thread, a failed write shown as a warning; (3) background work runs under a handler that records the error and keeps the app going; (4) photos freed once the size is used or the courier leaves; (5) `Housekeeping`: abandoned folders deleted after a day, raw analysis files of records trimmed after 30 days, a warning below 500 MB free; (6) the scanner pauses after 60 s and the photo camera after 90 s without a touch, and the preview reuses one buffer |
| The app closed by itself (native) | ONNX Runtime crashes natively when several AI sessions are created at once (seen here: SIGSEGV in `createSession` with three loads at the same moment), and no Java handler can catch that. Every AppModel loaded its own models, and closed them 3 s after it was cleared, even if a measurement still ran on them; leaving with Back and reopening loaded a second pair (~100 MB more native memory) | `Models`: one SAM and one depth model for the whole process, loaded one at a time under one lock, never closed while the app lives (`StabilityTest`: five loads at once give one of each) |
| Not known why it closed | No record on the phone | `Diagnostics`: every crash written to `files/diag`, Android's own record of how the app ended (Android 11+: crash, not responding, killed for memory) read at the next start and shown once on home with **Kirim log**; Pengaturan → **Diagnostik** |
| Wrong resi number | The scanner took the barcode nearest the window's middle; a label's order number or sorting code was often that one | The format check and the choice above |
| Moving the selection was hard | The photo ignored touches while a pick was being cut out and measured; the touch handler kept acting on the previous photo after switching photos; an older pick finishing late could overwrite a newer one; the tap/box switch disappeared after a result | Touches always taken, the newest pick wins (per-photo generation), the handler always calls the photo shown, the switch always there, a bigger picture |
| Hard to delete one of two photos or keep only the right one | Only **Ulangi foto** (which also opened the camera); the size was always the median of all photos | Per-photo cards with Dihitung, delete and Pakai foto N saja |

Tested in `StabilityTest` (models loaded once under concurrent requests, errors caught and recorded, exit reasons, housekeeping, the thumbnail cache, background writes and a failed write), `ResiReaderTest` (labels with the resi next to order numbers, the choice, the format rule) and `FlowTest` (the scan key's question, ticking, keeping one and deleting photos, freeing them on leaving). The resi numbers in the tests and screenshots are made up.

| Setelah tertutup sendiri | Dua foto: satu tidak dihitung | Kartu foto | Pengaturan |
|---|---|---|---|
| ![](docs/01e_beranda_setelah_tertutup.png) | ![](docs/05b_hasil_dua_foto.png) | ![](docs/05c_daftar_foto.png) | ![](docs/11_pengaturan.png) |

**Build 4 (still 1.0.0)** puts the label scan in Panduan ukur (step 2) and the Excel export in its last step.

**Build 3 (still 1.0.0)** adds the Excel report (tested in `ReportTest`; the sample opened in LibreOffice and openpyxl).

| Pengaturan | Ekspor Excel |
|---|---|
| ![](docs/11_pengaturan.png) | ![](docs/12_ekspor_excel.png) |

**Build 2 (still 1.0.0).** Up to build 1, **Scan pakai kamera** used the Google Play services code scanner. That scanner fails on a phone without Play services, or until its module has been downloaded over the network. On the PDA it answered only "Scan kamera tidak bisa dibuka". Build 2 reads the label in the app (`scan/ResiReader.kt`, `scan/ScanCamera.kt`, tested in `ResiReaderTest`), and installs over build 1 (same key).

Left out on purpose (they stay in UkurPaket):
- ARCore measuring and its device check;
- the DT20 sweep recorder and diagnostics;
- the test mode;
- the tape-measure calibration (the marker does its job).

## The marker

**The sheets** (`tools/marker/make_marker_pdf.py`, vector PDF, exact millimetres):

| Sheet | ArUco id (DICT_4X4_50) | Black square | White round it |
|---|---|---|---|
| A4 portrait | 1 | 160 mm | ≥ 25 mm |
| A3 portrait | 2 | 240 mm | ≥ 28 mm |

Each sheet carries:
- a 10 cm ruler to check the print scale;
- the how-to in Indonesian;
- a small sketch of where to put the sheet.

The two ids differ in at least 8 of 16 bits in every turn, and each differs from its own turns by at least 8 bits, so
one misread bit can never swap them. The generator checks its code table against the app's (`Aruco.kt`).
OpenCV reads the rendered PDFs as id 1 (159,9 mm) and id 2 (239,9 mm).

**How to use it.**
1. Print at 100 % (Actual size), on matte paper; laminate it or glue it to card so it stays flat.
2. Lay it flat on the same floor or table as the parcel, on the side facing the camera, about 5 cm from the parcel.
3. Take the photo from the parcel's corner, with the parcel and the whole black square in the picture.
4. Never put the sheet on top of the parcel.

**Detection** (`core/.../marker/Aruco.kt`, pure Kotlin, no OpenCV: it adds nothing to the APK):
1. Adaptive threshold at two window sizes.
2. Connected regions and their outer contours (Moore tracing), reduced to quadrilaterals (Douglas-Peucker).
3. Each corner refined from the four straight edges of the black border. Along each edge, the steepest white-to-black
   step across it is found to a fraction of a pixel. A line is fitted to those points by total least squares, with
   outliers removed. The corners are where neighbouring lines meet.
4. The 6 × 6 cells read through the homography, split by Otsu's threshold. The border must be black, and the contrast
   must be real. The bits are matched with ids 1 and 2 in the four turns, correcting at most 1 bit.

**Scale** (`MarkerScale.kt`). The engine models the floor as the level plane `up · X = −h` below the camera, with
`up` from the accelerometer, and every size scales with h. Each marker corner's ray meets that plane. For h = 1,
the four sides and two diagonals have lengths d; their true lengths D are s and s√2. So h = Σ dD / Σ d²: the same
model the box fit uses, so the scale is exactly the one it needs. A marker is used only when:
- its sides and diagonals fit within 5 % (a flat, true square);
- its own plane (from its homography) is within 15° of the accelerometer's level;
- it is at least 11 px across in the 480-wide picture;
- the depth map sees it on the same plane as the floor round the parcel. The ratio of the two heights from one
  depth map cancels the model's scale, and must be within 1,22×. This rejects a parcel on a table with the sheet on
  the floor, or the sheet put on top of the parcel.

In `PhotoMeasure.cameraHeight` the marker leads. Any other clue (depth model, focus, standing height) that disagrees
with it beyond what both allow is dropped. Without markers the engine measures exactly as before: UkurPaket's
67 tests are unchanged.

**Tested** (`:core`, synthetic photos with a DT50-like 66° lens, 960 × 1280, anti-aliased, blurred, unevenly lit,
noisy):

| Test | Result |
|---|---|
| 6 poses: camera 0,7–1,5 m, 30–60° down, rolled up to 12°, sheet turned any way, A4 and A3 | corners within 0,03–0,10 px of the truth; camera height within 0,1 %; 25–50 ms per 1,2 MP picture on the PC |
| Blur 1,6 / 2,4 px, noise up to 12 levels, 60 % shading | height within 0,25 % |
| Accelerometer's level 1° / 2° off (pitch) | height 1,3 % / 2,5 % off (roll: none) |
| Sheet propped up 25° | rejected (misfit 5,5 %, tilt 25°) |
| A corner covered; sheet cut by the picture's edge | not detected |
| Other ArUco ids, 300 random rectangles, tiles, noise | no false marker |
| Both sheets in one photo | both found, heights agree (1,300 m) |
| Half-size preview (480 × 640) | found, 6 ms per frame on the PC |
| OpenCV's ArUco detector on the same pictures | same ids and top-left corners on all; its corners 0,2–0,6 px off (sub-pixel refine on), these 0,03–0,10 px |
| Whole measurement: carton 40 × 30 × 20 cm + A4 sheet, depth model's height off by ×1,35 / ×0,70 / ×1,60 | without marker 54,1 × 40,5 × 26,9 / 28,0 × 21,0 × 14,0 / 64,1 × 48,0 × 32,0 cm; **with marker 40,2 × 30,0 × 20,0 / 39,9 × 29,9 × 19,9 / 40,1 × 30,0 × 20,0 cm, Akurat**, no calibration |
| Sheet on the floor, parcel on a table | marker rejected, with the reason |

What synthetic photos cannot show is the DT50's own camera:
- its focal length (it has no factory calibration; 66° is assumed);
- its accelerometer's level;
- real paper and light.

The next ZIP from the phone (Pengaturan → Data foto untuk analisis) is the real check. Each `shot_N.json` holds the
marker's corners.

## Build

```bash
./gradlew :ukuraja:assembleRelease     # ukuraja/build/outputs/apk/release/ukuraja-release.apk
# signed with ukuraja/debug.keystore (in the repo), the same key for every build
./gradlew :ukuraja:testDebugUnitTest   # flow, scanner, export, Excel report, small-screen layout and screenshot tests (screenshots into ukuraja/screenshots/)
./gradlew :core:testDebugUnitTest      # the engine's marker tests
python tools/marker/make_marker_pdf.py marker   # the sheets (reportlab), also copied into ukuraja/src/main/assets/marker/
```
