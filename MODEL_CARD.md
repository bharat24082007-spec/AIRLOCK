# Research model card · synthetic use only

[Training and evaluation](benchmarks/sentinel9.py) fit two averaged perceptrons from scratch using the [group split](DATASET_CARD.md). Eight deterministic shuffles with seed 909, integer updates and a positive margin threshold. Document features use normalized words and trigrams, replacing digit-bearing candidates with a shared symbol. Token features use position-relative words, character classes, length and adjacent separators. One positive label requires a token wholly inside an annotated range. Raw source offsets come from Python regex matches. No normalization is applied to index arithmetic. These scores have no probabilistic calibration.

The [encoder](benchmarks/semantic9.py) uses two CPU threads and one inter-op thread, validates token offsets, refuses oversized token sequences, checks finite 384-wide embeddings and mean-pools without padding. The prediction uses cosine similarity to normalized training class means. It never emits generated strings. [Shadow inference](benchmarks/shadow9.py) associates predictions with original candidate offsets. No fine-tuning, source-code execution or credential validation.

|Frozen material|SHA-256|
|---|---|
|Both sparse weights, sorted JSON|`1aafa0052caf8bf35f7801592cb340f80c5f96aa2c565f4a528465a46ca32922`|
|MiniLM graph|`98a01d88b7de996cdea58c32ca71208c09968d143798814b2ea09d3439dc334f`|
|Tokenizer JSON|`2c3387be76557bd40970cec13153b3bbf80407865484b209e655e5e4729076b8`|
|Two class means, native array bytes|`be940259bc46da16d7e29b64eaa12908ce5f5cc67abc3bebcccf59164adfe0ba`|
|Tokenizers cp310 abi3 Windows AMD64 wheel|`1f0823bb00c5fdc98e487354d54dd55a03848d61a1a0bf29a68c77f24f3b26c3`|

Prototypes agreed across these CPU runs. Floating-point results can vary by execution provider and hardware. [Observed weaknesses](MODEL_SELECTION_REPORT.md) include English-centric token boundaries, short identifiers, arbitrary strings, context ambiguity, synthetic digit imbalance and limited scenario families. No personal content or production use. No independent human audit.
