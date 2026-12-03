# Pack Count QC · kotak butter cookie (3 pack)

Kamera melihat kotak di station packing. Sistem menghitung isinya per slot dan **memberi alert kalau pack di
dalam kotak tidak komplit**. Konsepnya sama dengan dashboard *Pack Count QC* di robot packing (project 08):
- peta slot;
- alert dengan snapshot;
- event log;
- riwayat per box;
- grafik isi;
- timeline.

Bedanya, objeknya kotak kue yang diisi tangan.

| | |
|---|---|
| Objek | kotak Bourbon Butter Cookie terbuka, 3 slot, tiap slot 1 bungkus kue |
| Kamera | apa saja: kamera laptop/HP lewat browser, USB, IP camera / aplikasi HP, atau rekaman |
| Jalan di | Docker, CPU saja (ONNX Runtime). Tidak perlu GPU atau PyTorch. Image ±200 MB |
| Kecepatan | deteksi ±27 ms per frame (4 core CPU), dibatasi 15 frame/detik |

Screenshot dashboard dan video demo dari rekaman contoh ada di folder `docs/` paket ZIP (tidak di-commit karena berisi rekaman uji).

## Jalankan

```bash
docker compose up -d --build
# buka http://localhost:8000
```

Lalu pilih kamera.

| Kamera | Cara |
|---|---|
| **Kamera laptop / webcam USB di komputer yang membuka dashboard** (Windows, Mac, Linux) | default (`QC_SOURCE=browser`). Di dashboard klik **Pakai kamera browser**. Kalau ada lebih dari satu kamera, pilih di dropdown sebelah tombol. Halaman harus dibuka lewat `http://localhost:8000` (browser hanya memberi akses kamera di localhost atau HTTPS) |
| **HP sebagai kamera terpisah** | pasang aplikasi IP camera di HP (mis. *IP Webcam* Android). HP dan komputer di Wi-Fi yang sama. Pengaturan → Sumber kamera: `http://IP-HP:8080/video` |
| **IP camera / CCTV** | `rtsp://user:pass@IP:554/...` |
| **USB camera, Linux** | `docker compose -f docker-compose.yml -f docker-compose.usb.yml up -d --build` (sumber `0` = `/dev/video0`) |
| **Webcam lewat relay (Mac/Windows, tanpa browser)** | di komputer: `pip install opencv-python && python tools/webcam_relay.py`, sumber: `http://host.docker.internal:8081/video.mjpg` |
| **Rekaman (tanpa kamera)** | taruh video di `./samples`, sumber: `file:/samples/nama.mp4` (diputar berulang) |

Sumber bisa diganti kapan saja di **Pengaturan**, tanpa restart.

Variabel di `docker-compose.yml`:
- `QC_SOURCE`, `QC_SLOTS`, `QC_PRODUCT`, `QC_MAX_FPS`, `QC_PORT`;
- `BASE_IMAGE`, kalau Docker Hub tidak bisa diakses.

## Tes live manual (langkah yang disarankan)

1. Kamera di atas meja, menghadap ke bawah. Jarak ±40–70 cm, kotak terlihat utuh, cahaya merata.
2. Taruh kotak **terbuka** di bawah kamera, isi 3 pack, tangan di luar gambar.
3. **Pengaturan → Kalibrasi**:
   - **1. Box PENUH**: tunggu 2 detik.
   - Ambil semua pack, lalu **2. Box KOSONG**: tunggu 2 detik.
   - Isi lagi.

   Ambang tiap slot sekarang diambil dari kamera dan cahaya lu sendiri. Langkah ini opsional, karena ambang bawaan 45% sudah bekerja di video contoh, tapi disarankan.
4. Ambil satu pack, tarik tangan keluar. ±2 detik kemudian:
   - **alert merah "PACK TIDAK KOMPLIT · Box #N · 2/3"** dengan bunyi;
   - slot yang kosong berkedip merah di Slot map;
   - event dengan snapshot di Event Log.
5. Masukkan lagi pack-nya. Event **"komplit lagi 3/3"** muncul dan alert hilang.
6. Tutup kotak, atau angkat kotak keluar dari gambar. Record box masuk **Box history**: komplit, atau kurang dengan slot yang kosong dan tindakannya ("Tahan, tambah 1 pack"). Tombol **Box selesai** di Pengaturan menutup record secara manual.

## Cara kerjanya

1. **Detektor** (`models/cookie_box_yolo11n.onnx`, YOLO11n, 3 kelas) mencari:
   - `box_open`: badan kotak terbuka, tanpa tutup;
   - `box_closed`: kotak tertutup;
   - `hand`: tangan dan lengan.
2. **Slot.** Badan kotak dibagi 3 di sisi panjangnya. Panel ujung (label putih dan gambar kue) dilewati. Kalau kotak tegak di gambar, slot diurutkan dari atas ke bawah.
3. **Isi slot.** Di tengah tiap slot dihitung porsi piksel "warna pack": bungkus merah (Lab a* tinggi) atau kue kuning (b* tinggi). Kardus kosong berwarna krem-abu, juga saat kena bayangan, jadi jauh dari warna pack. Di frame kunci video contoh:
   - slot berisi terbaca 57–87%;
   - slot kosong 0–31%;
   - ambang 45%, atau hasil kalibrasi.
