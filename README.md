# search-freshness-check

A small, reproducible check of whether web search APIs return the fresh answer to developer questions whose answer changed recently.

**Scope: 8 tasks, Dec 16, 2026.** It is a spot check, not a benchmark, and the numbers should be quoted that way.

Also on Hugging Face as a dataset, one row per API call: https://huggingface.co/datasets/keithzhai/search-freshness-check

Write-up as a page: https://huggingface.co/spaces/keithzhai/search-freshness-check

Short paper (PDF, abstract, method, tables): [paper/freshness-spot-check-2026-12-22.pdf](paper/freshness-spot-check-2026-12-22.pdf)

Write-up as a blog post: https://keithzhai.hashnode.dev/do-web-search-apis-find-answers-that-changed-this-week-a-small-reproducible-check

**Disclosure:** this was written and run by people at TinyFish, which makes one of the APIs tested (TinySearch). The queries, truth set, raw responses and scoring script are all here so anyone can check or rerun it.

## Result (Dec 16, 2026, 08:06 UTC)

Each API was called twice per task, with 10 results: once with the query only (plain) and once with a date window. Each API also got the options its own docs recommend (see Method).

| Fresh answer found | Exa | TinySearch | Tavily |
|---|---|---|---|
| **In the top 10, plain or date window** | **8 of 8** | **8 of 8** | **6 of 8** |
| In the top 10, plain | 8 of 8 | 7 of 8 | 5 of 8 |
| In the top 10, date window | 8 of 8 | 7 of 8 | 4 of 8 |
| In the top 3, date window | 8 of 8 | 5 of 8 | 4 of 8 |
| At #1, date window | 8 of 8 | 3 of 8 | 4 of 8 |
| At #1, plain | 7 of 8 | 2 of 8 | 4 of 8 |
| Median latency, plain / date window | 0.85 s / 0.98 s | 0.42 s / 1.43 s | 0.20 s / 0.20 s |

The first row counts a task as found when either variant had the fresh answer in its top 10. TinySearch had 7 of 8 with each variant on its own, and the two misses were different tasks (GitHub webhooks without a window, FastAPI with one), so together it found all 8.

- **Recall:** Exa and TinySearch found every fresh answer in their top 10. Tavily missed the two package releases (LangChain 1.7.0, about 32 hours old at run time, and FastAPI 0.168.1, about 38 hours old) with both variants.
- **Ranking:** Exa ranked the fresh answer higher. With a date window it was first on all 8 tasks; TinySearch put it first on 3 and in the top 3 on 5, and Tavily first on 4.
- **Latency:** Tavily was the fastest. Latency includes the client's network and varies run to run (see the first run below).

Position of the first result that states the fresh answer ("-" means not in the top 10):

| Task (fresh since) | Exa plain | Exa date window | TinySearch plain | TinySearch date window | Tavily plain | Tavily date window |
|---|---|---|---|---|---|---|
| T1 Node.js security release (Dec 9) | 1 | 1 | 3 | 1 | - | 1 |
| T2 GitHub webhooks incident (Dec 13) | 1 | 1 | - | 5 | 2 | - |
| T3 LangChain 1.7.0 (Dec 15) | 1 | 1 | 7 | 6 | - | - |
| T4 vLLM 0.35.0 (Dec 8) | 1 | 1 | 3 | 1 | 1 | 1 |
| T5 Gemini 4 Carbon price change (Dec 1) | 3 | 1 | 1 | 2 | 1 | 1 |
| T6 GPT-5 API shutdown (Dec 11) | 1 | 1 | 2 | 2 | 1 | - |
| T7 arXiv 2612.16984 (Dec 10) | 1 | 1 | 1 | 1 | 1 | 1 |
| T8 FastAPI 0.168.1 (Dec 14) | 1 | 1 | 4 | - | - | - |

Text-length check: the APIs return different amounts of text per result. Scoring on title, URL and only the first 300 characters of text (`--chars 300`) changes four numbers: Exa with a date window drops to 7 of 8 in the top 10 and the top 3 and to 5 of 8 at #1, Exa plain to 5 of 8 at #1, and Tavily plain to 3 of 8 at #1. TinySearch is unchanged, and Exa still finds all 8 with either variant.

## First run (Dec 16, 07:41 to 07:44 UTC)

An earlier run sent only the query and the date window, with no other options (`run.py --no-options`). Its data is in `data/2026-12-16-first/`. TinySearch and Tavily ran at 07:41; Exa ran at 07:44 because the first Exa key was invalid (those 16 calls returned 401 and are not included). The picture was the same: in the top 10 with either variant, Exa 8 of 8, TinySearch 8 of 8, Tavily 6 of 8; at #1 with a date window, Exa 8 of 8, TinySearch 5 of 8, Tavily 5 of 8. Median latency was 0.66 s / 0.74 s for Exa, 1.11 s / 1.94 s for TinySearch and 0.94 s / 0.83 s for Tavily.

## Method

- **Tasks** (`tasks.json`): 8 questions written and fixed on Dec 14, 2026, before any search was run. Each has one fresh answer confirmed from the publisher (release registries, status pages, vendor docs). Package versions are re-checked against PyPI at run time (`truth-pypi*.json`).
- **Calls** (`run.py`): each task sent to each API twice, with 10 results:
  - plain: the query and the options below
  - date window: the same, plus TinySearch `recency_minutes`, Exa `startPublishedDate`, Tavily `start_date`. Tavily's filter takes whole days only. Windows: 1 day for T3 and T8, 14 days for T5, 7 days for the rest.
