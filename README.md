# Moch Island

Dynamic Island untuk Linux Mint XFCE (X11) dengan maskot moch lapis lazuli yang digambar langsung oleh kode.

## Fitur
UI HTML/CSS/SVG di PyQt6-WebEngine: tab ikon, kartu bento, maskot hidup, musik + lirik, File Drop QR, pengingat, Pomodoro, Screen Time.

## Kebutuhan
Linux Mint XFCE (X11), Python 3.10+, compositor aktif.

## Instalasi
```bash
sudo apt install python3-venv python3-pip libxcb-cursor0 x11-utils fonts-inter playerctl pulseaudio-utils dbus
python3 -m venv .venv
.venv/bin/pip install -e .
.venv/bin/moch-island
```

## Pemakaian
Arahkan kursor ke kapsul untuk membuka panel. Ketuk maskot berkali-kali untuk membuatnya ngambek. File Drop memakai HTTP tanpa enkripsi: gunakan di Wi-Fi tepercaya.

Screen Time memerlukan `xprop` (`x11-utils`) dan menghitung jendela aktif, termasuk saat ditinggal.

## Tangkap layar dan kecerahan
Paket: `sudo apt install ffmpeg brightnessctl pulseaudio-utils x11-xserver-utils x11-utils`.

- `Ctrl+Shift+S` (bisa diganti di Pengaturan) membuka overlay; `Esc` membatalkan. Gambar masuk `~/Pictures/MochSnaps` dan clipboard, video masuk `~/Videos/MochSnaps`. Hanya layar utama.
- `brightnessctl` butuh izin: `sudo usermod -aG video $USER`, lalu login ulang. Tanpa izin, dipakai peredupan `xrandr` (tanpa setup). Minimum 15%.

## Blur dengan picom
`backdrop-filter` CSS tidak bisa mengaburkan desktop; blur di belakang jendela hanya dari picom.

Matikan compositor XFCE (Window Manager Tweaks → Compositor), pasang `sudo apt install picom`, lalu:
```bash
picom --backend glx --blur-method dual_kawase --blur-strength 5
```
Opsi blur bergantung versi picom (cek `picom --version`). Blur dapat mencakup area persegi di sekitar kapsul.

## Latar belakang dan autostart
Jalankan sekali: `bash install.sh`. Aplikasi berjalan di latar (terminal boleh ditutup), menyala otomatis saat login, dan muncul di menu aplikasi. Jika folder proyek dipindah, jalankan lagi. Hapus dengan `bash uninstall.sh`.

Arahkan kursor ke kapsul untuk membuka menu cepat.

## Screenshot
_Tambahkan di sini._

## Lisensi
MIT

## Cara Merilis Versi Baru di GitHub
1. Naikkan `__version__` di `moch_island/__init__.py` (misalnya `0.6.0`); `pyproject.toml` membacanya otomatis.
2. Commit, lalu `git push`.
3. `git tag v0.6.0 && git push --tags`
4. Di GitHub: Releases → Draft a new release → pilih tag, tulis catatan, **Publish release** (bukan draft atau pre-release).

Di aplikasi, isi `GitHub Repo` (`owner/repo`) pada Pengaturan → Pembaruan. Repo harus publik. Pembaruan menjalankan kode dari repo itu, jadi isi hanya repo yang Anda percayai.
