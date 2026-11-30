// Uygulama: Soru (canlı akış, sonuç, inceleme), Geçmiş (günlük, replay), Yan yana (iki model).
import { useCallback, useEffect, useState } from "react";

import { SegmentedControl } from "@/components/atoms/SegmentedControl";
import CodeBlock from "@/components/primitives/CodeBlock";

import { AppLayout, ErrorNotice } from "../components/custom";
import { getEnvelope, getHealth } from "../data/api";
import type { Health } from "../data/types";
import AnswerCard from "./AnswerCard";
import ComparePage from "./ComparePage";
import { LiveFlow } from "./Flow";
import Home from "./Home";
import { HistoryTabs, SavedAnalysis } from "./HistoryPage";
import { type Lang, setLang, T } from "./i18n";
import LiveStream from "./LiveStream";
import SettingsPanel, { type Options, QuestionComposer } from "./QuestionPanel";
import ResultView from "./ResultView";
import ReviewPanel from "./ReviewPanel";
import { useRun } from "./useRun";

type Drawer = { eid: string; text: string } | null;
type Page = "ask" | "history" | "compare";
type Theme = "light" | "dark";

// Görünüm tercihleri yalnız bu tarayıcıda (localStorage); erişilemezse varsayılan.
function stored<V extends string>(key: string, allowed: readonly V[], fallback: V): V {
  try {
    const v = window.localStorage.getItem(key);
    return v && (allowed as readonly string[]).includes(v) ? (v as V) : fallback;
  } catch {
    return fallback;
  }
}
function remember(key: string, value: string) {
  try {
    window.localStorage.setItem(key, value);
  } catch {
    /* tercih kaydedilemezse oturum boyunca geçerli */
  }
}
const prefersDark = () => typeof window !== "undefined" && window.matchMedia?.("(prefers-color-scheme: dark)").matches;

