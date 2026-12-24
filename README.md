# MINOTABE
# Nama Kelompok 
1. Muhammad Maghfirza Ardifa Widyanto (25032014037)
2. Reyfani Nazuwa Putri (25032014076)
3. Shendy Arziana Cahyani (25032014076
   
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


## INFOMRASI DATA YANG DIGUNAKAN DAN INFORMASI PENGGUNAAN DATA
## Produksi
Data produksi yang diterbitkan oleh Badan Pusat Statistik (BPS) Provinsi Jawa Timur, dikelompokkan berdasarkan komoditas dan wilayah penghasil. Setiap catatan produksi merepresentasikan jumlah produksi suatu komoditas pada wilayah dan tahun tertentu. Data digunakan untuk menggambarkan kondisi serta perkembangan produksi komoditas di 38 kabupaten/kota di Provinsi Jawa Timur.

Pengelompokan komoditas dalam aplikasi mencakup beberapa kategori, antara lain:

Tanaman Pangan: kelompok komoditas hasil produksi tanaman pangan.

Peternakan: kelompok komoditas yang berkaitan dengan hasil produksi peternakan.

Hortikultura: kelompok komoditas sayuran, buah-buahan, dan hasil hortikultura lainnya.


## Peta perbandingan wilayah

Halaman perbandingan menggunakan tile OpenStreetMap (OSM) melalui layanan daring OpenStreetMap.de sebagai latar belakang peta. Oleh karena itu, komputer yang menjalankan aplikasi GUI harus terhubung ke internet agar peta dapat ditampilkan. Sementara itu, batas administrasi kabupaten/kota yang digunakan untuk visualisasi disimpan secara lokal dalam format GeoJSON.

Data batas administrasi wilayah Jawa Timur diperoleh dari Badan Informasi Geospasial (BIG) melalui layanan Geoservices BIG, pada layer Batas Wilayah Administrasi Kabupaten/Kota (BATAS_KABKOTA_AR). Pengambilan data dilakukan dengan memfilter fitur berdasarkan atribut WADMPR dengan nilai Jawa Timur. Selanjutnya, atribut WADMKK digunakan untuk memperoleh nama kabupaten/kota, sedangkan KDPKAB digunakan sebagai kode identifikasi wilayah. Geometri yang diperoleh kemudian digabungkan (dissolve) berdasarkan kode KDPKAB menggunakan pustaka Shapely sehingga setiap kabupaten/kota direpresentasikan sebagai satu fitur geometri. Hasil pengolahan disimpan dalam file poligon_big_jawa_timur.geojson dengan sistem koordinat geografis EPSG:4326. Proses validasi dilakukan untuk memastikan hasil pengolahan mencakup 38 kabupaten/kota di Jawa Timur.

Sumber data batas wilayah:

Badan Informasi Geospasial (BIG): [Layanan Batas Wilayah Administrasi Kabupaten/Kota.](https://geoservices.big.go.id/rbi/rest/services/BATASWILAYAH/BATAS_KABKOTA_AR/MapServer/0)

Koordinat acuan setiap kabupaten/kota diperoleh melalui proses pengolahan geometri dari GeoJSON BIG tersebut, bukan dengan mengambil koordinat secara terpisah dari sumber lain. Prosesnya dilakukan dengan mengubah geometri dari sistem koordinat EPSG:4326 ke EPSG:32749 (UTM Zona 49S), kemudian menghitung titik pusat geometri (centroid) setiap wilayah. Hasil titik pusat selanjutnya dikonversi kembali ke EPSG:4326 untuk memperoleh nilai lintang (latitude) dan bujur (longitude). Koordinat tersebut disimpan dalam file centroid_38_kabupaten_kota_jatim.csv, yang memuat kode wilayah, nama wilayah, latitude, longitude, dan jenis geometri. Nilai latitude dan longitude tersebut selanjutnya digunakan untuk mengisi kolom latitude dan longitude pada tabel wilayah di database MINOTABE.

Dalam peta perbandingan, setiap kabupaten/kota diberi warna berdasarkan persentase perubahan produksi antara tahun pertama dan tahun terakhir yang dipilih. Penurunan produksi ditampilkan menggunakan gradasi merah hingga oranye dengan batas perubahan -15%, nilai 0% ditampilkan sebagai warna netral, sedangkan kenaikan produksi ditampilkan menggunakan gradasi hijau hingga +15%. Nilai perubahan yang berada di luar rentang tersebut menggunakan warna pada batas skala. Apabila data produksi pada tahun awal atau tahun akhir tidak tersedia, atau produksi pada tahun awal bernilai nol, wilayah dikategorikan sebagai data yang tidak mencukupi untuk menghitung persentase perubahan. Nama kabupaten/kota ditampilkan di atas masing-masing area berwarna untuk memudahkan identifikasi wilayah.

Apabila pengguna telah menyimpan lokasi SPPG, peta juga menampilkan pin lokasi milik akun yang sedang masuk. Batas tampilan peta disesuaikan agar seluruh pin yang relevan tetap terlihat. Lokasi SPPG milik akun lain tidak ditampilkan.

Selain membandingkan perubahan produksi, halaman ini menyediakan pengurutan wilayah berdasarkan jarak dan estimasi waktu tempuh melalui rute jalan dari lokasi SPPG pengguna menuju koordinat acuan masing-masing kabupaten/kota. Koordinat tujuan diperoleh dari kolom latitude dan longitude pada tabel wilayah di database. Pengguna dapat menekan tombol pada setiap baris untuk menampilkan rute menuju wilayah yang dipilih pada peta.

Wilayah dengan jarak rute jalan terpendek ditandai menggunakan pin berbentuk bintang berwarna kuning dan garis batas wilayah berwarna kuning. Sementara itu, titik acuan kabupaten/kota lainnya tetap ditampilkan menggunakan pin biru. Perhitungan jarak dan estimasi waktu tempuh menggunakan layanan Open Source Routing Machine (OSRM) secara daring. Dengan demikian, komputer harus terhubung ke internet dan koordinat lokasi SPPG pengguna dikirimkan ke layanan OSRM untuk memperoleh informasi rute. Estimasi waktu yang dihasilkan merupakan perkiraan berdasarkan jaringan jalan dan tidak mencerminkan kondisi lalu lintas secara langsung. Layanan publik OSRM dapat memiliki batas penggunaan dan sewaktu-waktu tidak tersedia.

Sumber layanan peta dan rute:

OpenStreetMap: [Hak Cipta dan Kontributor.](https://www.openstreetmap.org/copyright)

OpenStreetMap Foundation: [Tile Usage Polic](https://operations.osmfoundation.org/policies/tiles/)

OpenStreetMap.de: [Layanan Tile Peta](https://www.openstreetmap.de/).

OSRM: [Open Source Routing Machine.](https://project-osrm.org/)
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

