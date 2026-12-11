# Unduhin

*[English below](#english)* · Tampilan tersedia dalam **Bahasa Indonesia** dan **English**: pilih lewat tombol **ID / EN** di pojok kanan atas (pilihan diingat browser).

Unduh video dari **YouTube, TikTok, Instagram, VK, dan Facebook** untuk keperluan belajar.

- **Tampilan** (`index.html`, `style.css`, `app.js`, `i18n.js` untuk teks dua bahasa) di-hosting di GitHub Pages.
- **Mesin pengunduh** (`helper/unduhin_helper.py`, memakai [yt-dlp](https://github.com/yt-dlp/yt-dlp)) berjalan di komputer Anda sendiri pada `http://127.0.0.1:8899`.

Browser tidak bisa mengambil video langsung dari platform-platform tersebut karena diblokir aturan keamanan (CORS). Karena itu halaman di github.io berbicara dengan helper lokal ini.

## Deploy ke GitHub Pages
1. Buat repo baru, misalnya `unduhin`, lalu unggah semua file di folder ini (termasuk `.nojekyll` dan folder `helper`).
2. Buka **Settings → Pages**. Pada *Source* pilih **Deploy from a branch**, branch `main`, folder `/ (root)`, lalu **Save**.
3. Situs akan tayang di `https://namaanda.github.io/unduhin/`.

## Tombol "Unduh Helper"
`unduhin-helper.zip` adalah paket siap pakai yang diunduh lewat tombol di halaman. Isinya folder `helper` plus salinan tampilan, supaya alamat cadangan `http://127.0.0.1:8899` tetap jalan. Jika Anda mengubah file di folder `helper`, buat ulang ZIP ini. Di github.io, halaman juga menampilkan tautan cadangan ke ZIP seluruh repo (branch `main`).

## Menjalankan helper (sekali per sesi)
1. Pasang **Python 3.9+** (Windows: centang *Add Python to PATH*).
2. (Disarankan) Pasang **ffmpeg** agar bisa memilih 1080p ke atas dan MP3.
   - Windows: `winget install ffmpeg` · macOS: `brew install ffmpeg` · Linux: `sudo apt install ffmpeg`
3. Jalankan:
   - Windows: klik dua kali `helper/start-windows.bat`
   - macOS/Linux: `sh helper/start-mac-linux.sh`
4. Buka situs Unduhin Anda. Indikator di kanan atas akan berubah hijau, **Helper terhubung**.

File tersimpan di `Downloads/Unduhin`. Tombol *Simpan ke perangkat* juga mengirim salinannya lewat browser.

Opsi helper: `--port 8899`, `--folder "D:\Video"`, `--origin https://domain-lain.com` (helper otomatis mengizinkan `*.github.io` dan `localhost`).

**Jika tidak terhubung** (sering terjadi di Safari, yang memblokir halaman https memanggil http lokal), buka `http://127.0.0.1:8899`. Helper juga menyajikan tampilan yang sama secara lokal.

**Jika suatu situs gagal**, perbarui yt-dlp, karena platform sering berubah: jalankan ulang skrip start (otomatis memperbarui), atau `python -m pip install -U yt-dlp`.

## Helper menyala otomatis (opsional)
Supaya tidak perlu membuka helper setiap kali, jalankan **sekali** skrip autostart. Helper akan berjalan tersembunyi (tanpa jendela) setiap kali Anda login, dan memperbarui yt-dlp sendiri saat menyala.
- **Windows:** klik dua kali `helper/autostart-windows.bat`. Matikan dengan `helper/autostart-off-windows.bat`. Log: `%USERPROFILE%\.unduhin-helper.log`.
- **macOS / Linux:** `sh helper/autostart-mac-linux.sh`. Matikan dengan `sh helper/autostart-mac-linux.sh off`.
  - macOS memakai LaunchAgent. File disimpan ke `~/Unduhin`, karena macOS membatasi akses program latar belakang ke folder Downloads. Log: `~/Library/Logs/unduhin-helper.log`.
  - Linux memakai layanan systemd pengguna, atau autostart desktop jika systemd tidak tersedia.

Skrip akan menanyakan alamat situs Anda (misalnya `https://namaanda.github.io/unduhin/`). **Sebaiknya diisi**: helper lalu hanya melayani situs Anda dan localhost, bukan semua situs `*.github.io`. Ini penting karena helper akan menyala terus. Jika folder helper dipindah, jalankan skrip autostart lagi.

## Keamanan
- Helper hanya mendengarkan di `127.0.0.1`, jadi tidak bisa diakses dari komputer lain.
- Hanya menerima link dari 5 platform yang didukung, dan hanya melayani permintaan dari halaman `*.github.io` atau `localhost`.
- Tidak ada login, cookie, atau data akun yang dipakai. Video privat atau yang butuh login tidak didukung.

## Gunakan dengan bertanggung jawab
Proyek ini untuk keperluan belajar. Unduh hanya video milik Anda sendiri, video berlisensi bebas (misalnya Creative Commons), atau video yang pemiliknya izinkan untuk diunduh. Hormati hak cipta dan ketentuan layanan setiap platform, dan jangan mengunggah ulang atau menjual konten orang lain.

---

## English

Download videos from **YouTube, TikTok, Instagram, VK and Facebook** for learning. The interface is bilingual: use the **ID / EN** switch in the top-right corner (your choice is remembered).

- The **interface** (`index.html`, `style.css`, `app.js`, `i18n.js`) is hosted on GitHub Pages.
- The **downloader** (`helper/unduhin_helper.py`, powered by [yt-dlp](https://github.com/yt-dlp/yt-dlp)) runs on your own computer at `http://127.0.0.1:8899`. Browsers can't fetch videos from these platforms directly (CORS), so the github.io page talks to this local helper.

**Deploy:** create a repo, upload every file (including `.nojekyll` and `helper/`), then **Settings → Pages → Deploy from a branch → `main` / root → Save**.

**Run the helper:** install Python 3.9+ (and ideally ffmpeg for 1080p+ and MP3), then double-click `helper/start-windows.bat` on Windows or run `sh helper/start-mac-linux.sh` on macOS/Linux. Keep the window open. To start it automatically at every login (hidden, no window), run `helper/autostart-windows.bat` once on Windows (turn off with `autostart-off-windows.bat`) or `sh helper/autostart-mac-linux.sh` on macOS/Linux (`… off` to turn off). Enter your site address when asked so the always-on helper only serves your site. Files are saved to `Downloads/Unduhin` (`--folder` to change). If Chrome asks to allow local network access, choose Allow. If it still won't connect (e.g. Safari), open `http://127.0.0.1:8899`. Phones are not supported.

**Use responsibly:** only download your own videos, freely licensed videos, or videos whose owner allows it. Don't re-upload or sell others' content, and follow each platform's terms. Private or login-only videos are not supported.
