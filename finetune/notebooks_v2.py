"""bist-ft2 eğitim notebook'ları: Colab (asıl) ve Kaggle (yedek) tek kaynaktan.

    python finetune/notebooks_v2.py          # colab_train_v2.ipynb, kaggle_train_v2.ipynb yazar

Eğitim ayarları bist-ft ile aynıdır (`colab_train.ipynb` CFG; test `tests/test_notebooks_v2.py`
denetler). Tek fark kayıt sıklığı: eval/save 25 → 20 adım (ücretsiz oturum kesilirse kaybı
küçültür; eğitim hiperparametresi değildir). Veri `finetune/data_v2` (fmt_v3), paket
`pack_colab.py --v2` → `dist/bist_ft2_bundle.zip`. Platform farkları yalnız yol, gizli anahtar ve
GPU seçimidir; eğitim, devam, dışa aktarma ve Modelfile hücreleri aynı metindir.
"""

from __future__ import annotations

import json
import pprint
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FT = ROOT / "finetune"
NAME = "bist-ft2"
GGUF_NAME = "bist-ft2-qwen3-4b-q4_k_m.gguf"
BUNDLE = "bist_ft2_bundle.zip"
# bist-ft eğitim ortamı (C:\models\bist-ft\run_info.json "versions"); torch ortamınki kalır.
PINS = {
    "unsloth": "2026.11.12",
    "transformers": "5.17.0",
    "trl": "1.15.0",
    "peft": "0.21.2",
    "datasets": "4.8.5",
    "gguf": "0.19.0",
    "bitsandbytes": "0.50.2",
}
CFG = {
    "max_seq_length": 8192,
    "load_in_4bit": True,
    "r": 16,
    "lora_alpha": 32,
    "lora_dropout": 0.0,
    "target_modules": ["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"],
    "learning_rate": 2e-4,
    "num_train_epochs": 2,
    "per_device_train_batch_size": 1,
    "gradient_accumulation_steps": 16,
    "warmup_ratio": 0.05,
    "lr_scheduler_type": "cosine",
    "weight_decay": 0.0,
    "seed": 42,
    "eval_steps": 20,
    "save_steps": 20,
    "save_total_limit": 3,
    "quantization": "q4_k_m",
}
# Kayıt sıklığı dışındaki her alan bist-ft ile aynı olmalı.
SAVE_FIELDS = ("eval_steps", "save_steps")


def md(text: str) -> dict:
    return {"cell_type": "markdown", "metadata": {}, "source": _lines(text)}


def code(text: str) -> dict:
    return {"cell_type": "code", "execution_count": None, "metadata": {}, "outputs": [],
            "source": _lines(text)}  # fmt: skip


def _lines(text: str) -> list[str]:
    lines = text.strip("\n").split("\n")
    return [ln + "\n" for ln in lines[:-1]] + [lines[-1]]


