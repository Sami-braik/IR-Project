"""Task 6 evaluation: extraction quality (geo + temporal) and retrieval quality (A-D variants).

Run from the project root:
    uv run python -m app.elasticsearch.evaluation.evaluate

Outputs (in this folder): report.md, results.json, llm_judgments.json, llm_temporal_big.json,
temporal_comparison.md
The relevance judge is a local Ollama model (qwen2.5:3b by default; set JUDGE_MODEL to change it).
The temporal annotator is a hosted big model (set LLM_API_KEY, LLM_BASE_URL, LLM_MODEL).
"""
import json
import math
import os
import random
import re
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from pathlib import Path

import requests

from app.elasticsearch.query.lexical_relevance import client as es
from app.elasticsearch.query.query_parser import query_parser
from app.elasticsearch.query.ranking import combine, score_candidates, to_points
from app.services.centroid_service import normalize_country_name

BASE = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
PROCESSED = BASE / "output" / "processed_articles.jsonl"
PARSED = BASE / "data" / "reuters_parsed.jsonl"
GEOJSON = BASE / "data" / "geojson" / "ne_110m_admin_0_countries.geojson"
GEONAMES = BASE / "data" / "geonames" / "geonames.db"
INDEX = "reuters_v1"
OLLAMA = os.environ.get("OLLAMA_URL", "http://localhost:11434")
MODEL = os.environ.get("JUDGE_MODEL", "qwen2.5:3b")
BIG_KEY = os.environ.get("LLM_API_KEY", "")
BIG_URL = os.environ.get("LLM_BASE_URL", "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions")
BIG_MODEL = os.environ.get("LLM_MODEL", "gemini-2.5-pro")
GEO_N, TEMP_N, SEED, WORKERS = 600, 50, 42, 8
EX = ThreadPoolExecutor(WORKERS)


# ------------------------------------------------------------------ LLM judge
def llm(prompt, num=6, schema=None):
    body = {"model": MODEL, "prompt": prompt, "stream": False,
            "options": {"temperature": 0, "num_predict": num}}
    if schema:
        body["format"] = schema
    return requests.post(f"{OLLAMA}/api/generate", json=body, timeout=600).json().get("response", "")


def llm_many(prompts, num=6, schema=None):
    return list(EX.map(lambda p: llm(p, num, schema), prompts))


# ------------------------------------------------------------------ country mapping
EXTRA = {  # Reuters tags missing from the 110m geojson, mapped to ISO-2
    "antigua": "AG", "aruba": "AW", "bahrain": "BH", "barbados": "BB", "bermuda": "BM",
    "burma": "MM", "cayman-islands": "KY", "czechoslovakia": "CZ", "guam": "GU",
    "hong-kong": "HK", "kampuchea": "KH", "liechtenstein": "LI", "malta": "MT",
    "mauritius": "MU", "singapore": "SG", "swaziland": "SZ", "trinidad-tobago": "TT",
    "uae": "AE", "us-virgin-islands": "VI", "yemen-arab-republic": "YE",
    "yemen-demo-republic": "YE", "yugoslavia": "RS", "zaire": "CD",
}
EXPAND = {  # historical Reuters tags span several modern ISO-2 countries
    "ussr": {"RU", "UA", "BY", "KZ", "UZ", "GE", "AZ", "AM", "KG", "TJ", "TM", "MD",
             "LT", "LV", "EE"},
    "czechoslovakia": {"CZ", "SK"},
    "yugoslavia": {"RS", "HR", "SI", "BA", "MK", "ME", "XK"},
}


def load_jsonl(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f]


def tag_countries():
    """Reuters <PLACES> tag -> set of modern ISO-2 country codes."""
    names = {}
    for feature in json.load(open(GEOJSON, encoding="utf-8"))["features"]:
        p = feature["properties"]
        iso = p.get("ISO_A2_EH") or p.get("ISO_A2")
        for key in ("ADMIN", "NAME_EN", "NAME"):
            if p.get(key) and iso and iso != "-99":
                names.setdefault(normalize_country_name(str(p[key])), iso)
    tags = sorted({t for r in load_jsonl(PARSED) for t in r.get("places") or []})
    out = {}
    for tag in tags:
        iso = names.get(normalize_country_name(tag)) or EXTRA.get(tag)
        out[tag] = EXPAND.get(tag, {iso} if iso else set())
    return out


