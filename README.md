# MINOTABE

## Menjalankan aplikasi desktop

1. Pastikan Python dan server MySQL/Laragon sudah tersedia.
2. Buat database `minotabe` dan impor `minotabe.sql` jika belum dilakukan. Periksa isi skrip terlebih dahulu sebelum menjalankannya pada database yang sudah berisi data.
3. Dari folder proyek, pasang dependensi:

   ```powershell
   python -m pip install -r requirements.txt
   ```

4. Atur koneksi database di PowerShell sesuai konfigurasi MySQL setempat:

   ```powershell
   $env:DB_HOST = "127.0.0.1"
   $env:DB_USER = "root"
   $env:DB_PASSWORD = "kata-sandi-mysql"
   $env:DB_NAME = "minotabe"
   ```

5. Jalankan GUI desktop:

   ```powershell
   python run_gui.py
   ```

`python main.py` tetap menjalankan antarmuka CLI. Database MySQL harus aktif dan dapat diakses dari komputer yang menjalankan aplikasi.

## Catatan
- python main.py tetap digunakan untuk menjalankan antarmuka CLI (Command Line Interface).
- python run_gui.py digunakan untuk menjalankan aplikasi berbasis GUI (Graphical User Interface).
- Jika ingin mendaftarkan akun SPPG menggunakan email, jalankan kelola_email_sppg.py terlebih dahulu untuk menambahkan dan mengelola daftar email yang diizinkan melakukan pendaftaran akun.


## INFOMRASI DATA YANG DIGUNAKAN
## Peta perbandingan wilayah

Halaman perbandingan menggunakan tile OpenStreetMap.de secara daring, sehingga
komputer yang menjalankan GUI perlu terhubung ke internet untuk menampilkan latar peta.
Wilayah yang dibandingkan diwarnai dari data batas kabupaten/kota GeoJSON lokal.
Data batas [Indonesia ADM2 dari geoBoundaries](https://www.geoboundaries.org/api/current/gbOpen/IDN/ADM2/)
bersumber dari BPS, WFP, dan OCHA ROAP, tahun batas 2020, dengan lisensi
[CC BY 3.0 IGO](https://creativecommons.org/licenses/by/3.0/igo/).

Tile peta © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright)
dan tunduk pada [kebijakan penggunaan tile](https://operations.osmfoundation.org/policies/tiles/).
Persentase tren dibandingkan dari tahun pertama ke tahun terakhir yang dipilih:
penurunan memakai gradasi merah-oranye hingga -15%, 0% netral, dan kenaikan
memakai gradasi hijau hingga +15%; nilai di luar rentang memakai warna batas.
Jika data tahun awal atau akhir tidak tersedia, atau produksi tahun awal bernilai
nol, wilayah ditampilkan sebagai data yang tidak cukup untuk menghitung persentase.
Nama kabupaten/kota ditampilkan di atas area berwarna. Jika user sudah menyimpan
lokasi SPPG, pin milik akun yang sedang masuk juga ditampilkan; peta menyesuaikan
batas tampilan agar pin tetap terlihat. Lokasi akun lain tidak ditampilkan.

Peta perbandingan juga mengurutkan wilayah terpilih berdasarkan jarak dan
estimasi waktu rute jalan dari lokasi SPPG ke koordinat acuan wilayah.
Koordinat tujuan dibaca dari kolom `latitude` dan `longitude` pada tabel
`wilayah`; isi kolom tersebut terlebih dahulu menggunakan data koordinat
kabupaten/kota. Tombol pada setiap baris menampilkan rute wilayah itu di peta.
Wilayah dengan jarak jalan terpendek diberi pin bintang kuning dan garis batas
kuning; titik acuan wilayah lain tetap ditampilkan dengan pin biru.
Perhitungan rute memakai layanan OSRM daring, sehingga komputer harus
terhubung ke internet dan koordinat lokasi SPPG dikirim ke layanan tersebut.
Estimasi waktu tidak mencerminkan lalu lintas langsung. Layanan publik dapat
memiliki batas penggunaan atau sewaktu-waktu tidak tersedia.

## Pendataan lokasi SPPG

Menu Pendataan Lokasi menyimpan satu lokasi untuk setiap akun pada tabel
`lokasi_sppg`. Tabel tersebut harus dibuat terlebih dahulu di database `minotabe`.
User dapat memilih koordinat dengan mengeklik peta atau meminta lokasi perangkat
melalui Location Services Windows. Akses lokasi perangkat hanya diminta setelah
tombol GPS ditekan; pemilihan manual tetap tersedia jika izin atau perangkat
lokasi tidak tersedia. Tampilan peta memerlukan koneksi internet.
Data lokasi dapat dihapus dari formulir dengan tombol **Hapus Data Lokasi**;
aplikasi meminta konfirmasi dan hanya menghapus lokasi milik akun yang sedang
masuk.

## Tren Harga Produsen

Menu **Tren Harga Produsen** menampilkan data harga produsen tingkat Provinsi Jawa Timur yang bersumber dari Badan Pusat Statistik (BPS), bukan harga per kabupaten/kota. Sebelum memakai menu tersebut, pilih database `minotabe`, buat backup, lalu jalankan `tambahan_harga.sql` jika tabel `harga_komoditas` dan `harga_produsen` belum tersedia. Jangan jalankan ulang `minotabe.sql` pada database yang sudah berisi data karena skrip utama tersebut menghapus dan membuat ulang tabel inti.

Komoditas dan pilihan semester pada halaman harga dimuat berdasarkan data yang tersedia di database. Periode yang belum memiliki data tidak ditampilkan. Tabel ringkasan memuat semua komoditas yang memiliki harga pada kedua bulan pembanding di akhir semester. Sementara itu, kartu perubahan harga tetap merangkum tujuh komoditas utama.

File `query_tren_harga.sql` merupakan referensi query `SELECT` yang digunakan aplikasi, bukan skrip migrasi yang perlu dijalankan melalui phpMyAdmin. Placeholder query mengikuti format PyMySQL (`%s`).
