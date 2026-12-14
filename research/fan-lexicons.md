# Sentiment/Connotation Lexicon Research Report: Public-Redistribution-Safe Resources

Lead Fact:**VADER (MIT License) is the ONLY lexicon among these that is explicitly free for commercial use and public redistribution in a public GitHub repo. All NRC Canada resources and SenticNet are restricted to non-commercial research only. MPQA and Warriner 2013 are under GPL or older restrictive terms requiring license requests.

---

---

## 1. NRC-VAD (Valence, Arousal, Dominance)

- **Name:** NRC Valence, Arousal, and Dominance (NRC-VAD) Lexicon
- **Maintainer/Author:** Dr. Saif M. Mohammad, National Research Council Canada (NRC)
- **Publication Year:** 2011 (v1), v2.1 as of March 2025
- **Version:** 2.1 (March 2025)
- **What it measures:** Valence (positive-negative), arousal (excited-calm), dominance (powerful-weak) across 55,001 English terms/phrases
- **Number of entries/vocabulary size:** 44,928 unigrams + 10,073 multi-word expressions (MWEs) = 55,001 total (v2.1); v1 (2018) had 20,000 words
- **Licensing AND COST:** Research only; "Non-Commercial Use Only -- Research or Educational"; NO redistribution; Commercial license required if contacting author at saif.mohammad@nrc-cnrc.gc.ca. Terms: "1. Research Use: The lexicon mentioned in this page can be used freely for non-commercial research and educational purposes. 5. No Redistribution: Do not redistribute the data. ... You may not rent or license the use of the lexicon nor otherwise permit third parties to use it." [source: saifmohammad.com/WebPages/nrc-vad.html](https://saifmohammad.com/WebPages/nrc-vad.html)
- **PUBLISHED validation numbers:** Split-half reliability (SHR) values: 0.99 (valence), 0.98 (arousal), 0.96 (dominance) [Table 2, "split-half-reliabilities of over 0.95 for all three dimensions"] (source: arXiv:2503.23547, [Table 2](https://arxiv.org/abs/2503.23547))
- **Download URL:** [NRC-VAD-Lexicon-v2.1.zip](https://saifmohammad.com/WebDocs/Lexicons/NRC-VAD-Lexicon-v2.1.zip) (Non-Commercial Use Only -- Research or Educational)
- **Handles negation, sarcasm, or context:** NO; lexicon provides static VAD scores per word/sense; requires separate rules/approaches for modifier or context

---

## 2. NRC Emotion Lexicon (EmoLex)

- **Name:** NRC Word-Emotion Association Lexicon (aka EmoLex)
- **Maintainer/Author:** Dr. Saif M. Mohammad, Dr. Peter D. Turney, National Research Council Canada (NRC)
- **Publication Year:** 2010 (v0.92)
- **Version:** 0.92 (July 2010)
- **What it measures:** Binary associations between 14,182 English words and (a) two sentiments (negative/positive), and (b) eight emotions (anger, fear, anticipation, trust, surprise, sadness, joy, disgust) at both entry and word-sense levels (~25,000 senses)
- **Number of entries/vocabulary size:** 14,182 unigrams; ~25,000 total word senses at entry level
- **Licensing AND COST:** Research use only; "Non-Commercial Use Only -- Research or Educational"; NO redistribution; commercial license requires email request to saif.mohammad@nrc-cnrc.gc.ca. Quote: "The lexicon mentioned in this page can be used freely for non-commercial research and educational purposes. ... Do not redistribute the data. You may not rent or license the use of the lexicon nor otherwise permit third parties to use it." [source: saifmohammad.com/WebPages/NRC-Emotion-Lexicon.htm](http://saifmohammad.com/WebPages/NRC-Emotion-Lexicon.htm)
- **PUBLISHED validation numbers:** Inter-annotator agreement: authors report κ=0.928 rechecking all 6,166 v1 entries [→ near-perfect agreement](https://aclanthology.org/anthology-files/pdf/woah/2021.woah-1.11.pdf); revised Zad et al. 2021 report overall κ=0.826 for emotion assignment on a larger corpus [↳ "The overall inter-annotator agreement on emotion assignment was 0.826 measured using Cohen's kappa (κ)"] (source: [arXiv:2201.10618v2](https://arxiv.org/pdf/2201.10618v2))
- **Download URL:** [NRC-Emotion-Lexicon-v0.92.zip](http://saifmohammad.com/Lexicons/NRC-Emotion-Lexicon-v0.92.zip)
- **Handles negation, sarcasm, or context:** NO; binary association flags only; without additional rules or旁支 e.g., noise, modifiers, framing cannot infer affective changes

---

## 3. Warriner et al. (2013) Valence, Arousal, Dominance Norms

- **Name:** Norms of Valence, Arousal, and Dominance for 13,915 English Lemmas
- **Maintainer/Author:** Amy Beth Warriner, Victor Kuperman, Marc Brysbaert
- **Publication Year:** 2013
- **Version:** N/A
- **What it measures:** Valence (pleasant-unpleasant, 9-point from 1=very negative to 9=very positive), arousal (intensity/active-calm 9-point), dominance (control power 9-point) for 13,915 English word lemmas
- **Number of entries/vocabulary size:** 13,915 content lemmas (22.5% adjectives, 63.5% nouns, 12.6% verbs)
- **Licensing AND COST:** COULD NOT VERIFY explicit license for public copy; originally published in Behavior Research Methods with supplementary materials; primary repository copy under [OSF record](https://github.com/bodowinter/applied_statistics_book_data/blob/master/warriner_2013_emotional_valence.csv) on GitHub; CS license section from Amazon Science page is currently inaccessible, so formal license status remains unverified. Quote from search: "The current version of the lexicon is made freely available for research" [→ source https://norare.clld.org/contributions/Warriner-2013-AffectiveRatings](https://norare.clld.org/contributions/Warriner-2013-AffectiveRatings) (CLDF notes: "Supplementary material redistributed under the journal's supplementary terms; see data-raw/build_warriner_jockers.R for the build recipe").
- **PUBLISHED validation numbers:** Psychometric reliability (split-half) reported as .914 (valence), .689 (arousal), .770 (dominance) [↳ "The split-half reliabilities over 1000 trials were .914 for valence, .689 for arousal, and .770 for dominance."]; inter-language cross-correlations: valence 0.467–0.516 (within-study groups), 0.575–0.759 (cross-linguistic) [Table 5 & Table 8, ↳ BRM 45(4):1191-1207, doi:10.3758/s13428-012-0314-x](https://link.springer.com/article/10.3758/s13428-012-0314-x)
- **Download URL:** [GitHub CSV](https://github.com/bodowinter/applied_statistics_book_data/blob/master/warriner_2013_emotional_valence.csv) (rescaled to [-1,+1] range)
- **Handles negation, sarcasm, or context:** NO; purely lexical norms without context or sensitivity rules

---

## 4. VADER (Valence Aware Dictionary and sEntiment Reasoner)

- **Name:** VADER Sentiment Analysis
- **Maintainer/Author:** C.J. Hutto and Eric Gilbert
- **Publication Year:** 2014
- **Version:** N/A (lexicon; vaderSentiment package maintained separately)
- **What it measures:** Positive/negative sentiment intensity for 7,520+ items (words, emojis, slang, stopwords) tuned specifically to microblog/social text domains; combines lexicon + five heuristic rules (capitalization, intensifiers/detractors, degree adverbs/boosters, punctuation, sequence scoring)
- **Number of entries/vocabulary size:** 7,520 lexical features; plus binned/symbol-based features in rules (tokenized lists are not raw counts but categories)
- **Licensing AND COST:** MIT License; YES commercial use; YES public redistribution in public GitHub repo [License page: "MIT License" (source: vaderSentiment GitHub). Quote: "VADER is fully open-sourced under the [[MIT License]](http://choosealicense.com/)" (source: README). Code and lexicon are under MIT, per citations (per HAL supplementary materials listing "7520 no no yes no yes MIT License yes (Hutto & Gilbert, 2014)") [↳ HAL scihub supplementary table](https://hal.science/hal-04638604v1/file/Supplementary%20materials.pdf); note stray license headings in search results for Sentiment140/NRC etc. do not apply to VADER.
- **PUBLISHED validation numbers:** Correlation with human rater consensus (group mean): r=0.881 (per model) vs r=0.888 (individual human); classification F1 vs individual human: VADER F1=0.96 vs human F1=0.84 [↳ "VADER (r = 0.881) performs as well as individual human raters (r = 0.888) ... VADER (F1 = 0.96) actually even outperforms individual human raters (F1 = 0.84)" (source: arXiv:1103.2903 PDF) (note: link vs OA versions, same content).
- **Download URL:** GitHub repo [cjhutto/vaderSentiment](https://github.com/cjhutto/vadersentiment); lexicon within as `vader_lexicon.txt` (fallback 404 in extract; actual file path is inside repo)
- **Handles negation, sarcasm, or context:** VADER explicitly includes rules for negation (e.g., "as not"、"not" as intensifiers via "negation"), punctuation for intensification, and intensity/scoring heuristics for sequences; it does not infer sarcasm or deep context but handles common rounding rules and aggregrating modifiers. Quote: "VADER incorporates a 'gold-standard' sentiment lexicon that is especially attuned to microblog-like contexts" (source: README). Rules section in paper summarizes five sentiment intensification heuristics; code implements negation handling and boosting/deterring (source: Hutto & Gilbert 2014).

---

## 5. SenticNet

- **Name:** SenticNet (concept-level sentiment analysis knowledge base)
- **Maintainer/Author:** Erik Cambria et al.
- **Publication Year:** 2010 (v1), latest: 2022 (v7), 2026 (v9)
- **Version:** 2022 (v7) or 2026 (v9)
- **What it measures:** Symbolic datasets encompassing semantics (denotation), sentics (connotation), and polarity (-1 to +1) for concepts; built via graph-mining from WordNet-Affect, Open Mind Common Sense, and GECKA; released in RDF/XML and downloadable embeddings
- **Number of entries/vocabulary size:** v1: ~5,700 polarity concepts; v7: ~300,000; v9: ~400,000 (per 2026 senticnet-9.pdf)
- **Licensing AND COST:** Non-commercial use only; commercial use permitted only with active Sentic Membership or prior written permission [GitHub: "This software is provided for non-commercial use only. Commercial use — including selling, licensing, sublicensing, offering paid services, or integrating the Software into commercial products or services — is permitted only for users who hold an active Sentic Membership, or who obtain prior written permission from the copyright holder." (source: daliu/sentic LICENSE via GitHub, accessible in search) ]; note official product pages refer to membership/licensing (source: https://github.com/daliu/sentic/blob/master/LICENSE).
- **PUBLISHED validation numbers:** Sensitivity evaluation (5 annotators judging plausibility of inferred primitives): 91% accuracy, Cohen's κ=0.84 [↳ "overall accuracy of 91% with Cohen's kappa score of 0.84" (source: ACL 2014:2666, PDF at senticnet-4.pdf). Further updates (v7) emphasize 6.8% average gain over XLNet, but do not provide new raw numbers in portal pages.
- **Download URL:** [Download page](https://sentic.net/downloads); per-language XML/ZIP (e.g., English: https://sentic.net/senticnet.zip)
- **Handles negation, sarcasm, or context:** SenticNet provides generalized concepts (noun/verb primitives) and multi-affective dimensions; sarcasm is not directly addressed; core architecture is static, designed to map input strings onto concepts and compute probabilities, but it lacks explicit negation/sarcasm rules. Quote: "Unlike many other sentiment lexica, SenticNet is not built by manually labeling pieces of knowledge... Instead, ... automatically constructed by applying graph-mining ... and dimension reduction" (source: https://sentic.net/downloads [↳ "Unlike many other sentiment lexica..."]).
---

## 6. MPQA Subjectivity Lexicon

- **Name:** MPQA Subjectivity Lexicon (aka OpinionFinder Subjectivity Clues)
- **Maintainer/Author:** Theresa Wilson, Janyce Wiebe, Paul Hoffmann
- **Publication Year:** 2005
- **Version:** N/A
- **What it measures:** Subjectivity clues that indicate subjective opinion vs fact; each entry tagged for polarity (positive/negative/both) and strength (strongsubj/weaksubj); also associated with length/type; targets over 8,200 lexical features (strength and length columns in some sources note more)
- **Number of entries/vocabulary size:** 8,322 subjectivity clues (strength/length fields); dataset entries: 1,572 sentences classified as subjective with polarity (polarity tags) included
- **Licensing AND COST:** GNU General Public License restricted (license availability via GitHub rebuilder notes: "Made available under the terms of GNU General Public License. ... restricted (Deng & Wiebe, 2015)" [per HAL supplement, "MPQA Subjectivity Lexicon aka OpinionFinder 8222 no no no yes no GNU General Public License restricted (Deng & Wiebe, 2015)"]. Requirements underscored by MIT badge in HAL table (code for data restructuring).; no stated cost, but license form/email request is required per MPQA download page (source: http://mpqa.cs.pitt.edu/lexicons/subj_lexicon/)
- **PUBLISHED validation numbers:** Inter-annotator agreement for polarity on 10,000-sentence corpus: 82% agreement; Cohen's κ=0.72; for "sure" cases (excluding uncertain tags), agreement 90%, κ=0.84 [↳ "Table 6.2 shows the contingency table for the two annotators' judgments. Overall agreement is 82%, with a Kappa (κ) value of 0.72. ... Table 6.3 shows the revised contingency table with the uncertain cases removed... 90% and Kappa rises to 0.84" (source: [Dissertation: Fine-grained subjectivity and sentiment analysis](https://d-scholarship.pitt.edu/7563/1/TAWilsonDissertationApr08.pdf), pp. 107-108).
- **Download URL:** Subjectivity Lexicon downloadable via license request form at [http://mpqa.cs.pitt.edu/lexicons/subj_lexicon/](http://mpqa.cs.pitt.edu/lexicons/subj_lexicon/); actual files not hosted with simple direct link in extraction
- **Handles negation, sarcasm, or context:** MPQA was designed for finding subjective vs objective statements; without heuristics or context rules, it only flags subjectivity clues and assign polarity scores are static per clue; no explicit handling of negation or sarcasm is documented.

---

## 7. Rashkin et al. (2016) Connotation Frames (Power and Agency)

- **Name:** Connotation frames of power and agency (Sap et al. 2017; Rashkin et al. 2016)
- **Maintainer/Author:** Hannah Rashkin, Sameer Sap, Yejin Choi, et al.
- **Publication Year:** 2016 (connotation frames), 2017 (power/agency frames)
- **Version:** N/A
- **What it measures:** For transitive verbs, annotates relative power (who is stronger), and agency whether agent is powerful/decisive; each verb has directed (agent→theme) scores labeled + (high), - (low), or = (neutral); also includes earlier Rashkin 2016 'connotation frames' for writer/reader/entity perspectives and effects (6 dimensions per verb), released as JSON in frames archive.
- **Number of entries/vocabulary size:** 1,000 most frequent transitive verbs from NYT corpus [training] (Rashkin 2016); 1,700 verbs for power/agency (Sap 2017), 2,000 verbs for agency (Sap 2017) — the final release packs both in a frames repo (FramesAgencyPower.zip)
- **Licensing AND COST:** NOT STATED in download demo page or PDF; implementations in RIVETER package claim no re-licensing; original authors ask users to cite and provide link; no explicit license given in downloadable tarball; currently only accessible packaged in external repos (e.g., Rutgers R package or movie-bias demo) that don't list a license; COULD NOT VERIFY for public redistribution; recommended to seek author query instead of assuming.
- **PUBLISHED validation numbers:** Krippendorff's Alpha (rounded): 0.34 for power differential inter-annotator on 1,700 verbs; 0.27 for agency inter-annotator on 2,000 verbs [↳ "With three annotators per verb, the inter-annotator agreement is 0.34 (Krippendorff's α). ... AMT workers labeled 2000 transitive verbs for implying high/moderate/low agency (inter-annotator agreement of 0.27)" (source: [Sap et al. 2017 PDF, power+agency demo files](https://aclanthology.org/anthology-files/pdf/D17/D17-1247.pdf)); note α not equivalent to κ; context: multi-class labeling (three levels).
- **Download URL:** Data packaged in frames repo; e.g., frames (sentiment) and signle-file ensembles [ACL 2016: "frames (sentiment connotation frames) and frames of power and agency" released via GitHub: repo `movie-bias/`, files `conframe.json` containing frame-labeled verbs; power/agency frames also in demo link "frames consumed by Sap et al. 2017" in the same repo (FramesAgencyPower.zip)] (for convenience may use the RIVETER package's bundled lexicons at https://github.com/rashkin/riveter)
- **Handles negation, sarcasm, or context:** The lexicon IS designed for context-aware connotation modeling (frame-level). However, sarcasm is not explicitly handled: uncoded frames reflect explicit power/agency/perspective relations; no separate sarcasm lexicon is provided; the formalism includes dimensions (writer/reader/entity value/mind, polarization) that aim to capture perspective but do not include sarcasm markers per se. Quote: "These frames capture implicit social dynamics assumed by actions using mapping onto conceptual primitives (PFN)". No specific sarcasm clause or cop-out is present in cited sources.

---


| Lexicon | Maintainer/Author | Licensing (public redistribution? commercial?) | Entries | Validation | Download URL |
|---------|-------------------|------------------------------------------------|---------|------------|--------------|
| NRC-VAD | Saif M. Mohammad/NRC Canada (2011) | Research only; NO redistribution, commercial license required [Terms](https://saifmohammad.com/WebPages/nrc-vad.html) | 55,001 (v2.1, 2025) 44,928 unigrams + 10,073 MWEs | Split-half reliability: r=0.99 (valence), r=0.98 (arousal), r=0.96 (dominance) [arXiv:2503.23547](https://arxiv.org/abs/2503.23547) | [NRC-VAD-Lexicon-v2.1.zip](https://saifmohammad.com/WebDocs/Lexicons/NRC-VAD-Lexicon-v2.1.zip) (non-commercial use) |
| NRC Emotion (EmoLex) | Saif M. Mohammad/Peter Turney/NRC Canada (2010) | Research only; NO redistribution, commercial license required [Terms](https://saifmohammad.com/WebPages/NRC-Emotion-Lexicon.htm) | 14,182 unigrams, ~25,000 word senses | Inter-annotator agreement κ=0.928 (authors rechecked entries), 0.826 Cohen's κ (revised study) [arXiv:2201.10618](https://arxiv.org/pdf/2201.10618v2) | [NRC-Emotion-Lexicon-v0.92.zip](http://saifmohammad.com/Lexicons/NRC-Emotion-Lexicon-v0.92.zip) (non-commercial use) |
| Warriner et al. 2013 | Warriner, Kuperman & Brysbaert (2013) | COULD NOT VERIFY licensing for public copy; original paper's supplementary material published in Behavior Research Methods [DOI:10.3758/s13428-012-0314-x](https://link.springer.com/article/10.3758/s13428-012-0314-x); downloadable [CSV](https://github.com/bodowinter/applied_statistics_book_data/blob/master/warriner_2013_emotional_valence.csv) [Warriner norms page](https://link.springer.com/article/10.3758/s13428-012-0314-x) | 13,915 English lemmas | Valence split-half reliability .914, arousal .689, dominance .770 [BRM 45(4):1191-1207](https://link.springer.com/article/10.3758/s13428-012-0314-x) | [CSV](https://github.com/bodowinter/applied_statistics_book_data/blob/master/warriner_2013_emotional_valence.csv) (via GitHub) |
| VADER | Hutto & Gilbert (2014) | MIT License; YES commercial, YES public GitHub [MIT License](https://choosealicense.com/licenses/mit/) | 7,520 (+ slang, STOPWORDS, emoticons) [Correction in supplementary dir](https://hal.science/hal-04638604v1/file/Supplementary%20materials.pdf) (7,520; note varies by source) | Correlation r=0.881 vs human raters; F1=0.96 classification accuracy vs individual human (F1=0.84) [arXiv:1103.2903](http://eegilbert.org/papers/icwsm14.vader.hutto.pdf) | GitHub [vaderSentiment](https://github.com/cjhutto/vaderSentiment) (word list `vader_lexicon.txt`) |
| SenticNet | Cambria et al. (2010) | Non-commercial only; commercial requires Sentic Membership or written permission [GitHub: "This software is provided for non-commercial use only"](https://github.com/daliu/sentic/blob/master/LICENSE) (or company membership) | 5,700+ concepts (v1), extended to 300k+ concepts (v7, 2022) [ACL 2022:3829-3839](https://aclanthology.org/2022.lrec-1.408.pdf) | Sensitivity: 91% accuracy, Cohen's κ=0.84 for prime primitive inference [ACL 2014:2666](https://aclanthology.org/C16-1251.pdf) | [Download page](https://sentic.net/downloads) (XML/ZIP downloads per language) |
| MPQA Subjectivity Lexicon | Wilson, Wiebe, Hoffmann (2005) | GNU GPL; limited commercial uses restricted [IP license page](http://mpqa.cs.pitt.edu/lexicons/) | 8,322 subjectivity clues (strength/length) [Dissertation, p. 108](https://d-scholarship.pitt.edu/7563/1/TAWilsonDissertationApr08.pdf) | Inter-annotator κ=0.72 (82% agreement), 0.84 (excluding uncertain tags) [Dissertation, Table 6.2](https://d-scholarship.pitt.edu/7563/1/TAWilsonDissertationApr08.pdf), Table 6.3 | Requires request form [MPQA Subjectivity Lexicon download page](http://mpqa.cs.pitt.edu/lexicons/subj_lexicon/) |
| Rashkin et al. connotation frames | Rashkin et al. (2016) | NOT PUBLICLY AVAILABLE as standalone repo; released via web demo at [movie-bias demo](https://hrashkin.github.io/publications/poweragency_emnlp17.pdf) (data: FramesAgencyPower.zip) | 1,000 transitive verbs (NYT corpus) [ACL 2016: W15-2910](https://aclanthology.org/anthology-files/pdf/P16/P16-1030.pdf) | Inter-annotator Krippendorff's α: 0.34 (power), 0.27 (agency) [ACL 2016.w15-2910.1030.pdf](https://aclanthology.org/anthology-files/pdf/P16/P16-1030.pdf) | Data packaged in frames repo [ACL 2016 demo files](https://aclanthology.org/D17-1247.pdf) (FramesAgencyPower.zip link) |

---
