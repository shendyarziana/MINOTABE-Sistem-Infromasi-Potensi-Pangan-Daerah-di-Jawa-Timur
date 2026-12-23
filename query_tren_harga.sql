-- Query untuk halaman "Tren Harga Produsen".
-- Placeholder %s diikat oleh aplikasi menggunakan PyMySQL. Jangan dijalankan langsung di phpMyAdmin.

-- 1. Dropdown "Pilih Komoditas"
SELECT k.id, k.nama, k.satuan, k.kategori
FROM harga_komoditas k
ORDER BY k.utama DESC, k.nama;

-- 2. Dropdown "Periode": daftar semester yang ada datanya untuk komoditas terpilih
--    %s = komoditas_id
SELECT YEAR(periode) AS tahun,
       IF(MONTH(periode) <= 6, 1, 2) AS semester,
       MIN(periode) AS awal, MAX(periode) AS akhir
FROM harga_produsen
WHERE komoditas_id = %s
GROUP BY tahun, semester
ORDER BY tahun DESC, semester DESC;

-- 3. Grafik bulanan
--    %s = komoditas_id, awal, akhir  (contoh: 5, '2025-07-01', '2025-12-01')
SELECT periode, harga
FROM harga_produsen
WHERE komoditas_id = %s AND periode BETWEEN %s AND %s
ORDER BY periode;

-- 4. Rata-rata pada periode terpilih ("Rata-rata 6 bulan")
--    %s = komoditas_id, awal, akhir
SELECT ROUND(AVG(harga)) AS rata_rata, COUNT(*) AS jumlah_bulan
FROM harga_produsen
WHERE komoditas_id = %s AND periode BETWEEN %s AND %s;

-- 5. Tabel ringkasan semua komoditas yang memiliki data pada kedua bulan
--    %s = akhir, akhir, akhir, akhir  (bulan terakhir periode, mis. '2025-12-01')
SELECT k.nama, k.satuan,
       s.harga AS bulan_lalu,
       n.harga AS bulan_ini,
       (SELECT ROUND(AVG(h.harga)) FROM harga_produsen h
         WHERE h.komoditas_id = k.id
           AND h.periode BETWEEN DATE_SUB(%s, INTERVAL 5 MONTH) AND %s) AS rata_6_bulan,
       n.harga - s.harga AS selisih,
       ROUND((n.harga - s.harga) / s.harga * 100, 1) AS persen
FROM harga_komoditas k
JOIN harga_produsen n ON n.komoditas_id = k.id AND n.periode = %s
JOIN harga_produsen s ON s.komoditas_id = k.id AND s.periode = DATE_SUB(%s, INTERVAL 1 MONTH)
ORDER BY persen DESC;

-- 6. Kartu "Kenaikan tertinggi"  (%s = akhir, akhir)
SELECT k.nama, k.satuan, n.harga, n.harga - s.harga AS selisih,
       ROUND((n.harga - s.harga) / s.harga * 100, 1) AS persen
FROM harga_komoditas k
JOIN harga_produsen n ON n.komoditas_id = k.id AND n.periode = %s
JOIN harga_produsen s ON s.komoditas_id = k.id AND s.periode = DATE_SUB(%s, INTERVAL 1 MONTH)
WHERE k.utama = 1 AND n.harga > s.harga
ORDER BY persen DESC
LIMIT 1;

-- 7. Kartu "Penurunan terbesar"  (%s = akhir, akhir)
--    Bisa kosong kalau tidak ada yang turun: tampilkan "Tidak ada penurunan".
SELECT k.nama, k.satuan, n.harga, n.harga - s.harga AS selisih,
       ROUND((n.harga - s.harga) / s.harga * 100, 1) AS persen
FROM harga_komoditas k
JOIN harga_produsen n ON n.komoditas_id = k.id AND n.periode = %s
JOIN harga_produsen s ON s.komoditas_id = k.id AND s.periode = DATE_SUB(%s, INTERVAL 1 MONTH)
WHERE k.utama = 1 AND n.harga < s.harga
ORDER BY persen ASC
LIMIT 1;

-- 8. Kartu "Rata-rata perubahan harga"  (%s = akhir, akhir)
SELECT COUNT(*) AS jumlah_komoditas,
       ROUND(AVG((n.harga - s.harga) / s.harga * 100), 1) AS rata_persen,
       SUM(n.harga > s.harga) AS naik,
       SUM(n.harga < s.harga) AS turun
FROM harga_komoditas k
JOIN harga_produsen n ON n.komoditas_id = k.id AND n.periode = %s
JOIN harga_produsen s ON s.komoditas_id = k.id AND s.periode = DATE_SUB(%s, INTERVAL 1 MONTH)
WHERE k.utama = 1;
