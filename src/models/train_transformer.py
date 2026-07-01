import os
import sys
import json
import torch
from torch.utils.data import Dataset
from transformers import AutoTokenizer, T5ForConditionalGeneration, Seq2SeqTrainer, Seq2SeqTrainingArguments

# Add root path to import custom packages
sys.path.append(os.path.join(os.path.dirname(__file__), '../../'))
from src.data.context_extractor import ContextExtractor

class MISRACodeDataset(Dataset):
    def __init__(self, data_pairs, tokenizer, max_source_length=128, max_target_length=128):
        self.data_pairs = data_pairs
        self.tokenizer = tokenizer
        self.max_source_length = max_source_length
        self.max_target_length = max_target_length

    def __len__(self):
        return len(self.data_pairs)

    def __getitem__(self, idx):
        source, target = self.data_pairs[idx]
        
        # Tokenize inputs
        source_inputs = self.tokenizer(
            source,
            max_length=self.max_source_length,
            padding="max_length",
            truncation=True,
            return_tensors="pt"
        )
        
        # Tokenize targets
        target_inputs = self.tokenizer(
            target,
            max_length=self.max_target_length,
            padding="max_length",
            truncation=True,
            return_tensors="pt"
        )
        
        labels = target_inputs.input_ids.squeeze(0)
        # Replace padding token id with -100 to ignore it in loss computation
        labels[labels == self.tokenizer.pad_token_id] = -100
        
        return {
            'input_ids': source_inputs.input_ids.squeeze(0),
            'attention_mask': source_inputs.attention_mask.squeeze(0),
            'labels': labels
        }

def generate_synthetic_remediation_pairs():
    """
    Generate synthetic prompt-response training pairs based on sample C files 
    to create a stable baseline for CodeT5 training demonstration.
    """
    extractor = ContextExtractor(window_size=3)
    data_pairs = []
    
    # 1. Add Rule 15.6 braces violation training pair
    violation_file_15_6 = 'tests/sample_codes/rule_15_6_violation.c'
    if os.path.exists(violation_file_15_6):
        res = extractor.extract_context(violation_file_15_6, line_num=5, rule_name="Rule 15.6")
        if res:
            # Source: Prompts with braces missing
            source = res['prompt']
            # Target: Correct remediation code with braces added
            target = "if (val > 0) {\n    printf(\"val is positive: %d\\n\", val);\n}"
            data_pairs.append((source, target))
            
    # 2. Add Rule 21.3 dynamic memory allocation violation training pair
    # Create a simple synthetic context for Rule 21.3 malloc
    source_malloc = (
        "[CLS] Rule: Rule 21.3 | Context:\n"
        "void process_data() {\n"
        "    int *buffer = (int *)malloc(10 * sizeof(int));\n"
        "    free(buffer);\n"
        "}\n[SEP]"
    )
    target_static = (
        "void process_data() {\n"
        "    static int buffer[10];\n"
        "}"
    )
    data_pairs.append((source_malloc, target_static))
    
    # Duplicate data pairs to make a small dataset for trainer validation
    return data_pairs * 5

def main():
    print("[Transformer] Initializing CodeT5 Fine-tuning Pipeline (Phase 4)...")
    
    # 1. Prepare data
    data_pairs = generate_synthetic_remediation_pairs()
    if not data_pairs:
        print("Error: Training data pairs could not be generated.")
        return
        
    print(f"Generated {len(data_pairs)} prompt-target pairs for training.")
    
    # 2. Load tokenizer and model (t5-small is lightweight and stable for demo)
    model_name = "t5-small"
    print(f"Loading pretrained tokenizer & model: {model_name}...")
    
    try:
        tokenizer = AutoTokenizer.from_pretrained(model_name, use_fast=False)
        model = T5ForConditionalGeneration.from_pretrained(model_name)
    except Exception as e:
        print(f"Error loading Hugging Face model: {e}")
        print("Tip: Make sure you have an active internet connection to download codet5-small.")
        return
        
    # 3. Create datasets
    train_dataset = MISRACodeDataset(data_pairs, tokenizer)
    
    # 4. Define training arguments
    # Optimized for fast baseline demonstration on CPU/GPU
    output_dir = 'data/processed/codet5_training_output'
    training_args = Seq2SeqTrainingArguments(
        output_dir=output_dir,
        num_train_epochs=1,
        max_steps=3,  # Fast 3 steps to demonstrate structural correctness quickly
        per_device_train_batch_size=1,
        warmup_steps=1,
        weight_decay=0.01,
        logging_steps=1,
        save_strategy="no",
        fp16=False,  # Set to False to prevent CPU dtype issues
        report_to="none"
    )
    
    # 5. Initialize Seq2SeqTrainer
    trainer = Seq2SeqTrainer(
        model=model,
        args=training_args,
        train_dataset=train_dataset
    )
    
    # 6. Train and Save Model
    print("\n--- Starting CodeT5 Model Fine-tuning ---")
    trainer.train()
    
    save_path = 'data/processed/codet5_misra_remediator'
    model.save_pretrained(save_path)
    tokenizer.save_pretrained(save_path)
    
    print(f"\nTransformer fine-tuning completed successfully!")
    print(f"Saved optimized CodeT5 model to: {save_path}")

if __name__ == "__main__":
    main()
