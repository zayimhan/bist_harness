# Sohbet şablonları (Faz 4 tasarımı §10, şablon eşleşmesi)

Ollama'dan alındı (2026-11-24, Ollama 0.40.17, model `qwen3:4b-instruct-2507-q4_K_M`,
ID `0edcdef34593`, GGUF blob `sha256-85e4a5b7…b18b9`). Değiştirilmeden saklanır; şablon
değişirse yeni dosya eklenir.

| Dosya | Komut | Not |
|---|---|---|
| `qwen3-4b-instruct-2507.gguf_chat_template.jinja` | `ollama show --template <model>` | GGUF içindeki Jinja şablonu; `ollama show` "template source: gguf_chat_template" diyor |
| `qwen3-4b-instruct-2507.modelfile_template.gotmpl` | `ollama show --modelfile <model>` içindeki `TEMPLATE` | Go şablonu |

Modelfile parametreleri: `stop <|im_start|>`, `stop <|im_end|>`, `temperature 0.7`, `top_k 20`,
`top_p 0.8`, `repeat_penalty 1`.

İki şablon aynı değildir (örnekler: Jinja son assistant turuna `<think>\n\n</think>\n\n` ekler;
araç şemaları Jinja'da `tool | tojson`, Go'da `{"type": "function", "function": …}` ile yazılır).
Çalışma anında hangisinin kullanıldığı ve Unsloth şablonunun bayt bayt eşleşmesi
`docs/harness_design.md` §10.3'teki testle belirlenir.
