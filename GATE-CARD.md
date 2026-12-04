# KARTU GATE — u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4

**Diisi SEBELUM satu baris kode ditulis** (metric-first-win §2). Grade lokal diisi setelah build.

```
KARTU GATE — u-janzen-madsen-2-undervisited-radar-rank-the-next-3384a9d4
Rank key:      Score — poin hidden test (100 total: 15 minggu breakout x 6 poin
               pada bar 0.2/0.4/0.6 + 2 minggu tanpa breakout x 5 poin).
               Dev proxy: 13 contoh publik, 100 poin (ex1 4 poin @ skor 1.0;
               p01-p12 masing-masing 8 poin @ skor >= 0.4).
Gate:          Grade lokal (kit checker, 12 practice snapshot p01-p12):
               - lolos >= 10 dari 12 practice pada bar 0.4, DAN
               - skor rata-rata practice >= 0.55, DAN
               - skor rata-rata >= baseline naive terbaik + 0.15
               (baseline: rank-by-total-visits dan rank-by-last-day-visits).
               Sumber gate: kit examples/reference + checker
               (examples/reference/checker/pack/main.ts); bar 0.4 dari RULES.txt.
Tempat berbayar: 15 (1st $151, 2nd $106, 3rd $74, ... 15th $1; pot $500 USDC)
Grade lokal:   kit checker (examples/reference/checker/pack/main.ts — scorer
               yang sama dengan grader) + simulasi invokasi grader persis
               (`python3 -P -s main.py`, PYTHONHASHSEED=0, /input/<id>.in →
               /output/<id>.out), 46–53 ms/test (cap 2.000 ms), output
               deterministik byte-identik antar run.
               ex1 1.0000 (bar 1.0) — PASS
               p01 0.6131, p02 0.6131, p03 0.7654 (quiet)
               p04 0.4852, p05 0.5531, p06 0.4383 (normal)
               p07 0.5578, p08 0.9364, p09 0.6118 (viral)
               p10 1.0000, p11 1.0000, p12 1.0000 (tanpa breakout — list kosong)
               Total dev: 100/100 poin (ex1 4 + 12×8).
               Rata-rata practice 0.7145; lolos 12/12 pada bar 0.4.
               Baseline naive (diukur pada 12 practice yang sama):
               rank-by-total-visits 0.042, rank-by-last-day 0.057,
               rank-by-last-3-days 0.040, rank-by-growth 0.044.
Margin vs gate: lolos 12/12 (gate ≥10/12) — margin +2 snapshot;
               rata-rata 0.7145 vs gate 0.55 — margin +0.1645;
               vs baseline terbaik 0.057 — margin +0.6575.
               Robustness: ensemble 3 set parameter; jitter ±10% pada bobot
               (30 trial) → rata-rata 0.647, min 0.451, lolos rata-rata
               11.1/12; split-half tuning (tune di 6 snapshot, uji di 6
               lainnya) → 0.666 dan 0.429–0.517. Minggu quiet paling rapuh
               (hanya 2–3 breakout; ambang nyaris kosong di p01 pada
               iterasi awal — diperbaiki dengan term gap proyeksi + drift).
Teknik:        TIDAK ADA dari §3 A/B/C/D yang cocok langsung (bukan speed/size/
               book/judge). Ini tugas signal-design + validasi: skor breakout
               dari multi-window trend (velocity + acceleration), rasio
               favorites/visits, session length, decay days-since-release,
               dan proyeksi 30 hari vs ambang 100k; threshold output kosong
               untuk minggu tanpa breakout. Iterasi sinyal dengan validasi
               pada 12 practice snapshot (3 quiet / 3 normal / 3 viral /
               3 no-breakout) + banding baseline naive.
Fee:           $0 — tidak ada keputusan modal (aturan 99,99% N/A).
Keputusan submit: GO — grade lokal 0.7145 di atas gate 0.55 dengan margin
               +0.1645, 12/12 lolos bar 0.4, dan 100/100 poin dev. Alasan
               satu baris: sinyal pertumbuhan berkelanjutan + threshold
               drift-adaptif mengalahkan baseline naive 12,5x dan lolos
               semua 12 practice termasuk 3 minggu tanpa breakout.
               (Submit tetap butuh tap Gas user; tugas ini berhenti di
               entry terverifikasi.)
```

## Catatan desain (sebelum build)

- Hidden set: 17 test — 15 minggu breakout (6 quiet, 3 normal, 6 viral; bar
  0.2/0.4/0.6, 5 test tiap bar, 6 poin tiap test) + 2 minggu tanpa breakout
  (5 poin tiap test, lolos HANYA dengan list kosong).
- Skor per test: DCG ternormalisasi — pick benar di rank i memberi
  1/log2(i+1); penyebut = jumlah 1/log2(i+1) untuk i=1..max(jumlah pick,
  jumlah breakout). Pick salah di atas pick benar mendorongnya turun;
  pick ekstra di luar jumlah breakout menambah penyebut. Jadi: rank
  menurut P(breakout) menurun, dan HANYA sertakan pick di atas threshold
  kepercayaan — list kosong pada minggu tanpa breakout bernilai 1.0.
- Sinyal yang membedakan breakout dari spike satu hari (dari RULES.txt):
  pertumbuhan berkelanjutan vs spike yang memudar; favorites share dan
  session length menunjukkan staying power (noisy); game baru vs game
  yang memudar setelah launch; minggu viral = drift platform naik,
  jadi ambang harus relatif terhadap distribusi snapshot itu sendiri.
- Beberapa game flat lalu naik setelah snapshot — tidak bisa diprediksi
  dari snapshot; diabaikan (bukan target).
- Batas: 2 detik/test, 1 CPU, 1024 MB, tanpa network; program deterministik
  (dua run harus byte-identik); main.py (Python 3.13) atau main.ts (Node 22).
  Dipilih: main.py — stdlib saja, tanpa dependensi.
- Tie-break: ukuran repo terkompresi (lebih kecil lebih baik), lalu
  penerimaan lebih awal. Jaga repo tetap kecil.