CON = sqlite3.connect(GEONAMES, check_same_thread=False)


@lru_cache(maxsize=None)
def ref_country(name, lat, lon):
    """Country (ISO-2) of a georeference: nearest GeoNames P row with this name."""
    sql = ("SELECT country_code, latitude, longitude FROM locations "
           "WHERE {} = ? COLLATE NOCASE AND feature_class = 'P' AND country_code IS NOT NULL")
    rows = CON.execute(sql.format("name"), (name,)).fetchall()
    if not rows:
        rows = CON.execute(sql.format("asciiname"), (name,)).fetchall()
    if not rows:
        return None
    return min(rows, key=lambda r: (r[1] - lat) ** 2 + (r[2] - lon) ** 2)[0]


# ------------------------------------------------------------------ extraction: georeferences
def eval_geo(rows):
    tags = tag_countries()
    sample = random.Random(SEED).sample([r for r in rows if r.get("places")], GEO_N)
    tp = n_pred = n_gold = covered = 0
    macro = []
    for r in sample:
        gold_set = set().union(*(tags.get(t, set()) for t in r["places"]))
        pred_set = set()
        for ref in r.get("georeferences") or []:
            pt = ref["location"]
            code = ref_country(ref["text"], round(pt["lat"], 3), round(pt["lon"], 3))
            if code:
                pred_set.add(code)
        hit = len(gold_set & pred_set)
        tp += hit; n_pred += len(pred_set); n_gold += len(gold_set)
        covered += bool(pred_set)
        p = hit / len(pred_set) if pred_set else 0.0
        rc = hit / len(gold_set) if gold_set else 0.0
        macro.append(2 * p * rc / (p + rc) if p + rc else 0.0)
    P = tp / n_pred if n_pred else 0.0
    R = tp / n_gold if n_gold else 0.0
    return {"n_articles": len(sample), "seed": SEED, "countries_predicted": n_pred,
            "countries_gold": n_gold, "true_positives": tp, "precision": P, "recall": R,
            "f1": 2 * P * R / (P + R) if P + R else 0.0,
            "macro_f1": sum(macro) / len(macro), "articles_with_prediction": covered}


# ------------------------------------------------------------------ extraction: temporal (LLM annotator)
TEMP_SCHEMA = {
    "type": "object",
    "properties": {"expressions": {"type": "array", "items": {
        "type": "object",
        "properties": {"text": {"type": "string"},
                       "value": {"anyOf": [{"type": "string"},
                                           {"type": "array", "items": {"type": "string"}}]}},
        "required": ["text", "value"]}}},
    "required": ["expressions"],
}


def temporal_prompt(title, body, date):
    return f"""Extract the time expressions from this Reuters article. Normalize each with the article date as reference.
Example: article date 1987-02-26, text "Arrivals for the week ended February 22 were higher." ->
{{"expressions":[{{"text":"the week ended February 22","value":["1987-02-16","1987-02-22"]}}]}}
Use YYYY-MM-DD for a day, YYYY-MM for a month, YYYY for a year, [start, end] for a range.
Article date: {date}
Title: {title[:200]}
Article: {body[:2500]}
Return JSON only."""


def norm_value(v):
    """Normalize a temporal value for comparison: [d] -> d, drop a time suffix, range -> tuple."""
    def one(x):
        s = str(x)
        return s[:10] if re.fullmatch(r"\d{4}-\d{2}-\d{2}T.*", s) else s
    if isinstance(v, list):
        vals = [one(x) for x in v]
        return vals[0] if len(vals) == 1 else tuple(vals)
    return one(v) if v is not None else None


def overlap(a, b):
    a, b = (a or "").strip().lower(), (b or "").strip().lower()
    return len(a) >= 3 and len(b) >= 3 and (a in b or b in a)


def big_llm(prompt, schema):
    """Call a hosted OpenAI-compatible chat model (big LLM, not local)."""
    headers = {"Authorization": f"Bearer {BIG_KEY}"}
    body = {"model": BIG_MODEL, "temperature": 0,
            "messages": [{"role": "user", "content": prompt}]}
    fmt = {"type": "json_schema", "json_schema": {"name": "temporal", "schema": schema}}
    r = requests.post(BIG_URL, headers=headers, json={**body, "response_format": fmt}, timeout=600)
    if r.status_code >= 400:  # some providers do not accept json_schema
        r = requests.post(BIG_URL, headers=headers, json=body, timeout=600)
    r.raise_for_status()
    return r.json()["choices"][0]["message"]["content"]


