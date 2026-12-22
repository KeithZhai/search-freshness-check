---
title: "Do web search APIs return answers that changed this week? A reproducible spot check of Exa, TinySearch and Tavily"
author: "Keith Zhai, TinyFish"
date: "December 22, 2026 (version 1). Data collected December 16, 2026."
---

## Abstract

AI agents use web search APIs to answer questions whose answers change often: the latest release of a package, a recent incident, a price change. We checked whether three web search APIs (Exa, TinySearch and Tavily) return the current answer to 8 developer questions whose answer had changed 1 to 15 days earlier. The tasks and their answers were fixed before any search was run. Each API was called twice per task with 10 results: once with the query only, and once with a date window. Each API also got the options its own documentation recommends. Exa and TinySearch had the fresh answer in their top 10 on 8 of 8 tasks (with or without the date window), and Tavily on 6 of 8. Exa ranked the fresh answer highest, at position 1 on all 8 tasks with a date window. With 8 tasks this is a spot check, not a benchmark. We release the queries, answer key, every raw response, the scoring script and a notebook that recomputes all tables without API keys.

**Conflict of interest.** The author works at TinyFish, which makes TinySearch, one of the APIs tested. Because of that, the task set was fixed in advance and all data is released so the results can be checked and rerun independently.

## 1. Question

Many search evaluations score relevance on static question sets. An agent that answers "what is the latest version of X" depends on something different: whether the index has picked up a change that happened days ago, and whether the new page outranks the old ones. We ask one narrow question. For a recently changed fact, is a result that states the new fact in the API's top 10, and at what position?

## 2. Method

**Tasks.** There are 8 questions, written and frozen on December 14, 2026, before any search was run (`tasks.json`). Each has one fresh answer confirmed from its publisher: release registries, a status page, vendor documentation, or arXiv. Package versions were checked again against the PyPI JSON API at run time.

| Task | Fresh answer (date it became true) |
|---|---|
| T1 | Node.js security release 22.24.0, 24.24.0, 26.15.0 (Dec 9) |
| T2 | GitHub "Incident with Webhooks" (Dec 13) |
| T3 | langchain 1.7.0 on PyPI (Dec 15) |
| T4 | vllm 0.35.0 on PyPI (Dec 8) |
| T5 | Gemini 4 Carbon API price change (Dec 1) |
| T6 | gpt-5 shut down in the OpenAI API (Dec 11) |
| T7 | arXiv 2612.16984 (Dec 10) |
| T8 | fastapi 0.168.1 on PyPI (Dec 14) |

**Calls.** Each task was sent to each API twice, requesting 10 results.

- *Plain:* the query plus the options below.
- *Date window:* the same, plus TinySearch `recency_minutes`, Exa `startPublishedDate` or Tavily `start_date`. Tavily's filter takes whole days only.
- Windows were 1 day for T3 and T8, 14 days for T5, and 7 days for the rest.

**Options.** These were fixed in `tasks.json` before the run, following each API's documentation. Nothing else was tuned.

- TinySearch: `purpose` (one sentence per task), and `domain_type=news` on the two news tasks (T2, T6).
- Exa: highlights on every call, and `category=news` on T2 and T6.
- Tavily: `topic=news` on T2 and T6.

**Timing.** For each task, all three APIs were called from one machine within seconds of each other, on December 16, 2026 at 08:06 UTC. That was 16 calls per API, all HTTP 200, with no reruns and no results left out.

**Scoring.** A result counts when every pattern for its task appears in its title, URL or returned text (`score.py`). Every match was also checked by hand. The patterns exclude three false matches found that way: an older webhooks incident, `langchain-core` 1.7.0 from October, and a different GitHub incident.

## 3. Results

| Fresh answer found | Exa | TinySearch | Tavily |
|---|---|---|---|
| **In the top 10, plain or date window** | **8 of 8** | **8 of 8** | **6 of 8** |
| In the top 10, plain | 8 of 8 | 7 of 8 | 5 of 8 |
| In the top 10, date window | 8 of 8 | 7 of 8 | 4 of 8 |
| In the top 3, date window | 8 of 8 | 5 of 8 | 4 of 8 |
| At #1, date window | 8 of 8 | 3 of 8 | 4 of 8 |
| At #1, plain | 7 of 8 | 2 of 8 | 4 of 8 |

The table below gives the position of the first result that states the fresh answer. A dash means the answer was not in the top 10.

| Task | Exa plain | Exa window | TinySearch plain | TinySearch window | Tavily plain | Tavily window |
|---|---|---|---|---|---|---|
| T1 | 1 | 1 | 3 | 1 | - | 1 |
| T2 | 1 | 1 | - | 5 | 2 | - |
| T3 | 1 | 1 | 7 | 6 | - | - |
| T4 | 1 | 1 | 3 | 1 | 1 | 1 |
| T5 | 3 | 1 | 1 | 2 | 1 | 1 |
| T6 | 1 | 1 | 2 | 2 | 1 | - |
| T7 | 1 | 1 | 1 | 1 | 1 | 1 |
| T8 | 1 | 1 | 4 | - | - | - |

**Recall.** Exa and TinySearch found every fresh answer in their top 10. TinySearch found 7 of 8 with each variant on its own, and its two misses were different tasks, so together the variants found all 8. Tavily missed the two newest package releases, LangChain 1.7.0 (about 32 hours old at run time) and FastAPI 0.168.1 (about 38 hours old), with both variants.

**Ranking.** Exa ranked the fresh answer higher than the other two APIs.

**Robustness.**

- *Text length.* The APIs return different amounts of text per result. When scoring used only the title, the URL and the first 300 characters of text, four numbers changed, all for Exa or Tavily. The top-10 counts in the first row of the summary table were unchanged.
- *Earlier run.* A run at 07:41 to 07:44 UTC used only the query and the date window, with no other options. It gave the same top-10 counts: Exa 8 of 8, TinySearch 8 of 8, Tavily 6 of 8.

## 4. Limitations

- Eight tasks is a small sample. Differences of one or two tasks are within noise.
- The run used one location and one time of day.
- The date filters differ in granularity: Tavily accepts whole days only.
- The newest answer was about 32 hours old, so freshness within hours was not tested.
- Indexes change daily. Rerunning these tasks later measures what an index has kept, not how fresh it is. To repeat the check, write new tasks first.
- The scoring is pattern matching checked by hand, not a judgement of answer quality.

## 5. Data and code availability

- Code, tasks and raw responses: https://github.com/KeithZhai/search-freshness-check (MIT)
- Dataset, one row per API call: https://huggingface.co/datasets/keithzhai/search-freshness-check
- Keyless recomputation of every table: `reproduce.ipynb` in the repository
- To rerun with your own keys, see the repository README. Results that differ from ours are welcome as issues.

**Suggested citation:** Zhai, K. (2026). *Do web search APIs return answers that changed this week? A reproducible spot check of Exa, TinySearch and Tavily.* Spot check, 8 tasks, data collected December 16, 2026. https://github.com/KeithZhai/search-freshness-check
