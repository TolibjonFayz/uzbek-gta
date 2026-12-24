# Blender modellari

O'yindagi hamma mashinalar o'zimizniki (Blender 5.3, oynasiz skriptlar):

| Skript | Nima qiladi |
|---|---|
| `cars.py <id>` | Mashina generatori: 38 ta model (qo'lda sozlangan 7 ta + `art/specs.json` dan avtomatik ~30 ta + politsiya) |
| `import_full.py <id>` | Yuklab olingan modelni (DeLorean, Mazda AZ-1) o'yinga moslash: teksturalar saqlanadi, ~40k ga soddalashtiriladi |
| `common.py` | Umumiy yordamchilar: `rbox`, `cyl`, `place_on` (kuzov sirtiga raycast), `export_glb`, `export_extra`, `render_views` |
| `import_car.py` | Muqobil: yuklab olingan modelni vertex color'ga "pishirib" juda yengil qilish (hozir ishlatilmaydi) |

## Hammasini qayta yasash

```bash
# 1) o'yin spec'larini eksport (vehicles.js -> art/specs.json) — README pastida node buyrug'i
# 2) har bir mashina (art/<id>.glb + art/<id>_lod.glb + art/export/<id>/*.{blend,fbx,obj})
"C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" --background --factory-startup --python tools/blender/cars.py -- mercedes_g63 art [render_papka]
# 3) paket
node tools/pack-blender.js            # art/*.glb -> assets/models/blender.pack.gz
```
Paket o'zgarsa `js/models.js` dagi `blender.pack.gz?v=` raqamini oshiring.

Asl modellar: `import_full.py -- delorean <manba.glb> assets/models/full/delorean.glb` (+ `_lod.glb`).

## O'yinda qanday ishlaydi

- `models.js carModelFor`: `b/<slug(nom)>` bo'lsa o'shani oladi ('Mercedes G63' -> `b/mercedes_g63`); politsiya -> `b/malibu2_police`.
- **LOD**: har mashinaning `<id>_lod` nusxasi (~1,4k uchburchak, g'ildiraklar kuzovda) 42 m dan uzoqda chiziladi.
- **Chizish chaqiruvlari**: `pack-blender.js` oddiy ranglarni (`c:#hex`) bitta `vc` (vertex color) guruhiga
  birlashtiradi — mashina ~9 chaqiruvda chiziladi (avval ~35). Pozitsiya Int16, normal Int8 (hajm ~2x kichik).
- Asl modellar (`spec.full`): GLTFLoader + Draco, o'yin ochilgandan keyin fonda; trafikdagi bitta mashina almashtiriladi.
  LOD fayli teksturasiz — materiallar asl modeldan nom bo'yicha olinadi.

## Generator qoidalari

- Blender'da oldinga = **-Y**, tepaga = +Z (glTF'da +Z oldinga, chap = +X). Model **haqiqiy metrda**.
- Obyektlar: `body` + `wheel-front-left/right`, `wheel-back-left/right` (origin = o'q markazi).
- Material nomlari: `paint` (o'yin rangi), `glass`, `hl`, `tl`; qolganlari o'z rangida (pack'da `vc`).
- Avtomatik profil spec'dan: `wsB/roofF/roofR/rwB` (L/2 ga nisbat), `noseH/hoodH/tailH/roofH`, `ohF/ohR`, `type`.
  Brend panjarasi `BRAND` jadvalida (kidney, single, merc, slim, tiger, cascade, bars).
- Maxsuslar: `g63`, `ambulance`, `police`, `mixer`, `fura`, `tahoe`, `damas`, `svj` (`*_extras` funksiyalar).

## specs.json eksporti

```bash
node -e "const s=new Proxy(function(){},{get:(t,k)=>k==='prototype'?{}:s,construct:()=>s,apply:()=>s});global.window=global;global.G={};global.THREE=s;global.document={getElementById:()=>null,addEventListener(){},createElement:()=>s};require('./js/vehicles.js');const o={};for(const k in G.CAR_SPECS){const v=Object.assign({},G.CAR_SPECS[k]);delete v.colors;o[k]=v}require('fs').writeFileSync('art/specs.json',JSON.stringify(o,null,1))"
```

## v3 — surat bo'yicha chizilgan modellar (cars3.py)

- `car_profiles.py` — har mashinaning o'lchamlari (yon profil, kesim, oyna/fara/panjara konturlari, choklar). Yangi mashina = yangi profil.
- `bash tools/blender/v3.sh <id>` — to'liq model (~120-170k uchburchak) va bosqich renderlari: `art/v3/<id>/` (qutilar, shakl, materiallar, detallar, yakuniy). `--fast` — faqat tez ko'rish.
- `bash tools/blender/v3game.sh <id>...` — o'yin varianti (~22-30k + LOD ~2k) `art/<id>.glb`, keyin `node tools/pack-blender.js` va `js/models.js` dagi `blender.pack.gz?v=` ni oshirish.
- Tayyor: nexia3, cobalt, spark, matiz, malibu2, malibu2_police, damas, onix, monza, tahoe, traverse, hyundai_elantra (CN7), hyundai_sonata (DN8), kia_k5 (DL3), kia_sonet, mercedes_e200 (W213), mercedes_s500 (W222 L), mercedes_maybach, mercedes_g63 (W463), bmw_m5 (F90), bmw_m8 (F92), bmw_x7 (G07), audi_a6 (C8), audi_a8_l (D5), audi_rs7, audi_q7 (4M), audi_rs_q8, vw_polo, vw_jetta, vw_passat, vw_arteon, vw_tiguan, vw_touareg, svj (Aventador SVJ), tez_yordam.
- Yuk mashinalari (betonovoz, fura): `tools/blender/trucks.py <id> <master.glb>` (qismlardan yig'iladi: kabina, rama, qo'sh g'ildirak, baraban/egar), keyin `import_named.py -- <master.glb> art/<id>.glb 16000 --v3`.
- Tez yo'l: `python tools/blender/derive_profile.py <asos> <yangi> L= W= H= WB= FO=` o'xshash profilni yangi o'lchamga moslaydi, keyin brend detallari (panjara, nishon `emblem`, chiroqlar) qo'lda. LOD tekshiruvi: `blender -b --factory-startup --python tools/blender/view_glb.py -- out.png art/<id>.glb art/<id>_lod.glb`.
- LOD ni ham ALBATTA ko'zdan kechiring (uzoqdan): bir marta tomi yirtilgan holda chiqib ketgan. `import_named.py` da `lod_v3()`.

## Shahar buyumlari (city.py)

    bash tools/blender/cb.sh city.py chinor,terak kiosk,metro    # guruhlar parallel quriladi -> art/city/<nom>.glb + <nom>_lod.glb
    bash tools/blender/vc.sh rasm.png 30 kiosk kiosk_lod          # yonma-yon render
    node tools/pack-blender.js art/city city.pack.gz s            # -> assets/models/city.pack.gz

- Har model to'liq va `_lod` (uzoq uchun yengil) nusxada quriladi; soya (AO) `Col` vertex rangiga pishiriladi.
- Material nomlari: `paint` (o'yinda rang beriladi), `glass`, `lamp` (tunda yonadi), `leaf` (rangi vertexda).
- O'yinda qo'yish: `G.prop(nom, x, z, burchak, {s, y, color, tint})` (js/props.js) — instancing, LOD va ko'rinmasa chizmaslik avtomatik.
- Paket o'zgarsa: js/models.js ichidagi `city.pack.gz?v=N` va index.html'dagi `models.js?v=N` ni oshiring.
- Binolar: `city_buildings.py` (panel5, panel9, yangiuy, ofis, minora, minora2, hovli1, hovli2); `win` — deraza, `winlit` — tunda yonadigan deraza.
- Do'kon va stansiyalar: `city_shops.py` (oshxona, choyxona, fastfud, market, benzin, servis, stol, javon, kassa, maydoncha); `ichki` — tunda iliq yorishadigan ichki yuza. `ravoq()` — milliy ravoq.
- Markaz: `city_markaz.py` (temur, hotel, kuranty, arka, monument, teatr, teleminora, favvora); `haykal()` — ellipsoid/quvurlarni voxel remesh bilan bitta haykalga eritadi, `yozuv()` — bo'rtma matn.
- Eski shahar: `city_eski.py` (chorsu, rasta, rasta2, minor, hazrat, kokaldosh); `peshtoq()`, `koshin()`, `minora()`, `gumbaz()` — timuriy me'morchilik qismlari.
- Yirik inshootlar: `city_yirik.py` (humo, bunyodkor, olimp, muzsaroy, magic, charx, megaplanet, vokzal, perron, afrobosh/afrovagon, aeroport, samolyot, istiqlol, sportmaydon, hovuz). Harakatlanadiganlari o'yinda `G.propMesh(nom)` bilan olinadi.

## Kirish ekrani sahnasi (start_scene.py)

    blender -b --factory-startup --python tools/blender/start_scene.py -- art/start/off.png off 1920 110   # faralar o'chiq
    blender -b --factory-startup --python tools/blender/start_scene.py -- art/start/on.png on 1920 110     # faralar yoqilgan
    python tools/start-post.py                                                                              # -> assets/start/*.webp

Sinov uchun kichik kadr: `... -- sinov.png on 800 14` (~15 s). Rasm o'zgarsa index.html va js/start.js dagi `assets/start/*?v=N` ni oshiring.
