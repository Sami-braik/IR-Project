"""Temporal expression service: give it text, get dates back.

    from app.services.temporal_service import TemporalService

    svc = TemporalService()                       # no setup, model loads on first use
    svc.extract("Exports fell last month, the ministry said on Feb 26.", "1987-03-10")
    # -> [TemporalExpression(text="last month", value="1987-02", ...),
    #     TemporalExpression(text="Feb 26", value="1987-02-26", ...)]

    python -m app.services.temporal_service "Prices rose in Q3" --date 1987-04-01
"""
import argparse
import json
import logging
from typing import Iterable, Optional

import spacy
from spacy.language import Language

from app.schemas.article import Article
from app.schemas.temporal import TemporalArticle, TemporalExpression
from app.services import temporal_extraction as te

logger = logging.getLogger(__name__)


class TemporalService:
    def __init__(self, nlp: Optional[Language] = None, batch_size: int = 32):
        self._nlp = nlp
        self.batch_size = batch_size

    @property
    def nlp(self) -> Language:
        if self._nlp is None:
            self._nlp = spacy.load("en_core_web_sm", disable=["parser", "lemmatizer"])
        return self._nlp

    # ------------------------------------------------------------------ core
    def _spans(self, texts: list[str]):
        texts = [t or "" for t in texts]
        docs = self.nlp.pipe((te.normalize_caps(t) for t in texts), batch_size=self.batch_size)
        for text, doc in zip(texts, docs):
            sp = te.as_dicts(text, te.resolve_overlaps(list(te.spacy_spans(doc))))
            rx = te.as_dicts(text, te.resolve_overlaps(list(te.regex_spans(text))))
            yield sp, rx

    @staticmethod
    def _merge(candidates: list[dict]) -> list[TemporalExpression]:
        """Overlaps in the same field collapse to one: resolved > unresolved, longest, earlier pattern."""
        ranked = sorted(candidates, key=lambda d: (d["value"] is None, -(d["end"] - d["start"]),
                                                   te.PRIORITY.get(d["source"], -1)))
        kept: list[dict] = []
        for d in ranked:
            if not any(k["field"] == d["field"] and d["start"] < k["end"] and k["start"] < d["end"] for k in kept):
                kept.append(d)
        kept.sort(key=lambda d: (d["field"] != "title", d["start"]))
        return [TemporalExpression(**d) for d in kept]

    def _analyze(self, docs: list[tuple[str, str, Optional[str]]]) -> list[list[TemporalExpression]]:
        """docs = [(title, body, reference_date)] -> merged expressions per doc, one batched NLP pass."""
        flat = [t for title, body, _ in docs for t in (title, body)]
        spans = self._spans(flat)
        out = []
        for title, body, ref in docs:
            candidates = []
            for field, text in (("title", title), ("body", body)):
                for found in next(spans):
                    for d in te.add_values(found, text or "", ref):
                        d["field"] = field
                        candidates.append(d)
            out.append(self._merge(candidates))
        return out

    # ------------------------------------------------------------------ public API
    def extract(self, text: str, reference_date: Optional[str] = None) -> list[TemporalExpression]:
        """Plain text in, normalized temporal expressions out. reference_date: 'YYYY-MM-DD' (for 'last week' etc.)."""
        return self._analyze([("", text, (reference_date or "")[:10] or None)])[0]

    def resolve(self, article: Article) -> TemporalArticle:
        return self.resolve_many([article])[0]

    def resolve_many(self, articles: Iterable[Article]) -> list[TemporalArticle]:
        articles = list(articles)
        refs = [str(getattr(a, "date", "") or "")[:10] or None for a in articles]  # adjust if your field differs
        docs = [(getattr(a, "title", "") or "", getattr(a, "content", "") or "", r) for a, r in zip(articles, refs)]
        results = self._analyze(docs)
        out = []
        for a, ref, (title, body, _), exprs in zip(articles, refs, docs, results):
            status = "no_text" if not (title or body) else "date_found" if exprs else "no_date_found"
            out.append(TemporalArticle(**a.model_dump(), reference_date=ref,
                                       temporal_status=status, temporal_expressions=exprs))
        return out


def main():
    p = argparse.ArgumentParser(description="Extract temporal expressions from text.")
    p.add_argument("text")
    p.add_argument("--date", help="reference date, YYYY-MM-DD")
    args = p.parse_args()
    for e in TemporalService().extract(args.text, args.date):
        print(json.dumps({"text": e.text, "value": e.value}))


if __name__ == "__main__":
    main()