# --- Platforma özgü metinler -------------------------------------------------------------------
COLAB_INTRO = f"""
# BIST Harness — {NAME} ince ayarı (Qwen3-4B-Instruct-2507, QLoRA, Colab T4)

> **Önce oku: ücretsiz Colab oturumu eğitim bitmeden kapanabilir.** Eğitim T4'te tahmini
> **3,5–4 saat** sürer (bist-ft 106 adımda 2 sa 37 dk sürdü; {NAME} ~150 adım). Ücretsiz Colab
> boşta kalan oturumu (~90 dk etkileşimsiz) ve GPU kotası dolan oturumu uyarısız kapatır; en uzun
> oturum da garanti değildir. Bu yüzden:
> - Checkpoint'ler **her 20 adımda** (~25–30 dk) doğrudan Drive'a yazılır (son 3 + en iyi tutulur).
> - Oturum koparsa: Çalışma zamanı → Yeniden bağlan; **1–6. hücreleri** yeniden çalıştır, sonra
>   **7. hücre (durum)** ve **8. hücre (kaldığı yerden devam)**. Yarım yazılmış checkpoint
>   kullanılmaz, kenara alınır; eğitim son tam checkpoint'ten aynı optimizer/zamanlayıcı/rastgelelik
>   durumuyla sürer. En çok ~20 adım (~30 dk) iş kaybolur.
> - GPU kotası dolduysa birkaç saat sonra aynı adımlarla devam et ya da Kaggle yedek notebook'una
>   (`kaggle_train_v2.ipynb`) geç.
> - Sekmeyi açık tut; bilgisayar uykuya geçmesin.

Hücreleri **sırayla ve tek tek** çalıştır; her hücrenin üstünde ne yaptığı ve beklenen çıktı
yazılı. Tasarım: `docs/finetune_v2_design.md`; ayarlar bist-ft ile aynı (yalnız kayıt sıklığı
25 → 20 adım).

Hazırlık (bilgisayarında, bir kez; adım adım `finetune/README.md`):
1. `python finetune/pack_colab.py --v2` → `finetune/dist/{BUNDLE}`.
2. Zip'i Google Drive'da `MyDrive/bist_ft2/` klasörüne yükle.
3. Colab sol menü → 🔑 Secrets → `HF_TOKEN` (notebook'ta ve çıktılarda hiçbir yerde yazılmaz);
   not defterine erişim ver.
4. Çalışma zamanı → Çalışma zamanı türünü değiştir → **T4 GPU**.
"""

KAGGLE_INTRO = f"""
# BIST Harness — {NAME} ince ayarı, Kaggle yedeği (Qwen3-4B-Instruct-2507, QLoRA, T4)

Colab oturumu tekrar tekrar kesilirse ya da GPU kotası biterse bu notebook kullanılır. Hücreler
Colab notebook'uyla aynıdır; yalnız yollar, gizli anahtar ve GPU seçimi farklıdır.

> **Kaggle'da önerilen çalıştırma: "Save Version → Save & Run All (Commit)".** Arka planda,
> tarayıcı açık kalmadan en çok 12 saat çalışır; eğitim tahmini **3,5–4 saat**. Etkileşimli
> oturum boşta kalınca kapanabilir. Çıktılar (`/kaggle/working/bist_ft2/`) sürüm çıktısı olarak
> saklanır ve Output sekmesinden indirilir. Haftalık GPU kotası ~30 saattir.
> - Devam: yarıda kalan bir sürümün çıktısını (veya Drive'daki `checkpoints/` klasörünü dataset
>   olarak) "Add Input" ile ekle; 3. hücre `/kaggle/input/*/checkpoints/checkpoint-*` bulursa
>   kopyalar ve 8. hücre son tam checkpoint'ten devam eder. Kütüphane sürümleri 2. hücrede
>   sabitlenir (aynı sürümle devam).

Hazırlık (bir kez):
1. `python finetune/pack_colab.py --v2` → `finetune/dist/{BUNDLE}`; Kaggle → Datasets → New
   Dataset (**Private**) olarak yükle, notebook'a "Add Input" ile ekle.
2. Add-ons → Secrets → `HF_TOKEN` ekle ve bu notebook'a bağla (yazdırılmaz).
3. Settings → Accelerator **GPU T4 x2** (tek GPU kullanılır), **Internet on** (kurulum için;
   hesap telefonla doğrulanmış olmalı).
"""

COLAB_SETUP = """
from google.colab import drive

drive.mount("/content/drive")

import pathlib

PLATFORM = "colab"
DRIVE_DIR = pathlib.Path("/content/drive/MyDrive/bist_ft2")
BUNDLE = DRIVE_DIR / "bist_ft2_bundle.zip"
OUT_DIR = DRIVE_DIR  # checkpoints/ ve export/ Drive'da (oturum kapansa da kalır)
GGUF_TMP = "/content/gguf"
"""

