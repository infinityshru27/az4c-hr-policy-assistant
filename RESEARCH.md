# Research Note: HR Policy Assistant

## 1. Chunking: How I split the handbook

Chunking divides a long document into smaller pieces so that relevant information can be retrieved without passing the entire document to the language model.

| Option | How it works | Good for | Limitations |
|---|---|---|---|
| By section heading | Split the handbook using numbered subsection headings. | Policy documents with clear sections, titles and tables. | A section can be longer than the ideal context size. |
| Fixed size with overlap | Split text into chunks of a fixed number of words or tokens, with some repeated text between chunks. | Documents without a consistent heading structure. | Can split a policy condition or table across chunks. |
| By paragraph | Each paragraph becomes a separate chunk. | Short, independent explanations. | Related rules and exceptions may become separated. |

**I chose:** Heading-based chunking.

**Because:** The handbook has numbered subsections such as 4.2 Earned Leave and 8.1 Notice Period. Keeping each subsection together preserves its policy context, heading and related conditions. It also makes it easier to return the correct section to the employee.

I implemented this by identifying numbered subsection headings and collecting their content until the next subsection. Appendix A is excluded because it contains superseded policies.

## 2. Retrieval: How I find the right section

| Option | How it works | Good for | Limitations |
|---|---|---|---|
| Keyword search / BM25 | Finds documents using matching words. BM25 ranks documents based on term frequency and how rare a term is. | Exact policy terms, section names, grades and numerical details. | May miss questions phrased using different words. |
| Vector search | Converts text into embeddings and retrieves semantically similar content. | Paraphrased questions and similar meanings. | Can retrieve conceptually similar but factually incorrect sections, especially when exact numbers matter. |
| Hybrid retrieval | Combines keyword and vector retrieval. | Documents requiring both exact terminology and semantic matching. | More complex and requires tuning and evaluation. |

**I chose:** A lightweight keyword-based retrieval approach with heading weighting and selected synonyms.

My implementation is a custom keyword-overlap method, not a full BM25 implementation.

The retrieval method:
- Tokenizes the question and handbook sections.
- Removes generic words that produce irrelevant matches.
- Gives heading matches more weight than ordinary content matches.
- Expands selected synonyms, such as vacation and leave.
- Requires sufficiently specific matching terms to reduce false-positive retrieval.

**Why this choice:** Employee handbook questions frequently involve exact terms, policy names, grades and numerical values. A lightweight keyword method is easy to understand, fast and does not require an external embedding service.

I researched vector and hybrid retrieval but did not implement or benchmark them in this project.

## 3. Stopping made-up answers

A wrong HR policy answer can be more harmful than refusing to answer. Therefore, unsupported questions should receive a response containing "Please ask HR".

I used several safeguards:

1. **Retrieval filtering:** Generic words are removed, and retrieval requires sufficiently specific matches.
2. **Heading relevance:** Matching policy titles receive higher scores than ordinary content matches.
3. **Evidence-based generation:** The retrieved handbook sections are supplied to the language model, with instructions to use only that evidence.
4. **Fallback response:** If no relevant section is retrieved, the assistant returns an HR fallback with `section: None`.
5. **Model refusal handling:** If the model indicates that the evidence is insufficient, the assistant also returns the fallback.
6. **Superseded policies:** Appendix A is excluded during parsing because it contains old policies replaced by current policies.
7. **Dynamic handbook loading:** The assistant reads the handbook through `load_handbook()` instead of hardcoding policy values.

These safeguards reduce unsupported answers, but they do not guarantee that a language model will never hallucinate. Stronger evidence validation and confidence thresholds would improve reliability.

## 4. My test set and accuracy

My independent test set is stored in:

`tests/own_questions.json`

It contains 20 questions:
- 15 supported policy questions.
- 5 unsupported questions.
- Questions phrased differently from the handbook.
- Questions covering leave, travel, work-from-home, insurance, notice periods and office facilities.

The evaluation script is:

`tests/evaluate_own.py`

The initial full answer-quality evaluation produced the following results:

| Measure | Result |
|---|---:|
| Questions in my test set | 20 |
| Correct section | 20 / 20 (100%) |
| Supported answers matching all expected fact phrases | 6 / 15 (40%) |
| Unsupported questions correctly refused | 5 / 5 (100%) |
| Covered questions incorrectly refused | 0 / 15 (0%) |

**Important evaluation limitation:** Fact matching uses normalized exact phrases rather than semantic comparison. Consequently, some answers that expressed the correct meaning using different wording or number formatting were marked incorrect. However, manual review also identified genuine answer-quality issues, including an omitted policy condition and an initially contradictory answer. I subsequently tested and corrected the sick-leave response.

The 40% figure should therefore be interpreted as strict expected-phrase matching, not as a complete measure of semantic answer accuracy.

The provided assignment test suite also passed all 8 tests.

## What I learned and what I would improve

The experiments showed that identifying the correct section is not enough. The generated answer must also preserve all important policy conditions, exceptions and numerical details.

With more time, I would:

- Implement and compare BM25, vector and hybrid retrieval.
- Add a confidence threshold and stronger evidence validation.
- Evaluate answers using more robust fact-level checks.
- Test more multi-part questions and tricky policy exceptions.
- Reduce irrelevant information in generated answers.
- Explore a faster model or optimized inference to reduce CPU execution time.

## References

1. Robertson and Walker, *Some Simple Effective Approximations to the 2-Poisson Model for Probabilistic Weighted Retrieval*, 1994. [Information retrieval research](https://www.microsoft.com/en-us/research/publication/some-simple-effective-approximations-to-the-2-poisson-model-for-probabilistic-weighted-retrieval/).
2. Reimers and Gurevych, *Sentence-BERT: Sentence Embeddings using Siamese BERT-Networks*, 2019. [Research paper](https://arxiv.org/abs/1908.10084).
3. Lewis et al., *Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks*, 2020. [Research paper](https://arxiv.org/abs/2005.11401).

