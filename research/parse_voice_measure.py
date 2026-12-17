import spacy, collections
from rhetoscope.ingest import dedupe, fetch_feed, load_outlets
from rhetoscope.intrinsic import read_headline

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
n = len(texts)

def sig(doc):
    by_agent = [t.text for t in doc if t.dep_ == "agent"]
    vbn_acl = [t.text for t in doc if t.tag_ in ("VBN","VBD") and t.dep_ in ("acl","relcl")]
    nsubjpass = [t.text for t in doc if t.dep_ in ("nsubjpass","nsubj:pass")]
    auxpass = [t.text for t in doc if t.dep_ == "auxpass"]
    return by_agent, vbn_acl, nsubjpass, auxpass

counts = collections.Counter()
examples = collections.defaultdict(list)
for t, doc in zip(texts, docs):
    ba, acl, ns, aux = sig(doc)
    r = read_headline(t)
    if ba: counts["parsed_by_agent"] += 1
    if acl: counts["parsed_vbn_acl_or_relcl"] += 1
    if ns: counts["parsed_nsubjpass"] += 1
    if aux: counts["parsed_auxpass"] += 1
    if r.passive: counts["regex_passive"] += 1
    if acl and not r.passive:
        counts["acl_missed_by_regex"] += 1
        if len(examples["acl"]) < 10: examples["acl"].append(t)
    if ba and not r.passive:
        counts["by_agent_missed_by_regex"] += 1
        if len(examples["ba"]) < 10: examples["ba"].append(t)

print(f"corpus {n}\n")
for k, v in counts.most_common(): print(f"  {k:28} {v:4d}  ({100*v/n:.1f}%)")
print("\n--- by-agent phrases missed by the regex ---")
for e in examples["ba"]: print("  ", e[:100])
print("\n--- VBN acl/relcl missed by the regex ---")
for e in examples["acl"]: print("  ", e[:100])
