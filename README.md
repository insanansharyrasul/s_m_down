# All Downloader

Aplikasi terminal (TUI) untuk mengunduh video atau MP3 dari YouTube, Instagram, TikTok, dan X (Twitter).

## Kebutuhan

- [uv](https://docs.astral.sh/uv/)
- ffmpeg

Dependensi lain (Textual, yt-dlp, Deno) dipasang otomatis oleh `uv` saat pertama dijalankan, jadi butuh koneksi internet dan sedikit waktu.

## Menjalankan

Dari folder proyek:

```
uv run dl.py
```

## Pasang sebagai perintah

Dari folder proyek:

```
chmod +x dl.py
ln -s "$PWD/dl.py" ~/.local/bin/all-downloader
```

Setelah itu cukup ketik `all-downloader` dari folder mana saja. Perintah ini mengarah ke `dl.py`, jadi kalau folder proyek dipindah atau dihapus, link-nya harus dibuat ulang. Untuk menghapusnya: `rm ~/.local/bin/all-downloader`.

## Cara pakai

1. Tempel URL di kolom **URL** (biasanya `Ctrl+Shift+V`).
2. Pilih opsi di dropdown (lihat di bawah).
3. Tekan tombol **Download**, atau `Enter` di kolom URL.
4. Tunggu sampai muncul `Selesai:` beserta lokasi file.

### Tombol vim

Saat aplikasi dibuka, kolom URL ada di mode **INSERT** (bisa langsung tempel). Tekan `Esc` untuk masuk mode **NORMAL**. Mode yang aktif tampil di bagian atas.

| Tombol | Fungsi di mode NORMAL |
|---|---|
| `j` / `k` | Turun / naik antar kolom, atau antar opsi saat dropdown terbuka |
| `l` | Buka dropdown, pilih opsi, tekan tombol, atau mulai mengetik di kolom |
| `h` | Tutup dropdown tanpa memilih |
| `i` | Mulai mengetik di kolom |
| `Esc` | Keluar dari mode INSERT |

Tombol panah, `Tab`, `Enter`, dan mouse tetap bisa dipakai. Keluar dengan `Ctrl+Q`.

## Pilihan

| Pilihan | Isi | Default |
|---|---|---|
| Format | Video (MP4), Audio (MP3) | Video |
| Ukuran video | Terbaik, 2160p, 1440p, 1080p, 720p, 480p, 360p | 720p |
| Kualitas audio | 320, 256, 192, 128 kbps (hanya untuk MP3) | 192 kbps |
| Cookies | Tanpa, Firefox, Chrome, Brave | Tanpa |
| Folder tujuan | Folder mana saja | `~/Downloads` |

- Kalau ukuran yang dipilih tidak tersedia, diambil yang terdekat di bawahnya. Kalau tidak ada yang lebih kecil, diambil yang terkecil di atasnya.
- Bitrate MP3 yang lebih tinggi tidak menambah kualitas di atas audio sumber, hanya memperbesar file.

## Instagram dan X

Kalau unduhan gagal karena situs meminta login:

1. Login ke situs tersebut di Firefox, Chrome, atau Brave.
2. Pilih browser itu di dropdown **Cookies**.
3. Coba unduh lagi.

Skrip hanya membaca cookies saat mengunduh dan tidak menyimpannya.

## Nama file

- Video: `Judul [id] 720p.mp4`
- Audio: `Judul [id] 192k.mp3`

## Batasan

- Satu URL menghasilkan satu file. Playlist atau postingan berisi beberapa video hanya diambil yang pertama.
- Belum ada antrean atau riwayat unduhan.
- Video YouTube bisa memakai codec AV1, yang tidak bisa diputar di sebagian perangkat lama.
- Unduhan dari Instagram dan X serta pembacaan cookies belum diuji. Uji TikTok ditolak dengan pesan "IP address is blocked".

## Kalau gagal

- Baca pesan di bawah progress bar.
- Situs sering berubah. Ambil yt-dlp terbaru dengan `uv run --refresh --upgrade dl.py`.
- Cek pilihan dropdown tanpa mengunduh: `uv run dl.py --selftest`.

## Sticker

GUI (QML) untuk memotong video atau GIF menjadi MP4 512x512, bahan stiker WhatsApp. Butuh `uv` dan ffmpeg.

```
chmod +x sticker.py
ln -s "$PWD/sticker.py" ~/.local/bin/sticker
sticker video.mp4
```

Tarik pratinjau untuk menggeser kotak, scroll untuk zoom, atur detik mulai dan durasi, lalu klik **Simpan video**. `sticker.py` dan `sticker.qml` harus berada di folder yang sama. Tes: `sticker --test`.