KAGGLE_SETUP = """
import os

os.environ["CUDA_VISIBLE_DEVICES"] = "0"  # T4 x2: tek GPU (torch import edilmeden önce)

import glob
import pathlib
import shutil

PLATFORM = "kaggle"
found = glob.glob("/kaggle/input/*/bist_ft2_bundle.zip") + glob.glob(
    "/kaggle/input/*/*/bist_ft2_bundle.zip"
)
assert len(found) == 1, f"bist_ft2_bundle.zip input olarak eklenmeli; bulunan: {found}"
BUNDLE = pathlib.Path(found[0])
OUT_DIR = pathlib.Path("/kaggle/working/bist_ft2")  # sürüm çıktısı olarak saklanır
GGUF_TMP = "/tmp/gguf"  # birleştirilmiş 16-bit ara dosyalar çıktı kotasına girmesin
# Devam: önceki sürüm çıktısı veya Drive checkpoints/ klasörü input olarak eklendiyse kopyala.
(OUT_DIR / "checkpoints").mkdir(parents=True, exist_ok=True)
previous = sorted(glob.glob("/kaggle/input/**/checkpoints/checkpoint-*", recursive=True))
if previous and not any((OUT_DIR / "checkpoints").glob("checkpoint-*")):
    for src in previous:
        shutil.copytree(src, OUT_DIR / "checkpoints" / pathlib.Path(src).name)
    print("önceki checkpoint'ler kopyalandı:", [pathlib.Path(p).name for p in previous])
"""

COLAB_TOKEN = """
from google.colab import userdata

os.environ["HF_TOKEN"] = userdata.get("HF_TOKEN")  # yazdırma
"""

KAGGLE_TOKEN = """
from kaggle_secrets import UserSecretsClient

os.environ["HF_TOKEN"] = UserSecretsClient().get_secret("HF_TOKEN")  # yazdırma
"""


# --- Ortak hücreler ------------------------------------------------------------------------------
def install() -> str:
    lines = [f'!pip install --no-deps "{k}=={v}"' for k, v in PINS.items() if k != "unsloth"]
    return "\n".join(["%%capture", f'!pip install "unsloth=={PINS["unsloth"]}"', *lines])


CONFIG = f"""
import hashlib
import json
import os
import zipfile

WORK = pathlib.Path("/content/bist_ft2") if PLATFORM == "colab" else pathlib.Path("/tmp/bist_ft2")
CKPT_DIR = OUT_DIR / "checkpoints"
EXPORT_DIR = OUT_DIR / "export"
for d in (CKPT_DIR, EXPORT_DIR):
    d.mkdir(parents=True, exist_ok=True)

BASE_MODEL = "Qwen/Qwen3-4B-Instruct-2507"
# Eğitim şablonu: HF sohbet şablonu (şablon eşleşme testiyle Ollama çıkarım önekine eşit).
HF_TEMPLATE_SHA256 = "64f85b198065d0fba2a81f37e10ed68161ce2c19a754c7100e67e0ca2ee9c326"
# Dışa aktarmada GGUF'a yazılacak base GGUF Jinja şablonu (Ollama çalışma anında bunu kullanır).
BASE_JINJA_SHA256 = "40c21f34cf67d8c760ef72f8ad3ae5afad514299d4b06e91dd9a8d705af7b541"
GGUF_NAME = "{GGUF_NAME}"
# bist-ft ile aynı ayarlar; yalnız eval/save 25 -> 20 adım (oturum kesilirse kayıp küçük kalsın).
CFG = {pprint.pformat(CFG, sort_dicts=False, width=96)}
PINS = {pprint.pformat(PINS, sort_dicts=False, width=96)}
print(json.dumps(CFG, indent=1))
"""

VERSIONS = """
import importlib.metadata as md_


def version(p):
    try:
        return md_.version(p)
    except md_.PackageNotFoundError:
        return None


versions = {p: version(p) for p in [*PINS, "unsloth_zoo", "torch"]}
print(json.dumps(versions, indent=1))
diff = {p: (versions[p], v) for p, v in PINS.items() if versions[p] != v}
print("bist-ft sürümlerinden farklı:", diff or "yok")
"""