- **Options**, fixed in `tasks.json` before the run, following each API's docs: TinySearch `purpose` (one sentence per task) and `domain_type=news` on the two news tasks (T2, T6); Exa `category=news` on T2 and T6, and highlights on every call; Tavily `topic=news` on T2 and T6. Nothing else was tuned.
- **Timing**: all three APIs were called from one machine within seconds of each other for each task.
- **Scoring** (`score.py`): a result counts when every pattern for its task appears in its title, URL or returned text. Matches were also checked by hand. The patterns exclude three false matches found that way: an older webhooks incident, `langchain-core` 1.7.0 from October, and a different GitHub incident.
- **Calls used** in the 08:06 run: 16 per API, all HTTP 200. No reruns, and no results were left out.

## Limits

8 tasks is a small sample. One location, one time of day. The date filters differ in how fine-grained they are. Releases only hours old were not in this set: the newest answer was about 32 hours old. Results can change daily.

## Other public results that include TinySearch

Independent boards run by others, as they read on Dec 22, 2026. Each one uses its own tasks and scoring, so the numbers don't compare across boards.

- **[ScrapingBench](https://www.scrapingbench.com/search)** ([opencoredev/scraping-bench](https://github.com/opencoredev/scraping-bench)), v2 run, October 2026. An agent gets one provider as its only tool and has to return checked facts.
  - **Search track, 30 tasks:** Linkup 28/30. TinyFish and Firecrawl 26/30. Context.dev 25/30. String 23/30. You.com and Browserbase 21/30. The board puts Linkup, TinyFish, Firecrawl and Context.dev in its top tier, because their 95% intervals overlap.
  - **Scrape track, 40 tasks:** TinyFish 31/40, below the board's top tier.
  - Exa, Tavily, Brave and Parallel were not in this run.
- **[search-api-hillclimb](https://github.com/Chinteyley/search-api-hillclimb)**, Nov 8, 2026. Ten providers on free tiers. Each round drops the weakest providers.
  - **Qualifier round:** TinyFish 55/60 and was dropped after it.
  - **Coding round, 36 questions:** TinyFish 34/36. Exa, Parallel, Context.dev and You.com scored 36/36.

Re-check the linked pages before quoting any of these. The boards change.

## Rerun it with your own keys

You can rerun the check with your own keys; you need none of ours. It uses the standard library only (Python 3.9+), and any API without a key is skipped.

**1. Get the code**

```bash
git clone https://github.com/KeithZhai/search-freshness-check && cd search-freshness-check
export TINYFISH_API_KEY=... EXA_API_KEY=... TAVILY_API_KEY=...   # any subset
```

**2. Write fresh tasks first.** Rerunning our Dec 16 tasks today mostly measures what an index has kept, not how fresh it is. Before you run any search, edit `tasks.json` so each task has an answer that changed in the last few days, and fix it in place:

- `query`: the question as a developer would type it
- `fresh_answer` and `source`: the new answer and where the publisher states it
- `match`: regex patterns that all must appear in a result's title, URL or text. Check them against older pages too, so an outdated page can't match.
- `window_minutes`: the date window for the second call
- `purpose` and `news`: the per-API options (TinySearch `purpose`; news category or topic when `news` is true)

`run.py` also records the live PyPI version for tasks T3, T4 and T8 (`PYPI` at the top of the file). If you change what those tasks ask about, edit or empty `PYPI`.

**3. Run and score**

```bash
python3 run.py data/my-run                 # each API's recommended options
python3 run.py data/my-run-bare --no-options   # query and date window only
python3 score.py data/my-run               # position of the first result with the fresh answer
python3 score.py data/my-run --chars 300   # same, using only the first 300 characters of text per result
```

Each call is saved as `data/my-run/raw/<task>_<api>_<variant>.json` and keys are never written. Check every match by hand before you publish, as we did; a regex can match an older page.

**4. Share it.** If your numbers differ from ours, or you find a scoring mistake, please open an issue on the GitHub repo with your `data/` folder. We'd rather know.

To recompute our published numbers without any keys, use `reproduce.ipynb`, `python3 score.py data/2026-12-16-fair` or `python3 score.py data/2026-12-16-first`.

## Files

- `tasks.json`: queries, purposes, date windows, fresh answers, sources, match patterns
- `run.py`, `score.py`
- `reproduce.ipynb`: recomputes every table from the stored responses, no keys needed
- `data/2026-12-16-fair/`: the 08:06 run (one JSON per call, PyPI truth)
- `data/2026-12-16-first/`: the 07:41 run

## How to cite

Quote it as a spot check with its scope, for example: "found the fresh answer in the top 10 on 8 of 8 tasks, same as Exa, Tavily 6/8; 8 tasks, Dec 16".

```bibtex
@misc{search_freshness_check_2026,
  title        = {Search freshness check: Exa, TinySearch and Tavily on 8 recently changed developer questions},
  author       = {Zhai, Keith},
  year         = {2026},
  month        = dec,
  note         = {Spot check, 8 tasks, run Dec 16, 2026. Run by TinyFish, which makes TinySearch.},
  howpublished = {\url{https://huggingface.co/datasets/keithzhai/search-freshness-check}}
}
```

## License

MIT
