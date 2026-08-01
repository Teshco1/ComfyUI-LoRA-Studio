from dataclasses import dataclass, field
from typing import Any


@dataclass
class LoRAAsset:
    name: str
    filename: str
    path: str

    sha256: str = ""

    favorite: bool = False
    rating: int = 0

    preview: str | None = None
    notes: str = ""

    trigger_words: list[str] = field(default_factory=list)

    keywords: dict = field(default_factory=lambda: {
        "metadata": [],
        "civitai": [],
        "user": []
    })

    metadata: dict[str, Any] = field(default_factory=dict)

    source: str = "unknown"

    @classmethod
    def from_dict(cls, data: dict):

        allowed = {
            "name",
            "filename",
            "path",
            "sha256",
            "favorite",
            "rating",
            "preview",
            "notes",
            "trigger_words",
            "keywords",
            "metadata",
            "source",
        }

        clean = {
            k: v
            for k, v in data.items()
            if k in allowed
        }

        return cls(**clean)

    def to_dict(self):

        return {
            "filename": self.filename,
            "path": self.path,
            "sha256": self.sha256,
            "favorite": self.favorite,
            "rating": self.rating,
            "preview": self.preview,
            "notes": self.notes,
            "trigger_words": self.trigger_words,
            "keywords": self.keywords,
            "metadata": self.metadata,
            "source": self.source,
        }