BUNDLE_CHECK = """
with zipfile.ZipFile(BUNDLE) as z:
    z.extractall(WORK.parent)
manifest = json.loads((WORK / "data/manifest.json").read_text())
assert manifest["format"] == "harness_fmt_v3", manifest["format"]
for name, info in manifest["files"].items():
    if name == "rejected.jsonl":
        continue
    digest = hashlib.sha256((WORK / "data" / name).read_bytes()).hexdigest()
    assert digest == info["sha256"], f"{name} SHA-256 uyuşmuyor"
    print("ok", name, digest[:12])
print("örnek sayıları:", manifest["examples"], "| veri commit:", manifest["commit"])
"""

MODEL = """
# Unsloth, transformers'tan önce import edilmeli (yamaları ancak böyle uygulanır).
from unsloth import FastLanguageModel

# isort: split
from transformers import AutoTokenizer

model, _ = FastLanguageModel.from_pretrained(
    model_name=BASE_MODEL,
    max_seq_length=CFG["max_seq_length"],
    load_in_4bit=CFG["load_in_4bit"],
    dtype=None,
    token=os.environ["HF_TOKEN"],
)
tokenizer = AutoTokenizer.from_pretrained(BASE_MODEL, token=os.environ["HF_TOKEN"])
assert hashlib.sha256(tokenizer.chat_template.encode()).hexdigest() == HF_TEMPLATE_SHA256, (
    "HF sohbet şablonu değişmiş: şablon eşleşme testi yeniden koşulmalı"
)
model = FastLanguageModel.get_peft_model(
    model,
    r=CFG["r"],
    lora_alpha=CFG["lora_alpha"],
    lora_dropout=CFG["lora_dropout"],
    target_modules=CFG["target_modules"],
    bias="none",
    use_gradient_checkpointing="unsloth",
    random_state=CFG["seed"],
)
model.print_trainable_parameters()
"""

ENCODE = """
from datasets import Dataset


def load(name):
    return [json.loads(x) for x in (WORK / "data" / f"{name}.jsonl").read_text().splitlines()]


def hf_messages(messages):  # finetune/check_template.py ile aynı dönüşüm
    return [{k: v for k, v in m.items() if k != "tool_name"} for m in messages]


def encode(ex):
    tools = ex["tools"] or None
    prompt = tokenizer.apply_chat_template(
        hf_messages(ex["messages"]), tools=tools, tokenize=False, add_generation_prompt=True
    )
    full = tokenizer.apply_chat_template(
        hf_messages(ex["messages"] + [ex["target"]]), tools=tools, tokenize=False
    )
    assert full.startswith(prompt), ex["id"]
    p_ids = tokenizer(prompt, add_special_tokens=False)["input_ids"]
    ids = tokenizer(full, add_special_tokens=False)["input_ids"]
    assert ids[: len(p_ids)] == p_ids, ex["id"]
    assert (len(p_ids), len(ids)) == (ex["prompt_tokens"], ex["tokens"]), ex["id"]
    assert len(ids) <= CFG["max_seq_length"], ex["id"]
    return {
        "input_ids": ids,
        "attention_mask": [1] * len(ids),
        "labels": [-100] * len(p_ids) + ids[len(p_ids) :],
    }


train_rows, val_rows = load("train"), load("val")
train_ds = Dataset.from_list([encode(e) for e in train_rows])
val_ds = Dataset.from_list([encode(e) for e in val_rows])
print(
    "eğitim",
    len(train_ds),
    "doğrulama",
    len(val_ds),
    "en uzun",
    max(map(len, train_ds["input_ids"])),
)
"""

