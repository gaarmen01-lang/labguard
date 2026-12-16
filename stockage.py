"""Stockage des documents ajoutés par l'admin.

- Sur Vercel : Vercel Blob privé (variable BLOB_READ_WRITE_TOKEN, ajoutée
  automatiquement quand un stockage Blob est relié au projet).
- En local : le dossier ./uploads (ignoré par Git).
- Sur Vercel sans Blob : aucun stockage (le disque de Vercel est en lecture seule
  et effacé à chaque redémarrage), l'ajout de documents est alors désactivé.

À côté des PDF, un fichier _index.json garde le texte déjà extrait de chaque PDF.
Au démarrage, le site lit ce seul fichier au lieu de relire tous les PDF, et il
vérifie les changements avec une simple lecture de ses métadonnées. Cela reste
largement dans les quotas gratuits de Vercel Blob (plan Hobby).
"""
from __future__ import annotations

import json
import os
from pathlib import Path

PREFIXE = "documents/"
INDEX = "_index.json"


def _etag(e: str | None) -> str | None:
    return e.strip().removeprefix("W/").strip('"') if e else e


class StockageLocal:
    nom = "dossier local"

    def __init__(self, dossier: Path):
        self.dossier = dossier

    def fichiers(self) -> list[dict]:
        if not self.dossier.is_dir():
            return []
        return [{"nom": f.name, "taille": f.stat().st_size, "date": f.stat().st_mtime}
                for f in sorted(self.dossier.glob("*.pdf"))]

    def version(self) -> str | None:
        f = self.dossier / INDEX
        return f"{f.stat().st_mtime_ns}:{f.stat().st_size}" if f.is_file() else None

    def lire_index(self) -> tuple[dict, str | None]:
        return json.loads((self.dossier / INDEX).read_text("utf-8")), self.version()

    def ecrire_index(self, contenu: dict) -> None:
        self.dossier.mkdir(parents=True, exist_ok=True)
        (self.dossier / INDEX).write_text(json.dumps(contenu, ensure_ascii=False), "utf-8")

    def lire(self, nom: str) -> bytes:
        return (self.dossier / nom).read_bytes()

    def ecrire(self, nom: str, data: bytes) -> None:
        self.dossier.mkdir(parents=True, exist_ok=True)
        (self.dossier / nom).write_bytes(data)

    def supprimer(self, nom: str) -> None:
        (self.dossier / nom).unlink(missing_ok=True)

    def ecrire_donnees(self, nom: str, data: bytes) -> None:
        """Fichier de travail (ex. cache des vecteurs), remplacé à chaque écriture."""
        self.ecrire(nom, data)


class StockageBlob:
    nom = "Vercel Blob (privé)"

    def __init__(self):
        from vercel.blob import sync as blob  # dépendance : vercel-blob
        from vercel.blob.errors import BlobNotFoundError
        self.blob, self.absent = blob, BlobNotFoundError

    def fichiers(self) -> list[dict]:
        # « list » compte comme opération avancée : appelé seulement après un ajout ou une suppression
        return [{"nom": e.pathname[len(PREFIXE):], "taille": e.size, "date": e.uploaded_at.timestamp()}
                for e in self.blob.query_blobs(prefix=PREFIXE) if e.pathname.lower().endswith(".pdf")]

    def version(self) -> str | None:
        try:
            return _etag(self.blob.head_blob(PREFIXE + INDEX).etag)
        except self.absent:
            return None

    def lire_index(self) -> tuple[dict, str | None]:
        r = self.blob.get_blob(PREFIXE + INDEX, access="private")
        return json.loads(r.body), _etag(r.metadata.etag)

    def ecrire_index(self, contenu: dict) -> None:
        self.blob.put_blob(PREFIXE + INDEX, json.dumps(contenu, ensure_ascii=False).encode(),
                           access="private", content_type="application/json",
                           allow_overwrite=True, cache_control_max_age=60)

    def lire(self, nom: str) -> bytes:
        return self.blob.get_blob(PREFIXE + nom, access="private").body

    def ecrire(self, nom: str, data: bytes) -> None:
        self.blob.put_blob(PREFIXE + nom, data, access="private",
                           content_type="application/pdf", allow_overwrite=False)

    def supprimer(self, nom: str) -> None:
        self.blob.delete_blob(PREFIXE + nom)

    def ecrire_donnees(self, nom: str, data: bytes) -> None:
        """Fichier de travail (ex. cache des vecteurs), remplacé à chaque écriture."""
        self.blob.put_blob(PREFIXE + nom, data, access="private", content_type="application/json",
                           allow_overwrite=True)


def ouvrir(racine: Path):
    """Choisit le stockage disponible, ou None s'il n'y en a pas."""
    if os.environ.get("BLOB_READ_WRITE_TOKEN"):
        return StockageBlob()
    if os.environ.get("VERCEL") or os.environ.get("VERCEL_ENV") or os.environ.get("AWS_LAMBDA_FUNCTION_NAME"):
        return None  # disque en lecture seule sur Vercel
    return StockageLocal(racine / "uploads")
