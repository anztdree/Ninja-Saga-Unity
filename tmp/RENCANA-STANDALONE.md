# Rencana Kerja — APK Unity Ninja Saga 100% Local Standalone (revisi 2026-12-31)

Tujuan tunggal: **SATU APK Unity** yang berdiri sendiri (tanpa app eksternal, tanpa download, tanpa server online).

## Komponen yang sudah ada di tangan (semua terverifikasi)

| Komponen | Isi | Status |
|---|---|---|
| APK Unity v1.0 (`com.ninja.local`) | Engine: Unity 6000.6.5f1 + Jint JS + renderer UI JSON + loader manifest | ✅ repo |
| Pack "Unity Assets" (ZIP 1,2 GB) | `files/` tree: assets 243 MB + ui 1,1 GB + manifest hash | ✅ Drive (terbuka) |
| APK CoreUpdate 0.5 | Server Node offline + payload 513 MB (server 37 MB, db 31 MB, SWF 492 MB) | ✅ MediaFire (payload sudah didecrypt) |
| NinjaSaga-Community-Release (2 GB) | Server "Genjutsu" PHP+Node untuk client Flash + dokumentasi | ✅ Drive |

Yang belum: **tidak ada source project Unity** (file "Unity Assets" ternyata pack konten, bukan project). Semua kerja dilakukan lewat **repackaging APK** (apktool) — tidak butuh source.

## Arsitektur target (satu APK)

```
┌─────────────────── SATU APK ───────────────────────────┐
│ classes.dex                                            │
│  ├─ Boot: salin assets/files/** → persistentDataPath   │
│  ├─ Boot: jalankan Node (libnode) → 127.0.0.1:8080     │
│  └─ UnityPlayerActivity (client Unity)                 │
│ lib/: libunity, libil2cpp, libjint… + libnode + bridge │
│ assets/: data.unity3d (engine) + files/ (pack 1,3 GB)  │
│          + payload server (offline/server + data)      │
└────────────────────────────────────────────────────────┘
   client Unity ⇄ 127.0.0.1 (AMF data + konten files/) — tanpa internet
```

## Langkah eksekusi

**Fase 1 — RE client Unity (jawab 3 pertanyaan):**
1. Protokol & port: client Unity ke 127.0.0.1 mana persisnya (3000? 8080? AMF? socket.io?) — dump literal metadata v108 (scanner struktural) + sniff lalu lintas di emulator.
2. Sumber logika JS (`skills/*.js`, `rig/*.js`): dari `data.unity3d` atau dari server? (bongkar data.unity3d dengan UnityPy)
3. Path konten: apakah client baca `<persistentDataPath>/files/…` (zip pack root bernama `files/` → indikasi kuat) dan apakah ada fallback StreamingAssets.

**Fase 2 — Uji kombinasi (buktikan dulu, baru bangun):**
4. Jalankan server offline Node (payload 0.5) di PC/laptop; arahkan client Unity (APK asli) ke IP lokal (via konfigurasi/patch) → pastikan bisa login, pilih karakter, battle.
5. Jika client Unity ternyata tidak kompatibel dengan server 0.5 (protokol beda), evaluasi: server dari Community-Release (Genjutsu pvp-server port 3000 — port 3000 di string client mengarah ke sini!) atau adapter kecil Node.

**Fase 3 — Bangun satu APK (jalur A, tanpa source):**
6. `apktool d` APK Unity v1.0.
7. Tambahkan ke `assets/`: pack `files/` (1,3 GB) + payload server ter-decrypt (`offline/` ~560 MB) — opsi kompres: simpan sebagai 2 file zip di assets, diekstrak first-run (hemat APK & cepat).
8. Suntik: `libnode.so` + `libnodebridge.so` + smali bootstrap (pertahankan nama kelas `com.theforgotten.niggasange.*` — simbol JNI melekat) + smali/copier first-run + urutan boot: salin file → start Node → baru Unity render.
9. Samakan port (env `NSO_HTTP_PORT`, `pvp_lan_port`, atau patch client) agar client ⇄ server nyambung tanpa patch tambahan.
10. Build apktool, **sign dengan kunci sendiri**, uji di device/emulator (install bersih = tidak boleh minta apa pun dari luar).
11. Publish hasil di **GitHub Releases** repo ini (APK > 100 MB tidak bisa lewat git biasa).

