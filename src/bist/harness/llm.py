"""Ollama modeli (motorun gerçek koşu modeli; docs/harness_design.md §2).

Yerel Ollama sunucusuna `ollama` istemcisiyle bağlanır (isteğe bağlı `[llm]` ekstrası; içe aktarma
yalnız kullanılırken). Her turda modele yalnız geçerli durumun araç alt kümesi verilir. Aynı turda
birden çok araç çağrısı gelirse yalnız ilki çalıştırılır, kalanların sayısı günlüğe yazılır.

İstek zaman aşımı (2026-11-28): iki değerlendirme koşusunda Ollama üretimi bitirip boşta kaldığı
hâlde istemci açık bağlantıda süresiz bekledi (sunucu yeniden başlatılarak çözüldü). İstek
`REQUEST_TIMEOUT_S` sonra kesilir ve bir kez yeniden gönderilir (top_k 1 deterministik: aynı
çıktı); ikinci deneme de olmazsa tur `llm_error` olarak kaydedilir (bağlam taşmasıyla aynı yol).
Yeniden deneme turun ölçümlerinde `retried` olarak görünür.

Cevap turu sınırı (A1, 2026-11-28; docs/harness.md "A1"): GENERATE_EXPLANATION turunda
`num_predict` ANSWER_NUM_PREDICT ve istek zaman aşımı ANSWER_TIMEOUT_S, yeniden deneme yok. Sınıra
takılan ya da zaman aşımına uğrayan cevap `metrics["truncated"]` (motor: ANSWER_TRUNCATED).
"""

from __future__ import annotations

import time
from datetime import UTC, datetime

from bist.harness.engine import Turn, schemas

# Varsayılan model ince ayarlı model (Faz 7'de kabul edildi, 2026-11-28 kullanıcı kararı); temel
# model bayrakla seçilir (`eval/run_harness_eval.py --base`). Her günlük ve rapor modeli yazar.
DEFAULT_MODEL = "bist-ft"
BASE_MODEL = "qwen3:4b-instruct-2507-q4_K_M"
# top_k 1 (açgözlü çözümleme; 2026-11-25 kararı): tekrarlanabilirlik deneyinde metin eşleşmesi
# 1/6 -> 6/6 (eval/results/2026-11-25_repro_exp). base_v5 ve FT karşılaştırması aynı ayarla.
DEFAULT_OPTIONS = {"temperature": 0, "top_k": 1, "seed": 42, "num_ctx": 16384, "num_gpu": 99}
# Tek tur için üst sınır (en uzun cevap turu ~60 sn); aşılırsa bir kez yeniden denenir.
REQUEST_TIMEOUT_S = 300
# Cevap turu (A1): kayıtlı 853 cevap turunun en uzunu 1.788 token; ölçülmüş cevaplar değişmez.
ANSWER_NUM_PREDICT = 2048
ANSWER_TIMEOUT_S = 180


def _transport_error(error: Exception) -> bool:
    """İstemcinin taşıma katmanı hatası (httpx/httpcore zaman aşımı, bağlantı kopması).

    harness ağ kütüphanesi import etmez (tests/test_architecture.py); tür modül adından anlaşılır.
    """
    module = type(error).__module__
    return module.startswith(("httpx", "httpcore")) or isinstance(
        error, ConnectionError | TimeoutError
    )


class OllamaModel:
    def __init__(
        self,
        model: str = DEFAULT_MODEL,
        options: dict | None = None,
        answer_options: dict | None = None,
        fresh_answer: bool = False,
    ) -> None:
        """answer_options: yalnız GENERATE_EXPLANATION turunda eklenen seçenekler (ör. top_k 1);
        fresh_answer: cevap turundan önce model boşaltılır (istem önbelleği taşınmaz). İkisi
        tekrarlanabilirlik deneyi içindir (docs/evaluation.md); varsayılan kapalı."""
        import ollama  # noqa: PLC0415  (isteğe bağlı bağımlılık)

        self.client = ollama.Client(timeout=REQUEST_TIMEOUT_S)
        self.answer_client = ollama.Client(timeout=ANSWER_TIMEOUT_S)
        self.response_error = ollama.ResponseError
        self.model = model
        self.options = {**DEFAULT_OPTIONS, **(options or {})}
        self.answer_options = answer_options or {}
        # İz kaydı (docs/trace_schema.md): koşunun gerçek Ollama seçenekleri.
        self.run_options = {
            "tool_turns": dict(self.options),
            "answer_turn": {**self.options, **self.answer_options,
                            "num_predict": ANSWER_NUM_PREDICT},
        }  # fmt: skip
        self.fresh_answer = fresh_answer

    def act(self, messages, tools, state, ctx) -> Turn:
        answer = state == "GENERATE_EXPLANATION"
        if answer and self.fresh_answer:
            self.client.generate(model=self.model, prompt="", keep_alive=0)  # boşalt
        options = {**self.options, **(self.answer_options if answer else {})}
        if answer:
            options.setdefault("num_predict", ANSWER_NUM_PREDICT)
        client = self.answer_client if answer else self.client
        started = time.perf_counter()
        started_at = datetime.now(UTC).isoformat(timespec="milliseconds")
        retried = None
        for attempt in (1,) if answer else (1, 2):
            try:
                response = client.chat(
                    model=self.model,
                    messages=messages,
                    tools=schemas(tuple(tools)) or None,
                    options=options,
                )
                break
            except self.response_error as error:  # bağlam taşması vb.: ölçüm olarak kaydedilir
                return Turn(
                    text="",
                    metrics={"llm_error": str(error), "state": state, "started_at": started_at},
                )
            except Exception as error:  # zaman aşımı / bağlantı: bir kez yeniden
                if not _transport_error(error):
                    raise
                retried = f"{type(error).__name__}: {error}"
                if answer:  # cevap turu: yeniden deneme yok, şablon cevaba düşer (A1)
                    metrics = {"llm_error": retried, "state": state, "truncated": True,
                               "started_at": started_at}  # fmt: skip
                    return Turn(text="", metrics=metrics)
                if attempt == 2:
                    return Turn(text="", metrics={"llm_error": retried, "state": state,
                                                  "started_at": started_at})  # fmt: skip
        message = response.message
        metrics = {
            "started_at": started_at,
            "prompt_eval_count": response.prompt_eval_count,
            "eval_count": response.eval_count,
            "eval_duration_s": (response.eval_duration or 0) / 1e9,
            "total_duration_s": (response.total_duration or 0) / 1e9,
            "wall_s": time.perf_counter() - started,
        }
        if retried:
            metrics["retried"] = retried
        if answer and getattr(response, "done_reason", None) == "length":
            metrics["truncated"] = True
        calls = message.tool_calls or []
        if calls:
            first = calls[0].function
            return Turn(
                tool=first.name,
                arguments=dict(first.arguments),
                extra_calls=len(calls) - 1,
                metrics=metrics,
            )
        return Turn(text=message.content or "", metrics=metrics)
