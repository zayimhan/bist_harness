# Kod ve repo kuralları

## Kod

- **Python ≥ 3.11**, kod içeren her modülde `from __future__ import annotations`, tip ipuçları zorunlu.
- **Adlandırma:** kod tanımlayıcıları İngilizce (`load_prices`), docstring ve yorumlar Türkçe.
- **Biçim ve lint:** `ruff format .` ve `ruff check .` temiz olmadan commit yapılmaz
  (satır uzunluğu 100).
- **Sabitler** yalnızca `bist.config` içinde. Modüller `from bist import config`
  ile alır ve `config.X` olarak kullanır (kopyalamaz).
- **Kütüphane kodu** `print` kullanmaz, değer döndürür; çıktı/log yalnızca
  komut satırı giriş noktalarında (`main()`) üretilir.
- **Her modülün başında** ne yaptığını ve (varsa) nasıl çalıştırıldığını anlatan
  bir docstring bulunur.
- **Gizli bilgiler** (API anahtarları) yalnızca `.env` dosyasında durur, koda yazılmaz.
- Komut satırı araçları modül olarak çalışır: `python -m bist.pipeline.prices`.
  `sys.path` değiştirmek yasak.

## Testler

- `tests/` altında, `pytest` ile. Ağa çıkan test yazılmaz; dış kaynaklar
  `monkeypatch` ile taklit edilir, veri `tests/factories.py` ile üretilir.
- Mimari kurallar `tests/test_architecture.py` ile denetlenir.

## Commit

- Biçim: `tür(kapsam): kısa açıklama` (Türkçe). Türler: `feat`, `fix`, `refactor`,
  `docs`, `test`, `chore`, `data`.
  Örnek: `feat(pipeline): fiyat verisi indirme ve dondurma`
- Bir yol haritası adımı = bir (veya birkaç küçük) commit.
- Commit mesajlarına yapay zekâ ortak yazar satırı eklenmez.
- Commit öncesi: `ruff format . ; ruff check . ; pytest` hepsi temiz ve
  `git diff --stat` ile yalnızca beklenen dosyaların değiştiği kontrol edilir
  (editörde açık kalan eski bir sürümün kaydedilmesine karşı).
- Bağımlılık değiştiğinde kilit dosyası yenilenir:
  `pip freeze --exclude-editable | Out-File -Encoding ascii requirements-lock.txt`
  (PowerShell'in `>` yönlendirmesi UTF-16 yazar; kullanmayın)

## Sabitler ve durumlar

- Kapı çıktıları `config.Gate`, model eylemleri `config.Action` (StrEnum) üzerinden
  kullanılır; metin olarak tekrar yazılmaz.
- Makro serinin kaynağı, kodu ve yayın kuralı yalnızca `config.MACRO_SERIES` içinde tanımlanır.
- Peer grubu ve benchmark sorusu `config.peer_group_of` / `config.benchmark_of` ile cevaplanır;
  grup üyeliği başka yerde kopyalanmaz (`tests/test_config.py` tutarlılığı denetler).

## Veri

- Ham veri ve model dosyaları repoya girmez (`.gitignore`). Manifestler ve
  `data/reference/` altındaki elle hazırlanmış tablolar girer.
