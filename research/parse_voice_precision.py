import spacy
from rhetoscope.ingest import dedupe, fetch_feed, load_outlets

nlp = spacy.load("en_core_web_sm")
outlets, baseline = load_outlets("config/feeds.yaml")
heads = []
for name, of in list(outlets.items()) + [(baseline.outlet, baseline)]:
    for url in of.urls:
        try: heads.extend(fetch_feed(url, outlet=name))
        except Exception: pass
heads = dedupe(heads)
texts = [h.title for h in heads]
docs = list(nlp.pipe(texts, batch_size=64))

# acl/relcl VBN in full, to eyeball true vs false positive
hits = [(t, doc, tok) for t, doc in zip(texts, docs)
        for tok in doc if tok.tag_ == "VBN" and tok.dep_ in ("acl","relcl")]
print(f"total VBN acl/relcl hits: {len(hits)}")
for t, doc, tok in hits:
    print(f"  [{tok.text:16}] {t[:96]}")

print("\n=== auxpass-only (unambiguous periphrastic passive) ===")
for t, doc in zip(texts, docs):
    if any(x.dep_ == "auxpass" for x in doc):
        print("  ", t[:96])
