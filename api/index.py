"""Point d'entrée Vercel : réutilise le serveur de app.py comme fonction Python."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import Handler  # noqa: E402


class handler(Handler):  # Vercel cherche une classe nommée « handler »
    pass
