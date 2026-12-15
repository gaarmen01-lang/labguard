"""Stockage des documents ajoutés par l'admin.

- Sur Vercel : Vercel Blob privé (variable BLOB_READ_WRITE_TOKEN, ajoutée
  automatiquement quand un stockage Blob est relié au projet).
- En local : le dossier ./uploads (ignoré par Git).
- Sur Vercel sans Blob : aucun stockage (le disque de Vercel est en lecture seule
  et effacé à chaque redémarrage), l'ajout de documents est alors désactivé.
"""
from __future__ import annotations

import os
from pathlib import Path

PREFIXE = "documents/"


class StockageLocal:
    nom = "dossier local"

    def __init__(self, dossier: Path):
        self.dossier = dossier

    def lister(self) -> list[dict]:
        if not self.dossier.is_dir():
            return []
        return [{"nom": f.name, "taille": f.stat().st_size, "date": f.stat().st_mtime}
                for f in sorted(self.dossier.glob("*.pdf"))]

    def signature(self) -> str:
        return "|".join(f"{d['nom']}:{d['taille']}:{d['date']}" for d in self.lister())

    def lire(self, nom: str) -> bytes:
        return (self.dossier / nom).read_bytes()

    def ecrire(self, nom: str, data: bytes) -> None:
        self.dossier.mkdir(parents=True, exist_ok=True)
        (self.dossier / nom).write_bytes(data)

    def supprimer(self, nom: str) -> None:
        (self.dossier / nom).unlink(missing_ok=True)


class StockageBlob:
    nom = "Vercel Blob (privé)"

    def __init__(self):
        from vercel.blob import sync as blob  # dépendance : vercel-blob
        self.blob = blob

    def _entrees(self):
        return list(self.blob.query_blobs(prefix=PREFIXE))

    def lister(self) -> list[dict]:
        return [{"nom": e.pathname[len(PREFIXE):], "taille": e.size,
                 "date": e.uploaded_at.timestamp(), "etag": e.etag}
                for e in self._entrees() if e.pathname.lower().endswith(".pdf")]

    def signature(self) -> str:
        return "|".join(f"{d['nom']}:{d['etag']}" for d in self.lister())

    def lire(self, nom: str) -> bytes:
        return self.blob.get_blob(PREFIXE + nom, access="private").body

    def ecrire(self, nom: str, data: bytes) -> None:
        self.blob.put_blob(PREFIXE + nom, data, access="private",
                           content_type="application/pdf", allow_overwrite=False)

    def supprimer(self, nom: str) -> None:
        self.blob.delete_blob(PREFIXE + nom)


def ouvrir(racine: Path):
    """Choisit le stockage disponible, ou None s'il n'y en a pas."""
    if os.environ.get("BLOB_READ_WRITE_TOKEN"):
        return StockageBlob()
    if os.environ.get("VERCEL") or os.environ.get("VERCEL_ENV") or os.environ.get("AWS_LAMBDA_FUNCTION_NAME"):
        return None  # disque en lecture seule sur Vercel
    return StockageLocal(racine / "uploads")
