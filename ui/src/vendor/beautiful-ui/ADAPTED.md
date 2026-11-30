# Beautiful UI uyarlamaları (bist-ui)

Kaynak ve lisans: `SOURCE.md`, `LICENSE` (MIT). Değiştirilmemiş haller git geçmişinde (79ab5fb).
Tüm uyarlamalar geriye uyumludur (yeni prop verilmezse kütüphanenin davranışı aynı) ve dosyada
`bist-ui:` yorumuyla işaretlidir; değişen dosyaların başına kaynak/lisans yorumu eklendi.

| Dosya | Uyarlama | Neden |
|---|---|---|
| primitives/ThinkingState.tsx | `working?: boolean` (canlı mod: sabit zaman çizelgesi yerine dış durum, tüm satırlar görünür); Search demo satırlarındaki dış bağlantılar kaldırıldı | Harness olayları gerçek zamanlı; çevrimdışı güvence |
| primitives/TaskRows.tsx | Durağan `status: "failed"` (kırmızı rozet ve hap); ayrıntısı olmayan satır açılmaz (ok gizli) | Başarısız durum ve doğrulayıcı sonucu canlı animasyonsuz gösterilir |
| primitives/ToolChips.tsx | `instant` (satırlar beklemeden), `onSelect(label)` (chip → zarf), diff yoksa diff alanı yok | Araç çağrıları veriden; zarf JSON'u açılır |
| primitives/StreamingText.tsx | `instant`, cite belirtecinde `source` dizini, `onSource(i)` (dış bağlantı yerine zarf açma), öneri yoksa bölüm yok, demo kaynak bağlantıları kaldırıldı | Kanıt satırındaki E-kimliği ilgili zarfı açar; çevrimdışı |
| primitives/LoadingState.tsx | Varsayılan uzak video (`videoSrc`) kaldırıldı | Çevrimdışı; Surfer varyantı kullanılmaz |
| primitives/PromptBar.tsx | `models`/`modelKey`/`onModelChange` (model menüsü veriden), `tools={false}` (+, @, /, dikte kapalı), `disabled` (koşu sürerken); `models` verildiyse boş olsa da demo listesine düşülmez, `emptyModelLabel` gösterilir (2026-11-30) | Model listesi Ollama'dan; demo araçlarının karşılığı yok |
| primitives/ApprovalCard.tsx | `onSubmitted(answers, custom)`: serbest metin cevapları da iletilir (ikinci argüman) | İnsan incelemesinin notu |
| primitives/RecordsTable.tsx | `labels` (sütun başlıkları), `strengthLabels`, `onOpen(id)` (ad/bağlantı hücresi dış adres yerine analiz açar), `defaultSort`, `readOnly` (CRM özellik/hesap/AI menüleri ve alt bilgi kapalı); `https://<website>` bağlantısı hiç kurulmaz; `app/globals.css` fill modunda `overscroll-behavior: auto` (2026-11-30) | Günlük listesi; demo menülerinin karşılığı yok; çevrimdışı; tablo üstünde tekerlek sayfayı kaydırmıyordu |
| primitives/Flowchart.tsx | `edges` (bağlantılar dışarıdan), düğümde `icon` (verilmezse demo ikonu), `status` (idle soluk / active vurgulu / failed kırmızı halka; bağlantılar ilerledikçe renklenir), `compact` (küçük şema: satır aralığı 34, kart/ikon/yazı küçük) | Ana ekranda ve canlı koşuda harness akış şeması (2026-11-30) |
| primitives/InsightCards.tsx | `fill` (tam genişlik), `onPill(key)` (hap düğmesi işlevi; boş hap çizilmez) | Ana ekranda hazır örnek ve karar günlüğü özetleri (2026-11-30) |
| primitives/SidebarNav.tsx | `@central-icons-react` (ücretli) yerine `iconoir-react` (MIT) ikonları, aynı `size` arayüzü | Kütüphane README'sinin önerdiği değişim; lisans |

Kütüphane dışı bileşenler (`ui/src/components/custom.tsx`): AppLayout, Section, DateField,
ErrorNotice, KeyValue, RateBars — gerekçeleri dosyada ve docs/ui_design.md §6'da.

Kullanılmayan kopyalar (kütüphane dosyası olarak durur, arayüz çizmez): StreamingText (2026-11-30'da sonuç bölümü kanıt listesine geçti), Chip, EntityChip, StreamText, Switch, TextRow, GlideMenu, SidebarNav.
