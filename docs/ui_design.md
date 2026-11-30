# Arayüz (bist-ui) tasarımı

Durum: **onaylandı** (2026-11-29). Kullanıcı kararları:
- Model–biçim eşlemesi önce ve ayrı (`harness/models.py`); bilinmeyen model varsayılana düşmez, açık
  hata (`--format` ile elle). CLI, eval ve arayüz kullanır.
- Build çıktısı repoya girer; `[ui]` ekstrası (fastapi, uvicorn), npm bir kerelik indirme ve
  package-lock.json onaylı.
- İnceleme: `log.add_review` + `reviews.jsonl` yalnız ekleme (önceki kayıt silinmez/değişmez), zaman
  damgası ve karar; inceleme analiz sonucunu ve replay'i değiştirmez (test).
- RecommendationCard kullanılmaz.
- Arayüz tamamen ayrık: çekirdek (harness, araçlar, eval, research, finetune, bist-ask) arayüz
  paketlerini import etmez; `[ui]` olmadan çekirdek ve bist-ask çalışır (mimari testi).
- Sıra (her adım ayrı commit, çalışır halde): a) models.py, b) arka uç + SSE + sarmalayıcı +
  değişmezlik testi, c) ana ekran (soru, canlı akış, sonuç ve kanıt; demo edilebilir), d) inceleme,
  e) günlük listesi ve replay, f) fmt_v3 fixture'ları ve sözleşme testleri, g) yan yana (isteğe bağlı).

## 0. Değişmez kısıtlar (kullanıcı)

- Her soru harness'ten (`bist.harness.engine.run`) geçer; doğrudan Ollama'ya soru gönderen mod yok.
- Tamamen yerel ve internetsiz çalışma: CDN, uzak font, analitik yok; tüm varlıklar repoda.
- Harness, araçlar, eval ve teacher **davranışı** değişmez; arayüz yalnız harness'i çağırır. FT SHA'ları ve
  altın konuşmalar aynı kalır (testle).
- Tek komut (`bist-ui`), README'de yazılı.
- Arayüz modelden bağımsız: model adı, cevap biçimi, durum/araç adları, uyarı kodları, etiketler sabit
  kodlanmaz; bilinmeyen alan veya durum genel görünümle gösterilir, hata vermez.
- Bileşenler Beautiful UI kütüphanesinden; karşılığı yoksa kütüphanenin görsel diliyle yeni bileşen.

## 1. Kaynak: Beautiful UI (incelendi)

| | Bulgu | Kaynak |
|---|---|---|
| Teknoloji | Next.js 15 (App Router) · React 19 · Tailwind CSS v4 · TypeScript; bileşenler `"use client"` React dosyaları | repo README, package.json |
| Dağıtım | shadcn kayıt defteri (`npx shadcn add https://www.beautifului.dev/r/<ad>.json`) veya kopyala-yapıştır; ortak temel `app/globals.css` (`@theme` belirteçleri: `ink`, `line`, `field`, `rounded-control`, `rounded-window`, `shadow-btn` …) zorunlu | site kod penceresi, README |
| Lisans | **MIT**, "Copyright (c) 2026 Shane Levine"; ek atıf koşulu yok, MIT gereği telif ve izin metni kopyalarda bulunmalı | github.com/slev12397/beautiful-ui/blob/main/LICENSE, beautifului.dev/license |
| Bağımlılıklar | react, react-dom; `liveline` 0.0.7 (MIT, çalışma zamanı bağımlılığı yok; InsightCards), `glimm` 0.3.x (MIT; PromptBar), `iconoir-react` (MIT), `class-variance-authority`, `clsx`, `tailwind-merge` (MIT; atoms/Button). `@central-icons-react` **ücretli** (yalnız SidebarNav) | npm kayıt defteri |
| Fontlar | Inter, JetBrains Mono (`next/font/google`) | app/layout.tsx |
| Uzak kaynaklar | LoadingState "Surfer" varyantı Vercel Blob videosu; demo verisinde dış bağlantılar (`<a href>`); bileşenlerde `fetch` yok | kaynak dosyalar |
| Veri | Bileşenler props alır; varsayılanları gömülü demo sabitleri. Bazı alt parçalar props'a bağlı değil (InsightCards karuseli `<Card/>`'ı props'suz çizer; RecordsTable sütunları `COLUMN_META`; PromptBar modelleri `MODELS`; Flowchart koşul kartı) | kaynak dosyalar |

Repo'ya giriş: bileşen dosyaları sabit bir commit'ten (`slev12397/beautiful-ui@<sha>`) **olduğu gibi**
`ui/src/vendor/beautiful-ui/` altına kopyalanır (ayrı commit; uyarlamalar sonraki commit'lerde diff
olarak görünür). Her dosyanın başına kaynak yolu, commit SHA'sı ve "MIT, Copyright (c) 2026 Shane
Levine" yorumu eklenir; `ui/src/vendor/beautiful-ui/LICENSE` tam MIT metni; kök `THIRD_PARTY_NOTICES.md`
tüm üçüncü taraf lisansları (Beautiful UI, React, Tailwind, Vite, liveline, glimm, iconoir, cva/clsx/
tailwind-merge, Inter ve JetBrains Mono OFL-1.1). Uyarlanan dosyalar `ui/src/vendor/beautiful-ui/ADAPTED.md`
içinde tek tek listelenir (ne değişti, neden).

## 2. Teknoloji yığını ve gerekçe

| Katman | Seçim | Gerekçe |
|---|---|---|
| Ön yüz | **Vite + React 19 + TypeScript + Tailwind v4** (statik SPA) | Kütüphane React 19 + Tailwind v4; bileşenler Next'e özgü API kullanmıyor (`next/font` yalnız layout'ta). Next.js sunucusu gerekmez; statik build Python'dan servis edilir, demo günü node gerekmez |
| Fontlar | `@fontsource/inter`, `@fontsource/jetbrains-mono` (OFL) npm paketlerinden; Vite woff2'leri build'e gömer | `next/font/google` (uzak) yerine yerel dosya |
| Arka uç | **FastAPI + uvicorn**, yalnız `127.0.0.1`; canlı olaylar **SSE** (`StreamingResponse`, ek kütüphane yok) | Harness Python; tek süreç; SSE tek yönlü akış için yeterli, WebSocket gerekmez |
| Bağımlılık | Yeni isteğe bağlı grup `pip install -e ".[ui]"` (fastapi, uvicorn); `requirements-lock.txt` güncellenir | Çekirdek ve eval bağımlılıkları değişmez |