STATUS = """
import math

# Tam checkpoint: Trainer'ın devam için okuduğu dosyaların hepsi var ve boş değil.
REQUIRED = ("trainer_state.json", "optimizer.pt", "scheduler.pt", "adapter_model.safetensors")
batch = CFG["per_device_train_batch_size"] * CFG["gradient_accumulation_steps"]
total_steps = math.ceil(len(train_ds) / batch) * CFG["num_train_epochs"]


def checkpoints():
    out = []
    for d in sorted(CKPT_DIR.glob("checkpoint-*"), key=lambda p: int(p.name.split("-")[1])):
        ok = all((d / f).exists() and (d / f).stat().st_size > 0 for f in REQUIRED)
        evals = []
        if ok:
            try:
                state = json.loads((d / "trainer_state.json").read_text())
                evals = [h["eval_loss"] for h in state["log_history"] if "eval_loss" in h]
            except (json.JSONDecodeError, KeyError):
                ok = False
        out.append({"path": d, "step": int(d.name.split("-")[1]), "complete": ok,
                    "eval_loss": evals[-1] if evals else None})  # fmt: skip
    return out


def resume_point():
    \"\"\"Son tam checkpoint; yarım yazılmışlar `_incomplete/` altına alınır (Trainer okumaz).\"\"\"
    resume = None
    for c in checkpoints():
        if c["complete"]:
            resume = str(c["path"])
        else:
            (CKPT_DIR / "_incomplete").mkdir(exist_ok=True)
            c["path"].rename(CKPT_DIR / "_incomplete" / c["path"].name)
            print("yarım checkpoint kenara alındı:", c["path"].name)
    return resume


for c in checkpoints():
    print(c["path"].name, "tam" if c["complete"] else "YARIM", "eval_loss", c["eval_loss"])
done = max([c["step"] for c in checkpoints() if c["complete"]], default=0)
print(f"toplam adım {total_steps}; tamamlanan {done}; kalan {total_steps - done}")
"""

TRAIN = """
from transformers import DataCollatorForSeq2Seq, Trainer, TrainingArguments

# transformers 5'te warmup_ratio yok: ısınma adımı orandan açıkça hesaplanır (sürümden bağımsız).
warmup_steps = math.ceil(CFG["warmup_ratio"] * total_steps)
print("toplam adım", total_steps, "ısınma adımı", warmup_steps)

args = TrainingArguments(
    output_dir=str(CKPT_DIR),
    per_device_train_batch_size=CFG["per_device_train_batch_size"],
    per_device_eval_batch_size=1,
    gradient_accumulation_steps=CFG["gradient_accumulation_steps"],
    num_train_epochs=CFG["num_train_epochs"],
    learning_rate=CFG["learning_rate"],
    lr_scheduler_type=CFG["lr_scheduler_type"],
    warmup_steps=warmup_steps,
    weight_decay=CFG["weight_decay"],
    fp16=True,
    bf16=False,
    optim="adamw_8bit",
    logging_steps=5,
    eval_strategy="steps",
    eval_steps=CFG["eval_steps"],
    save_strategy="steps",
    save_steps=CFG["save_steps"],
    save_total_limit=CFG["save_total_limit"],
    load_best_model_at_end=True,
    metric_for_best_model="eval_loss",
    greater_is_better=False,
    seed=CFG["seed"],
    data_seed=CFG["seed"],
    report_to="none",
    remove_unused_columns=False,
)
trainer = Trainer(
    model=model,
    args=args,
    train_dataset=train_ds,
    eval_dataset=val_ds,
    data_collator=DataCollatorForSeq2Seq(tokenizer, padding=True, label_pad_token_id=-100),
)
last = resume_point()
print("kaldığı yerden devam:", last or "yok (baştan)")
result = trainer.train(resume_from_checkpoint=last)
print(result)
"""

LOSS = """
metrics = trainer.evaluate()
print(metrics)
history = trainer.state.log_history
(EXPORT_DIR / "loss_history.json").write_text(json.dumps(history, indent=1))
for h in history:
    if "eval_loss" in h or "loss" in h:
        print(h.get("step"), h.get("loss"), h.get("eval_loss"))
print("en iyi checkpoint:", trainer.state.best_model_checkpoint)
"""

ADAPTER = """
model.save_pretrained(str(EXPORT_DIR / "lora_adapter"))
tokenizer.save_pretrained(str(EXPORT_DIR / "lora_adapter"))
print(sorted(p.name for p in (EXPORT_DIR / "lora_adapter").iterdir()))
"""