## Risiko & mitigasi
- Startup race (Node belum siap saat client connect) → splash "Menyiapkan server…" + retry connect di boot Unity; server start sinkron di Java sebelum activity.
- Ukuran APK besar (~2 GB) → pertimbangkan split ABI (arm64 saja = −80 MB lib) dan zip+ekstrak first-run.
- Tamper check client (jika ada) → dites saat fase 2; kalau ada, hanya bisa dijawab lewat RE IL2CPP.
- Versi metadata v108 → parser literal custom sudah dimulai (header layout baru; scanner struktural dijalankan di fase 1).

## Urutan tugas berikutnya
1. Dump literal metadata v108 (scanner struktural) → jawab port/protokol/path.
2. Bongkar `data.unity3d` (UnityPy) → cari bundle JS game.
3. Uji server 0.5 di PC + client Unity → bukti konsep.
4. Bangun APK gabungan (fase 3) → sign → uji install bersih.

## UPDATE 2026-12-31 (sesi 4): tanpa PC + bukti backend + toolchain siap

- **User tidak punya PC** → SEMUA dikerjakan di sandbox agent (analisis, patch, repackage, sign); user hanya uji APK jadi di HP via GitHub Releases. Langkah "uji di PC" diganti "uji di sandbox".
- **Backend TERBUKTI jalan**: payload 0.5 `offline/server/index.js` boot sukses di sandbox (Node v24, port 127.0.0.1:8080): `/` 200, `/api/account/current` 200, `/amf` 200, varian ninjasage, 368 token mapping. (php-cgi.exe hanya untuk web panel Windows — tidak dibutuhkan.)
- **Toolchain sandbox siap**: apktool 3.0.3 (work/tools/apktool.jar), uber-apk-signer 1.3.0 (v1+v2+v3), Node v24, Java 21.
- `ws.ninjasage.id` masih hidup (403 via Cloudflare untuk request polos) → user kemungkinan selama ini main online; target offline tetap sama.
- Literal blob ternyata terurut ALFABETIS (membantu patching literal: posisi mudah diprediksi); config keys WebSocket: `ws_host/ws_port/ws_url/ws_urls`.
- Fallback koordinat: strategi ServerUrl = patch literal `https://ws.ninjasage.id` → `http://127.0.0.1:8080/` (sama panjang 23: gunakan `http://127.0.0.1:8080/` + karakter harmless) ATAU pakai mekanisme IsLocalServer bila ketemu. Server Node kita kontrol penuh → bisa terima path apa pun.
- Build toolchain jar disimpan di work/tools/ (bukan repo; bisa diunduh ulang).

## BUILD v0.1 — 2027-01-01 (eksekusi jalur A)

