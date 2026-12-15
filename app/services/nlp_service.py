import logging
from collections import Counter
import spacy

logger = logging.getLogger(__name__)


class NLPService:
    def __init__(self, model_name: str):
        try:
            self.nlp = spacy.load(model_name)
        except OSError as exc:
            raise RuntimeError(
                f"spaCy model {model_name!r} is not installed. "
                f"Run: python -m spacy download {model_name}"
            ) from exc

    def extract_geographical_mentions(self, text: str) -> list[str]:
        if not text.strip():
            return []

        doc = self.nlp(text)
        return [
            entity.text.strip()
            for entity in doc.ents
            if entity.label_ in {"GPE", "LOC"}
            and entity.text.strip()
        ]

    def most_frequent_mentions(self, text: str) -> list[tuple[str, int]]:
        mentions = self.extract_geographical_mentions(text)
        counts = Counter(mention.casefold() for mention in mentions)
        display_names = {}
        for mention in mentions:
            display_names.setdefault(mention.casefold(), mention)
        return [
            (display_names[name], count)
            for name, count in counts.most_common()
        ]
