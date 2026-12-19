# Native-Speaker Review Workflow (`review/`)

1. **Export** candidate outputs for review:
   ```python
   from review import export_for_review
   export_for_review(["How are you?", "He went to the market."], "review_batch_01.csv")
   ```
2. **Review**: Native Halbi speakers fill in `corrected_text`, `adequacy_1_to_5`, `fluency_1_to_5`, `reviewer_id`, and set `verified=true`.
3. **Import** verified corrections directly into Translation Memory (immediately improving production lookups without retraining):
   ```python
   from review import import_corrections_to_tm
   tm, count = import_corrections_to_tm("review_batch_01.csv", save_path="data/translation_memory.jsonl")
   ```
4. **Retrain**: Periodically run `data_pipeline.pipeline.run_cleaning_pipeline(...)` and `train/train_lora.py` on the accumulated verified dataset.
