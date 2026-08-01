from typing import List

from ..models import LoRAAsset


class SearchEngine:
    """
    Simple asset search engine.

    Searches in:
        - name
        - notes
        - trigger words
        - metadata keywords
        - civitai keywords
        - user keywords
    """

    def __init__(self, database):
        self.db = database

    def search(self, query: str) -> List[LoRAAsset]:

        query = query.strip().lower()

        if not query:
            return []

        results = []

        for name in self.db.list():

            asset = self.db.get(name)

            if asset is None:
                continue

            score = 0

            # ----------------------------
            # Name
            # ----------------------------

            if query in asset.name.lower():
                score += 100

            # ----------------------------
            # Notes
            # ----------------------------

            if asset.notes:

                if query in asset.notes.lower():
                    score += 40

            # ----------------------------
            # Trigger Words
            # ----------------------------

            for trigger in asset.trigger_words:

                if query in trigger.lower():
                    score += 50

            # ----------------------------
            # Keywords
            # ----------------------------

            for group in asset.keywords.values():

                for keyword in group:

                    if query in keyword.lower():
                        score += 20

            if score > 0:
                results.append((score, asset))

        results.sort(
            key=lambda item: (
                -item[0],
                item[1].name.lower()
            )
        )

        return [asset for score, asset in results]