GGUF = """
base_jinja = (WORK / "templates/qwen3-4b-instruct-2507.gguf_chat_template.jinja").read_text()
assert hashlib.sha256(base_jinja.encode()).hexdigest() == BASE_JINJA_SHA256
tokenizer.chat_template = base_jinja
model.save_pretrained_gguf(GGUF_TMP, tokenizer, quantization_method=CFG["quantization"])
# Unsloth çıktıyı `<dizin>_gguf` klasörüne yazabiliyor (sürüme göre): iki yere de bakılır,
# nicemleme adı dosya adında olan tek GGUF seçilir.
found = [f for d in (GGUF_TMP, GGUF_TMP + "_gguf") for f in pathlib.Path(d).glob("*.gguf")]
wanted = [f for f in found if CFG["quantization"].lower() in f.name.lower()]
assert len(wanted) == 1, f"beklenen tek {CFG['quantization']} GGUF, bulunan: {found}"
gguf_path = wanted[0]
print(gguf_path, round(gguf_path.stat().st_size / 2**30, 2), "GB")

from gguf import GGUFReader

reader = GGUFReader(str(gguf_path))
field = reader.fields["tokenizer.chat_template"]
embedded = bytes(field.parts[field.data[0]]).decode("utf-8")
assert embedded == base_jinja, "GGUF şablonu base ile aynı değil"
print("GGUF sohbet şablonu = base GGUF şablonu ✓")
"""

MODELFILE = """
import shutil

go_template = (WORK / "templates/qwen3-4b-instruct-2507.modelfile_template.gotmpl").read_text()
modelfile = (
    f"FROM ./{GGUF_NAME}\\n"
    f'TEMPLATE \"\"\"{go_template}\"\"\"\\n'
    'PARAMETER stop "<|im_start|>"\\n'
    'PARAMETER stop "<|im_end|>"\\n'
    "PARAMETER temperature 0\\n"
    "PARAMETER top_k 1\\n"
    "PARAMETER seed 42\\n"
    "PARAMETER num_ctx 16384\\n"
    "PARAMETER repeat_penalty 1\\n"
)
(EXPORT_DIR / "Modelfile").write_text(modelfile)
shutil.copy(gguf_path, EXPORT_DIR / GGUF_NAME)
print((EXPORT_DIR / "Modelfile").read_text()[:200], "...")
"""

RUN_INFO = """
def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 24), b""):
            h.update(chunk)
    return h.hexdigest()


info = {
    "model": "bist-ft2",
    "platform": PLATFORM,
    "config": CFG,
    "base_model": BASE_MODEL,
    "data_manifest": manifest,
    "versions": versions,
    "final_eval": metrics,
    "best_checkpoint": trainer.state.best_model_checkpoint,
    "files": {p.name: sha(p) for p in EXPORT_DIR.iterdir() if p.is_file() and p.suffix != ".json"},
}
(EXPORT_DIR / "run_info.json").write_text(json.dumps(info, indent=1, default=str))
print(json.dumps(info["files"], indent=1))
"""


