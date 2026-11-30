// Kütüphane dışı bileşenler (docs/ui_design.md §6 listesi). Beautiful UI belirteçleriyle:
// renkler ink/line/field/surface, köşeler rounded-control/rounded-card, gölge shadow-hairline/card,
// 11–13 px tipografi. Her birinin nedeni dosyadaki yorumda.
import { SidebarCollapse, SidebarExpand } from "iconoir-react";
import type { ReactNode } from "react";

import type { Json } from "../data/types";

/** Uygulama kabuğu: kütüphanede sayfa ızgarası yok. */
export function AppLayout({
  header,
  left,
  main,
  collapsed = false,
  onToggle,
  toggleLabel,
}: {
  header: ReactNode;
  left: ReactNode;
  main: ReactNode;
  /** sol panel kapalı: yalnız açma düğmesi (dar şerit) */
  collapsed?: boolean;
  onToggle?: () => void;
  toggleLabel?: string;
}) {
  return (
    // Tam genişlik (geniş ekranda ortada dar bir kutu kalmasın); sol panel sabit ve açılır kapanır.
    <div className="min-h-screen bg-canvas text-ink">
      <header className="sticky top-0 z-30 border-b border-line bg-canvas px-6 py-3">{header}</header>
      <div
        className={`mx-auto grid w-full max-w-[2200px] grid-cols-1 gap-6 px-6 py-6 ${
          collapsed ? "lg:grid-cols-[40px_1fr]" : "lg:grid-cols-[300px_1fr] xl:grid-cols-[minmax(320px,400px)_1fr]"
        }`}
      >
        {/* dar ekranda (telefon) soru önce, ayarlar sonra; geniş ekranda solda */}
        <aside className="order-last flex min-w-0 flex-col gap-4 lg:sticky lg:top-[72px] lg:order-none lg:self-start">
          {onToggle && (
            <button
              type="button"
              onClick={onToggle}
              title={toggleLabel}
              aria-label={toggleLabel}
              aria-expanded={!collapsed}
              className={`flex h-9 items-center gap-2 rounded-[10px] bg-surface px-2.5 text-[12px] font-medium text-ink-2 shadow-hairline transition-colors hover:bg-hover hover:text-ink ${
                collapsed ? "w-10 justify-center px-0" : "self-start"
              }`}
            >
              {collapsed ? <SidebarExpand width={18} height={18} /> : <SidebarCollapse width={18} height={18} />}
              {!collapsed && toggleLabel}
            </button>
          )}
          {!collapsed && left}
        </aside>
        <main className="flex min-w-0 flex-col gap-5">{main}</main>
      </div>
    </div>
  );
}

/** Bölüm başlığı + içerik kartı (kütüphane kartlarının yüzey ve gölgesiyle). */
export function Section({ title, aside, children }: { title: string; aside?: ReactNode; children: ReactNode }) {
  return (
    <section className="rounded-card bg-surface p-3.5 shadow-hairline">
      <div className="mb-2 flex items-baseline justify-between gap-2">
        <h2 className="text-[13px] font-semibold text-ink">{title}</h2>
        {aside && <span className="font-mono text-[11px] text-ink-3">{aside}</span>}
      </div>
      {children}
    </section>
  );
}

/** Analiz tarihi: kütüphanede tarih alanı yok (PromptBar yalnız serbest metin). */
export function DateField({ label, value, max, onChange }: { label: string; value: string; max?: string; onChange: (v: string) => void }) {
  return (
    <label className="flex items-center justify-between gap-3 text-[12.5px] text-ink-2">
      <span className="font-medium">{label}</span>
      <input
        type="date"
        value={value}
        max={max}
        onChange={(e) => onChange(e.target.value)}
        className="h-7 rounded-control bg-field px-2 font-mono text-[12px] text-ink shadow-hairline outline-none focus:shadow-btn"
      />
    </label>
  );
}

/** Hata/uyarı bandı: kütüphanede yok (Ollama kapalı, model yok, koşu hatası). */
export function ErrorNotice({ title, children }: { title: string; children: ReactNode }) {
  return (
    <div role="alert" className="rounded-control bg-red-tint px-3 py-2 text-[12.5px] text-red shadow-hairline">
      <span className="font-semibold">{title}</span>
      <div className="mt-0.5 whitespace-pre-wrap break-words text-[12px]">{children}</div>
    </div>
  );
}

/** Genel alan görünümü: bilinmeyen alanlar ve router sözlüğü (iç içe veri JSON olarak). */
export function KeyValue({ data }: { data: Record<string, Json | undefined> }) {
  const entries = Object.entries(data).filter(([, v]) => v !== null && v !== undefined && !(Array.isArray(v) && v.length === 0));
  return (
    <dl className="grid grid-cols-[minmax(90px,auto)_1fr] gap-x-3 gap-y-1 text-[12px]">
      {entries.map(([k, v]) => (
        <div key={k} className="contents">
          <dt className="font-mono text-[11px] text-ink-3">{k}</dt>
          <dd className="min-w-0 break-words text-ink-2">
            {typeof v === "object" ? <code className="font-mono text-[11px]">{JSON.stringify(v)}</code> : String(v)}
          </dd>
        </div>
      ))}
    </dl>
  );
}

/** İki bağımsız oranın aynı 0–100 ölçekte çubukları. Kütüphanenin grafikleri zaman serisi
 *  (liveline) ya da bütünün parçaları (AllocationCard); bağımsız oranları dürüst göstermez.
 *  Sayılar zarftaki değerin kendisi; kaynak yolu altta. */
export function RateBars({ bars, caption, onOpen }: { bars: { key: string; value: number }[]; caption: string; onOpen?: () => void }) {
  return (
    <figure className="rounded-control bg-inset p-2.5 shadow-hairline">
      <div className="flex flex-col gap-1.5">
        {bars.map((b, i) => (
          <div key={b.key} className="grid grid-cols-[minmax(120px,auto)_1fr_56px] items-center gap-2">
            <span className="truncate font-mono text-[11px] text-ink-2">{b.key}</span>
            <span className="h-2.5 overflow-hidden rounded-full bg-field">
              <span
                className={`block h-full rounded-full ${i === bars.length - 1 ? "bg-line-strong" : "bg-accent"}`}
                style={{ width: `${Math.max(0, Math.min(100, b.value))}%` }}
              />
            </span>
            <span className="text-right font-mono text-[11.5px] tabular-nums text-ink">{b.value}</span>
          </div>
        ))}
      </div>
      <figcaption className="mt-1.5 text-[11px] text-ink-3">
        <button type="button" onClick={onOpen} className="font-mono underline decoration-dotted underline-offset-2 hover:text-ink-2">
          {caption}
        </button>
      </figcaption>
    </figure>
  );
}