def parse_expressions(raw):
    m = re.search(r"\{.*\}", raw or "", re.S)
    try:
        items = json.loads(m.group(0)).get("expressions", []) if m else []
    except (ValueError, AttributeError):
        items = []
    return [i for i in items if isinstance(i, dict) and "text" in i]


def eval_temporal(rows):
    cache_file = OUT / "llm_temporal_big.json"
    cache = json.loads(cache_file.read_text(encoding="utf-8")) if cache_file.exists() else {}
    sample = random.Random(SEED + 1).sample(rows, TEMP_N)
    todo = [r for r in sample if str(r["article_id"]) not in cache]
    if todo and not BIG_KEY:
        raise SystemExit("Set LLM_API_KEY (and LLM_BASE_URL / LLM_MODEL if needed) to annotate with a hosted LLM.")
    prompts = [temporal_prompt(r.get("title", ""), r.get("content", ""),
                               str(r.get("reference_date") or r.get("date", ""))[:10]) for r in todo]
    for r, raw in zip(todo, EX.map(lambda p: big_llm(p, TEMP_SCHEMA), prompts)):
        cache[str(r["article_id"])] = parse_expressions(raw)
    if todo:
        cache_file.write_text(json.dumps(cache, indent=1), encoding="utf-8")

    gold_total = found = correct = ex_resolved = matched_ex = 0
    per_article = []
    for r in sample:
        golds = cache[str(r["article_id"])]
        ex = r.get("temporal_expressions") or []
        resolved = [e for e in ex if e.get("value") is not None]
        ex_resolved += len(resolved)
        used = set()
        g_found = g_correct = 0
        cmp_rows = []
        for g in golds:
            gv, gt = norm_value(g.get("value")), str(g.get("text", ""))
            hits = [i for i, e in enumerate(ex) if overlap(gt, e.get("text", ""))]
            ok = [i for i in hits if norm_value(ex[i].get("value")) == gv]
            if hits:
                g_found += 1
            if ok:
                g_correct += 1
                used.update(ok)
            cmp_rows.append({"llm_text": gt, "llm_value": g.get("value"),
                             "service": [{"text": ex[i].get("text"), "value": ex[i].get("value")}
                                         for i in hits],
                             "found": bool(hits), "value_ok": bool(ok)})
        gold_total += len(golds); found += g_found; correct += g_correct
        matched_ex += len(used)
        per_article.append({"id": str(r["article_id"]),
                            "date": str(r.get("reference_date") or r.get("date", ""))[:10],
                            "title": r.get("title", ""), "llm": cmp_rows,
                            "service": [{"text": e.get("text"), "value": e.get("value"),
                                         "field": e.get("field"), "source": e.get("source")} for e in ex],
                            "gold": len(golds), "found": g_found, "correct": g_correct})
    P = matched_ex / ex_resolved if ex_resolved else 0.0
    R = correct / gold_total if gold_total else 0.0
    return {"n_articles": len(sample), "seed": SEED + 1, "annotator": BIG_MODEL,
            "gold_expressions": gold_total, "found": found, "normalised_correctly": correct,
            "extractor_resolved": ex_resolved, "matched_extractor": matched_ex,
            "precision": P, "recall": R, "f1": 2 * P * R / (P + R) if P + R else 0.0,
            "per_article": per_article}