**Build çıktısı repoya girer** (önerilen): `npm run build` → `src/bist/ui/static/` (yaklaşık 0,5–1 MB).
Demo makinesinde yalnız Python gerekir. Bayatlık koruması: build `static/build_info.json`'a `ui/src`,
`package-lock.json` ve vendor dosyalarının SHA-256'sını yazar; pytest kaynak özetini yeniden hesaplar,
farklıysa "npm run build çalıştır" diye düşer. `node_modules/` Git dışı. Geliştirmede bir kez internet
gerekir (`npm ci`); çalışma zamanında gerekmez.

Bu bilgisayar: node v22.14.0, npm 11.4.2 (yeterli). Ollama'da yüklü: bist-ft, qwen3:4b-instruct-2507-q4_K_M,
qwen3:4b, qwen2.5:7b, qwen2.5:3b. fastapi/uvicorn kurulu değil.

## 3. Klasör yapısı

```
src/bist/ui/                 # arka uç (Python paketi; yalnız bist.harness'i çağırır)
    __init__.py
    server.py                # FastAPI uygulaması, CSP başlıkları, statik dosyalar
    events.py                # EventModel: modeli saran canlı olay yayıcı (engine'e dokunmaz)
    runs.py                  # koşu kuyruğu (tek GPU: aynı anda bir koşu), SSE kanalları
    view.py                  # veri katmanı: sonuç/günlük -> görünüm modeli (genel, modelden bağımsız)
    charts.py                # zarftan grafik verisi (alan kalıbıyla, araç adıyla değil)
    reviews.py               # insan incelemesi: harness.log.add_review + reviews.jsonl geçmişi
    cli.py                   # bist-ui komutu
    static/                  # Vite build çıktısı (Git'te) + build_info.json
ui/                          # ön yüz kaynağı
    package.json, package-lock.json, vite.config.ts, tsconfig.json, index.html
    src/
        vendor/beautiful-ui/ # kütüphane dosyaları (atoms/, primitives/, globals.css), LICENSE, ADAPTED.md
        app/                 # sayfalar ve yerleşim (yalnız kütüphane bileşenlerini birleştirir)
        components/          # kütüphane dışı bileşenler (§6 listesi)
        data/                # API istemcisi ve görünüm modeli tipleri (view.py ile aynı şema)
        main.tsx
tests/fixtures/ui/
    logs_fmt_v2/<analysis_id>/   # bist-ft gerçek günlükleri (seçilmiş, §9)
    logs_fmt_v3/<analysis_id>/   # bist-ft2 biçimli öğretmen konuşmaları (generator_v2 + log.write)
```

Mimari testi (`tests/test_architecture.py`) genişler: `bist.ui` yalnız `bist.harness` ve `bist.config`'i
import eder (`bist.tools`, `bist.datastore`, `bist.analytics` doğrudan yok; zarflar günlükten okunur);
ağ yalnız Ollama istemcisi (yerel) üzerinden.

## 4. Engine'e dokunma şekli

**Canlı olaylar engine değişmeden alınır.** `engine.run(question, model, …)` her model turunda
`model.act(messages, tools, state, ctx)` çağırır. CLI bugün bunu `Progress` sarmalayıcısıyla kullanıyor.
`bist.ui.events.EventModel(inner, emit)` aynı yöntemle:

1. Her `act` çağrısında `messages` listesinin önceki çağrıdan beri eklenen kısmını olay olarak yayar.
   Örnekler: harness mesajları (router satırı, veri kalitesi, durum mesajları), araç sonuçları,
   ENTITY_MISMATCH/REPEATED_ARGUMENTS araç mesajları, [DÜZELT]. Yeni zarflar `ctx.records`'tan gelir
   (eid + tam zarf). İlk çağrıda `ctx.route` da yayılır.
2. `inner.act`'i çağırır, dönen turu (araç çağrısı veya metin, süre, `metrics`) yayar, **aynı nesneyi
   değiştirmeden döndürür**.
3. Koşu bitince kalan mesajlar ve sonuç nesnesi yayılır; `harness.log.write` ile günlüğe yazılır.

Olay türü mesajın rolünden (`user` / `assistant` / `tool`), `tool_calls`'tan ve sonuç nesnesindeki
`calls[].code`'dan çıkarılır. Metin önekleri arayüzde değil arka uçta, harness'in kendi yardımcılarıyla
sınıflanır (`format.is_correction`, `format.WORDS[lang]`). Tanınmayan mesaj `generic` olayıdır.

Değişmezlik testi: altın S1–S5 (TR/EN) öğretmen konuşmaları `EventModel` ile ve onsuz koşulur; sonuç
nesneleri birebir aynı olmalı.

Ayrı bir `on_event` kancası **gerekmiyor**. Sarmalayıcı bir olayı yakalayamazsa (ör. RISK_GATE anı)
önerilecek kanca şudur: `engine.run(..., on_event=None)`, varsayılan None, yalnız `emit` çağırır,
dönüş değeri kullanılmaz. Şu an gerek görülmedi: gate ve doğrulama son cevap turundan hemen sonra
sonuç nesnesinde gelir.

**Harness'e tek ekleme (onay gerekli): model–biçim eşlemesi.** Bugün `engine.run(fmt=…)` varsayılanı
fmt_v2. CLI ve eval biçim vermiyor, yani bist-ft2 bugünkü kodla fmt_v2 alır. Bu, Faz 7 bist-ft2
ölçümünü de bozar. Öneri `src/bist/harness/models.py`:

```python
MODEL_FORMATS = {"bist-ft": FORMAT_V2, "bist-ft2": FORMAT_V3}   # tek tanım yeri
def format_for(model: str) -> str   # ":latest" atılır; bilinmeyen/base -> FORMAT_VERSION (fmt_v2)
```

