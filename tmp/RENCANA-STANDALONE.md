# Rencana Kerja — APK Unity Ninja Saga 100% Local Standalone

Tujuan tunggal: **SATU APK Unity** yang berdiri sendiri (tanpa app eksternal, tanpa download, tanpa server online).

## Status: 2 jalur, 1 blocker

### Jalur B — REBUILD DARI SOURCE (utama, paling bersih)
Jika file "Unity Assets" = project Unity:
1. Buka project di Unity 6000.6.5f1.
2. Tanam semua konten game ke dalam APK:
   - file JS + asset game → `Assets/StreamingAssets/` (ikut tercompile ke dalam APK).
   - copy first-run dari StreamingAssets → `persistentDataPath` (client sudah punya logika path ini).
3. Hilangkan ketergantungan server online:
   - opsi 1: tanam server Node (libnode + payload) ke dalam APK Unity (plugin Android + service) — client tetap bicara ke 127.0.0.1;
   - opsi 2: client sudah punya Jint (JS engine) — kalau semua logika bisa berjalan lokal, server hanya perlu menyajikan data → ganti dengan C# lokal.
4. Build APK → satu file, sign, selesai.

### Jalur A — GABUNG APK TANPA SOURCE (fallback, tanpa Unity project)
1. `apktool d` APK Unity v1.0.
2. Masukkan dari app 0.5: `libnode.so` + `libnodebridge.so` + `libdecrypt.so` (arm64 + armv7), `payload.bin`, smali bootstrap Node (pertahankan nama kelas `com.theforgotten.niggasange.*` — nama itu melekat pada simbol JNI `Java_com_theforgotten_niggasange_*`).
3. Mulai server Node SEBELUM UnityPlayerActivity render (splash/boot service, port 8080/3001).
4. Arahkan client Unity ke 127.0.0.1 (perlu verifikasi mekanisme konfigurasinya — lihat "pertanyaan terbuka").
5. Build ulang dengan apktool, sign dengan kunci sendiri.
6. Risiko: mixed-smali, startup race, signature check (jika ada), upgrade client sulit.

## Yang masih harus dijawab (RE client Unity)
- [ ] Dump string literal metadata v108 yang benar (header format baru — scanner struktural, bukan Il2CppDumper lama).
- [ ] Client Unity bicara protokol apa persisnya ke 127.0.0.1:3000 — socket.io 0.9? AMF? HTTP?
- [ ] Dari mana client mengundudh JS game (skills/*.js dll): persistentDataPath / StreamingAssets / HTTP dari server?
- [ ] Apakah client bisa diarahkan ke 127.0.0.1 tanpa patch (ada settings/config), atau harus di-patch (perlu source / hex edit IL2CPP).

## Langkah berikutnya (urutan)
1. **UNLOCK file "Unity Assets"** (ubah sharing Google Drive → "Anyone with the link") — tanpa ini jalur B mati.
2. Analisis isi "Unity Assets" (apakah project Unity atau hanya asset pack).
3. RE client Unity: dump literal v108 + (jika perlu) Il2CppDumper yang support metadata 108 / custom dump dari global-metadata.
4. Uji hipotesis: jalankan server offline Node (dari payload) di PC/laptop, arahkan client ke IP lokal — buktikan kombinasi client Unity + server offline bekerja.
5. Pilih jalur B (jika source ada) atau A (fallback), eksekusi, build, uji di device Android.
6. Simpan hasil build di GitHub Releases repo ini (APK > 100 MB tidak bisa lewat git biasa).

## Catatan teknis penting
- Sandbox agen: 2 CPU / 8 GB RAM / ~8 GB disk — cukup untuk analisis & git, **tidak** untuk build Unity. Build dilakukan user di PC, atau CI (GitHub Actions + game-ci) jika nanti perlu.
- Semua temuan teknis ada di `tmp/ANALISIS-2026-12-31.md`.
- Workspace agen: folder `tmp/` di repo ini (sesuai kesepakatan).