export default function App() {
  const [health, setHealth] = useState<Health | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [options, setOptions] = useState<Options>({ model: "", setup: "D", asOf: "" });
  const [drawer, setDrawer] = useState<Drawer>(null);
  const [page, setPage] = useState<Page>("ask");
  const [lang, setLangState] = useState<Lang>(() => {
    const l = stored<Lang>("bist-ui-lang", ["tr", "en"], "tr");
    setLang(l);
    return l;
  });
  const [panel, setPanel] = useState<"open" | "closed">(() => stored<"open" | "closed">("bist-ui-panel", ["open", "closed"], "open"));
  const togglePanel = () => {
    const next = panel === "open" ? "closed" : "open";
    remember("bist-ui-panel", next);
    setPanel(next);
  };
  const [theme, setTheme] = useState<Theme>(() => stored<Theme>("bist-ui-theme", ["light", "dark"], prefersDark() ? "dark" : "light"));
  const [opened, setOpened] = useState<string | null>(null);
  const [historyTab, setHistoryTab] = useState<"prepared" | "all">("prepared");
  const [modelB, setModelB] = useState("");
  const main = useRun();
  const runA = useRun();
  const runB = useRun();

  useEffect(() => {
    document.documentElement.classList.toggle("dark", theme === "dark");
    document.documentElement.style.colorScheme = theme;
    remember("bist-ui-theme", theme);
  }, [theme]);

  const changeLang = (l: Lang) => {
    setLang(l);
    remember("bist-ui-lang", l);
    setLangState(l);
  };

  useEffect(() => {
    getHealth()
      .then((h) => {
        setHealth(h);
        const usable = h.models.filter((m) => m.format).map((m) => m.name);
        const model = usable.find((n) => n.replace(/:latest$/, "") === h.default_model) ?? usable[0] ?? "";
        setOptions({ model, setup: h.setups.includes("D") ? "D" : h.setups[0], asOf: "" }); // boş: tarih sorudan, yoksa analiz tarihi (router)
        setModelB(usable.find((n) => n !== model) ?? model);
      })
      .catch((e) => setError(String(e)));
  }, []);

  const ask = useCallback(
    (question: string) => {
      setError(null);
      setDrawer(null);
      if (page === "compare") {
        // İki koşu da hemen gönderilir; sunucu tek GPU için sırayla koşar.
        runA.run(question, options);
        // İkinci model birinciyle aynı olamaz (ör. sol panelde model değişti): ilk farklı model.
        const others = (health?.models ?? []).filter((m) => m.format && m.name !== options.model).map((m) => m.name);
        runB.run(question, { ...options, model: others.includes(modelB) ? modelB : others[0] ?? modelB });
        return;
      }
      setPage("ask");
      main.run(question, options);
    },
    [page, options, modelB, main, runA, runB, health],
  );

  const showEnvelope = useCallback(async (load: () => Promise<unknown>, eid: string) => {
    try {
      const envelope = await load();
      if (envelope) setDrawer({ eid, text: JSON.stringify(envelope, null, 1) });
    } catch (e) {
      setError(String(e));
    }
  }, []);

  const running = !!(main.live?.running || runA.live?.running || runB.live?.running);
  const pageLabels: Record<Page, string> = { ask: T.pageAsk, history: T.pageHistory, compare: T.pageCompare };
  const pageOf = (label: string) => (Object.keys(pageLabels) as Page[]).find((k) => pageLabels[k] === label) ?? "ask";
  const themeLabels: Record<Theme, string> = { light: T.themeLight, dark: T.themeDark };
  return (
    <AppLayout
      header={
        <div className="flex flex-wrap items-center gap-3">
          <span className="text-[14px] font-semibold">{T.title}</span>
          <span className="hidden text-[12px] text-ink-3 md:inline">{T.subtitle}</span>
          <SegmentedControl
            className="ml-auto"
            options={Object.values(pageLabels)}
            value={pageLabels[page]}
            onChange={(p) => {
              setPage(pageOf(p));
              setDrawer(null);
            }}
          />
          <span title={T.lang}>
            <SegmentedControl options={["TR", "EN"]} value={lang.toUpperCase()} onChange={(l) => changeLang(l.toLowerCase() as Lang)} />
          </span>
          <span title={T.theme}>
            <SegmentedControl
              options={[themeLabels.light, themeLabels.dark]}
              value={themeLabels[theme]}
              onChange={(t) => setTheme(t === themeLabels.dark ? "dark" : "light")}
            />
          </span>
        </div>
      }
      collapsed={panel === "closed"}
      onToggle={togglePanel}
      toggleLabel={panel === "closed" ? T.panelShow : T.panelHide}
      left={<SettingsPanel health={health} options={options} onOptions={setOptions} />}
      main={
        <>
          {(page === "compare" || (page === "ask" && main.live)) && <QuestionComposer health={health} options={options} onOptions={setOptions} onAsk={ask} running={running} />}
          {error && <ErrorNotice title={T.error}>{error}</ErrorNotice>}
          {page === "ask" && main.live?.error && <ErrorNotice title={main.live.error.error}>{main.live.error.message}</ErrorNotice>}
          {page === "history" && !opened && <HistoryTabs key={historyTab} initial={historyTab} onOpen={setOpened} />}
          {page === "history" && opened && (
            <SavedAnalysis
              aid={opened}
              decisions={health?.review_decisions ?? []}
              onBack={() => setOpened(null)}
              onOpenEnvelope={(eid) => showEnvelope(() => getEnvelope(opened, eid), eid)}
            />
          )}
          {page === "compare" && (
            <ComparePage health={health} modelA={options.model} modelB={modelB} onModelB={setModelB} runA={runA} runB={runB} onOpenEnvelope={showEnvelope} />
          )}
          {page === "ask" && !main.live && (
            <Home
              health={health}
              options={options}
              onOptions={setOptions}
              onAsk={ask}
              running={running}
              onOpenHistory={(tab) => {
                setHistoryTab(tab);
                setOpened(null);
                setPage("history");
              }}
            />
          )}
          {page === "ask" && main.live && <AnswerCard live={main.live} />}
          {page === "ask" && main.live && (
            <div className="grid grid-cols-1 gap-5 xl:grid-cols-[minmax(0,1fr)_minmax(0,1fr)]">
              <section className="flex flex-col gap-2.5">
                <h2 className="text-[13px] font-semibold text-ink">{T.liveFlowTitle}</h2>
                <LiveFlow live={main.live} />
              </section>
              <div className="flex min-w-0 flex-col gap-5">
                <LiveStream live={main.live} onOpenEnvelope={(eid) => showEnvelope(() => main.envelope(eid), eid)} />
              </div>
            </div>
          )}
          {page === "ask" && main.live?.result && (
            <ResultView view={main.live.result.view} onOpenEnvelope={(eid) => showEnvelope(() => main.envelope(eid), eid)} />
          )}
          {page === "ask" && main.live?.result && (
            <ReviewPanel
              aid={main.live.result.analysis_id}
              view={main.live.result.view}
              decisions={health?.review_decisions ?? []}
              onUpdated={(view) => main.setLive((s) => (s?.result ? { ...s, result: { ...s.result, view } } : s))}
            />
          )}
          {drawer && (
            <div className="fixed inset-y-0 right-0 z-40 w-full max-w-[460px] overflow-y-auto bg-canvas p-4 shadow-overlay">
              <div className="mb-2 flex items-center justify-between">
                <span className="text-[13px] font-semibold">
                  {T.envelope} {drawer.eid}
                </span>
                <button type="button" onClick={() => setDrawer(null)} className="rounded-control px-2 py-1 text-[12px] text-ink-2 hover:bg-hover">
                  {T.close}
                </button>
              </div>
              <CodeBlock lines={drawer.text.split("\n")} code={drawer.text} filename={`${drawer.eid}.json`} />
            </div>
          )}
        </>
      }
    />
  );
}
