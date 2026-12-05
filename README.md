# LibreOffice Sunda Tools

Perkakas basa Sunda untuk LibreOffice: kamus éjahan (spellchecker) dan
pamenggal kecap (hyphenation).

> Status: **Phase 0**. Encoding, format `.dic`, packaging, kerangka afiks,
> dan tes dasar sudah dibenahi. Audit morfologi dan penugasan flag masih
> berjalan.

## Eusi paket

- `su_ID.dic` — kamus Hunspell, dihasilkan dari `data/lexicon.tsv`.
- `su_ID.aff` — aturan afiks basa Sunda.
- `hyph_su_ID.dic` — pola pamenggal kecap.
- `data/lexicon.tsv` — sumber utama lema + flag.
- `data/phrases.txt` — frasa multi-kata yang tidak dimasukkan ke `.dic`.
- `data/review_queue.tsv` — entri yang perlu ditinjau (OCR, kata serapan,
  singkatan, kandidat kata Indonesia).
- `vendor/almamang/` — snapshot sumber `hunspell-su` untuk reproduksibilitas.

## Build

```sh
make build   # menghasilkan su_ID.dic dari data/lexicon.tsv
make test    # validasi struktur + tes terima/tolak + cakupan korpus
make oxt     # menghasilkan dist/KamusBasaSunda-<versi>.oxt
```

Tes lookup memerlukan `spylls`:

```sh
pip install -r requirements-dev.txt
```

Tanpa `spylls`, validasi struktur tetap berjalan, tetapi tes lookup dan
cakupan korpus dilewati.

## Sumber data

- [Wikikamus Basa Sunda](https://su.wiktionary.org) — daftar lema.
- Kamus Basa Sunda (Sacadibrata/Satjadibrata) — rujukan kosakata.
- [hunspell-su](https://github.com/almamang/hunspell-su) oleh Taufik
  Rahmadiansyah — leksikon dan kerangka afiks, digunakan di bawah MPL-2.0.
- Kamus Indonesia karya Benitius Brevoort — dasar historis paket ini.

Rincian atribusi dan lisensi ada di [NOTICE.md](NOTICE.md).

## Keterbatasan yang masih diketahui

- Penugasan flag dari sumber masih terlalu longgar. Contoh bentuk yang ikut
  diterima tetapi perlu ditinjau: `diimah`, `kaimah`, `paimah`, `piimah`.
  Daftarnya ada di `data/known_overgeneration.txt`.
- Aturan `N-`/`paN-` baru mencakup beberapa huruf awal; alomorf untuk
  d/g/j/h sudah ditambahkan, tetapi l/m/n/r/w/y dan bentuk khusus masih
  perlu verifikasi.
- Sebagian entri hasil OCR perlu ditinjau. Lihat `data/review_queue.tsv`.
- Pola hyphenation belum divalidasi untuk `é`, `eu`, `ng`, `ny`, dan kata
  ulang.

## Lisensi

Kode dan perkakas mengikuti `LICENSE` (GPL-3.0). Data kamus yang berasal
dari `hunspell-su` memakai MPL-2.0; teks Wiktionary memakai CC BY-SA.
Lihat [NOTICE.md](NOTICE.md).