4. **Tangan.** Slot yang tertutup kotak `hand` lebih dari 15% tidak dibaca, dan statusnya ditahan. Tangan yang hanya memegang ujung kotak tidak menghentikan pengecekan.
5. **Stabil dulu, baru berubah.** Status slot baru berubah kalau bacaannya sama selama 0,4 detik, jadi tidak berkedip karena bayangan atau satu frame buram.
6. **Alert.** Kotak dinilai setelah 0,8 detik tidak ada tangan di atas slot. Kalau isinya kurang dari 3 selama 1,0 detik, alert **High** keluar, sekali per kombinasi slot kosong. Kalau kotak komplit lagi, alert selesai dengan event Info.
7. **Record box** ditutup saat:
   - tutup kotak ditutup (terlihat tertutup 0,6 detik);
   - kotak keluar gambar selama 1,5 detik;
   - tombol **Box selesai** ditekan.

Semua angka waktu dan ambang bisa diubah di Pengaturan, dan disimpan di volume `/data`.

**Severity:**

| Severity | Event |
|---|---|
| High | pack tidak komplit; box ditutup atau keluar dalam keadaan kurang |
| Medium | pack diambil dari slot |
| Low | pack masuk |
| Info | box masuk, dibuka, komplit |

## Hasil pada video contoh

Video contoh: 25 detik, kamera dipegang tangan. Alurnya:
1. kotak tertutup, lalu dibuka;
2. 3 pack diambil satu per satu;
3. dimasukkan lagi.

Penilaian dilakukan pada 50 frame kunci yang dilabel manual (`training/labels.json`).

| | Hasil |
|---|---|
| Kotak ditemukan (IoU ≥ 0,5) | 50/50 |
| Kotak tertutup dikenali | 5/5 |
| Slot yang terlihat dibaca benar | 84/100 |
| Slot yang ditahan karena tangan | 13/100 |
| Slot salah | 3/100: semuanya tepat saat pack baru diambil, sistem menyusul 0,4 detik kemudian |
| Urutan event | box masuk → dibuka → pack diambil S1, S2, S3 → pack masuk S1, S2 → **ALERT 2/3, S3 kosong (19,0 detik)** → pack masuk S3 → **komplit lagi (21,4 detik)** |

Detektor:
- dilatih dari 43 frame kunci video contoh plus variasinya: latar diganti kayu, polos, gelap, gradasi, dan noise; diputar 90/180/270°; warna digeser;
- divalidasi pada 7 frame kunci yang tidak ikut dilatih: mAP50 1,00, mAP50-95 0,90 (box_open 0,87; box_closed 0,98; hand 0,84).

`docs/demo.mp4` (di paket ZIP) adalah video dashboard yang dirender dari video contoh dengan `tools/render_demo.py`. Semua yang tampil berasal dari detektor dan engine, tidak ada yang diskrip.

## API

| | |
|---|---|
| `GET /` | dashboard |
| `GET /stream.mjpg` | gambar kamera dengan overlay (MJPEG) |
| `GET /snapshot.jpg` | satu frame terakhir |
| `WS /ws` | status (verdict, slot, counter, history) dan event baru, push |
| `WS /ws/camera` | kamera browser: satu JPEG per pesan |
| `GET /api/state` | status sekarang |
| `GET /api/events?limit=&since_id=` · `GET /api/boxes` · `GET /api/export.csv` | event, record box, CSV untuk Excel |
| `GET /api/snapshots/{file}` | snapshot event |
| `GET/PUT /api/settings` | pengaturan (sumber, slot, ambang, waktu, bunyi) |
| `POST /api/source` | ganti kamera: `{"source": "..."}` |
| `POST/GET/DELETE /api/calibrate` | kalibrasi `{"kind": "full"|"empty"}` |
| `POST /api/box/finish` · `POST /api/reset` | tutup record box sekarang · reset shift |
| `POST /api/check` | satu gambar (multipart `image`), hasil deteksi dan slot, tanpa mengubah status live |
| `GET /healthz` | dipakai `HEALTHCHECK` Docker |

## Struktur

```
app/        FastAPI (main), kamera (camera), detektor ONNX (detector), slot dan warna (slots),
            logika QC (engine), alur per frame (pipeline), overlay (render), SQLite dan snapshot (store),
            dashboard (static/)
models/     detektor YOLO11n ONNX
tools/      run_video.py (jalankan dan nilai rekaman), render_demo.py (video dashboard),
            webcam_relay.py (webcam ke container di Mac/Windows)
training/   label frame kunci, pembuat dataset, script training dan export
tests/      pytest: engine (frame sintetis) dan API (model asli)
```

Tes:

```bash
pip install -r requirements.txt pytest httpx
pytest -q
```

## Batasan yang perlu diketahui

- **Detektor dilatih dari satu video**, dengan latar seprai, plus augmentasi latar dan rotasi. Untuk kamera, meja dan cahaya yang berbeda biasanya tetap jalan, tapi kalau kotak sering tidak terdeteksi, rekam 20–30 detik dari kamera station itu dan latih ulang (`training/`, ±30 menit di CPU).
- **Warna pack khusus produk ini**: bungkus merah dan kue kuning. Produk lain perlu ambang atau aturan warna lain di `app/slots.py`, atau model slot sendiri.
- **Tangan yang tidak terdeteksi** (sarung tangan dengan warna lain, misalnya) bisa terbaca sebagai isi. Jeda 0,4 detik mengurangi efeknya, tapi lebih baik tangan masuk data latih.
- **Satu kotak per station.** Kalau ada dua kotak di gambar, yang diikuti adalah kotak yang sedang dilacak.