def cells(platform: str) -> list[dict]:
    colab = platform == "colab"
    where = "Drive'daki `MyDrive/bist_ft2/`" if colab else "`/kaggle/working/bist_ft2/`"
    return [
        md(COLAB_INTRO if colab else KAGGLE_INTRO),
        md("## 1. GPU kontrolü\nBeklenen: `Tesla T4`, ~15 GB bellek."),
        code("!nvidia-smi --query-gpu=name,memory.total --format=csv"),
        md(
            "## 2. Kurulum (sürümler bist-ft eğitimiyle aynı)\n~2–3 dk. Sürümler 4. hücrede "
            "yazdırılır ve `run_info.json`'a girer. Kurulum sabit sürümle başarısız olursa "
            "sabitlemeyi kaldırma kararını bana sor (farklı sürüm kayda geçer)."
        ),  # fmt: skip
        code(install()),
        md(f"## 3. Yollar\nÇıktılar (checkpoint'ler, adapter, GGUF, Modelfile) {where} altında."),
        code(COLAB_SETUP if colab else KAGGLE_SETUP),
        md(
            "## 4. Yapılandırma ve sürümler\nTüm sabitler burada; ayarlar bist-ft ile aynı "
            "(yalnız eval/save 20 adım). Beklenen: farklı sürüm `yok`."
        ),  # fmt: skip
        code(CONFIG.strip() + "\n\n" + VERSIONS.strip()),
        md(
            "## 5. Veri paketi ve bütünlük denetimi\nZip açılır; her dosyanın SHA-256'sı "
            "`manifest.json` ile karşılaştırılır. Beklenen: tüm satırlar `ok`, biçim "
            "harness_fmt_v3, örnek sayıları veri raporuyla aynı."
        ),  # fmt: skip
        code(BUNDLE_CHECK),
        md(
            "## 6. HF token ve model\n`HF_TOKEN` gizli anahtardan okunur, yazdırılmaz. Taban model "
            "4-bit yüklenir; tokenizer şablon özeti denetlenir. Ardından örnekler hazırlanır: "
            "yalnız son assistant turu öğretilir; token sayıları yerelde ölçülenle aynı olmalı."
        ),  # fmt: skip
        code((COLAB_TOKEN if colab else KAGGLE_TOKEN).strip() + "\n\n" + MODEL.strip()),
        code(ENCODE),
        md(
            "## 7. Durum: kayıtlı checkpoint'ler\nHer oturum açılışında (ilk kez dahil) çalıştır. "
            "Beklenen ilk seferde: checkpoint yok, tamamlanan 0. Devamda: son tam checkpoint ve "
            "kalan adım."
        ),  # fmt: skip
        code(STATUS),
        md(
            "## 8. Eğitim — kaldığı yerden devam\nCheckpoint varsa son tam olandan devam eder, "
            "yoksa baştan başlar; her 20 adımda doğrulama kaybı ve checkpoint yazılır. Oturum "
            "koparsa: 1–7'yi yeniden çalıştır, sonra bu hücreyi. Beklenen: eğitim ve doğrulama "
            "kaybı düşer."
        ),  # fmt: skip
        code(TRAIN),
        md(
            "## 9. Doğrulama kaybı ve kayıp eğrisi\nEn iyi checkpoint yüklenmiş durumda; "
            "`loss_history.json` yazılır."
        ),  # fmt: skip
        code(LOSS),
        md("## 10. Adapter'ı kaydet\nGGUF dışa aktarma bozulursa buradan yeniden üretilir."),
        code(ADAPTER),
        md(
            "## 11. GGUF q4_K_M dışa aktarma — base şablonuyla\nDışa aktarmadan hemen önce "
            "tokenizer şablonu base GGUF Jinja şablonuyla değiştirilir; GGUF içindeki şablon "
            "base ile bayt bayt karşılaştırılır. ~10–15 dk."
        ),  # fmt: skip
        code(GGUF),
        md(
            "## 12. Modelfile (base ile aynı şablon ve ayarlar)\n`TEMPLATE` base'in Go "
            "şablonu; temperature 0, top_k 1, seed 42, num_ctx 16384, base stop token'ları."
        ),  # fmt: skip
        code(MODELFILE),
        md(
            f"## 13. Çalışma bilgisi ve indirme listesi\nİndirilecekler ({where}`export/`): "
            f"`{GGUF_NAME}`, `Modelfile`, `run_info.json`, `loss_history.json` (adım adım: "
            "`finetune/README.md`)."
        ),  # fmt: skip
        code(RUN_INFO),
    ]


def notebook(platform: str) -> dict:
    meta = {"kernelspec": {"display_name": "Python 3", "name": "python3"},
            "language_info": {"name": "python"}}  # fmt: skip
    if platform == "colab":
        meta |= {"accelerator": "GPU", "colab": {"gpuType": "T4", "provenance": []}}
    return {"cells": cells(platform), "metadata": meta, "nbformat": 4, "nbformat_minor": 0}


def render(platform: str) -> str:
    return json.dumps(notebook(platform), ensure_ascii=False, indent=1) + "\n"


PATHS = {"colab": FT / "colab_train_v2.ipynb", "kaggle": FT / "kaggle_train_v2.ipynb"}


def main() -> int:
    for platform, path in PATHS.items():
        path.write_text(render(platform), encoding="utf-8", newline="\n")
        print(path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