Kullananlar: `bist-ui`, `bist-ask` (CLI) ve Faz 7 eval betikleri (`run_open_eval`, `run_step_eval` …).
bist-ft ve base için sonuç fmt_v2 kalır, davranış değişmez. FT SHA, altınlar ve mevcut eval kayıtları
aynı kalır (testle). Arayüz yalnız model adını gönderir; biçimi `format_for` seçer ve sonuçta görünür.

**Model listesi:** `GET /api/models`, Ollama'nın yerel `/api/tags` listesi (harness'in `ollama`
istemcisiyle). Her model için `format_for` sonucu döner. bist-ft2 `ollama create` ile yüklenince
arayüz değişmeden listede görünür. Varsayılan model `llm.DEFAULT_MODEL`.

**İnsan incelemesi:** mevcut `harness.log.add_review(aid, decision, reason)` kullanılır (ACCEPT |
MODIFY | REJECT; `log.json` `human_review` alanı). Ek olarak `logs/<aid>/reviews.jsonl` her kararı ve
notu zaman damgasıyla ekler (geçmiş; `add_review` son kararı tutar). "Not ekle" karar değiştirmeden
yalnız `reviews.jsonl`'a yazar. Replay `human_review`'u okumadığı için replay sonucu değişmez.

## 5. Sonuç nesnesi sözleşmesi (arayüzün dayandığı şema)

Kaynak: `engine.run` dönüşü + `harness.log.write` eklentileri (`logs/<aid>/log.json`), `messages.json`,
`envelopes/E<n>.json`. Arayüz **yalnız** bunları okur.

| Alan | Tip | Not |
|---|---|---|
| `analysis_id`, `analysis_date`, `data_fingerprint` | str | log.write |
| `meta` | dict | format, system, procedural_version, commit, model, source/eval… (serbest anahtarlar) |
| `format` | str | `harness_fmt_v1` / `v2` / `v3` (bilgi; görünüm buna dallanmaz) |
| `system`, `model`, `id`, `setup`, `as_of`, `lang`, `question` | str | `model` eski günlüklerde yok → `meta.model` → "—" |
| `route` | dict | question_type, tickers, group, start/end, signals, plan, unsupported_requests … (anahtar-değer olarak çizilir) |
| `decisions[]` | {index, state, train, tools[], context_tokens, schema_tokens} | durum izi |
| `turns[]` | {state, …metrics} | süre/token (serbest anahtarlar) |
| `calls[]` | {state, name, arguments, model_arguments?, eid?, code?, gate?, extra_calls?, harness_normalized?} | `eid` yoksa çalıştırılmadı (ENTITY_MISMATCH, REPEATED_ARGUMENTS, izin dışı); `code` hata kodu |
| `harness_calls[]` | {eid, tool, arguments} | veri kalitesi, compare_strategies |
| `envelopes[]` | {eid, tool} | tam zarf `envelopes/E<n>.json`: tool, version, params, result, warnings[{code, message…}], gate, sources |
| `gate` | dict \| null | gate, labels{primary, labels, forbidden, reasons}, required_warnings, eids … |
| `failed_states[]`, `invalid_calls[]` | list | |
| `validations[]` | {ok, hard[], soft[], label, info?} | cevap başına |
| `answers[]`, `final`, `delivered` | str | `delivered` kullanıcıya giden metin |
| `delivered_by` | str | model / harness_template / validator_fallback / cancelled; eski günlükte yok → "model" |
| `rejected`, `truncated`, `interrupted` | bool | eski günlükte yok → false |
| `human_review` | str \| dict | "PENDING"/"REQUIRED" ya da {status, reason, date} (add_review) |
| `messages.json` | [{role, content, tool_calls?, tool_name?}] | tam akış |
| *(diğer)* | herhangi | "Diğer alanlar" altında JSON olarak gösterilir |

