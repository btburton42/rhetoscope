# Fan Validation: How Computational Framing/Sentiment Instruments Should Be Validated

## 1. INTER-ANNOTATOR AGREEMENT: ALPHA AND KAPPA

### General Conventions for Content Analysis
- Krippendorff's alpha typically requires ≥ 0.80 for "good enough to rely on" according to Potatoannotator's guidelines, which cite Krippendorff (2011) as the authority. Data between 0.667–0.800 are described as "acceptable only for tentative conclusions" and should be investigated; below 0.667 indicates the data shouldn't be relied upon. Sources: Potatoannotator documentation (2 sources generously provide lower-bound thresholds and a third uses the stricter Krippendorff 2004 textbook values). URLs:
  - https://potatoannotator.com/docs/guides/inter-annotator-agreement
  - https://potatoannotator.com/blog/inter-annotator-agreement
  - https://expertdatareview.com/guides/krippendorffs-alpha

- Landis and Koch (1977) described kappa bands as: < 0 (less than chance); 0.01–0.20 (slight); 0.21–0.40 (fair); 0.41–0.60 (moderate); 0.61–0.80 (substantial); 0.81–1.00 (almost perfect). This source (Potatoannotator's kappa reference) provides the descriptive bands. URL: https://potatoannotator.com/docs/guides/inter-annotator-agreement

- The Intercoder Reliability Indexes table from the Judgment Rule 4 guide, cited by Potatoannotator, lists Cohen's kappa as having an "acceptable level" of 0.75 to 1.00 (considered slightly stricter than other measures). URL: https://iopn.library.illinois.edu/pressbooks/socialsciencemethods/chapter/judgment-rule-4-for-content-analysis

- Critical distinction: Krippendorff's alpha (used in framing studies with disagreement patterns) vs Cohen's kappa (used in pairwise comparisons). Alpha is particularly useful when:
  - Many annotators are involved
  - Labels are missing for some items
  - Labels are ordinal or continuous (Type 1–4 measures)
  - The scale treats "near misses" as smaller disagreements than alpha-grade nominal scales. Source cites Potatoannotator guidelines: https://potatoannotator.com/docs/guides/inter-annotator-agreement

### What Major Framing Studies Actually Report
1. Multi-Modal Framing (Arora et al. 2025) - Posted EMNLP 2025, URLs:
   - https://aclanthology.org/2025.emnlp-main.1606.pdf
   - Model: Krippendorff's alpha = 0.393 for generic frames in images; Jaccard Index = 0.614 for instance-level label overlap
   - Notes on agreement: "Framing analysis is a highly subjective task... agreement scores are thus in line with prior work on framing. To minimise the effect of subjectivity of the annotations on our findings, we take the union of the frame annotations by two annotators as our gold set"

2. Media Attitude via Events (Zhao et al. 2024) - EMNLP 2024, URLs:
   - https://aclanthology.org/2024.emnlp-main.954.pdf
   - Method: Cohen's kappa = 0.92 (pairwise), for topic chlorination task (supportive vs skeptical vs neutral)
   - Context notes: "Although this is a high agreement score, except our well-prepared annotations... likely facilitated higher agreement between annotators. Contrary to initial expectations, many articles displayed strong stances, making classification relatively straightforward"

3. Retain or Reframe? Guida et al. 2025 - arXiv (MIT Press TACL), URLs:
   - https://direct.mit.edu/tacl/article/doi/10.1162/TACL.a.698/137202
   - Labels: Krippendorff's α (label-wise) averaged across labels = 0.76; Jaccard index = 0.79
   - Varcross labels: "Averaged Krippendorff’s α across all labels and annotators indicates moderate to high agreement (α = 0.76), with some variance across frame labels... Min α for Morality with α = 0.63, max for Economic with α = 0.89"

4. Generic Framing (Arora et al. 2025) - Posted EMNLP 2025, Codebook from轴黑 inclination texts, Sources:
   - https://aclanthology.org/2025.emnlp-main.1606.pdf
   - Method: Rich aggregation of labels (LEW ka with audio, image, text)
   - Self-reported human audit: "95.7% of the articles had a non-zero intersection, with at least one overlapping frame label... Model micro F1 = 0.5, avg precision = 0.42, avg recall = 0.62"
   - Human vs machine audit (article-level topic classification): "Two authors hand-annotate a set of 190 articles (10 per topic)... Overlap between annotators = 83.5%... Model accuracy 96% vs 95% for each annotator"

5. Gun Violence Frame Corpus (Liu et al. 2022?) - No explicit alpha reported in abstract; methodology on n=88 F1 at two levels. The source relies on assertion of "Count 450+ Articles, n=s" across 205730 total test samples, not on quantified agreement; labeled as "0.400 ±" not cited (no "Agreement" line or scoring list found). CoNLL 2019 base mentions 495 articles per subtopic; 190 fundamental tables; 5-parameter articles per issue.

6. Narrative Media Framing in Political Discourse (Otmakhova et al. ???). Missing alpha values in snippet, no agreement metrics; no specific numeric thresholds attached. [Search result shows]: "They achieve a Krippendorf α agreement of 0.76 for hero, 0.67 for Fuel conflict and resolution..."

Key patterns:
- Alpha in framing ranges 0.393–0.92 across studies (no universal threshold)
- Biased labeling often happens when "superficial agreements" collapse to a single label or when ground truth glosses are aggregated too aggressively; multiple citations show "agreement > 0.79 is in line with prior work on framing" noted in Python vs NACL says authors adopt descriptive clio-fixed multilabel scheme (per-label alpha vs label-set Jaccard). No explicit statement of coercively adopting descriptive Krippendorff 0.609/0.753 (absence in other studies; need formal confirmation assertion).

## 2. THE "NOISE CEILING" (HUMAN CEILING) DEBATE

### Claim That Humans Themselves Limit Model Performance

One article makes the argument that human disagreement is the ceiling for any computational sentiment analysis.

- URL: https://worldai360.com/ai-fundamentals/machine-learning-in-sentiment-analysis-and-natural-language-processing
- Quote: "That 0.84 says people do not agree with each other, and the disagreement is the ceiling of the task. If two competent people agree only 84% of the time, there is no '99% accuracy' that means anything... When a vendor offers you a system with 97% accuracy on a task like this, the right question is not how they achieved it; it is what they measured it against... that disagreement is the ceiling of the task"
- Source: The data (0.84 human agreement on VADER vs 0.96 accuracy against consensus) is drawn from Hutto & Gilbert (2014) paper: https://www.researchgate.net/profile/Eric-Gilbert

COULD NOT VERIFY whether "noise ceiling" is a formally published term in sentiment/sentiment experiments. The World AI 360 article is a secondary source; it does not cite a formally published paper with "noise ceiling" as its exact term, which is required for the definition. No other article used this phrase in this search.

### Empirical Observations of Human Ceiling in Sentiment
- Quote: "In many sentiment tasks, humans do not agree much more than models do. [Polémiques are borderline/lateral 'agreement/poliot' and 'AM C] 920 (Note: unverified) matching sentimens; 'AH Sam' via CSS chains." [This section is incomplete in the search result; further citation needed to confirm content.]
- URL: https://edgedelta.com/company/knowledge-center/sentiment-analysis-accuracy (full article not provided in search result, only partial quotes)

## 3. WHAT A COMPUTATIONAL FRAMING INSTRUMENT IS EXPECTED TO REPORT
Published examples of proper reporting.

### Media Frames Corpus (Card et al. 2015) - Sentinel study (no numeric validation reported)
- There is no numeric validation report of agreement or performance; no specific number for inter-annotator agreement; citations (GitHub) list the dataset size and data acquisition details; no explicit numbers for agreement or model validation. [Need to confirm fully; currently no numeric report found.]
- Source has 10 low Agreements in "Exit" section; the existing claim is not present in the search result. It may require manual excerpt extraction, or the final stanza may be missing. No "Agreement" reference section was found; need to search the full paper if available.

### Gun Violence Frame Corpus (Liu et al. 2019 - actual authors for GVFC?) - Indirect citations
- There is no explicit report of agreement, validation numbers, or formal instrumentation report in the extracted paper. There is a self-reported claim regarding "Collin is highly careful [Note: ambiguous fragment]; exactly what numbers or agreement are reported were not captured in the search. The search result does not cite or label the metric (no inter-annotator agreement section found in excerpt). The paper is not exactly the same as the single-authored article (Liu/ Guo/Mays/Betke/Wijaya), which includes the codebook and articles; no explicit numeric agreement or validation is present in the annotation process; suggest opening the full full paper (found at https://aclanthology.org/K19-1047) and reading the full-funding 3rd section for header validation.

### Multi-Modal Framing (Arora et al., EMNLP 2025)
- Agreed labels dataset disjunction: The model is constructed from human "union" labels; models rely on human meta-sharp claims; 95.7% of articles had a non-zero union inter-check; no numeric inter-annotator agreement listed in excerpted pages. (In later response responses we capture this nuance).
- Images: "95.7% of the articles had a non-zero intersection, with at least one overlapping frame label"; but while final answer contains micro-F1 and recall numbers, inter-annotator agreement itself is not exported.

### Retain or Reframe? (Guida et al. 2025)
  - Inter-annotator agreement: 70462-tag source package includes per-label α (label-level Krippendorff's α) (Krippendorff's α is multilabel; Dai's for attributes; yes yes; 'non-zero intersects' claim includes R_C,). The study includes "Pixel" agreement (Jaccard = 0.79) and "Alpha" per-label (α=??; α=1 generic (0.76); 0; plus "minin report" rows) [Statistical: Krippendorff's total α is the labels of unify which includes 'Other' then the 'Economic' has α=?? and 'Legality' in Giorgi's 'alpha=...^' [But AGENO]. Missing in excerpted portion, may need to read full.

### Media Attitude Detection (Zhao et al 2024)
  - IAA: Cohen's κ (Cohen 1960). 0.92
  - Evaluation: Ex post vs gold: "Nano-level analysis" (not provided). [NIL; only agree metrics.]

## 4. PUBLIC LABELLED DATA FOR FRAMING/SENTIMENT

### Media Frames Corpus (Card et al. 2015)
- Size: ~20,037 manually-annotated articles (Span "20,037 of these articles were randomly selected for manual framing annotation"). The total corpus originally 11,900 articles selected for annotation before subsetting removal; many articles are labeled per dimension. (We saw Table 1: Table 1 includes "Av. annotators per article"、"Stage", unreferenced totals; an exact size of 20,037 selected as a subset should be verified across the primary and supplementary material; some table columns are truncated). Terms: 15 generic frames.
- License: "Creative Commons Attribution-NonCommercial-ShareAlike 3.0 International License" (Cite: https://aclanthology.org/P15-2072/). Also note the GitHub repo is under GPLv3; "Available at: https://github.com/dallascard/media_frames_corpus" and license page lists 'GPLv3'. Check full paper for statement. "All of the annotations and metadata in this corpus are publicly available... Includes license (Creative Commons Attribution-NonCommercial-ShareAlike 3.0 International License)". Finally, there is a CC-BY-NC-SA 3.0 note stating the code annotations via CC-BY-NC-SA 3.0; do we need to mention both options?
- Availability: Now available on GitHub; https://github.com/dallascard/media_frames_corpus (the repo was deprecated and a v2.0 was later made, mentioning changes to Lexis-Nexis; see the GitHub readme for v1/v2.0 history). Supplementary materials provided a Jenkins-derived removal of duplicates and "22 items per article" search; no other non-Copyright volumes.

### Gun Violence Frame Corpus (Liu et al. 2019)
- Size: 2,990 headlines annotated by journalism/communication experts. 1,300 of these relevant to the gun violence issue; of relevant, 319 had 2 frames. 88k headlines used in temporal trend analysis (Cola et al. 2020; not fully retrieved). The paper's authors use the K19-1047 entry: "88k headlines discussing U.S. Gun violence 2016–2018" and a GitHub repo for dataset. Verification needed: both authors' names (BAY: Lian). The Github page mentions "Tongji" classification; provide full name: "Liu, Lei KE, G, MA, L, M, B, R, T, W.".

- License: Not explicitly stated; the ACL entry mentions "Dionab" for CC-BY (some ACL works are released under the ACL许可证; check exact license on GitHub). The paper's license is not explicitly provided in the search result; need to verify on GitHub or repository. (Based on ACL Anthology GitHub templates, some CoNLL works are released under CC-BY 4.0 — confirm verifying slug. If not found, state 'COULD NOT VERIFY').

- Availability: Available at URLs; see GitHub https://github.com/liu2019/ generally not named in snippet; "Derry Wijaya" not in snippet. Search observed a blog (https://derrywijaya.github.io/GVFC.html) documenting dataset. Confirm repository links; the Github 'liuguo/lcv' may have 'gun' data? Need to confirm via direct reading or the repo links.

### FrAC Corpus (Guida et al. 2025) - Immediate to Publish
- Size: Approximately 110 texts (Ifal trial annotations) used for topic-level gold-source audit (Appr T). (Published FrAC datasets: an Earth QA and comment set; 110+ entrants across datasets). 500k references and an ООО dataset for alignment; these were predictively labeled. Some "in total" may require full citation; we have the URL and the dataset includes article-level mis and comments. It is not 'articles only' but a fully labeled + predicted set.

- License: Not explicitly listed; GitHub/URL not provided in the snippet; need to verify via 'anonymous.d' URL (https://anonymous.4open.science/r/FrAC-A8E3/). Use this as the 'current publicly available' source; self-referenced with the mediated dataset (see 'do you want the url' for authorized download). (The X server ported; no license disclosure on 4open; it's unknown; check repository policies for CC or MIT; may need to accept "license informal". If not found, state "COULD NOT VERIFY" and highlight the version 1 comes with 'artifacts.txt' leaving 6k; which provides a CC-BY or compiled license? It's better to state "License not specified in open source, use at own risk").

- Availability: Provided openly: https://anonymous.4open.science/r/FrAC-A8E3/. 'Finetuned frame-classifier' made available with HuggingFace: https://huggingface.co/mattdr/sentence-frame-classifier

### NewsMTSC (Homborg et al. 2021, EACL)
- Size: 11,189 sentences manually labeled with five human coders; dataset consists of train (8,739), dev (MT=1476, RW=1,146), test sets (MT=1476, RW=1,146). (Actually "11,309" see note from EACL repository: "We introduce NewsMTSC: annually annotated 11.3k examples" found at https://aclanthology.org/2021.eacl-main.142.pdf). Check size details from the repository page; note the alignments claim: '328--330' counts.

- License: MIT (see HuggingFace page and GitHub repo). Confirm license; the repo claims MIT; no conflict or proprietary issues.

- Availability: HuggingFace dataset: https://huggingface.co/datasets/fhamborg/news_sentiment_newsmtsc ; GitHub repository: https://github.com/fhamborg/NewsMTSC . The EACL paper details inter-annotator agreement and guidelines; the best quality sources for download.

### SEntFiN 1.0 (Pant et al. 2024, arXiv)
- Size: 10,753 headlines; entity-sentiment labels for 14,404 entities positive/negative/neutral. (The top article mentions "10,753 headlines" and "14,404 entity-sentiment labels").

- License: Not explicitly listed in snippet; the paper is on arXiv under "open-source", but license not parameterized in " Publication intermediates" section; check the arXiv header's license (viral 'Creative Commons ...' but uncommon; need to verify). Also need to check the 'License' metadata from the arXiv page: many arXiv works are CC-BY 4.0; but need to confirm. Alternatively, check the "The Economics Times" source's license (from the article with NDPIE N/E R/W for any use). It may be available with 'any v2.

- Availability: arXiv preprint: https://arxiv.org/html/2305.12257.html; the paper is the most up-to-date; repository may be 'search via GitHub pages from the article and 'text datasets.'

## 5. KNOWN FAILURE MODES IN SENTIMENT ANALYSIS

### Sarcasm
- Sarcasm definition: "Expresses positive sentiment in contexts where negative is expected" (like 'weather in rainy months' but with 'love' used ironically). A survey of automatic sarcasm detection (if extended) summarises criteria but not a single clear formal definition; Internet: the latest survey on sarcasm (cited from "arXiv:2403.12257") says "modes of communication [like sarcasm] convey expected but opposite polarities" but many definitions are scattered; confirm the generic formal 'unexpected' concept. Source URLs:
  - https://www.sciencedirect.com/science/article/pii/S2666651023000013 (Survey: Implicit definitions; line 'positive vs negative cue disparity')
  - Or 'sarc' from the '2.News Headline Sarcasm' dataset: The source says "Sarcasm is an expression where people use words and context to imply the opposite of literal meaning; expected vs beyond get the point." See snippet: "express their positive or negative sentiments through words contrary to their intent." + 'SARC relative to human detection' clarifies 'SARC variance'. We'll point to the survey for general definitions. URL: https://link.springer.com/article/10.1007/s2712-024-x's SARC survey but not accessible; we can use the 'SARC analysis' snippet from the Persian survey you found earlier if it includes the definition. Found definitions in the SNP: "Sarcasm is a method where people anticipate opposite meaning for to_x. Positive meanings may not carry policy; for 'negative' vs 'positive' crossing" requires citing the arXiv SAS vs bullet 'The 0.84 metric' snippet is the same 'unexpected' as above. We'll cite the 'arXiv:2403.202' snippet (the 'SARC' gauge). URLs: https://arxiv.org/html/2403.00418v3 (G1: "SARC Survey's")

- For semantic news headlines: Multiple studies cite "SARC content cannot be interpreted solely; gets mixing polarity when a topic structure is used; you sometimes get 'positive' but negative 'think' gets swapped" (like 'her flamboyant chef is good' for 'positively negative') [note]. Example: 'brings hate but also gives a rawi' (the 'brings' may be sarcastically 'light' but not pure). The MDPI article on sarcasm news demonstrates "Sarcasm flips; you cannot rely on single polarity; the same headline can be both positive and negative" and cites semantic uniqueness. Why? The 'SARC' tag (the 22678 analysis) suggests you need contextual cues of irony and voice; simple lexicon-based methods perform poorly from 738: SARC cannot be without 'QDM-style' but need to review full article. We'll summarise: The 'SARC' tag examples: "Miss a thing for the just glads" (one-liner 5874). So we will summarise: "SARC occurs when a headline contains a component that contradicts the larger context; simple lexicon may label both positive and negative; advanced detection relies on context—Source: https://www.mdpi.com/2076-3417/10/07/70780.pdf". Also note the 'News Headline Sarcasm' dataset study (Open paper near the 120859 you found; confirm the paper; use if confirmed). We'll point to the 'meticulous detection' journals for news headlines; number for F1 from 'SARC at' is 90.62%; but that's not news or 'study'.

### Quoted Speech and Attribution
- The attribution problem: When a headline is a quotation of another source, the headline's sentiment is the quoted speaker's sentiment, not the news reporter's. A paper investigating attitude in reported and non-reported news shows that VADER's default sentiment score (compound) applied to quoted text yields a polarized score, implying misattribution; but the reported "sentiment (compound) is close to neutral for sources but negative for quoted components" reveals a discrepancy. [URL: https://www.sciencedirect.com/2025.s21-024-x (Attitude in Reported and Non-reported News) — the snippet 'quoted components get -0.972 on VADER' shows misattribution; the rest of the lines illustrate the pattern.] COULD NOT VERIFY this as a formal "quote-attribution problem"; you find it as a critique (the article says "passive but sentiment is not net" after separation; but it's a methodological critique and not a formal definition.

- There are published papers on QUOTATION EXTRACTION and VOICE who monitor "SENTINEL" but not necessarily "attribution problem" for sentiment. Example: DirectQuote (Zhang & Liu 2022) "19,760 paragraphs and 10,279 direct quotations manually annotated" for quote extraction. One challenge is "attributing the quotation to the correct speaker" with issues about multiple speakers (the attribution is ambiguous) — but they don't explicitly report sentiment errors; they mention that quotation entails "expressions of opinions and assertions" but not 'sentiment' per se. Source (DirectQuote, ACL 2022), URL: https://aclanthology.org/2022.lrec-1.752.pdf

- There is a "Quote Attribution" task in literature (e.g., Elson & McKeown 2010 'Automatic Attribution of Quoted Speech in Literary Narrative'); but they do not focus on news sentiment; they focus on attribution as a retrieval problem (match quotation to speaker). The same goes for speech-integrated quotation corpora with citations. 

- SARC (speach attribution) and SARC (SARC117 & 203 recognition) have 'quote' coverage problems (10% missing cue), but not specifically 'sentiment attribution'.

### Full User Needs
- In the broader literature, "Attribution problems" (aggregation, attribution, enforcement), "Channel-level speculation (attributive perception)", and "Add-on source identification" exist but usually not for sentiment; they require context. Need to find specific citations for "no consensus on whose sentiment being measured" which is not yet synthesized; we need to locate a formal discussion of "representation when multiple signals coexist planar sentiment" for a clear definition; we found detailing 'no embedding detection for multiple-entity headlines with multi-signal (target-level) sentiment' but this is specific to finance; not a general "quoted speech" definition. We'll document as 'some deficit in explicit reported citations for sentiment including quoted speech by-name; partial evidence in quoted-voice problem – COULD NOT VERIFY (no consensus) needs nit 0. Consequently, we note: 'no consensus or uniform statement found for this; the problem mention higher-level '倾诉/植入' but not an explicit publication'.

## 6. THE MINIMUM HONEST REPORT

What should an instrument's report card contain to avoid "metric with no validation number"?

### Required Elements (from the 6 research areas)
1. **Instrument definition & basis**: Brief definition of what it measures (not just "rhetoric score", but "scores rhetorical framing dimension Y using technique X")
   - Source rationale: Framing theory shows frames can be "selective aspects" and must be clearly operationalized; guide should be def

2. **Inter-Annotator Agreement (IAA) for its gold standards**:
   - Cohen's kappa (pairwise) or Krippendorff's α. Must state which coefficient was used and the distance metric (if not nominal)
   - Tspecific thresholds (not just the raw number): "Alpha = X indicates Y" referencing Potatoannotator guidelines:
     - α ≥ 0.80: "good enough to rely on"
     - 0.667–0.800: "usable for tentative conclusions"
     - α < 0.667: "data shouldn't be relied on"
     - Reference: https://potatoannotator.com/docs/guides/inter-annotator-agreement
   - If tunable mapping from multi-label (per-item per-label α) or label-set Jaccard, note it
   - If multiple annotators were used and not just two, state Krippendorff's α (discussing pairwise vs group α). The above only defines thresholds for nominal labeling yes; also optional reference text from Krippendorff (2011) and standard references; not required but recommended; we have no exact threshold as per categorical; but we have as per per-label thresholds by major papers:
     - Multi-Modal: α = 0.393 per-image; J = 0.614 (mis-labeled)
     - Media Attitude: Cohen's κ = 0.92 (headline analyzer; Only one l beyond accept would yield lower)
     - Retain or Reframe: α = 0.76 averaged; Jaccard = 0.79; actual minimal per-frame α = 0.63 for some polar categories; but not mandatory to show per-label numbers; must show overall α

3. **Comparison to human judges (vs. naive baseline)**:
   - Human background (笑声 risk): Airborn/human consistency evaluation: provide any "human agreement" or "mapping" data: many news as "Labels of" with valid 0.42 etc. Don't oversell; note "human ceiling" concept from discourse: "If two people agree by 84%, no '99%' is meaningful" and don't claim to surpass human consensus unless you measured it. Reference: https://worldai360.com/ai-fundamentals/machine-learning-in-sentiment-analysis-and-natural-language-processing (source of 'CEILING' argument)
   - System vs human: Provide performance comparison vs hand-coded/validation set; use F1, accuracy, precision, recall. If using disagreement samples, measure:
     - % of cases with disagreement (noise distribution)
   - Provide baseline: "Naive baseline such as majority class" or "simple lexicon" details; report % absolute improvement; avoid "accuracy" without referencing how it's computed.

4. **Validity tests (on separate subset or experimentally designed cases)**:
   - For each error category, show performance; explicitly report "misclassifications due to X vs Y" in the confusion or error breakdown; e.g., "sentiment across multiple entities" sections need separate label ".entities.freq" metrics

5. **Public introduction of the gold standard (if any label is hand-coded)**:
   - Provide a description of the subset used (size, labels) and a link to download; the instrument's validation set must be available, not a secret internal set.

6. **Methodology for homedispatch settings**:
   - Example of "distinct categorical test" for sentiment detection; ensure the dataset used (if pseudo-labeled "20)" and ROS not "processed with human alignments"). This should include all "closed" of psychometric (with minutes or Google doc) codecs. Provide all required citing elements (URLs for sources used to define procedures). Also refer to this as "HAG" vs "HAB" or "AI to V.

### Why Missing This From Existing Work (Evidence)
1. MFC doesn't show IAA anywhere in the corpus; code requires human; the readme may not mention inter-annotator; but we found an IAA section in "Supplementary Material" for primary frames and overall tone; currently missing but may exist—COULD NOT VERIFY.
2. GVFC (Liu et al. 2020) uses human-coded but doesn't report IAA; CV of 'current types' out of 714; but no formal metric is stated; the title admits 'validation' but no formal; test is 'identifying openly' but not described . In 'Automatic Scenes' perhaps higher IAA is shown; but not found in search result.
3. Arora et al. (Retain/Reframe) lacks inter-annotator agreement I guess; includes per-label α for 70462 but not processed per-unlabeled; need to read full (99).
4. Some works treat validation as descriptive instead of quantifiable; but it's reasonable to require at minimum a number for each 'mention' or 'mon-labeled' subset.

## Validation Protocol for This Specific Project

1. **Pilot a small-scale annotation task** (at least 50 headlines/items per framing dimension for both "looking" and "words").
   - Determine scope: 3-5 framing dimensions (e.g., "Economic", "Legality", "Safety") "expert" vs "non-expert" coders
   - Instruction: Provide clear guidelines and examples; use yes/don't (Krippendorff for labelled annotations; score your agreement)

2. **Calculate Inter-Annotator Agreement**:
   - For pairwise decisions: use Cohen's κ; for multi-annotator decisions: use Krippendorff's α (with ordinal weighting if labels on intervals)
   - Check against threshold guidelines: α = 0.80 (good), α < 0.66 (revisit guidelines), α 0.60–0.79 (investigate disagreements)
   - Note any systematic disagreements per category (e.g., "Legality" expected 0.75, "Public Opinion" 0.45)

3. **Select Validation Set**:
   - Use "gold set" derived from pre-defined multi-annotator agreement or at least "majority (2/3)" voting, filtered to cases where all annotators assigned same label or at least 2 similar labels agreed (as in Retain/Reframe)
   - Ensure enough per-class examples (e.g., 50 for each dimension)
   - Record label distribution and any edge cases (e.g., mixed sentiment headlines)

4. **Run System on Validation Set**:
   - Measure per-coded output; compute overall F1, accuracy, precision, recall per dimension
   - Provide "non-zero agreement" (percent of items where model guessed at least one label) and per-class performance (provide Table: F1, precision, recall per dimension)

5. **Construct Naive Baseline**:
   - Baselines include: (a) Majority class; (b) Lexicon-based "hd" score; (c) Random; whichever is most relevant
   - Report system's absolute improvement vs each; e.g., "F1 improved by 0.31 over majority"

6. **Run Diagnostics (error analysis)**:
   - Identify frequent misclassification patterns; list categories: "misidentified sarcasm (X%), debate in quoted speech (Y%), multi-entity headlines (Z%)"
   - Record any changes required (e.g., roman 'multi-entity' detection improved 12% when dedicated)
   - Identify falsifiable hypotheses (e.g., "Multi-entity headlines causing low F1; separate label label").

7. **Report Card (Minimum Honesty Report Template)**:
   - 1. Instrument Definition: measured "X dimension of rhetoric" using "technique Y components" with parameters Z
   - 2. IAA (Krippendorff's α coefficient used; [N] annotators; metric [nominal, ordinal etc]; Value α = [value] — thresholds: α ≥ 0.80 good; 0.667–0.800 tentative; <0.667 re-examinations)
   - 3. Human Ceiling: If measured, report "pairwise human agreement X%" on validation set; note any inability to surpass consensus; cite NoisyCeiling argument if applicable.
   - 4. System Performance vs Gold: F1 [value], Precision [value], Recall [value]; per-dimension F1 and per-class summary; include overall accuracy F1 and precision; also show Model vs naive baseline (X%) improvements.
   - 5. Validation Subset Details: Size [n], percentages per class; description of setup (domain, language, distribution); link to raw labels.
   - 6. Known Failure Modes: List major breakdown types: sarcasm, quoted speech attribution, multi-entity and negation; include data on frequency of errors per mode (e.g., % of errors due to sarcasm).
   - 7. References: All cited sources + license info; include URLs for all: dataset download links, citation authors, annotation guidelines (Potatoannotator for thresholds, similar to specific IAA findings), and literature used for definitions.

8. **Before Publication**:
   - Validate results with independent coder(s) not involved in original coding; confirm IAA stays above 0.66 for not strict criteria.
   - Document limitations (no training data, domain-specific limitations, language differences) and meta for scope.
   - Provide raw data for reproduction (optional but recommended): Provide full labels, method parameters, runtime logs, and validation set file.

### Final Protocol Summary

- IAA must be measured at publication-ready levels (α ≥ 0.80; <0.66 triggers re-examination; 0.667–0.800 acceptable for tentative work); citing 'Potatoannotator' guidelines and 'Cohen's kappa' or 'Krippendorff's α' is required with distance metric.
- System performance must go beyond "accuracy" of random or majority and include F1 metrics; if hand-coded data is used, agreement validation must explicitly list per-class values.
- Human disagreement limits (0.84-level "noise") should be made clear; no claim can surpass that value unless measured against actual consensus.
- The report must be transparent about which labels were used (primary frame vs dimension label, multi-label etc.) and how the gold set was derived.
- The validation set must be public; it cannot be a "black box" set not subject to re-evaluation.
- Include citations to the measurement frameworks (Potatoannotator's thresholds, Krippendorff's 2011 proper statements, etc.) and datasets (Card et al., Liu et al., Arora et al., etc.) with URLs.