def write_temporal(temp):
    L = ["# Temporal extraction: hosted LLM annotation vs service (TemporalService)", "",
         "## What the program did", "",
         f"1. Took a random sample of {temp['n_articles']} articles (seed {temp['seed']}) from `output/processed_articles.jsonl`.",
         f"2. Asked the hosted LLM `{temp['annotator']}` to list every time expression with its normalised value, using the article date as reference.",
         "3. Took the service output from the article field `temporal_expressions` (spaCy date entities + regex patterns, overlap removal, ISO normalisation).",
         "4. Matched each LLM expression to a service expression by text overlap (one text contains the other, length >= 3) and compared the normalised values.",
         "5. Precision = matching service expressions / service expressions with a value. Recall = correctly matched LLM expressions / all LLM expressions. F1 = harmonic mean.", "",
         "## Summary", "", "| Metric | Value |", "|---|---|",
         f"| LLM annotator | `{temp['annotator']}` |",
         f"| LLM expressions | {temp['gold_expressions']} |",
         f"| Found by service | {temp['found']} |",
         f"| Found with correct normalised value | {temp['normalised_correctly']} |",
         f"| Service expressions with a value | {temp['extractor_resolved']} |",
         f"| Precision | {temp['precision']:.3f} |",
         f"| Recall | {temp['recall']:.3f} |",
         f"| F1 | {temp['f1']:.3f} |", "",
         "## Per-article comparison", ""]
    for a in temp["per_article"]:
        L += [f"### {a['id']} — {a['date']} — {a['title']}", "",
              "| LLM expression | LLM value | Service text | Service value | Found | Value ok |",
              "|---|---|---|---|---|---|"]
        if not a["llm"]:
            L.append("| (none) | | | | | |")
        for c in a["llm"]:
            for s in c["service"] or [{}]:
                L.append(f"| {c['llm_text']} | {c['llm_value']} | {s.get('text', '')} | "
                         f"{s.get('value', '')} | {'yes' if c['found'] else 'no'} | "
                         f"{'yes' if c['value_ok'] else 'no'} |")
        all_ex = "; ".join(f"`{s['text']}` -> {s['value']} ({s['source']})" for s in a["service"])
        L += ["", f"All service expressions: {all_ex or 'none'}", ""]
    (OUT / "temporal_comparison.md").write_text("\n".join(L), encoding="utf-8")


# ------------------------------------------------------------------ retrieval: 15 (text, time, place) queries
QUERIES = [
    ("Q1", ("cocoa harvest", "February 1987", "Brazil")),
    ("Q2", ("oil prices OPEC", "last week of March 1987", "Persian Gulf")),
    ("Q3", ("interest rates", "", "Tokyo")),
    ("Q4", ("grain exports", "April 1987", "")),
    ("Q5", ("", "15 June 1987", "London")),
    ("Q6", ("coffee exports", "March 1987", "Brazil")),
    ("Q7", ("steel output", "", "Japan")),
    ("Q8", ("wheat prices", "May 1987", "")),
    ("Q9", ("stock market", "", "New York")),
    ("Q10", ("dollar exchange rate", "February 1987", "West Germany")),
    ("Q11", ("gold prices", "January 1987", "")),
    ("Q12", ("airline merger", "1987", "USA")),
    ("Q13", ("trade talks", "April 1987", "Japan")),
    ("Q14", ("cocoa prices", "March 1987", "London")),
    ("Q15", ("bank lending rates", "May 1987", "West Germany")),
]
WEIGHTS = {
    "A": {"lexical": 1.0},
    "B": {"lexical": 0.35, "semantic": 0.35},
    "C": {"lexical": 0.35, "temporal": 0.15, "spatial": 0.15},
    "D": {"lexical": 0.35, "semantic": 0.35, "temporal": 0.15, "spatial": 0.15},
}


def judge_prompt(text, time, place, doc):
    return f"""Rate this news article relevance to the query.
Query: text: {text or 'any'}; time: {time or 'any'}; place: {place or 'any'}
Article title: {doc.get('title', '')}
Article date: {str(doc.get('date', ''))[:10]}
Article text: {doc.get('content', '')[:600]}
Is it 0 (not relevant), 1 (partly relevant) or 2 (fully relevant)? Answer:"""


def judge_one(args):
    key, prompt = args
    for _ in range(2):
        m = re.match(r"\s*([012])", llm(prompt, num=6))
        if m:
            return key, int(m.group(1))
    return key, 0


def metrics(ranked, grades, judged):
    rel = lambda i: grades.get(i, 0) >= 1
    p10 = sum(rel(i) for i in ranked[:10]) / 10
    total_rel = sum(rel(i) for i in judged)
    hits = 0; ap = 0.0
    for k, i in enumerate(ranked[:20], 1):
        if rel(i):
            hits += 1
            ap += hits / k
    ap = ap / total_rel if total_rel else 0.0
    dcg = sum((2 ** grades.get(i, 0) - 1) / math.log2(k + 1) for k, i in enumerate(ranked[:10], 1))
    ideal = sorted((grades.get(i, 0) for i in judged), reverse=True)[:10]
    idcg = sum((2 ** g - 1) / math.log2(k + 1) for k, g in enumerate(ideal, 1))
    return {"P@10": p10, "MAP": ap, "nDCG@10": dcg / idcg if idcg else 0.0}


