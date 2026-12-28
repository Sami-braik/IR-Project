## 3. Discussion: where D wins or loses against A

Overall, D is best on every metric: P@10 0.433 vs 0.347 for A, MAP 0.415 vs 0.245, nDCG@10 0.461 vs 0.343.
Variant B (BM25 + semantic) gives most of the gain over A (nDCG@10 0.460).
Variant C (BM25 + recency + localization) gives a small gain over A (0.368 vs 0.343).
Adding all four signals in D improves MAP over B (0.415 vs 0.382) and keeps nDCG@10 nearly equal (0.461 vs 0.460).

D wins against A on 10 of 15 queries: Q1, Q3, Q4, Q5, Q7, Q11, Q12, Q13, Q14 and Q15.
- Q1 (cocoa harvest, February 1987, Brazil): A = 0.00, D = 0.50. BM25 alone puts no relevant cocoa article in the top 10. The semantic signal and the date signal bring "BAHIA COCOA REVIEW" (26 Feb 1987, grade 2) to rank 3.
- Q3 (interest rates, Tokyo): A = 0.08, D = 0.37. "Tokyo" is geocoded correctly; the spatial signal and semantic signal raise Japan rate articles.
- Q5 (15 June 1987, London, no text): A and B return no results (0.00). C and D use only time and place and get 0.39. This shows that time and place signals can answer a query with no topic words.
- Q4, Q11 and Q14: D uses the date range and place to lift articles in the right period/city. For example, Q14 MAP is 0.54 for D vs 0.23 for A.
- Q12 (airline merger, 1987, USA): A = 0.55, D = 0.91. Semantic matching finds "merger" and "airline" articles that BM25 ranks lower.

D loses against A on three queries: Q2, Q6 and Q9 (D-A nDCG@10: -0.12, -0.16, -0.03). D ties A on Q8 and Q10, where both fail.
- Q2 (oil prices OPEC, last week of March 1987, Persian Gulf): A = 0.63, D = 0.51. "Persian Gulf" is not geocoded (geopoint = null), so only the temporal signal is added. The narrow date window moves a 7 April "GULF EDIBLE OIL PRICES" article (grade 0) above relevant 17 March OPEC articles (grade 2). The temporal signal helps when lexical matches are weak, but hurts when strong lexical matches fall just outside the requested week.
- Q6 (coffee exports, March 1987, Brazil): A = 0.81, D = 0.65 (B = 0.79, C = 0.46). "Brazil" is geocoded to Brazil, Indiana (USA), not to the country Brazil. The spatial signal then promotes US articles and demotes Brazilian coffee articles. The drop in C shows that localization is the cause.
- Q9 (stock market, New York): A = 0.39, D = 0.36 (B = 0.58). "New York" is geocoded to New York, UK (53.08, -0.14). The spatial signal gives high scores to UK articles, so the semantic gain is lost.

The main lesson: the place signal has a large effect because its score is in [0, 1] and is easy to saturate. One wrong geocoded point can override a good lexical/semantic score. The temporal signal is a soft Gaussian (sigma = 7 days), so it also scores near-month articles high. It cannot enforce an exact month.

## 4. Error analysis: three failed queries

**Q10: (dollar exchange rate, February 1987, West Germany)** — P@10 = 0, MAP = 0, nDCG@10 = 0 for all variants.
- The parser extracts the date correctly (`1987-02`), but returns `geopoint = null` for "West Germany". The spatial signal is off in every variant.
- Every article in D's top 10 is dated March, April or October 1987. None is from February 1987, so the judge gives grade 0 to all 36 pooled articles.
- The lexical query treats "West Germany" and "dollar exchange rate" as OR terms. It returns March/October stories about West Germany (debt, aid, Louvre accord) and March dollar/rate stories. The temporal weight (0.15) is too small to move a true February article to the top. The February matches in Elasticsearch are loose OR matches (e.g. "TOKYO GRAIN EXCHANGE...") and are not about the dollar or West Germany.
- Fix direction: geocode country names (not only cities) and treat the query date range as a hard filter (or give it a larger weight) when the query names an explicit month.

**Q8: (wheat prices, May 1987, no place)** — D P@10 = 0.20, MAP = 0.09, nDCG@10 = 0.14.
- The collection has no article that matches "wheat prices" (or even "wheat") in May 1987. This is a data gap for this query.
- D's top 10 articles are from April, March, June and October 1987. Ten of the 21 unique top-10 articles are from April 1987. They get high temporal scores because the Gaussian decay is wide (sigma = 7 days), but the judge gives them grade 0 because they are not from May.
- C (BM25 + time + place) has nDCG@10 0.07, lower than A (0.14); D (0.14) is lower than B (0.22). The temporal signal pulls near-month but wrong-month documents up and pushes good lexical matches down.
- The LLM judge is also noisy here: one October 1987 wheat article got grade 1, while April 1987 wheat price articles got grade 0.
- Fix direction: use time as a filter when an exact month is specified, and use a smaller sigma for month-level queries.

**Q15: (bank lending rates, May 1987, West Germany)** — D P@10 = 0.10, MAP = 0.08, nDCG@10 = 0.20; C = 0.00.
- Elasticsearch finds no May 1987 article for "bank lending rates" or "bank lending rates West Germany". The correct month does not exist for this topic in the collection.
- "West Germany" is not geocoded (`geopoint = null`), so the localization signal is absent.
- BM25 matches the words "West Germany" and "rate" in unrelated stories (debt rescheduling, aid to Bolivia, Ericsson order). D's top 10 contains articles from March, April, June and October; only 3 of 37 pooled articles get grade 1.
- Without a correct place point and with no May documents, the time and place signals cannot repair the ranking. B (semantic) keeps a small advantage (0.30 vs 0.20 for D).
- Fix direction: resolve country names to country centroids or country codes, and filter by date before the weighted combination.

## Limitations

- The relevance judge is one local 3B model (`qwen2.5:3b`). Its grades are not checked by a human.
- The temporal annotation of the 50 random articles is made by a hosted big LLM (the Freebuff assistant), not by the local model. The service output is compared with it in `temporal_comparison.md`. This annotation is not checked by a human either.
- The relevance scale is strict: an article gets 2 only when text, time and place all match. A wrong month therefore gives grade 0 even when the topic is right.
- The candidate pool for MAP is the judged top-20 of the four variants, not the whole collection.
