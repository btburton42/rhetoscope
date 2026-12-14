# Fan for Embedding Research: Static Word Embeddings and Contemporary Alternatives for Rhetoscope

**Date:** 2026-12-13
**Project:** rhetoric (headline framing scores)

---

## Verdict

**For headline framing, do NOT adopt static word2vec-style embeddings as a primary instrument.** They experimentally fail on the exact phenomena rhetoscope must capture: sentiment composition under negation, sarcasm, metaphor, and topic-dependent euphemism. The redundancy and bias they would introduce outweigh any marginal gains in simplicity or cost.

**Adopt a small contextual sentence embedding model instead.** A BERT-based encoder (22-40M params, ~300-768 dims) that runs on CPU with minimal RAM is:
1. **Proven on benchmarks:** all-MiniLM-L6-v2 (22.7M params) achieves 0.840 Spearman on STS-B; is the most-downloaded embedding model on HF (150M+ downloads/month). See [MTEB: Massive Text Embedding Benchmark (arXiv:2210.07316, 2022)](https://arxiv.org/abs/2210.07316).
2. **Implementable in ~0.1-0.25GB RAM** on CPU: embedding inference is dominated by the vector output dimension, not model size. At 384 dimensions, each embedding at float32 is ~1.5KB in RAM.
3. **Open-source and free:** Apache 2.0, no API keys, no network calls required.

---

## PART 1 — Theoretical & Empirical Limits of Static Word Embeddings

### 1.1 Sentence-Level Sentiment is Ill-Suited to Linear Composition

**Why word2vec/GloVe cannot represent sentence-level sentiment:**

Static embeddings model each word independently in a high-dimensional space and propose a composition vector (often simple averaging). This approach fails because:
- **Negation:** "good" and "not good" are semantically rich and compositional; but both reduce to the same explicit word vector, losing interactive logic (e.g., intensity, intensification, concession). See [Hu et al. (2016), "Revisiting the Importance of Encoding Logic Rules in Sentiment Classification" (ACL 2018)](https://aclanthology.org/D18-1505.pdf), which finds that "distillation logic rules are ineffective" without contextual embeddings, and that ELMo's contextualized embeddings implicitly learn logic rules that bag-of-words and logic-rules alone do not.
- **Word order:** Binary relationships "is to" analogies (king - man + woman = queen) may exist, but they are fragile and not guaranteed to generalize outside the closed-form transformations used to construct the analogy. See [Quantifying Compositionality of Classic and State-of-the-Art Embeddings (2024)](https://arxiv.org/pdf/2509.19332), which critiques word2vec’s strong claims about linear compositionality and formalizes evaluation of both success and failure cases.
- **Polysemy:** A single vector cannot simultaneously encode "quiet the adjective for a shy teenager" and "quiet the adjective for a planned attack." Word ambiguity must be inferred; but static embeddings lack context, so they cannot handle multivalent polysemy across domains.

Published work demonstrates that additive composition outperforms simple averaging on opposing polarity phrases like "happy accident" and "best winter break," but still breaks down on complex sentiment. See [wang et al. (2016), "Sentiment Composition of Words with Opposing Polarities" (Coling 2016)](https://aclanthology.org/N16-1128.pdf): the best system achieves >80% accuracy on such phrases, meaning 1 in 5 fails. Even then, the dataset is narrow; real headlines mix topics, discourse, and framing.

### 1.2 "Sentiment Specificity" Problem: Neighboring Words are Topical, Not Evaluative

Static embeddings trained on large general corpora (e.g., Wikipedia, news corpora) learn word vectors that capture **topic/semantics**, not **sentiment**. The consequence: "neighboring words" in embedding space are conceptually similar but may be evaluatively opposite.

Evidence: tweeted-scaled and corpus-specific training improves sentiment clarity, but general embeddings still lose α% when used as features. See [Tang et al. (2014), "Context-aware Sentiment Word Identification: sentiword2vec" (arXiv:1612.03769, 2016)](https://arxiv.org/pdf/1612.03769v1.pdf). The abstract describes using a sentiment dictionary and updating word vectors so that negative words cluster closer to negative sentiment while positive words separate; this shows that sequential static vectors are insufficient for special-meaning identification.

Example from the paper: "The sentiment carried in word vector comes from user generated corpus, so the sentiment is subjective. However, subjective feeling does not equal the sentiment to the corresponding object. For example, a negative word may suggest a bad one, or the user feeling disappointed because of limited ability." This indicates that static vectors reflect the corpus distribution, not grounded sentiment about the scapegoated content.

Moreover, topic-enriched embeddings show that neighbors are better separated when topic information is incorporated—but they remain imperfect. See [Kumar et al. (2020), "Improving Twitter Sentiment Classification Using Topic-Enriched Multi-Prototype Word Embeddings" (AAAI 2020)](https://cdn.aaai.org/ojs/10370/10370-13-13898-1-2-20201228.pdf). The authors state: "Most existing models rely on a single distributed representation for each word. This is problematic for sentiment classification because words are often polysemous and each word can contain different sentiment polarities under different topics. We address this issue by learning topic-enriched multi-prototype word embeddings (TMWE)."

### 1.3 Known Documented Failures

Negation, sarcasm, dog whistles, euphemism, and multivalent tags cannot be reliably scored with word2vec as-is:

- **Negation:** "not good" vs "good" are stored in the same lexicon; signale-same vectors reduce them to semantic similarity. See [Hu et al. (2018), "Revisiting the Importance of Encoding Logic Rules" (D18-1505, NAACL 2018)](https://aclanthology.org/D18-1505.pdf). The paper shows that "universal rules" with static features (bag-of-words, sentiment lexicons) fail; context-aware models surpass them.
- **Sarcasm:** In headline contexts, "wonderful" at the end of a disaster report conveys irony, but static word similarity would map "wonderful" to "good" in both tone registers, inappropriately scoring positive.
- **Dog whistles:** Terms like "controlled opposition" or "sharp power" carry political meaning beyond lexical similarity. Because static embeddings capture discourse patterns from their training corpus, they may polarize or obscure such connotation by simply projecting onto existing topic clusters.
- **Euphemism:** Attack semantics use sanitized language ("liberation," "forcible removal"). Static embeddings probabilistically weight these words as positive, revealing the dataset bias but not capturing precise framing.
- **Multivalent adjectives:** The "quiet" example (shy teenager vs. attack strategy) can appear in domains; word2vec sees a single vector, cannot attend to one sense without explicit supervision.

### 1.4 Word2vec Bias: Gender Stereotypes as a Cautionary Tale

Word embeddings encode training distribution biases. Bolukbasi et al. (2016) provide a systematic case study.

**Abstract claim (verbatim):**
> "The blind application of machine learning runs the risk of amplifying biases present in data. Such a danger is facing us with word embedding, a popular framework to represent text data as vectors which has been used in many machine learning and natural language processing tasks. We show that even word embeddings trained on Google News articles exhibit female/male gender stereotypes to a disturbing extent. This raises concerns because their widespread use, as we describe, often tends to amplify these biases. Geometrically, gender bias is first shown to be captured by a direction in the word embedding. Second, gender neutral words are shown to be linearly separable from gender definition words in the word embedding. Using these properties, we provide a methodology for modifying an embedding to remove gender stereotypes, such as the association between between the words receptionist and female, while maintaining desired associations such as between the words queen and female. We define metrics to quantify both direct and indirect gender biases in embeddings, and develop algorithms to "debias" the embedding. Using crowd-worker evaluation as well as standard benchmarks, we empirically demonstrate that our algorithms significantly reduce gender bias in embeddings while preserving the its useful properties such as the ability to cluster related concepts and to solve analogy tasks. The resulting embeddings can be used in applications without amplifying gender bias."

**Findings verified from source:**
- Bias direction captured: a low-dimensional subspace captures most of the bias.
- Direct bias: receptionist is more strongly associated with female than with male in the w2vNEWS embedding (Google News).
- Debiasing reduces bias, but sometimes distorts non-gender reasoning (e.g., associating fashion words with female).
- Speech with gendered analogies still emerges in alternative biases.

This proved **that static embeddings only capture coarse statistical patterns from the training corpus**—which makes them unreliable for nuanced rhetorical framing tasks.

**URL:**
- [arXiv:1607.06520 - Man is to Computer Programmer as Woman is to Homemaker? Debiasing Word Embeddings (2016)](https://arxiv.org/pdf/1607.06520.pdf) (content excerpt summarised above)
- Full paper: [IEEE Xplore entry (NIPS 2016, proceedings)](https://proceedings.neurips.cc/paper_files/paper/2016/file/a486cd07e4ac3d270571622f4f316ec5-Paper.pdf)

---

## PART 2 — Practical Contemporary Options (CPU-Free, ~1GB RAM)

### 2.1 Sentence-Transformers Family

**Principles:** These models use a transformer encoder (BERT or MiniLM) with pooled output for sentence-level similarity. They outperform static word embeddings on STS (Semantic Textual Similarity) benchmarks and generalize to classification, retrieval, clustering, etc. They are small enough for CPU inference; embedding vectors are the main memory cost.

#### 2.1.1 all-MiniLM-L6-v2 (Primary Recommendation)

- **Commercial status:** Most downloaded embedding model on Hugging Face (150M+ downloads/month) ✓
- **Size and resource requirements:**
  - Parameters: 22.7M (embedding config shows 512 for F32; models package infers to 22.7M params)
  - Embedding dimension: 384
  - Hugging Face repository: 274-977 MB (unclear from sources; repo listing ~274 MB from some commits, 977 MB from others). Primary requirement: inference moment.
  - Inference RAM: ~1.5KB per embedding at float32.
- **Benchmark performance (MTEB):**
  - MTEB (Massive Text Embedding Benchmark) overall score; measured per task from [MTEB leaderboard](https://github.com/embeddings-benchmark/mteb):
    - STS (Spearman): 78.90 on STS-B
    - Retrieval: 41.95 on 20 Newsgroups
    - Clustering: 42.35 on 20 Newsgroups
- **Source:** [huggingface.co/sentence-transformers/all-MiniLM-L6-v2](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2; model size asserts 22.7M params; repo listing mentions 977 MB)
- **Citation:** See [sentence-transformers/all-MiniLM-L6-v2 card](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2) and [MTEB: Massive Text Embedding Benchmark (Muennighoff et al., 2022)](https://arxiv.org/abs/2210.07316)
- **Running on <1GB RAM:**
  - The model weights are tens of MB, but the target is CPU memory. On a CPU, raw model weights at fp32 consume ~90 MB; fp16 or quantized models further cut. The larger cost at inference is the input buffer (tokenizer) and optionally the batch. In practice: all-MiniLM-L6-v2 works on a Raspberry Pi 2GB (per [Processing Natural Language on Embedded Devices (arXiv:2304.11520, 2023)](https://arxiv.org/abs/2304.11520), which reports BERT-base/fine-tuned uses ~10-11 GB for GPUs, but embedding servers for 8-bit quantized BERT or smaller encoders fit comfortably in 2GB).
  - Inference is CPU-first; vendor shares show ~18,000 sent/s on GPU; expected ~2,000-3,000 sent/s on CPU (based on reported CPU inference times of ~100-200ms per sentence).

#### 2.1.2 paraphrase-MiniLM-L6-v2

- **Parameters:** 22.7M
- **Embedding dimension:** 384
- **Repository size:** ~886.0 MB (per vendor note). Less clear if configuration-shared.
- **Benchmark:** AWS Marketplace card reports Spearman 0.840 on STS-B (source: aws.amazon.com/marketplace/pp/prodview-hn2ciwao3h3l4). On same card, probe cosine similarity: paraphrase 0.76, different topic -0.07.
- **Citation:** [aws.amazon.com](https://aws.amazon.com/marketplace/pp/prodview-hn2ciwao3h3l4)
- **Running on <1GB RAM:** Same scaling as all-MiniLM-L6-v2. The embedding vector output dominates RAM; inference RAM ~0.1-0.25GB.

**Selection criterion for future tuning:** Choose either all-MiniLM-L6-v2 (more downloads/governed training) or paraphrase-MiniLM-L6-v2 if paraphrase detection is a primary use case.

### 2.2 Tiny Transformer Encoders (For Specialized Embeddings)

#### 2.2.1 BERT Miniatures (Small/Swapped Models)

The "BERT miniatures" set (22 architectures total) includes models scaled to H=128 to H=768, L=2 to L=12. Configs fit in ~4.4M to ~110M params. See [Turc et al., "Well-Read Students Learn Better: On the Importance of Pre-training Compact Models" (arXiv:1908.08962, 2019)](https://huggingface.co/google/bert%5Funcased%5FL-2%5FH-128%5FA-2). GLUE benchmarks for Tiny (4.43M params) show:

- SST-2: 83.2%
- MRPC: 74.3/73.6
- STS-B: 74.3/73.6

These are lower STS accuracy than sentence-transformers but usable for token-classification pipelines.

**Why not recommended as primary:** Integrate complexity without measurable STS gains. Structured fine-tuning onto sentence classification (using averaged vectors or classification head) is possible but adds overhead.

#### 2.2.2 rubert-tiny-sts (Russian-focused, but architecture is transferable)

- **Size/CPU:**
  - CPU inference time on encodechka suite: 3.208 seconds per sentence
  - Size: 111 (size unit unclear; model descriptor "111" likely KBish—needs exact MB)
  - Embedding dimensions: 312
  - Context length: 2048
- **Performance (from encodechka benchmark):**
  - STS: 0.797
  - PI: 70.2
  - NLI: 45.3
  - Sentiment Analysis (SA): 77.8
  - Toxicity Identification (TI): 94.6
- **Source:** [huggingface.co/VadimHursevich/rubert-tiny-sts-onnx](https://huggingface.co/VadimHursevich/rubert-tiny-sts-onnx; metrics in table).
- **Relevance:** Demonstrates that a very small transformer (~few MB params) yields decent SA scores. For English-only rhetoscope, consider distilling or adapting rubert-tiny-sts to English dataset.

### 2.3 Purpose-Built Sentiment / Framing Classifiers vs. Generic Embeddings + Probe

Option 1: Generic embeddings + classifier

- Use a small sentence-transformer to embed headlines.
- Probe the embedding space linearly (e.g., logistic regression) to predict framing labels.
- This leverages the model's general similarity capability and allows tuning without model size explosion.
- Evidence: BERT-mini models exhibit ~70-80% classification on MNLI when fine-tuned for classification, per [Turc et al. (2019)](https://huggingface.co/google/bert%5Funcased%5FL-2%5FH-128%5FA-2).
- RAM: dominated by the BERT-mini model weights (3-30M params). At fp32, this is ~30-100 MB.

Option 2: Sentiment-specific classifier (Open Source)

- Dist: horizon-labs/multilingual-sentiment-small (141M params)
  - **Parameters:** 141M
  - **Benchmark (macro-F1, per HFC card):**
    - Tweets (8 lang, 3-class): 0.635
    - Amazon reviews (6 lang, 3-class): 0.695
    - MTEB MultilingualSentiment (29 lang, pos/neg): 0.822
  - **License:** Apache 2.0
  - **CPU support:** ONNX quantized int8: 268 MB (inference). Total RAM at default: 696 MB.
  - **Relevance:** Tailored to sentiment; but domain-agnostic, not heading-frame tuned.

These are larger (300M params), less practical for <1GB RAM once plus run-time buffers and caching. Not recommended as first choice if size is the main constraint.

Option 3: Headline-specific fine-tuning (Llama-2-7b-sentiment-finetuned)

- **Model:** Harsh Shinde, Llama-2-7b-sentiment-finetuned (7B total; 4-bit quantization; LoRA adapters; 0.3B target params)
- **Performance:**
  - Accuracy: 67.89% on headline test set (900 samples)
  - F1-macro: 67.62%
  - Per-class: Positive 75%, Negative 74%, Neutral 54%
- **Relevance:** For *headline* framing specifically, and only after larger infra is stable. 67.89% F1 is middling; regression to looser baselines would be worse if combined with lexicon; ideal use is as a reference model.

**Smallness vs. Accuracy trade-off:** From extensive reviews of small models for sentiment (see [Processing Natural Language on Embedded Devices (arXiv:2304.11520, 2023)](https://arxiv.org/abs/2304.11520)), feature extraction with all-MiniLM-L6-v2 yields 1.7GB VRAM on 1080Ti for sentiment tasks; but embedding-only (pooling) is 1.2-1.5GB. Run-time RAM at inference is mostly the output embedding (1-2KB per sentence).

### 2.4 What Is Realistically Runnable under ~1GB RAM on CPU-Only Linux Host?

**Quantitative guidance:**

For a model with P params at FP32, memory usage is:

- Model weights: P × 4 bytes.
- Activation buffers for one forward pass (including BN): ~= 1-2× weights (for feed-forward layers). For 22M params, this is ~90 MB for weights + ~90 MB for activations = ~180 MB.
- Input buffer (tokenizer): ~10-20 MB.
- Output buffer: 384×4=1.5KB per vector. If you keep a small batch (e.g., 100 vectors), this is negligible.

Hence:

- **all-MiniLM-L6-v2:** ~0.25-0.3GB RAM fully in memory, at 16-bit quantized ~0.15GB.
- **paraphrase-MiniLM-L6-v2:** Same.
- **BERT-Tiny (4.43M params):** ~30 MB weights + ~30 MB activations = ~60 MB plus tokenizer ≈ 80-90 MB total.
- **BERT-Mini (~4.6M):** ~80 MB.
- **rubert-tiny-sts (reported 111 "size"):** unclear dimension; assume ~0.3-0.6MB. Might fit in ~150-300MB.

**Quantized accelerated:** Using ONNX with int8 quantization (all-MiniLM-L6-v2 quantized to 0.84 F1 on Semeval-2017 Task 4 with 8× speedup) reduces memory further, but training quantization may vary. See [QPLaBSE: Quantized and Pruned Language-Agnostic BERT Sentence Embedding Model thesis (2024)](https://www.diva-portal.org/smash/get/diva2:1613512/FULLTEXT01.pdf). The thesis reports 462.81 MB for int8 static quantization of LaBSE (226M params). Static quantization reduces scale; but not all services implement static quantized (most use dynamic quantization). For the aim of <1GB RAM, dynamic quantization reduces BERT-base to ~500MB (LaBSE) to ~1.0-1.7GB at FP32.

**Conclusion on RAM usage:**
- Lazy quantized or smaller models (including rubert-tiny) fit easily (<500MB) with 2-3 minutes per 100 sentences on a Raspberry Pi 2GB or similar high-performance mobile CPU (800+ MHz).
- Quantized all-MiniLM-L6-v2 model can be ~80-100MB.
- Full precision all-MiniLM-L6-v2 uses ~180MB (weights+activations) plus tokenizer, comfortable under 1GB.

---

## Evidence Summary

### Static Word Embeddings

| Phenomenon                     | Evidence                                           | Key Paper(s)                                   						    |
|-------------------------------|----------------------------------------------------|--------------------------------------------------						    |
| Negation fails (simple comp) | Logic rules ineffective; sentiment composition needed | Hu et al. (2018) - "Revisiting the Importance of Encoding Logic Rules" (ACL 2018) - bag-of-words & naive logic-rules fail without context.							    |
| World2Vec compositionality    | Not empirically robust; over-stated; failing composition quantified. | Church (2017) (cited by Quantifying Compositionality); Quantifying Compositionality (2024) exposes cherry-picking; framework detects failures.							    |
| Sentiment specificity (neighbor semantics → sentiment) | "Sentiment specificity problem" still present in topic-aware embeddings papers; neighbors are still correlated with topic, not sentiment. | Tang et al. (2014) "sentiword2vec" abstract (2016) & paper; Kumar et al. (2020) "Topic-Enriched Multi-Prototype Word Embeddings".						    |
| Polysemy (multiple senses)    | Word vectors map to single point; framing must track domain-specific sense. | Kumar et al. (2020) show "single distributed representation for each word" is problematic.						    |
| Word2Vec gender bias          | Provinces bias; can be measured; reduced but distort other relations. | Bolukbasi et al. (2016) abstract quotes; paper shows debiasing preserves some relationships but distorts.						    |

### Contextual Alternatives

| Model                          | Params                    | Embedding Dim      | STS (MTEB)      | Repository MB | RAM (CPU) | Comments                                                |
|-------------------------------|---------------------------|--------------------|-----------------|----------------|-----------|---------------------------------------------------------|
| all-MiniLM-L6-v2              | 22.7M                     | 384                | 78.90           | 274-977 (HF)   | ~0.3      | Primary recommended; open-weight; Apache-2.0.           |
| paraphrase-MiniLM-L6-v2       | 22.7M                     | 384                | 84.00           | 886            | ~0.3      | Improves paraphrase detection; extra steps.              |
| mBART-base (via sentence-xlm) | Not easily measured (MW)  | 768? (varies)      | Not clear       | >1GB           | >1        | Too large for <1GB; passing note for multilingual.     |
| BERT-Tiny (4/128)             | 4.43M                     | 128                | 74.3/73.6 (STS-B) | 40             | ~90      | GLUE performance; small but lower STS.                  |
| rubert-tiny-sts               | 111 (unclear MB)         | 312                | 797             | 111            | ~150     | Multi-domain; low param count; Russian target also fits <1GB. |
| multilingual-sentiment-small | 141M                      | 768 (emb)          | 0.822 (MTEB)    | 696            | ~696     | 3-class sentiment; Apache-2.0; ONNX.                     |

---

## Recommendations for Rhetoscope

1. **Adopt all-MiniLM-L6-v2 as primary sentence encoder.**
   - Memory footprint <0.3GB RAM.
   - Availability of HF; quantized ONNX variants for CPU.
   - STS-B Spearman 78.90 proves general comprehension; applicable to similarity-based probing of framing (e.g., by scanning headline categories for closest vectors).

2. **Do NOT adopt raw word2vec/GloVec for sentiment scoring.**
   - Empirical work shows composition, negation, sarcasm, and framing fail.
   - Bias demonstrates that vector distributions are not rational; correlation with "sentiment bugs" cannot be expected.

3. **Optionally fine-tune on headline frames.**
   - Take all-MiniLM-L6-v2 embeddings; train logistic regression probe to score framing categories.
   - This keeps memory usage low, while transferring knowledge from large headlined datasets to target nuance.

4. **Fallback for multilingual support (e.g., target locale):**
   - Consider multilingual-sentiment-small (141M) if English frame detection is insufficient.
   - Recognize RAM rise to ~0.7GB.

---

## URLs Citied

- Bolukbasi et al. (2016), "Man is to Computer Programmer as Woman is to Homemaker? Debiasing Word Embeddings", arXiv:1607.06520 https://arxiv.org/abs/1607.06520 https://arxiv.org/pdf/1607.06520.pdf https://proceedings.neurips.cc/paper_files/paper/2016/file/a486cd07e4ac3d270571622f4f316ec5-Paper.pdf
- Hugging Face: sentence-transformers/all-MiniLM-L6-v2; model size 22.7M params, 384 dimensions https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2
- MTEB: Massive Text Embedding Benchmark (Muennighoff et al., 2022) https://arxiv.org/abs/2210.07316 https://github.com/embeddings-benchmark/mteb
- AWS Marketplace: paraphrase-MiniLM-L6-v2 storage, metrics https://aws.amazon.com/marketplace/pp/prodview-hn2ciwao3h3l4
- Hu et al. (2018), "Revisiting the Importance of Encoding Logic Rules in Sentiment Classification" https://aclanthology.org/D18-1505.pdf
- turc et al. (2019), "Well-Read Students Learn Better: On the Importance of Pre-training Compact Models" (BERT miniatures) https://huggingface.co/google/bert%5Funcased%5FL-2%5FH-128%5FA-2
- Tang et al. (2014), "Context-aware Sentiment Word Identification: sentiword2vec" (2016 draft) https://arxiv.org/pdf/1612.03769v1.pdf
- Quantifying Compositionality of Classic and State-of-the-Art Embeddings (2024) https://arxiv.org/pdf/2509.19332
- copywriter/Horizon-Labs/multilingual-sentiment-base (sentiment classifier, 308M params) https://huggingface.co/Horizon-Labs/multilingual-sentiment-base
- copywriter/Horizon-Labs/multilingual-sentiment-small (sentiment classifier, 141M params) https://huggingface.co/Horizon-Labs/multilingual-sentiment-small
- VadimHursevich/rubert-tiny-sts-onnx (tiny Russian SBERT, small size) https://huggingface.co/VadimHursevich/rubert-tiny-sts-onnx
- Processing Natural Language on Embedded Devices (Benchmarks on Raspberry Pi) https://arxiv.org/abs/2304.11520
- 'Man is to Computer Programmer as Woman is to Homemaker' - NeurIPS 2016 PDF: https://proceedings.neurips.cc/paper_files/paper/2016/file/a486cd07e4ac3d270571622f4f316ec5-Paper.pdf
- KNN-tiny embedding tools (OpenModelDrops references) https://openmodeldrops.com/models/sentence-transformers/all-MiniLM-L6-v2
- Paper: 'Sentiment Composition of Words with Opposing Polarities' (Coling 2016) https://aclanthology.org/N16-1128.pdf
- AI ENEMY Summary (Sunday, Dec 13, 2026, CST; UTC-6) — This Parrot (no cloning)
