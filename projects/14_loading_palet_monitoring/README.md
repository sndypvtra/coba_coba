# Mockup webapp · CV Monitoring Loading Palet (Paket Hemat)

Mockup konsep webapp dari RAB *Software CV Monitoring Loading Palet, Paket Hemat* (Minyakita dan Merah Putih):

- 3 titik loading: Daan Mogot 1, Daan Mogot 2, dan Semarang.
- Owner memantau semua site dari HQ di Daan Mogot 2.
- Admin dan operator bekerja di site masing-masing.

Semua angka, nama orang, plat, dan nomor surat jalan di mockup adalah **ilustrasi**. Gambar kamera berasal dari **render 3D**, bukan rekaman.

## Halaman (`mockup/pages/*.png`, 3840 × 2160)

| No | Halaman | Untuk | Fitur RAB |
|---|---|---|---|
| 00 | Peta fitur: owner vs lapangan, alur kerja per truk, cakupan RAB | semua | F01–F12 |
| 01 | Overview Multi-Site: KPI 3 site, kartu per site, truk per jam, exception, produk | Owner | F07 F08 F10 (+ multi-site) |
| 02 | Live Monitoring DM1: CAM-01..03 dengan overlay AI, slot CAM-04, sesi aktif, palet P1–P12, event feed | Operator | F01 F02 F03 F05 |
| 03 | Loading Session: foto surat jalan + OCR, matching engine SJ vs ANPR vs counting, rincian palet, audit trail | Admin | F03 F06 F07 |
| 04 | Exceptions semua site: tabel, bukti klip + snapshot, statistik 7 hari | Owner | F04 F08 |
| 05 | Detail exception: player klip 10 dtk, sudut kamera, resolusi, aktivitas | Admin | F04 F08 |
| 06 | Riwayat Loading: cari plat / tanggal / no. SJ, playback, urutan muat vs SJ, download | Owner | F07 F09 |
| 07 | Reports: laporan harian, export Excel & PDF, jadwal kirim, isi file Excel | Owner | F10 |
| 08 | Users & Roles: akun 3 site, matriks hak akses Owner / Admin / Operator | Owner | F11 (+ role Owner) |
| 09 | Kamera & Zona: daftar kamera, editor garis hitung & zona, denah DM1, loading rules & retensi | Admin | F02 F03 F04 |
| 10 | System Health: server, fps per kamera, storage, backup PostgreSQL, model AI, Managed AI Service | Owner | F12 + Managed AI Service |
| 11 | Pengaturan Notifikasi Telegram | Owner | tambahan |
| 12 | Mockup HP: alert exception + snapshot, laporan harian 18:00, system alert & verifikasi | Owner | tambahan |

## Owner vs lapangan

**Owner (HQ Daan Mogot 2)**

- Multi-site overview
- Live monitoring semua site
- Exceptions & approval
- Riwayat & playback
- Reports & export
- Notifikasi Telegram
- Users & roles
- System health

**Admin site**

- Loading session dan verifikasi surat jalan
- Matching
- Resolve exception
- Kamera, zona & loading rules
- Riwayat & laporan site
- Operator site

**Operator**

- Live monitoring dock
- Sesi loading
- Upload surat jalan dari HP
- Lihat exception dan beri komentar

## Di luar RAB (tambahan, ditandai di mockup)

- **Role Owner dan dashboard multi-site.** RAB fitur 11 hanya menyebut role admin dan operator.
- **Sinkron data antar-site ke HQ.** Butuh koneksi site-to-site, misalnya VPN.
- **Notifikasi Telegram.** RAB fitur 04 hanya menyebut notifikasi di dashboard. Server HQ butuh akses internet ke `api.telegram.org`. Video tetap di server lokal; yang dikirim hanya snapshot terkompres, ringkasan, dan file laporan.

## Asumsi yang perlu dikonfirmasi

- **Layout Daan Mogot 1** mengikuti sketsa dan catatan lapangan:
  - Loading outdoor dengan truk box tertutup, dimuat lewat pintu belakang saja.
  - Truk parkir sejajar DINDING, kabin di utara.
  - Gerbang loading dock ada di DINDING, mulai ±2 m lewat ujung belakang truk, terbuka ke arah CAM-03.
  - CAM-01 di DINDING depan (ANPR).
  - CAM-02 di DINDING ±3 m lewat gerbang, melihat ke pintu belakang.
  - CAM-03 di tembok 4,5 m, tinggi 3 m, 5 m dari truk, menghadap tegak lurus ke truk.
  - Posisi CAM-03 di sepanjang truk diambil sejajar bagian belakang bak, supaya pintu belakang dan gerbang ikut terlihat.
- **Daan Mogot 2 dan Semarang** diasumsikan sama dengan DM1 sampai ada sketsa dari site tersebut.
- **CAM-04** (kamera ke-4 per lokasi di RAB) ditampilkan sebagai slot "belum dikonfigurasi", karena posisinya belum ada di catatan.
- **Satu dock per site**, sehingga sesi loading di satu site tidak tumpang tindih.

## Cara build

```bash
node scene/render.js              # gambar kamera + kotak overlay (mockup/img/*.jpg, *.json) + denah DM1
cd mockup
python3.13 build.py --icons       # HTML semua halaman (html/*.html) + subset ikon Material Symbols
node shoot.js                     # PNG 2x (pages/*.png); node shoot.js --1x 05 untuk cek cepat
```

- Scene 3D: three.js r160 (`scene/vendor`), dirender di Chromium (SwiftShader).
- Font: Inter (OFL) dan Material Symbols Rounded (Apache 2.0), lisensi ada di `mockup/fonts`.