**fmt_v2 ve fmt_v3 farkı:** sonuç nesnesinin şeması **aynı**. Biçim yalnız `messages` içeriğini
değiştirir: fmt_v3 durum mesajlarına "Sorudan …" satırlarını ekler. Arayüz mesaj metnini olduğu gibi
gösterdiği için ayrım gerekmez; `format` alanı bilgi olarak gösterilir. fmt_v1 (97 eski günlük) ve
alan eksik eski fmt_v2 günlükleri (114 günlükte delivered_by/truncated/interrupted, 498'inde model yok)
için varsayılanlar tablodaki gibidir. Cevap bölümleri (kısa cevap/kanıt/uyarılar/etiket), arka uçta
`format.WORDS[lang].sections` ile ayrılır; ayrılamazsa ham metin gösterilir. Kanıt satırındaki
E-kimlikleri sabit bir kalıpla değil, `envelopes[].eid` listesindeki kimliklerin metinde geçtiği
yerlerden bulunur.

**Görünüm modeli (`view.py` → JSON, ön yüzün tek girdisi):** `header` (soru, tarih, model, biçim,
kurulum, dil), `route` (anahtar-değer), `timeline[]` (sıralı olaylar: `kind` ∈ {harness, state,
call, tool_result, harness_tool_message, correction, answer, generic}, `state`, `text`, `eid?`,
`code?`, `raw`), `envelopes{eid: tam zarf}`, `answer{sections | raw, eids_in_text}`, `gate`,
`validations`, `review{status, history[]}`, `charts[]`, `extra{bilinmeyen alanlar}`. Ön yüz `kind`'ı
bilmiyorsa `generic` çizer.

## 6. Ekranlar ve bileşen eşlemesi

| Ekran parçası | Beautiful UI bileşeni | Veri | Uyarlama |
|---|---|---|---|
| Yan menü (Soru, Geçmiş, Karşılaştır) | **SidebarNav** | sayfalar, son analizler (`recents`) | ücretli `@central-icons-react` → `iconoir-react` (README'nin önerdiği değişim) |
| 1. Soru girişi | **PromptBar** (`demo={false}`, `onSend`) | soru | model menüsü gömülü `MODELS` yerine prop (`/api/models`); `@` kaynak ve `/` komut menüleri kapalı |
| 1. Model ve kurulum seçimi | **GlideMenu** (+ atoms/Button) | Ollama modelleri, `format_for`, kurulumlar (C/D, harness'in `SETUPS`'ından) | yok |
| 1. Dil | atoms/**ValuePill** | `route.lang` (otomatik, salt gösterim) | yok |
| 2. Bekleme | **LoadingState** (Drive/Dots) | geçen süre | "Surfer" (uzak video) kaldırılır |
| 2. Router sonucu, harness satırları | **ThinkingState** (Steps) | `route` anahtar-değer, harness olayları | yok |
| 2. Durumlar (plan ilerleyişi) | **TaskRows** | `decisions`/olaylar: durum, çağrı sayısı, done/running/failed | durum adları veriden; zaman çizelgesi (TICKS) yerine olay sırası |
| 2. Araç çağrıları | **ToolChips** | `calls`: ad, argümanlar, eid/kod; tıklayınca ayrıntı | ikon eşlemesi genel (çalıştı / çalıştırılmadı / hata), araç adına göre değil |
| 2. ENTITY_MISMATCH, REPEATED_ARGUMENTS | **ToolChips** satırı + atoms/**ValuePill** (orange) | `calls[].code`, harness mesajı | yok |
| 2. [DÜZELT] turu | **ThinkingState** satırı (Reasoning) | düzeltme mesajı, ilk cevap | yok |
| 2/3. Zarf JSON'u, parametreler | **CodeBlock** (Code) | tam zarf / argümanlar (`to_json` biçimi) | yok |
| 3. Kısa cevap + kanıt satırları | **StreamingText** (`loop={false}`) | `answer.sections`; `cite` = E-kimliği; `sources` = zarflar (ad = araç, alan = eid) | kaynak görseli/bağlantısı yerine zarf açma (tıklama → CodeBlock) |
| 3. Uyarılar, RISK_GATE, etiket | atoms/**ValuePill** + **EntityChip** | `gate`, zarf uyarı kodları, `labels.primary` | yok (ton: gate'e göre genel eşleme PASS→green, uyarılı→orange, UNSAFE→red; bilinmeyen→neutral) |
| 3. Doğrulayıcı sonucu | **TaskRows** (List) | `validations[]`: ok/hard/soft/info | yok |
| 3. Grafik (ör. isabet ve taban oranı) | **InsightCards** kabuğu + **AllocationCard** (DOM çubukları) | `charts.py`: zarftaki yüzde çiftleri | karusel sayfalarına props geçirilir (bugün `<Card/>` props'suz); liveline zaman serisi gerektirdiği için kategorik karşılaştırmada AllocationCard |
| 3. Akışın şeması (isteğe bağlı) | **Flowchart** | plan durumları sırası (router → durumlar → RISK_GATE → doğrulayıcı) | yalnız adım kartları; gömülü koşul kartı kullanılmaz |
| 4. İnsan incelemesi | **ApprovalCard** (radio: Onayla / Reddet / Değiştir) + **PromptBar** (not) | `human_review`, `reviews.jsonl` | seçenek metinleri dil dosyasından |
| 5. Geçmiş analizler | **RecordsTable** | `logs/*/log.json` özetleri (soru, tarih, model, kurulum, etiket, delivered_by, inceleme) | gömülü `COLUMN_META` yerine `columns` prop'u; "strength" sütunu kullanılmaz |
| 5. Replay sonucu | **TaskRows** (zarf başına aynı/farklı, router, RISK_GATE, doğrulama) + **CodeBlock** (Diff, fark varsa) | `harness.log.replay` | yok |
| 6. Base ↔ FT yan yana | 3. ekranın bileşenleri iki sütunda (yeni bileşen yok) | iki koşu (sırayla; tek GPU) | yok |

Kullanılmayanlar: RecommendationCard (güven ölçeri; etiket bir yatırım önerisi gibi okunabilir,
kural ihlali riski), Fine-tune Card (tasarım özelliği düzenleyici; karşılığı yok), ChatComposer
(sahte zamanlı cevaplar; cevap harness'ten gelir), ContextCards/DiffTable/FilterTable/Search/
SelectionActions/AgentScreen (gerek yok; DiffTable replay farkında yedek).

**Kütüphane dışı yazılacak bileşenler** (kütüphanenin belirteçleriyle: `ink*` renkleri, `line`,
`field`, `rounded-control`/`rounded-window`, `shadow-btn`, 11–13 px tipografi, aynı boşluk ölçeği):

| Bileşen | Neden |
|---|---|
| `DateField` (analiz tarihi) | Kütüphanede tarih/metin alanı yok (PromptBar yalnız serbest metin). Yerel `<input type="date">`, belirteçlerle stillenir; `as_of` sınırı (≤ 2026-09-10) arka uçta `check_as_of` ile denetlenir |
| `AppLayout` (sayfa ızgarası) | Kütüphane bileşenleri tek tek; uygulama kabuğu (yan menü + içerik + sağ panel) yok |
| `ErrorNotice` (Ollama kapalı, model yok, koşu hatası) | Kütüphanede hata/uyarı bandı yok; CLI'nin `check_ollama` metnini gösterir |
| `KeyValue` (genel alan görünümü) | Bilinmeyen alanlar ve router sözlüğü için; ThinkingState satırına sığmayan iç içe veride CodeBlock'a düşer |

## 7. Modelden bağımsızlık kuralları

- Ön yüzde model adı, durum adı, araç adı, uyarı kodu, etiket listesi **yok**; hepsi API'den gelir.
  Test: `ui/src` ve `src/bist/ui` içinde `PLANS` durum adları, kayıt defterindeki araç adları,
  etiketler, uyarı kodları ve model adları aranır; geçerse test düşer (fixture ve testler hariç).
- Sabit olan yalnız sözleşme alan adlarıdır (§5) ve arayüz metinleri (TR/EN dil dosyası).
- Bilinmeyen `kind`, alan veya durum → genel görünüm (KeyValue/CodeBlock); hata fırlatılmaz.
- Grafikler araç adına göre değil, zarf alan kalıbına göre seçilir (ör. aynı nesnede `*_rate*_pct`
  ve `base_*rate*_pct`); kalıp yoksa grafik yok. Grafikteki her sayı zarftaki değerin kendisidir
  (yuvarlama ve birim zarftan); grafik yanında kaynak yolu (`E3 result.summary.5…`) gösterilir.

## 8. Çevrimdışı güvence

- Build: harici URL yok; fontlar ve ikonlar pakete gömülü; kaynak haritası dışarıya işaret etmez.
- Sunucu yalnız `127.0.0.1`'e bağlanır. Her yanıtta CSP: `default-src 'self'; connect-src 'self';
  img-src 'self' data:; font-src 'self'; style-src 'self' 'unsafe-inline'` (tarayıcı düzeyinde dışarı
  istek engellenir).
- Kütüphane demo verisindeki dış bağlantılar ve uzak video kaldırılır (ADAPTED.md).
- Test: `static/` içinde `http(s)://` geçen her dize taranır (izinli liste: yalnız lisans metinlerindeki
  adresler, çalıştırılmayan yorumlar); CSP başlığı test edilir.
- Analitik, e-posta, telemetri yok (kütüphanenin `components/site/` kısmı alınmaz).

## 9. Test planı

| Test | İçerik |
|---|---|
| Sözleşme (fmt_v2) | `tests/fixtures/ui/logs_fmt_v2/`: bist-ft gerçek günlüklerinden seçilmiş ~12 analiz. Seçim: model / harness_template / validator_fallback / iptal; ENTITY_MISMATCH, REPEATED_ARGUMENTS, [DÜZELT]; TR/EN; alanı eksik eski günlük; fmt_v1 günlüğü. Hepsi `view.py`'den hatasız geçer; her mesaj, çağrı ve zarf görünüm modelinde yer alır (veri düşmez) |
| Sözleşme (fmt_v3) | `tests/fixtures/ui/logs_fmt_v3/`: `generator_v2` öğretmen konuşmaları (20 alt tür, TR+EN, ENTITY_MISMATCH ve A4 karşıt örnek varyantları) `harness.log.write` ile günlüğe yazılır. Aynı denetimler. Not: `eval/golden/golden_v3.json` konuşma değil, beklenen cevap setidir. fmt_v3 konuşmaları bu yüzden onu üreten öğretmenden (generator_v2) alınır |
| Bilinmeyen veri | fixture'a bilinmeyen alan, durum, araç, uyarı kodu ve olay türü eklenir → genel görünüm, hata yok |
| EventModel değişmezliği | Altın S1–S5 TR/EN: sarmalayıcıyla ve onsuz sonuç birebir aynı; olay sırası mesaj sırasıyla aynı |
| API | FastAPI TestClient: modeller (Ollama sahte), koşu + SSE (betikli model), geçmiş listesi, zarf, inceleme yazımı (`add_review` + `reviews.jsonl`), replay, as_of > 2026-09-10 → LOOK_AHEAD hatası |
| models.format_for | bist-ft → v2, bist-ft2 → v3, `:latest` ekli ad, bilinmeyen → v2; bist-ft verisi yeniden üretimi aynı (ft_cmp), altınlar aynı |
| Modelden bağımsızlık | §7 sabit ad taraması |
| Çevrimdışı | §8 URL taraması ve CSP |
| Build güncelliği | `build_info.json` kaynak özeti = yeniden hesaplanan |
| Ön yüz (isteğe bağlı, npm) | `vitest`: görünüm modeli fixture JSON'larıyla bileşen çizimi; pytest'e bağlı değil |
| Elle | `bist-ui` ile bist-ft canlı soru (TR ve EN), ENTITY_MISMATCH sorusu (W10), inceleme, replay; tarayıcı ağ sekmesinde dışarı istek yok |

## 10. Tek komut

`bist-ui` (pyproject `[project.scripts]`) arka arkaya şunları yapar:

1. Ollama'yı denetler (kapalıysa açıklama yazar, arayüz yine açılır, "Ollama kapalı" bandını gösterir).
2. `127.0.0.1:8765`'te sunucuyu başlatır.
3. Tarayıcıyı açar (`--no-browser` ile kapatılır).

README'ye kurulum (`pip install -e ".[ui]"`), komut ve geliştirici notu (`npm ci; npm run build`)
eklenir.

## 11. Commit planı ve tahmini süre

| # | Commit | Süre (tahmini) |
|---|---|---|
| 1 | `docs(ui)`: bu belge (onaylı hali) | — |
| 2 | `feat(harness)`: `models.format_for` + CLI kullanır (bist-ft/base davranışı aynı; FT SHA ve altın testleri) | 0,5 sa |
| 3 | `chore(ui)`: Vite/React/Tailwind iskeleti, fontsource fontları, THIRD_PARTY_NOTICES, `[ui]` bağımlılıkları | 1 sa |
| 4 | `chore(ui)`: Beautiful UI dosyaları sabit commit'ten **değiştirilmeden** + LICENSE | 0,5 sa |
| 5 | `feat(ui)`: arka uç (server, events, view, reviews, charts) + fixture'lar + sözleşme ve API testleri | 3 sa |
| 6 | `feat(ui)`: vendor uyarlamaları (ADAPTED.md) + ekran 1–3 | 3 sa |
| 7 | `feat(ui)`: ekran 4 (inceleme) ve 5 (geçmiş, replay) | 2 sa |
| 8 | `feat(ui)`: ekran 6 (yan yana) | 1 sa |
| 9 | `build(ui)`: static build + `bist-ui` + README + çevrimdışı/bayatlık testleri | 1 sa |

Toplam yaklaşık 12 saat çalışma; her commit öncesi `ruff format . ; ruff check . ; pytest` ve
`git diff --stat`. Eğitim Colab'da sürerken GPU yerelde boş; canlı denemeler bist-ft ile yapılır.

## 12. Onay gereken kararlar (onaylandı, yukarıdaki kararlar)

1. Harness'e `models.py` (model–biçim eşlemesi) eklenmesi ve CLI ile eval betiklerinin kullanması. bist-ft
   ve base davranışı aynı kalır. Bu olmadan bist-ft2 fmt_v2 ile koşar.
2. Build çıktısının repoya girmesi (`src/bist/ui/static/`).
3. Yeni bağımlılıklar: Python `[ui]` (fastapi, uvicorn); npm tarafında bölüm 1–2'deki paketler.
   Kurulum ve Beautiful UI dosyalarının sabit commit'ten indirilmesi bir kez internet ister.
4. İnceleme kaydı: `add_review` (log.json) + `logs/<aid>/reviews.jsonl` geçmişi. "Onayla / Reddet /
   Değiştir" seçenekleri ACCEPT / REJECT / MODIFY'a karşılık gelir; not tek başına da eklenebilir.
5. Kullanılmayacak bileşenler, özellikle RecommendationCard (bölüm 6 gerekçesi).

## 13. Uygulama notları

- **(a) 225d67e** `harness/models.py`; **(b) 4d12bc4** arka uç (`src/bist/ui/`: server, runs, events,
  view, cli), SSE, `EventModel`; sarmalayıcıyla/sarmalayıcısız 11 senaryo × 2 dil sonuç birebir aynı.
  Canlı sonuç görünümü günlükten kurulur (canlı = sonradan açılan analiz).
- **(c)** ön yüz `ui/` (Vite 8, React 19, Tailwind 4), build `src/bist/ui/static/` (≈0,8 MB, yalnız
  latin ve latin-ext font alt kümeleri). Beautiful UI sabit commit 44a274e'den değiştirilmeden
  alındı (79ab5fb), uyarlamalar `ui/src/vendor/beautiful-ui/ADAPTED.md`.
- **Tasarımdan sapma:** §6'daki grafik için AllocationCard yerine kütüphane dışı `RateBars`. Neden:
  AllocationCard bir bütünün parçalarını çizer (genişlikler toplamı %100); isabet ve taban oranı
  bağımsız iki orandır, aynı çubukta parça gibi gösterilirse yanıltır. liveline zaman serisi ister.
  RateBars aynı belirteçlerle iki bağımsız çubuk ve kaynak yolu (E-kimliği + zarf yolu) gösterir.
- Kütüphane bileşenleri demo zamanlamasıyla (sabit animasyon sırası) yazılmış; canlı veri için
  geriye uyumlu prop'lar eklendi (ThinkingState `working`, ToolChips `instant`/`onSelect`,
  StreamingText `instant`/`onSource`, TaskRows `failed`, PromptBar model listesi ve `tools`).