def eval_retrieval():
    cache_file = OUT / "llm_judgments.json"
    grades_cache = json.loads(cache_file.read_text(encoding="utf-8")) if cache_file.exists() else {}
    per_query, all_rankings, all_grades, all_docs = {}, {}, {}, {}
    for qid, (text, time, place) in QUERIES:
        joined = " ".join(x for x in (text, time, place) if x)
        qtext, dates, gp = query_parser(joined)
        points = to_points(gp)
        signals, ids = score_candidates(qtext, dates, points)
        rankings = ({v: [i for i, _ in combine(signals, w, 20)] for v, w in WEIGHTS.items()}
                    if ids else {v: [] for v in WEIGHTS})
        pool = list(dict.fromkeys(i for r in rankings.values() for i in r))
        docs = {d["_id"]: d["_source"] for d in
                es.mget(index=INDEX, ids=pool, source_includes=["title", "content", "date", "places"])["docs"]
                if d.get("found")}
        todo = [(f"{qid}|{i}", judge_prompt(text, time, place, docs[i]))
                for i in pool if i in docs and f"{qid}|{i}" not in grades_cache]
        for key, grade in EX.map(judge_one, todo):
            grades_cache[key] = grade
        cache_file.write_text(json.dumps(grades_cache, indent=1), encoding="utf-8")
        grades = {i: grades_cache[f"{qid}|{i}"] for i in pool if f"{qid}|{i}" in grades_cache}
        all_rankings[qid] = rankings; all_grades[qid] = grades; all_docs[qid] = docs
        per_query[qid] = {
            "tuple": {"text": text, "time": time, "place": place},
            "parsed": {"text": qtext, "dates": dates,
                       "geopoint": gp.model_dump() if gp else None},
            "metrics": {v: metrics(rankings[v], grades, list(grades)) for v in WEIGHTS},
        }
    variants = {v: {m: sum(per_query[q]["metrics"][v][m] for q, _ in QUERIES) / len(QUERIES)
                    for m in ("P@10", "MAP", "nDCG@10")} for v in WEIGHTS}
    details = {}
    for qid, _ in QUERIES:
        details[qid] = {
            "D_top10": [{"id": i, "grade": all_grades[qid].get(i, 0),
                         "title": all_docs[qid][i].get("title", ""),
                         "date": str(all_docs[qid][i].get("date", ""))[:10],
                         "places": all_docs[qid][i].get("places", [])}
                        for i in all_rankings[qid]["D"][:10] if i in all_docs[qid]],
            "pool_grades": all_grades[qid],
            "rankings": all_rankings[qid],
        }
    return {"queries": dict(QUERIES), "per_query": per_query, "variants": variants,
            "details": details}


