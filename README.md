# LibreOffice Sunda Tools

Perkakas basa Sunda untuk LibreOffice: kamus éjahan (spellchecker) dan
pamenggal kecap (hyphenation).

> Status: **2.1.2**. Morfologi afiks disusun ulang dari *Tatabasa Sunda
> Kiwari* (2003); tes terima/tolak, cakupan korpus, dan paket OXT sudah
> berjalan. Audit penugasan flag dan entri masih berkelanjutan.

## Eusi paket

- `su_ID.dic` — kamus Hunspell, dihasilkan dari `data/lexicon.tsv`.
- `su_ID.aff` — aturan afiks basa Sunda.
- `hyph_su_ID.dic` — pola pamenggal kecap.
- `data/lexicon.tsv` — sumber utama lema + flag.
- bentuk kata lema + sublema tunggal-kata dari Kamus Basa Sunda
  Satjadibrata (2005) sudah dimasukkan ke `data/lexicon.tsv`, hanya bentuk
  kata, bukan definisi.
- `vendor/hunspell-su/` — snapshot korpus `hunspell-su` untuk reproduksibilitas.
- `KamusBasaSunda.update.xml` — feed update LibreOffice; `description.xml` menunjuk ke `raw.githubusercontent.com/Ilhamkang/Libre-Office-Sunda-Tools/main/...`.

## Build

```sh
make build   # menghasilkan su_ID.dic dari data/lexicon.tsv
make test    # validasi struktur + tes terima/tolak + cakupan korpus
make oxt     # menghasilkan dist/KamusBasaSunda-<versi>.oxt
```

## Update LibreOffice

Ekstensi mendukung **Tools → Extension Manager → Check for updates**. Sumber update memakai repo `Ilhamkang/Libre-Office-Sunda-Tools` lewat `KamusBasaSunda.update.xml`; unduhan OXT disajikan dari GitHub Release repo sama. Untuk dapat menerima update otomatis, install paket yang memuat `<update-information>`, lalu rilis versi baru dengan tag + asset OXT + update feed diperbarui.

Tes lookup memerlukan `spylls`:

```sh
pip install -r requirements-dev.txt
```

Tanpa `spylls`, validasi struktur tetap berjalan, tetapi tes lookup dan
cakupan korpus dilewati.

## Sumber data

- [Wikikamus Basa Sunda](https://su.wiktionary.org) — daftar lema.
- Kamus Basa Sunda (Sacadibrata/Satjadibrata) — rujukan kosakata.
- R. Satjadibrata, *Kamus Basa Sunda*, cetakan ketiga (2005, Kiblat Buku
  Utama) — lema + sublema (kata tunggal) dipakai tanpa definisi. PDF sumber
  tidak didistribusikan.
- **hunspell-su** oleh Taufik Rahmadiansyah — korpus leksikon, digunakan di
  bawah MPL-2.0. Analisis morfologi dalam proyek ini disusun ulang dari
  *Tatabasa Sunda Kiwari* (2003), bukan dari kerangka afiks sumber korpus.
- Kamus Indonesia karya Benitius Brevoort — dasar historis paket ini.

Rincian atribusi dan lisensi ada di [NOTICE.md](NOTICE.md).

## Keterbatasan yang masih diketahui

- Sebagian penugasan flag dari korpus masih longgar. Bentuk yang sudah
  diketahui salah sekarang masuk `tests/reject.txt`; kasus baru dicatat di
  `data/known_overgeneration.txt`.
- Alomorf `N-` dan `paN-` mengikuti Bagan 3.14 *Tatabasa Sunda Kiwari*,
  termasuk `nga-` untuk l/m/n/ny/r/w/y, `nge-` untuk kata saengang, dan
  varian khusus `nga-` untuk basis berawal `b`.
- Seselan `-ar-`, `-in-`, dan `-um-` tidak bisa dinyatakan sebagai aturan
  `PFX`/`SFX` Hunspell. Bentuk leksikalisasi yang dicontohkan grammar
  didaftarkan sebagai entri eksplisit.
- Awortan vokal (`kabudayaan` → `kabudayan`, `kabupatian` → `kabupatén`)
  juga ditangani sebagai entri eksplisit karena melibatkan perubahan vokal.
- Pola hyphenation belum divalidasi untuk `é`, `eu`, `ng`, `ny`, dan kata
  ulang.

## Lisensi

Kode dan perkakas mengikuti `LICENSE` (GPL-3.0). Data kamus yang berasal
dari `hunspell-su` memakai MPL-2.0; teks Wiktionary memakai CC BY-SA.
Lihat [NOTICE.md](NOTICE.md).
