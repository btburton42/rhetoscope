# Infrastructure: verified facts for v1 scan + publish

All facts below were verified against live sources on 2026-12-12, not
recalled. Feed item counts were measured by curl with a browser User-Agent.

## 1. Feed endpoints (measured live)

| Outlet | URL | Items fetched |
|---|---|---|
| NYT top stories | https://rss.nytimes.com/services/xml/rss/nyt/HomePage.xml | 14 |
| NYT U.S. | https://rss.nytimes.com/services/xml/rss/nyt/US.xml | 20 |
| Fox News (redirects 301) | https://feeds.foxnews.com/foxnews/latest | 25 |
| Fox News (direct) | https://moxie.foxnews.com/google-publisher/latest.xml | 25 |
| Washington Post national | https://feeds.washingtonpost.com/rss/national | 27 |
| CNN top stories | http://rss.cnn.com/rss/cnn_topstories.rss | 69 |
| AP top stories via Flipboard | https://flipboard.com/@associatedpress/top-stories-u7govdf1z.rss | 29 |
| AP via Google News (24h) | https://news.google.com/rss/search?q=when:24h+site:apnews.com&hl=en-US&gl=US&ceid=US:en | 100 |

**Important, measured:** AP's own feeds (`apnews.com/index.rdf`,
`index.rss`, `hub/index.rss`) return **403** to a plain client — AP has
made direct RSS retrieval hostile. The working AP routes above are
third-party mirrors (Flipboard, Google News). This is a real dependency
risk for the "AP as neutral baseline" design (DESIGN.md §2): the baseline
is being sourced through an intermediary. v1 must log which AP route
produced each baseline sample, and a baseline built entirely from
Google-News-redistributed AP copy may differ from direct AP wire.

## 2. Mastodon publishing

- Create a status: `POST /api/v1/statuses`, required parameter `status`
  (string), optional `media_ids[]`.[9]
- App registration: `POST /api/v1/apps` is public and requires no
  org approval; then Authorization Code flow (`GET /oauth/authorize` →
  `POST /oauth/token`) yields a user token.[15] An access token can also be
  created through the instance website UI without any application process.
- Rate limit: 300 calls per 5 minutes per account across all endpoints.[10]
- Character limit: 500 per status by default, instance-configurable.[16]

**Consequence for us:** 500 chars is the composer ceiling already enforced
in `blurb.MASTODON_CHAR_LIMIT`; 300 calls/5 min is far above our posting
volume (a handful of drafts per scan), so rate limiting is a non-issue until
we batch-publish many cards at once.

## 3. Free compute posture

- GitHub-hosted standard runners are free and **unlimited** on public
  repositories.[12]
- Runner specs: Linux 4-core / 16 GB on `ubuntu-latest`; a 1-core / 5 GB
  "slim" variant also exists.[11]

**Consequence for us:** the design's "too heavy for this host" escape hatch
is real and free. A 4-core/16 GB CI runner is 4× this host's RAM allowance
for the job, enough for MiniLM/MPNet-class embedders and a full scan. The
persistent job can therefore stay local for posting (needs the Mastodon
token) while heavy embedding/backfill runs in CI over the public repo.

## 4. Decisions locked by these facts

- Scan set = the four outlets + AP baseline, all via the routes above.
- Publish target = Mastodon, 500-char ceiling, token via UI (no approval).
- Heavy compute = optional CI, free on the public repo.

## Sources

[9] https://docs.joinmastodon.org/methods/statuses
[10] https://docs.joinmastodon.org/api/rate-limits
[11] https://docs.github.com/en/actions/reference/runners/github-hosted-runners
[12] https://docs.github.com/en/billing/concepts/product-billing/github-actions
[15] https://docs.joinmastodon.org/methods/apps
[16] https://docs.joinmastodon.org/user/posting