Komposisi APK gabungan yang dibangun:
- Base: `Ninja Local Unity_v1.0.apk` (com.ninja.local, Unity 6000.6.5f1, IL2CPP) — tidak tersentuh logikanya.
- `assets/nso_files.zip` (1,29 GB): pack konten files/ (assets+ui+il2cpp) — diekstrak first-run ke getExternalFilesDir(null) → .../Android/data/com.ninja.local/files/files/{assets,ui,il2cpp}.
- `assets/nso_offline.zip` (21 MB): offline/server (Node) + offline/data (ninjasaga.db) + variant.txt → diekstrak ke getFilesDir().
- `lib/{arm64-v8a,armeabi-v7a}/libnode.so + libnodebridge.so`: runtime Node.js dari app 0.5.
- `classes2.dex` (6,7 KB): `com.ninja.local.NSOBoot` (extract → DB copy → boot JS → NodeBridge.startNode → wait server) + `com.theforgotten.niggasange.NodeBridge` (replika persis kelas JNI 0.5; nama harus sama untuk simbol JNI).
- Injeksi smali: `UnityPlayerGameActivity.onCreate` → invoke-static NSOBoot.onActivityCreate (boot paralel dengan init Unity, tanpa blokir main thread).
- Manifest: + android:usesCleartextTraffic="true" (wajib agar http://127.0.0.1 tidak diblok).
- Patch literal metadata (sama panjang, 23 char): `https://ws.ninjasage.id` → `http://127.0.0.1:8080//` di (1) metadata APK, (2) metadata pack il2cpp (konsisten).
- Patch server index.js: normalisasi `//` di pathname + route fallback file pack (`/...` → NSO_ROOT/files/...) supaya client bisa ambil konten dari server lokal bila lokasi cache meleset.
- Boot JS (dibuat runtime): NSO_ROOT/NSO_CLIENT=ninjasage/NSO_HTTP_PORT=8080/NSO_DATA_DIR=filesDir/data/NSO_DB=filesDir/data/ninjasaga.db + chdir(offline/server) + require('./index.js') — pola identik app 0.5.
- DB: offline/data/ninjasaga.db → filesDir/data/ninjasaga.db (writable; settings.json juga di sana).

Alur boot di device: onCreate → thread nso-boot → [first run] unzip 2 asset → copy DB → tulis __android_boot.js → startNode({"node", bootJs}) → poll http://127.0.0.1:8080/ (maks 90s). Unity init berjalan paralel.

Rencana rilis: sign (uber-apk-signer v1+v2+v3) → GitHub Release `NinjaSaga-Standalone-v0.1` di repo. User uji di HP: install bersih, buka, lihat log/logcat tag NSOBoot bila perlu, laporkan: splash → login → pilih karakter → masuk dunia.

## STATUS: BUILD v0.1 SELESAI & DIRILIS (2027-01-01)

- APK final: `NinjaSaga-Local-Standalone-v0.1.apk` (1,24 GB, 427 entries) — zipalign ✓, signature v2+v3 ✓
- Keystore proyek: `work/build/nso-release.keystore` (alias `nso`, pass `NinjaSagaLocal2027` — untuk SEMUA build mendatang supaya update bisa install tanpa uninstall)
- Rilis: https://github.com/anztdree/Ninja-Saga-Unity/releases/tag/v0.1-standalone (release ID 505952508, prerelease)
- Verifikasi konten APK: classes.dex (injeksi boot) ✓, classes2.dex (NSOBoot+NodeBridge) ✓, nso_files.zip 1,29GB ✓, nso_offline.zip 21MB ✓, libnode+libnodebridge 2 ABI ✓, metadata patch `http://127.0.0.1:8080//` ✓
- Toolchain build: apktool 3.0.3, uber-apk-signer 1.3.0, d8 (build-tools r34), ECJ 3.47.0 (Huawei mirror; repo1 kena 429), android.jar platform-34-ext7

## Checklist uji user (v0.1)
1. Install APK (izinkan sumber tidak dikenal)
2. Buka app — first run ekstraksi ±1-3 menit (abaikan terlihat diam)
3. Cek: layar login muncul? login jalan? karakter bisa dibuat? masuk dunia? battle jalan?
4. Jika gagal: `adb logcat -s NSOBoot` (atau logcat umum) → kirim hasilnya

## v0.2 — ARSITEKTUR SERVER TERBUKA (2027-01-01, feedback user)

Masalah v0.1: server terkunci di APK → bug = rebuild + download 1,2GB. 
Solusi (arah user): **server root di Android/data/com.ninja.local/server/** — bisa dibuka/diedit langsung dari file manager (device user: Android/data terbuka).

Layout v0.2 di device:
```
Android/data/com.ninja.local/server/        ← NSO_ROOT (user-editable!)
├── offline/server/     kode server JS     ← fix bug tanpa rebuild APK
├── offline/data/       DB sumber (seed)
├── data/               DB aktif + settings.json
├── files/              pack konten (bisa ditambal asset dari server asli)
├── boot.json           config opsional {http_port, client, env{...}}
├── boot.log            log boot agent (baca langsung)
├── logs/server.log     console.log server di-tee ke file
├── .seed_offline.ok / .seed_files.ok   marker seed (skip kalau ada → edit user aman)
└── .RESET              buat file ini → boot berikutnya re-seed paksa
```

Perubahan v0.2:
- NSOBoot v2: seed-once + never-overwrite (per-zip marker), .RESET, boot.json config, boot.log, fallback otomatis ke files/server bila Android/data/<pkg>/server tidak writable.
- index.js: console.log/warn/error di-tee ke logs/server.log (user baca runtime error tanpa PC).
- classes2.dex 9,4KB (compile ECJ → d8), sama keystore proyek → update OTA-friendly.
- Sisanya (metadata patch, smali injection, manifest, pack zip) tidak berubah.

## v0.3 — APK RINGAN 136MB + PACK MANUAL (2027-01-01, arah user)

User: pack 1,3GB itu yang berat → diekstrak manual saja; APK siapkan tempatnya; perjelas struktur.
- Pack DIKELUARKAN dari APK → APK v0.3 = **136MB** (10x lebih kecil dari v0.2!)
- NSOBoot v3: buat `server/files/` + tulis `server/BACA-SAYA.txt` + peringatan boot.log bila pack kosong + **auto-patch** `files/il2cpp/Metadata/global-metadata.dat` (byte-replace sama panjang ws.ninjasage.id → 127.0.0.1:8080//) sehingga zip Drive asli user pun langsung cocok.
- Server seed tetap otomatis (21MB). `nso_files.zip` tetap disediakan sebagai asset release (identik zip Unity Assets user).
- Rilis: https://github.com/anztdree/Ninja-Saga-Unity/releases/tag/v0.3-standalone (ID 505992677), asset: APK 136MB + nso_files.zip 1,3GB.
- Struktur final & cara isi pack: lihat release notes + BACA-SAYA.txt di device.

## v1.0.0 — PONDASI (2027-01-01)

Laporan v0.3: force close. Perbaikan (arah user: website log, export file, port 8000, versi paten 1.0.0):
- **Node proses terpisah**: NSOService (manifest android:process=":node") — crash server tidak FC-kan game; START_STICKY
- **Mini Log Website port 8001** (murni Java, hidup walau Node mati): status + view + EXPORT file (browser simpan)
- **Port 8000**: metadata patch 8080→8000 (sama panjang), boot.js NSO_HTTP_PORT=8000, boot.json override
- **Version 1.0.0** (apktool.yml versionCode 2/versionName 1.0.0 — versi disimpan di yml bukan manifest; tanpa kutip!)
- Crash handler Java → files/crash.log; boot.log di server/boot.log sejak baris pertama
- APK 136MB, keystore proyek sama. Rilis: releases/tag/v1.0.0-pondasi (ID 506026081)
- Jika FC berulang: minta isi http://127.0.0.1:8001/ + boot.log + crash.log → tahap persis sebelum mati terlihat

## v1.0.1 — DIAGNOSA BERTAHAP + STRATEGI BARU (2027-01-01)

v1.0.0 masih FC. Diagnosa objektif: manifest/DEX/arsc-storage OK, TAPI aapt2 dump resources menunjukkan 4282 baris beda (arsc di-encode ulang, res path di-renamed) → tersangka utama.
- **Strategi baru (scripts/build_v101.py)**: zip-surgeon dari APK ASLI — arsc/res/byte asli tak disentuh; hanya replace manifest (rebuild apktool, verifikasi aapt xmltree), classes.dex (injeksi), metadata, + tambah classes2/nso_offline/libnode.
- Rilis 3 level tes: (0) APK asli → (1) client-only 80MB (patch endpoint saja) → (2) full 136MB.
- Kunci diagnosa user: TIMING FC (sebelum/saat/sesudah logo Unity), folder server/ terbentuk?, boot.log.

## ROOT CAUSE FC: META-INF/services HILANG (2027-01-01) — FIXED

FC saat klik pertama + Android/data kosong = crash sebelum Activity.onCreate. CRC diff entry-per-entry: 29 entri META-INF hilang dari semua build — termasuk META-INF/services/kotlinx.coroutines.{internal.MainDispatcherFactory,CoroutineExceptionHandler} → ServiceLoader korutina gagal → Dispatchers.Main tidak ada → crash saat init app. FIX: build_v101.py buang HANYA file signature (MANIFEST.MF/*.SF/*.RSA/DSA/EC); META-INF/services + version files dipertahankan. APK v1.0.1 di release sudah ditimpa dgn versi fixed (client-only 80MB + full 136MB). Verifikasi: hilang tinggal 3 file signature, CRC beda tepat 4.

## PONDASI TERBUKTI (2027-01-01) — uji server dgn Python AMF0 client

Sesuai arahan user ("dari pondasi", "server dulu baru client"), server local kini TERBUKTI menangani seluruh alur boot client tanpa device:
- registerUser ✓ → checkVersion ✓ (key+iv) → loginUser ✓ (AES-128-CBC password: key=ASCII __, iv=PKCS5pad(str(_),16), b64; status1 + uid + sessionkey) → getAllCharacters ✓ → characterRegister ✓ (char_id 2942 "TesterNinja") → getCharacterData ✓ (character_data lengkap)
- Boot path resmi: SystemLogin.* (bukan CharacterService utk list/data). Dispatcher: token_map.json + METHOD_ALIASES + readable names.
- Harness: scripts/amf0_test.py (mirror codec SabreAMF server; envelope + AMF0 encode/decode) — reusable utk uji ~90 service lainnya.
- Implikasi: client APK hanya perlu sampai ke endpoint; sisanya terbukti dijawab server. APK v1.0.1-full (fixed META-INF/services) tinggal uji device.

## v1.0.2 — DEX ASLI 100% (2027-01-01)

v1.0.1 masih FC saat klik (Android/data kosong). Bytecode injeksi dicek: SAH. Maka risiko dex round-trip dieliminasi total: apktool d --no-src (classes.dex byte-identical, diverifikasi hash), TANPA injeksi smali; hook = NSOApp (Application, manifest android:name) + guard proses; classes2.dex 9 class; manifest (NSOApp/service :node/cleartext/1.0.0); zip-surgeon (arsc/res asli); META-INF/services fix dipertahankan. Verifikasi aapt + hash semua ✓. Rilis: v1.0.2-aman (506202589). Prioritas sesuai user: mesin/runtime/tools dulu, gameplay service belakangan (server editable on-device + harness amf0_test.py).

## v1.0.2-FIXED: host API sebenarnya = ninjasigma.com (2027-01-02)

User: v1.0.2 TIDAK FC (mesin hidup ✓) tapi masih online. Grep byte-level: 'ninjasage.id' cuma 1x di metadata (socket sekunder). **Host API = literal "ninjasigma.com" (14 char)**. FIX: → "127.0.0.1:8000" (sama panjang) di 22 titik (APK + pack) + NSOService patchPackMetadata 4 pola saat boot. Build ulang via zip-surgeon (dex+arsc asli, META-INF/services ✓), asset release DITIMPA (1 APK, nama NinjaSaga-Local-1.0.0.apk, versi selalu 1.0.0 per aturan user). Bonus temuan: kredensial PlayTest bawaan client (unitytest/unitytest123).
DIAGNOSTIK YANG DIMINTA DARI USER: export http://127.0.0.1:8001/ (status server HIDUP/MATI + boot.log + server.log) — konfirmasi apakah node start di device (fallback ke server asli = gejala server mati).

## FIX FATAL: zip offline/ prefix + log perbaikan (2027-01-02)

boot.log device user: bootNode GAGAL ENOENT __android_boot.js → server Node TIDAK PERNAH start sejak v0.1! Penyebab: nso_offline.zip tanpa prefix offline/. FIX: zip 391 entries dgn offline/ prefix; NSOService log jelas (SEED SELESAI: N file, Server root: path, validasi index.js dgn return early); MiniLogServer 1 halaman gabungan + export tunggal. APK ditimpa di release (1 jenis, versi 1.0.0). client fallback online = gejala server mati.

## SERVER HIDUP DI DEVICE + HTTP/HTTPS SNIFFING (2027-01-02)

boot.log user: SEED SELESAI 322 file, index.js OK, node start, SERVER SIAP 8s, website 8001 hidup → MESIN JALAN. Client masih online (download dari produksi) → 2 penyebab dijawab: (1) zip prefix (sudah fix sebelumnya), (2) skema https → port 8000 kini sniff protokol (0x16=TLS→httpsServer self-signed; else http) — sandbox: http 200, https 200, AMF OK. Index.js butuh tls/{key,cert}.pem (seeded). Release asset ditimpa (1 APK 1.0.0). Minta user: buka app → tunggu → coba login → export log.

## 2 FIX dari log device (2027-01-02, sesi 6)

User tes konektivitas (pack sengaja belum diekstrak): server HIDUP, client masih ke produksi, server.log kosong AMF. FIX: (1) LOCAL_CDN hardcoded 8080 → dinamis (cdn field checkVersion kini benar); (2) request logging lengkap [http] di index.js. APK ditimpa di release. PENTING: export log SETELAH login attempt — logs/server.log kini mencatat SEMUA request. Jika nol request = URL produksi dari sumber tersembunyi (langkah: RE lebih dalam ke NinjaApi/JsonHttp alur URL).
