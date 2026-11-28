"""Ollama modeli (motorun gerçek koşu modeli; docs/harness_design.md §2).

Yerel Ollama sunucusuna `ollama` istemcisiyle bağlanır (isteğe bağlı `[llm]` ekstrası; içe aktarma
yalnız kullanılırken). Her turda modele yalnız geçerli durumun araç alt kümesi verilir. Aynı turda
birden çok araç çağrısı gelirse yalnız ilki çalıştırılır, kalanların sayısı günlüğe yazılır.
"""

from __future__ import annotations

import time

from bist.harness.engine import Turn, schemas

# Varsayılan model ince ayarlı model (Faz 7'de kabul edildi, 2026-11-28 kullanıcı kararı); temel
# model bayrakla seçilir (`eval/run_harness_eval.py --base`). Her günlük ve rapor modeli yazar.
DEFAULT_MODEL = "bist-ft"
BASE_MODEL = "qwen3:4b-instruct-2507-q4_K_M"
# top_k 1 (açgözlü çözümleme; 2026-11-25 kararı): tekrarlanabilirlik deneyinde metin eşleşmesi
# 1/6 -> 6/6 (eval/results/2026-11-25_repro_exp). base_v5 ve FT karşılaştırması aynı ayarla.
DEFAULT_OPTIONS = {"temperature": 0, "top_k": 1, "seed": 42, "num_ctx": 16384, "num_gpu": 99}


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

        self.client = ollama
        self.model = model
        self.options = {**DEFAULT_OPTIONS, **(options or {})}
        self.answer_options = answer_options or {}
        self.fresh_answer = fresh_answer

    def act(self, messages, tools, state, ctx) -> Turn:
        answer = state == "GENERATE_EXPLANATION"
        if answer and self.fresh_answer:
            self.client.generate(model=self.model, prompt="", keep_alive=0)  # boşalt
        options = {**self.options, **(self.answer_options if answer else {})}
        started = time.perf_counter()
        try:
            response = self.client.chat(
                model=self.model,
                messages=messages,
                tools=schemas(tuple(tools)) or None,
                options=options,
            )
        except self.client.ResponseError as error:  # bağlam taşması vb.: ölçüm olarak kaydedilir
            return Turn(text="", metrics={"llm_error": str(error), "state": state})
        message = response.message
        metrics = {
            "prompt_eval_count": response.prompt_eval_count,
            "eval_count": response.eval_count,
            "eval_duration_s": (response.eval_duration or 0) / 1e9,
            "total_duration_s": (response.total_duration or 0) / 1e9,
            "wall_s": time.perf_counter() - started,
        }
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