- Testler: `tests/test_ui_static.py` (build güncel, dış adres yok, ön yüz ve arka uç kodunda model/
  durum/araç/etiket adı yok), `tests/test_ui_api.py`, `tests/test_ui_events.py`, mimari testi.
- Elle: bist-ft ile canlı soru (TR) tarayıcıda; tüm istekler 127.0.0.1, konsol hatası yok.
- **(d)** İnsan incelemesi `src/bist/ui/reviews.py` + `POST /api/analyses/{aid}/review`: karar
  `harness.log.add_review` ile (ACCEPT/REJECT/MODIFY, sunucudan), her kayıt `reviews.jsonl`'a yalnız
  ekleme (zaman damgası UTC, karar, not, sonraki durum); karar yoksa yalnız not, durum değişmez.
  Ön yüz ApprovalCard (1: karar + "Yalnız not", 2: not), geçmiş ThinkingState satırları. Test
  `tests/test_ui_reviews.py`: önceki satırlar bayt bayt aynı, log.json'da yalnız `human_review`
  değişir, mesajlar/zarflar aynı, replay sonucu aynı. Elle: canlı koşuda yalnız not kaydı.
- **(e)** Günlük listesi `GET /api/analyses` (yeniden eskiye, `q` metin süzgeci, okunamayan günlük
  atlanır, özetler değişiklik zamanına göre önbellekte) ve `POST /api/analyses/{aid}/replay`
  (`harness.log.replay`; satırlar: çalıştırılan her zarf aynı/farklı + zarfa bağlanmayan farklar).
  Ön yüz: başlıkta SegmentedControl (Soru | Geçmiş), RecordsTable (salt okunur; ad hücresi analizi
  açar; sütun başlıkları ve inceleme etiketleri prop), kayıtlı analiz canlı akışla **aynı**
  bileşenlerle (zaman çizelgesi aynı indirgeyiciden geçer: `liveFromView`), inceleme ve replay
  (TaskRows). Arayüzden başlatılan koşularda model adı `canonical` ("bist-ft:latest" -> "bist-ft").
  Elle: 884 günlük listelendi, THYAO analizi açıldı, replay AYNI.
