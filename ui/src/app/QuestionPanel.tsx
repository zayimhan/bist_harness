// 1. Soru: ana alanın üstünde tam genişlikte PromptBar (soru + model); sol panelde ayarlar:
// DateField (analiz tarihi), SegmentedControl (kurulum + açıklaması), model durumu.
import { SegmentedControl } from "@/components/atoms/SegmentedControl";
import { StatusPill } from "@/components/atoms/StatusPill";
import PromptBar from "@/components/primitives/PromptBar";

import { DateField, ErrorNotice, Section } from "../components/custom";
import type { Health } from "../data/types";
import { T } from "./i18n";

export type Options = { model: string; setup: string; asOf: string };

function usableModels(health: Health | null) {
  return (health?.models ?? []).filter((m) => m.format);
}

/** Soru kutusu: geniş ve yüksek; model seçimi kutunun içinde. */
export function QuestionComposer({
  health,
  options,
  onOptions,
  onAsk,
  running,
  hero = false,
}: {
  health: Health | null;
  options: Options;
  onOptions: (o: Options) => void;
  onAsk: (question: string) => void;
  running: boolean;
  /** ana ekran: kart başlığı yok, daha yüksek metin alanı */
  hero?: boolean;
}) {
  const usable = usableModels(health);
  const selected = usable.find((m) => m.name === options.model);
  const box = (
    <div
      className={
        hero
          ? "[&_textarea]:min-h-[150px] [&_textarea]:text-[16px] [&_textarea]:leading-7"
          : "[&_textarea]:min-h-[96px] [&_textarea]:text-[15px] [&_textarea]:leading-6"
      }
    >
        <PromptBar
          demo={false}
          tools={false}
          tall
          disabled={running || !selected}
          placeholder={T.placeholder}
          models={usable.map((m) => ({ key: m.name, name: m.name, tag: m.format ?? "" }))}
          emptyModelLabel={T.noModelShort}
          modelKey={options.model}
          onModelChange={(model) => onOptions({ ...options, model })}
          onSend={onAsk}
        />
    </div>
  );
  if (hero) return box;
  return (
    <Section title={T.ask} aside={selected?.format ?? undefined}>
      {box}
    </Section>
  );
}

/** Sol panel: analiz tarihi, kurulum (ne anlama geldiğiyle), model durumu. */
export default function SettingsPanel({
  health,
  options,
  onOptions,
}: {
  health: Health | null;
  options: Options;
  onOptions: (o: Options) => void;
}) {
  const usable = usableModels(health);
  const unknown = (health?.models ?? []).filter((m) => !m.format);
  const selected = usable.find((m) => m.name === options.model);
  return (
    <>
      {health?.ollama_error && <ErrorNotice title={T.ollamaDown}>{health.ollama_error}</ErrorNotice>}
      <Section title={T.settings}>
        <div className="flex flex-col gap-3">
          <div className="flex flex-col gap-1">
            <DateField label={T.asOf} value={options.asOf} max={health?.analysis_date} onChange={(asOf) => onOptions({ ...options, asOf })} />
            <p className="text-[11.5px] leading-relaxed text-ink-3">
              {options.asOf ? T.asOfSet : T.asOfAuto(health?.analysis_date ?? "")}
              {options.asOf && (
                <button type="button" onClick={() => onOptions({ ...options, asOf: "" })} className="ml-1.5 underline hover:text-ink-2">
                  {T.asOfClear}
                </button>
              )}
            </p>
          </div>
          <div className="flex flex-col gap-1.5">
            <div className="flex items-center justify-between gap-3 text-[12.5px] text-ink-2">
              <span className="font-medium">{T.setup}</span>
              <SegmentedControl options={health?.setups ?? [options.setup]} value={options.setup} onChange={(setup) => onOptions({ ...options, setup })} />
            </div>
            {T.setupHelp[options.setup] && <p className="text-[11.5px] leading-relaxed text-ink-3">{T.setupHelp[options.setup]}</p>}
          </div>
          <div className="flex items-center justify-between gap-3 text-[12.5px] text-ink-2">
            <span className="font-medium">{T.model}</span>
            {selected ? <StatusPill tone="accent">{selected.name}</StatusPill> : <StatusPill tone="red">{T.noModels}</StatusPill>}
          </div>
          {unknown.length > 0 && (
            <p className="text-[11px] leading-relaxed text-ink-3">
              {T.unknownModels}: {unknown.map((m) => m.name).join(", ")}
            </p>
          )}
        </div>
      </Section>
    </>
  );
}
