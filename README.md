# AZ4C Campus Assignment, Level 4: HR Policy Assistant

## Assignment

This project implements an HR Policy Assistant for Tarangini Softworks. It answers employee questions using the employee handbook, identifies the supporting policy section, and avoids guessing when the handbook does not contain enough information.

## Project overview

I built an HR Policy Assistant using Python and Retrieval-Augmented Generation (RAG).

The assistant:
- Loads the generated employee handbook dynamically.
- Splits the handbook into numbered subsections.
- Retrieves relevant sections using keyword matching, heading relevance and selected synonyms.
- Uses a language model to generate concise answers based only on retrieved handbook evidence.
- Returns the supporting section independently of the language model.
- Responds with "Please ask HR" when relevant evidence is unavailable or the model indicates that the question is unsupported.

The public interface returns:
- `answer`: The response to the employee's question.
- `section`: The supporting handbook section, or `None` when the question cannot be answered.

## How to run

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

For local Hugging Face model execution, install the optional dependencies:

```bash
pip install -r requirements-local.txt
```

### 2. Generate your handbook

```bash
python data/generate.py --me your.email@example.com
```

Use the email address from your assignment invitation.

### 3. Configure the model

For a local Hugging Face model, configure:

```bash
export LLM_PROVIDER=local
export LLM_MODEL=Qwen/Qwen2.5-1.5B-Instruct
```

The model must be downloaded and available locally.

For an OpenAI-compatible endpoint, configure `LLM_BASE_URL`, `LLM_MODEL`, and `LLM_API_KEY` using your environment variables. Never commit API keys.

### 4. Run the assistant tests

```bash
python -m pytest -q
```

### 5. Run the independent evaluation

```bash
python tests/evaluate_own.py
```

## Implementation

- Parsed the handbook into numbered subsections while preserving section titles and content.
- Excluded Appendix A because it contains superseded policies.
- Implemented keyword-based retrieval with heading relevance and selected synonyms.
- Used stricter matching conditions to reduce false-positive retrieval for unsupported questions.
- Passed retrieved handbook content to the language model as its answer evidence.
- Kept section selection independent of the model.
- Added an HR fallback response when relevant evidence is unavailable or the model indicates that the answer is unsupported.
- Loaded the local model once and reused it to avoid repeated model initialization.

## Challenges and solutions

**Retrieval accuracy:** Similar policy sections sometimes contain overlapping words. I improved retrieval by giving heading matches more weight than ordinary content matches and adding selected synonyms.

**Superseded policies:** Old policy information could lead to incorrect answers. I excluded Appendix A during section parsing.

**Unsupported questions:** Questions outside the handbook should not receive invented answers. I added stricter retrieval matching and an HR fallback.

**Local model setup:** Running a language model locally on a CPU can be slow. I load the model once and reuse it rather than loading it for every question.

## Testing

The provided test suite passed:

- **8 out of 8 tests passed.**

My independent test set contains 20 questions, including supported policy questions and unsupported questions. It covers paraphrased questions, policy details and refusal behaviour.

The initial retrieval evaluation correctly identified the expected sections for 15 supported questions and rejected all 5 unsupported questions. The final answer-quality evaluation is maintained separately in `tests/own_results.json`.

## What I would improve

- Compare keyword retrieval with BM25, vector retrieval and hybrid retrieval.
- Add a confidence threshold and stronger evidence validation.
- Improve handling of multi-part questions and ambiguous queries.
- Expand automated tests for policy exceptions, tables and paraphrased questions.
- Evaluate answer accuracy and section accuracy on a larger independent test set.

## AI tool usage

I used ChatGPT as a development assistant to understand the assignment, discuss retrieval approaches, debug implementation issues, review code and improve documentation. I reviewed and tested the implementation and am responsible for understanding and explaining the final design.

## Submission

This project is submitted as part of the AZ4C Campus Assignment, Level 4: HR Policy Assistant.