- **(f)** Sözleşme fixture'ları `tests/fixtures/ui/make_fixtures.py`: `logs_fmt_v2/` 9 gerçek günlük
  (bist-ft model/şablon/doğrulayıcı yedeği cevabı, ENTITY_MISMATCH + REPEATED_ARGUMENTS, [FIX], EN,
  alanı eksik eski temel model günlüğü, fmt_v1, arayüz koşusu + reviews.jsonl); `logs_fmt_v3/` 44
  öğretmen konuşması (generator_v2: 20 alt tür × TR/EN + ENTITY_MISMATCH, wrong_p, wrong_direction,
  wrong_correlation; model adı bist-ft2, `harness.log.write`). `tests/test_ui_contract.py`: Python
  veri katmanı (`view.analysis_view`) veri düşürmeden geçer; görünüm şeması fmt_v2 = fmt_v3;
  bilinmeyen alan/mesaj/teslim türü genel görünüme düşer; ön yüz veri katmanı (`ui/src/data/live.ts`,
  `node --experimental-strip-types ui/scripts/contract.mjs`) tüm görünümleri işler (node yoksa atlanır).
- **(g)** Yan yana (`ui/src/app/ComparePage.tsx`, `useRun.ts`): soldaki panelden sorulan soru soldaki
  modelle ve seçilen ikinci modelle (SegmentedControl; liste Ollama + `harness.models`'tan) koşar;
  iki koşu da `/api/runs`'a hemen gönderilir, sunucu kilidi tek GPU için sırayla çalıştırır; her
  koşu ayrı karar günlüğü. Sütunlar ana ekranın bileşenleri (yeni bileşen yok). Elle: bist-ft ve
  temel model aynı soruda (temel model RUN_BACKTEST'i tamamlayamadı, şablon cevabı göründü).

## 14. Durum: rafa kaldırıldı (2026-11-29)

Kullanıcı kararıyla arayüz çalışması durduruldu (bist-ft2 değerlendirmesine geçildi). Tasarımdaki
yedi adımın (a–g) hepsi bitmiş, commit'li ve çalışır durumda (son commit 771e2a7); yarım dosya
yok. Kaldığı yer: plandaki işler tamam; açık kalanlar (sonra): README'de bist-ui bölümüne sanal
ortam etkinleştirme notu (`.venv\Scripts\Activate.ps1` ya da `.venv\Scripts\bist-ui.exe`),
bist-ft2 yüklendikten sonra arayüzde elle deneme (model listesinde kod değişmeden görünmeli),
SidebarNav uyarlandı ama kullanılmıyor (sayfa geçişi SegmentedControl).

## 15. Devam: yerleşim düzeltmesi (2026-11-30)

Kullanıcı bulgusu: arayüz ekranın küçük bir kısmında açılıyordu. Neden: kabuk ortada 1400 px'lik
kutu, soru paneli 420 px'lik sol sütun ve soru sorulana kadar ana alan tamamen boştu (1920×1080'de
ekranın büyük kısmı boş). Ayrıca Ollama kapalıyken model listesi boş gelince PromptBar kütüphanenin
demo listesine düşüp "Sprinkles 5" gösteriyordu.

- `AppLayout`: tam genişlik (en çok 2200 px), sol panel 360–460 px ve kaydırırken sabit (sticky),
  başlık sabit.
- Soru sayfası boşken: "Nasıl çalışır" (harness adımları, i18n metni; değerlendirme sorusu yok:
  dürüstlük testi) ve karar günlüğü listesi (satır tıklanınca Geçmiş sayfasında açılır).
- PromptBar: `models` verildiyse boş liste demo listesine düşmez; `emptyModelLabel` ("Model yok").
- Favicon (satır içi SVG; önceden 404).
- Doğrulama: başsız Edge + CDP ile 1920×1080: ana alan 1.373 px, panel 460 px, yatay taşma yok;
  arayüzden uçtan uca bir soru çalıştı (sonuç, zarflar, doğrulayıcı, inceleme görünür).
- Bilinen: kütüphanenin bazı iç bileşenleri (TaskRows, ApprovalCard, ToolChips) kendi sabit
  genişliğinde kalır; içerik etkilenmez.

### 15.1 Soru kutusu, kurulum açıklaması, TR/EN ve tema (2026-11-30, kullanıcı isteği)

- Soru kutusu (PromptBar) sol panelden ana alanın üstüne, tam genişlikte ve yüksek (metin alanı
  en az 120 px, 15 px yazı); sol panel "Ayarlar": analiz tarihi, kurulum, model durumu.
- Kurulum seçicisinin altında anlamı: D = tam harness (RISK_GATE + doğrulayıcı düzeltme turu;
  önerilen, sunum ayarı), C = deney kurulumu (risk kapısı ve düzeltme turu yok).
- Arayüz dili TR/EN (`i18n.ts`: iki sözlük, `setLang`), tema Açık/Koyu (kütüphanenin `.dark`
  belirteçleri; varsayılan işletim sistemi tercihi). İkisi de başlıkta SegmentedControl; seçim
  tarayıcıda (localStorage `bist-ui-lang`, `bist-ui-theme`; erişilemezse varsayılan) hatırlanır.
  Veri (soru, cevap, kodlar) çevrilmez.
- Sayfa durumu metinden bağımsız kimliklerle (`ask`/`history`/`compare`): dil değişince sekme kaybolmaz.
- Soru sayfasındaki karar günlüğü son 12 analizi gösterir; tam liste Geçmiş sekmesinde (300).
- Doğrulama: başsız Edge + CDP, 1920×1080, TR/açık ve EN/koyu: yatay taşma yok, konsol hatası yok.

### 15.2 Analiz tarihi hatası (2026-11-30)

Bulgu (`20261130-0d2ea040`): "As of 30.06.2026 …" sorusu 2026-09-10 ile koştu. Arayüz tarih alanının
varsayılanını (analiz tarihi) her istekte `as_of` olarak gönderiyordu; açık verilen tarih router'ın
sorudan okuduğu tarihin önüne geçer (CLI'da `--as-of` verilmezse sorudaki tarih kullanılır).
Düzeltme: tarih alanı varsayılan olarak boş; boşken `as_of` gönderilmez (router: sorudaki tarih, yoksa
analiz tarihi). Alanın altında hangi tarihin kullanılacağı yazar; doldurulursa sorudakinin yerine
geçtiği belirtilir ve "Temizle" ile boşaltılır. Doğrulama: aynı soru arayüzden `20261130-d75ac146`,
as_of 2026-06-30. Harness değişmedi.

### 15.3 Ana ekran yeniden (2026-11-30, kullanıcı isteği)

Karar günlüğü ana ekrandan kaldırıldı (Geçmiş sekmesinde). Ana ekran (`app/Home.tsx`, yalnız soru
sorulmadan önce): rozetler (StatusPill: yerel model, analiz tarihi), başlık ve açıklama, geniş
PromptBar (hero: kart başlığı yok, 150 px metin alanı); altta iki sütun: harness akışı
(Beautiful UI **Flowchart**: soru → router + veri kalitesi → durumlar ve izinli araçlar → RISK_GATE +
doğrulayıcı → cevap ve karar günlüğü; kartlar sürüklenir, tıklanan kartın bağlantıları vurgulanır;
iconoir ikonları) ve sorulabilecek analiz türleri (yalnız açıklama: araç adları arayüz kodunda sabit yazılmaz, test). Örnek soru metni yok.
Flowchart uyarlaması: `edges` ve düğüm `icon` (ADAPTED.md). Soru sorulunca soru kutusu normal
kartıyla üstte kalır, sonuçlar altında.

### 15.4 Canlı akış ve cevap kartı (2026-11-30, kullanıcı isteği)

- **Cevap kartı** (`app/AnswerCard.tsx`): soru kutusunun hemen altında. Koşu sürerken Shimmer ile
  "Analiz çalışıyor…" ve şu anki adım; bitince büyük kısa cevap, etiket ve risk kapısı (StatusPill),
  cevabı veren (ValuePill); harness şablonuysa turuncu çerçeve ve açık not. Ayrıntılar altta.
- **Canlı akış** (`app/Flow.tsx`): ana ekrandaki Flowchart koşu sırasında canlı. Düğüm durumu
  olaylardan: router sonucu geldi → Router bitti; ilk durum → veri kalitesi bitti, araçlar aktif;
  son durum (durum mesajının k/n adımı k = n) → RISK_GATE aktif; açıklama turu → doğrulayıcı aktif;
  sonuç → cevap (model ise bitti, harness ise kırmızı halka). Kart açıklamaları canlı: soru türü ·
  hisse/grup, şu anki durum · çağrı · zarf sayısı, gate → etiket, doğrulayıcı sonucu, cevabı veren.
  Durum/araç/model adı kodda yok (test_ui_static). Flowchart uyarlaması: `status` (ADAPTED.md).
- Doğrulama: başsız Edge + CDP, EN/koyu, gerçek bir soru (`20261130-74a278bb`): koşu sırasında ve
  sonunda ekran görüntüsü.

### 15.5 Sonuç ekranı sadeleştirme (2026-11-30, kullanıcı bulguları)

- Cevap kartında "Etiket: X"; risk kapısı yalnız etiketten farklıysa "Risk kapısı: Y" (ör. örüntü
  sorusunda kapı da INVESTIGATE: iki aynı hap görünüyordu). Akış şemasında da aynı değer tek.
- Kısa cevap modelin cevabının "Kısa cevap:" satırıdır (görünüm modeli ayrıştırır, kırpılmaz;
  `delivered == model_output`).
- Sonuç bölümü "Kanıt": kısa cevap tekrar edilmez; her kanıt satırı tıklanır zarf kimliği + araç adı
  (satırın kendi başından, veriden) + metin; kapı, etiket, cevabı veren, inceleme ızgarada; uyarılar
  ayrı satırda.
- TaskRows: ayrıntısı olmayan satır (ör. araç çağrısı olmayan açıklama turu) açılmaz, ok gizli.
- Çalıştırılmayan çağrının chip'i yalnız kod (ENTITY_MISMATCH vb.); "çalıştırılmadı" açıklaması
  ayrıntıda (chip kesiliyordu).

### 15.6 Hazır örnekler ve iz bilgisi (2026-11-30, sunum duyurusu)

- Geçmiş sekmesinde iki alt sekme: **Hazır örnekler (5 senaryo)** ve **Tüm analizler**. Hazır
  örnekler `traces/index.json`'dan (senaryo, dil, tekrar; `eval/make_traces_readme.py` iz
  kayıtlarıyla birlikte üretir) ve iz kayıtlarından: senaryo başına kart (TR/EN soru), her koşuda
  etiket, cevabı veren, süre, analizi açma ve **iz kaydı JSON indirme** (`GET /api/traces/<aid>`;
  kimlik yalnız harf-rakam-tire). `GET /api/prepared`.
- Her analizde (canlı ve kayıtlı) **İz bilgisi** bölümü: model, biçim, kurulum, analiz tarihi,
  temperature, top_k, seed, num_ctx, num_predict, başlangıç/bitiş (UTC), süre, harness commit'i,
  açılır sistem istemi (`analysis_view.run`; `model_options` ve `timing` artık `extra`'da değil).
- Kayıtlı analizde de üstte cevap kartı.
- Teslim paketi: `traces/index.json` iz kaydı sayılmaz, README ile birlikte `trace_index` rolüyle.

### 15.7 Özet kartları, ilerleme halkası, açılır kapanır panel (2026-11-30)

- Ana ekran sağ sütununda Beautiful UI **InsightCards** ("Özet"): hazır örneklerde etiket dağılımı,
  cevabı veren (model/harness), senaryo başına ortalama süre ve karar günlüğündeki son 300 analizin
  etiket dağılımı. Değerler `/api/prepared` ve `/api/analyses`'ten; etiket adları veriden okunur
  (arayüz kodunda sabit ad yok). Hap Geçmiş'in ilgili alt sekmesini açar. Uyarlama: `fill`, `onPill`.
- Cevap kartında koşu sürerken **ProgressRing**: son durum mesajının k/n adımı (veriden), ortada "k/n".
- Sol ayar paneli açılır kapanır ("Ayarları gizle"); kapalıyken 40 px şerit. Tercih tarayıcıda
  (`localStorage` `bist-ui-panel`).
- StreamingText uygulama kodundan çıkarıldı (kullanılmayan kopya vendor'da kalır, ADAPTED.md).
- Düzeltme: arayüz model sarmalayıcısı (`EventModel`) `run_options`'ı aktarmıyordu; arayüzden
  başlatılan koşuların günlüğünde temperature/seed yoktu (İz bilgisi "—"). CLI sarmalayıcısıyla aynı
  hale getirildi; test `test_wrapper_passes_run_options`.

### 15.8 Küçük akış şeması (2026-11-30)

- Flowchart uyarlaması `compact`: satır aralığı 64 → 34, kenar 24 → 14, küçük hap, kart, ikon ve
  yazı; düğüm genişlikleri 210 (soru 240, araçlar/cevap 250). Ana ekranda ve canlı akışta kullanılır.
- Ana ekran ve soru ekranında şema, 1280 px ve üzeri ekranlarda yan sütunda (önceden 1536 px).
- Düzeltme: Geçmiş → Tüm analizler tablosunun üzerinde fare tekerleği sayfayı kaydırmıyordu
  (RecordsTable kaydırma kutusunda `overscroll-behavior: none`; fill modunda dikey kaydırma yok).
  Fill modunda `auto`; CDP tekerlek denemesi tablo ortası ve kenarda aynı kaydırma.

### 15.9 Yan yana cevap kartları ve son gözden geçirme (2026-11-30)

- Yan yana: her sütunun başında cevap kartı (kısa cevap, etiket, risk kapısı, cevabı veren); iki
  modelin kısa cevabı üstte yan yana okunur. İkinci model listesinde birinci model yok; sol panelde
  model değişip ikisi aynı olursa ikinci koşu ilk farklı modelle yapılır.
- Gözden geçirme (CDP; 390, 1024, 1440, 1600, 1920 px; TR/EN, açık/koyu; konsol hatası ve yatay
  taşma yok). Düzeltmeler: 1024–1279 px'te ayar paneli 300 px (ana alan 537 → 637 px); telefonda
  soru önce, ayarlar sonra; kanıt bölümündeki kapı/etiket/cevabı veren/inceleme sabit 4 sütun yerine
  sarılır (dar sütunda kapı adı kesiliyordu); iz bilgisinde zaman damgası "YYYY-MM-DD HH:MM:SS"
  (etiket UTC) ve yalnız boşlukta bölünür; telefonda akış şeması ipucu gizli.
