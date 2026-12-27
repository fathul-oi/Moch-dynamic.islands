# Moch Island

Dynamic Island untuk Linux Mint XFCE (X11) dengan maskot moch lapis lazuli yang digambar langsung oleh kode.

## Fitur
UI HTML/CSS/SVG di PyQt6-WebEngine: tab ikon, kartu bento, maskot hidup, musik + lirik, File Drop QR, pengingat, Pomodoro, Screen Time.

## Kebutuhan
Linux Mint XFCE (X11), Python 3.10+, compositor aktif.

## Instalasi

### 1. Paling mudah: paket .deb (Linux Mint / Ubuntu / Debian)
Unduh `moch-island_<versi>_all.deb` dari halaman **Releases** → klik dua kali → **Install**. Buka **Moch Island** dari menu aplikasi; setelah itu ia menyala otomatis setiap login.

Butuh internet untuk dependensi, dan distro yang menyediakan `python3-pyqt6.qtwebengine` (misalnya Mint 22+, Ubuntu 24.04+). Hapus dengan `sudo apt remove moch-island`. Pernah memasang dari source? Jalankan dulu `bash uninstall.sh`.

### 2. Dari source (pengembang)
```bash
sudo apt install python3-venv libxcb-cursor0 playerctl pulseaudio-utils
git clone https://github.com/USERNAME/moch-island.git
cd moch-island
bash install.sh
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
1. Naikkan `__version__` di `moch_island/__init__.py`.
2. Commit dan `git push`.
3. `git tag v0.6.0 && git push origin v0.6.0` (samakan dengan `__version__`).

GitHub Actions membangun `.deb` dan membuat Release otomatis. Pembaru di aplikasi mengunduhnya lalu meminta kata sandi untuk memasang. Paket buatan Actions sudah berisi alamat repo. Bangun lokal: `bash packaging/build_deb.sh`.