# ------------------------------------------------------------------ report
def write_report(res):
    geo, temp, ret = res["geo"], res["temporal"], res["retrieval"]
    L = ["# Task 6 Evaluation Report", "",
         "## 1. Extraction quality", "",
         f"### Georeferences mapped to countries (random sample of {geo['n_articles']} labelled articles)",
         "",
         "Prediction = set of countries of the extracted georeferences (GeoNames lookup). "
         "Gold = Reuters `<PLACES>` tags mapped to ISO-2 country sets. "
         "Historical tags (USSR, Czechoslovakia, Yugoslavia) expand to their modern countries.",
         "",
         "| Metric | Value |", "|---|---|",
         f"| Precision (micro) | {geo['precision']:.3f} |",
         f"| Recall (micro) | {geo['recall']:.3f} |",
         f"| F1 (micro) | {geo['f1']:.3f} |",
         f"| Macro F1 | {geo['macro_f1']:.3f} |",
         f"| Articles with at least one extracted country | {geo['articles_with_prediction']}/{geo['n_articles']} |",
         "",
         f"### Temporal expressions (random sample of {temp['n_articles']} articles, hosted LLM annotator `{temp['annotator']}`)",
         "",
         "Annotator = hosted LLM. Service = program `TemporalService` output. "
         "See `temporal_comparison.md` for the full comparison and the steps.", "",
         "| Metric | Value |", "|---|---|",
         f"| Gold temporal expressions | {temp['gold_expressions']} |",
         f"| Found by extractor (span overlap) | {temp['found']} |",
         f"| Found and normalised correctly | {temp['normalised_correctly']} |",
         f"| Extractor resolved expressions | {temp['extractor_resolved']} |",
         f"| Matched with gold | {temp['matched_extractor']} |",
         f"| Precision | {temp['precision']:.3f} |",
         f"| Recall | {temp['recall']:.3f} |",
         f"| F1 | {temp['f1']:.3f} |",
         "",
         "## 2. Retrieval quality", "",
         "15 queries as (text, time, place) tuples. Pool = top-20 of every variant; "
         "each pooled article judged 0/1/2 by the LLM judge. "
         "P@10 uses grade >= 1 as relevant; MAP uses the pooled top-20; nDCG@10 uses gain 2^grade - 1.",
         "",
         "| Variant | Signals | P@10 | MAP | nDCG@10 |", "|---|---|---|---|---|",
         ]
    signals_text = {"A": "BM25 only", "B": "BM25 + semantic",
                    "C": "BM25 + recency + localization", "D": "all four (final)"}
    for v in "ABCD":
        m = ret["variants"][v]
        L.append(f"| {v} | {signals_text[v]} | {m['P@10']:.3f} | {m['MAP']:.3f} | {m['nDCG@10']:.3f} |")
    L += ["", "| Query | (text, time, place) | A nDCG | B nDCG | C nDCG | D nDCG | D MAP |",
          "|---|---|---|---|---|---|---|"]
    for qid, tup in QUERIES:
        q = ret["per_query"][qid]
        L.append(f"| {qid} | `{tup}` | " + " | ".join(
            f"{q['metrics'][v]['nDCG@10']:.2f}" for v in "ABCD") + f" | {q['metrics']['D']['MAP']:.2f} |")
    failed = sorted(ret["per_query"], key=lambda q: (ret["per_query"][q]["metrics"]["D"]["nDCG@10"],
                                                     ret["per_query"][q]["metrics"]["D"]["MAP"]))[:3]
    L += ["", "### Lowest-scoring queries for D (top 10 for error analysis)", ""]
    for qid in failed:
        q = ret["per_query"][qid]
        L += [f"**{qid}** tuple={q['tuple']} parsed={q['parsed']} "
              f"D P@10={q['metrics']['D']['P@10']:.2f} MAP={q['metrics']['D']['MAP']:.2f} "
              f"nDCG@10={q['metrics']['D']['nDCG@10']:.2f}", "",
              "| # | grade | title | date | places |", "|---|---|---|---|---|"]
        for n, d in enumerate(ret["details"][qid]["D_top10"], 1):
            L.append(f"| {n} | {d['grade']} | {d['title'][:70]} | {d['date']} | {', '.join(d['places'])} |")
        L.append("")
    analysis = OUT / "analysis.md"
    if analysis.exists():
        L += ["", analysis.read_text(encoding="utf-8")]
    comp = OUT / "temporal_comparison.md"
    if comp.exists():
        L += ["", comp.read_text(encoding="utf-8")]
    (OUT / "report.md").write_text("\n".join(L) + "\n", encoding="utf-8")


def main():
    rows = load_jsonl(PROCESSED)
    print(f"Loaded {len(rows)} processed articles")
    print("Georeference evaluation ...")
    geo = eval_geo(rows)
    print("Temporal evaluation (hosted LLM annotation may take a minute) ...")
    temp = eval_temporal(rows)
    write_temporal(temp)
    print("Retrieval evaluation (LLM judging may take a few minutes) ...")
    ret = eval_retrieval()
    results = {"geo": geo, "temporal": temp, "retrieval": ret}
    (OUT / "results.json").write_text(json.dumps(results, indent=1, default=str), encoding="utf-8")
    write_report(results)
    print("Geo P/R/F1:", round(geo["precision"], 3), round(geo["recall"], 3), round(geo["f1"], 3))
    print("Temporal found/correct/gold:", temp["found"], temp["normalised_correctly"], temp["gold_expressions"])
    print("Temporal P/R/F1:", round(temp["precision"], 3), round(temp["recall"], 3), round(temp["f1"], 3))
    for v, m in ret["variants"].items():
        print(v, {k: round(x, 3) for k, x in m.items()})


if __name__ == "__main__":
    main()
