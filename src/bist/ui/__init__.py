"""bist-ui: harness'in yerel web arayüzü (docs/ui_design.md).

Ayrık katman: yalnız `bist.harness` ve `bist.config`'i kullanır; çekirdek bu paketi import etmez
(tests/test_architecture.py). Bağımlılıklar `[ui]` ekstrasıdır (fastapi, uvicorn, ollama).
"""
