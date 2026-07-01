import os

class ContextExtractor:
    def __init__(self, window_size=3):
        """
        Extracts surrounding code context for a given violation node location.
        Formats the context into a prompt template suitable for Seq2Seq (CodeT5) models.
        """
        self.window_size = window_size

    def extract_context(self, file_path, line_num, rule_name):
        """
        Read C source code and extract lines [line_num - window_size, line_num + window_size].
        Formats prompt as: [CLS] Rule: {rule_name} | Context: {context_code} [SEP]
        """
        if not os.path.exists(file_path):
            print(f"File not found for context extraction: {file_path}")
            return None

        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                lines = f.readlines()

            total_lines = len(lines)
            # Line numbers are typically 1-indexed; convert to 0-based list index
            zero_based_idx = line_num - 1

            if zero_based_idx < 0 or zero_based_idx >= total_lines:
                print(f"Invalid line number {line_num} for file {file_path} (total lines: {total_lines})")
                return None

            # Calculate context window boundaries
            start = max(0, zero_based_idx - self.window_size)
            end = min(total_lines, zero_based_idx + self.window_size + 1)

            context_lines = lines[start:end]
            # Strip trailing newline only at outer boundaries, keep original spacing inside
            context_str = "".join(context_lines).strip()

            # Formulate the prompt for Transformer
            prompt = f"[CLS] Rule: {rule_name} | Context:\n{context_str}\n[SEP]"
            target_line_code = lines[zero_based_idx].strip()

            return {
                'prompt': prompt,
                'context_str': context_str,
                'target_line_code': target_line_code,
                'start_line': start + 1,
                'end_line': end
            }

        except Exception as e:
            print(f"Error extracting context: {e}")
            return None

def main():
    # Simple verification run
    import sys
    sys.path.append(os.path.join(os.path.dirname(__file__), '../../'))
    
    extractor = ContextExtractor(window_size=2)
    sample_file = 'tests/sample_codes/rule_15_6_violation.c'
    
    if os.path.exists(sample_file):
        print(f"Extracting context from {sample_file} around line 5...")
        result = extractor.extract_context(sample_file, line_num=5, rule_name="Rule 15.6")
        if result:
            print("\n--- Formatted Prompt for CodeT5 ---")
            print(result['prompt'])
            print("\nTarget Line Code:", result['target_line_code'])
    else:
        print(f"Sample file {sample_file} not found. Run from project root.")

if __name__ == "__main__":
    main()
