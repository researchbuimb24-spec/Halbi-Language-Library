"""LoRA fine-tuning script for NLLB-200 distilled (``hi->hlb`` and ``hne->hlb`` transfer).

License notice: ``facebook/nllb-200-distilled-600M`` is CC BY-NC 4.0 (non-commercial only).
Install optional dependencies: ``pip install halbi-translate[ml]``.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from halbi_translate.config import DEFAULT_HALBI_TOKEN, DEFAULT_PIVOT_MODEL


def load_jsonl(path: Path) -> list[dict[str, object]]:
    with path.open("r", encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


def train_lora(
    *,
    train_path: Path,
    dev_path: Path,
    output_dir: Path,
    model_name: str = DEFAULT_PIVOT_MODEL,
    source_nllb_code: str = "hin_Deva",
    halbi_token: str = DEFAULT_HALBI_TOKEN,
    init_from_code: str = "hne_Deva",
    epochs: int = 5,
    batch_size: int = 8,
    lr: float = 2e-4,
    lora_r: int = 16,
    lora_alpha: int = 32,
) -> None:
    """Fine-tune NLLB-200 + LoRA with ``hlb_Deva`` initialized from ``hne_Deva`` (or ``hin_Deva``)."""
    try:
        import torch
        from datasets import Dataset
        from peft import LoraConfig, TaskType, get_peft_model
        from transformers import (
            AutoModelForSeq2SeqLM,
            AutoTokenizer,
            DataCollatorForSeq2Seq,
            Seq2SeqTrainer,
            Seq2SeqTrainingArguments,
        )
    except ImportError as exc:
        raise ImportError("Install `halbi-translate[ml]` to run LoRA training.") from exc

    tokenizer = AutoTokenizer.from_pretrained(model_name, src_lang=source_nllb_code)
    model = AutoModelForSeq2SeqLM.from_pretrained(model_name)

    if halbi_token not in tokenizer.get_vocab():
        tokenizer.add_special_tokens({"additional_special_tokens": [halbi_token]})
        model.resize_token_embeddings(len(tokenizer))
        # Transfer-learning initialization: seed hlb_Deva embedding from Chhattisgarhi (hne_Deva).
        hlb_id = tokenizer.convert_tokens_to_ids(halbi_token)
        init_id = tokenizer.convert_tokens_to_ids(init_from_code)
        with torch.no_grad():
            emb = model.get_input_embeddings().weight
            if init_id != tokenizer.unk_token_id:
                emb[hlb_id].copy_(emb[init_id])

    peft_config = LoraConfig(
        task_type=TaskType.SEQ_2_SEQ_LM,
        r=lora_r,
        lora_alpha=lora_alpha,
        lora_dropout=0.05,
        target_modules=["q_proj", "v_proj", "k_proj", "out_proj"],
    )
    model = get_peft_model(model, peft_config)

    train_rows = load_jsonl(train_path)
    dev_rows = load_jsonl(dev_path)

    def tokenize_fn(batch: dict[str, list[str]]) -> dict[str, object]:
        tokenizer.src_lang = source_nllb_code
        model_inputs = tokenizer(batch["source_text"], max_length=256, truncation=True)
        tokenizer.tgt_lang = halbi_token
        labels = tokenizer(text_target=batch["target_text"], max_length=256, truncation=True)
        model_inputs["labels"] = labels["input_ids"]
        return model_inputs

    ds_train = Dataset.from_list(train_rows).map(tokenize_fn, batched=True)
    ds_dev = Dataset.from_list(dev_rows).map(tokenize_fn, batched=True)

    output_dir.mkdir(parents=True, exist_ok=True)
    args = Seq2SeqTrainingArguments(
        output_dir=str(output_dir),
        num_train_epochs=epochs,
        per_device_train_batch_size=batch_size,
        per_device_eval_batch_size=batch_size,
        learning_rate=lr,
        evaluation_strategy="epoch",
        save_strategy="epoch",
        predict_with_generate=True,
        fp16=torch.cuda.is_available(),
        logging_steps=25,
        report_to="none",
    )

    trainer = Seq2SeqTrainer(
        model=model,
        args=args,
        train_dataset=ds_train,
        eval_dataset=ds_dev,
        data_collator=DataCollatorForSeq2Seq(tokenizer, model=model),
        tokenizer=tokenizer,
    )
    trainer.train()
    model.save_pretrained(str(output_dir))
    tokenizer.save_pretrained(str(output_dir))


def main() -> None:
    parser = argparse.ArgumentParser(description="Fine-tune NLLB-200 + LoRA for Halbi.")
    parser.add_argument("--train", required=True, type=Path)
    parser.add_argument("--dev", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--model", default=DEFAULT_PIVOT_MODEL)
    parser.add_argument("--source-lang", default="hin_Deva", choices=("hin_Deva", "hne_Deva"))
    parser.add_argument("--init-from", default="hne_Deva", choices=("hne_Deva", "hin_Deva", "ory_Orya"))
    parser.add_argument("--epochs", type=int, default=5)
    parser.add_argument("--batch-size", type=int, default=8)
    parser.add_argument("--lr", type=float, default=2e-4)
    args = parser.parse_args()
    train_lora(
        train_path=args.train,
        dev_path=args.dev,
        output_dir=args.output,
        model_name=args.model,
        source_nllb_code=args.source_lang,
        init_from_code=args.init_from,
        epochs=args.epochs,
        batch_size=args.batch_size,
        lr=args.lr,
    )


if __name__ == "__main__":
    main()
