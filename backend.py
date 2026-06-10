import os
import base64
import json
from pathlib import Path
from typing import Optional, Dict, Any

import groq


class ExpenseAgent:
    """Agent d'extraction d'informations depuis une image via Groq SDK.

    Charge les prompts depuis les fichiers context.txt et prompt.txt situés
    dans le même répertoire que ce fichier.
    """

    def __init__(self):
        self.api_key = os.environ.get("GROQ_API_KEY")
        self.client = groq.Client(api_key=self.api_key)
        base = Path(__file__).resolve().parent
        self.context_txt = (base / "context.txt").read_text(encoding="utf-8") if (base / "context.txt").exists() else ""
        self.prompt_txt = (base / "prompt.txt").read_text(encoding="utf-8") if (base / "prompt.txt").exists() else ""

    def _build_payload(self, image_b64: str) -> Dict[str, Any]:
        # Construit le payload minimal attendu par l'endpoint Responses
        user_prompt = self.prompt_txt + "\n\nIMAGE_BASE64:" + image_b64
        return {
            "model": "meta-llama/llama-4-scout-17b-16e-instruct",
            "input": [
                {"role": "system", "content": self.context_txt},
                {"role": "user", "content": user_prompt},
            ],
            # on demande explicitement un JSON objet
            "response_format": {"type": "json_object"},
        }

    def extract_from_bytes(self, image_bytes: bytes, media_type: Optional[str] = None) -> Dict[str, Any]:
        """Encode l'image, appelle le modèle et retourne un dict avec les champs attendus.

        Retourne toujours un dictionnaire contenant au minimum les clés attendues
        (avec valeur None si manquante).
        """
        b64 = base64.b64encode(image_bytes).decode("utf-8")
        payload = self._build_payload(b64)

        try:
            resp = self.client.post(
                "/responses",
                body=payload,
                cast_to=groq.APIResponse,
            )
        except Exception as e:
            # Retourne une structure vide mais explicite en cas d'erreur de requête
            base = {k: None for k in [
                "type_document", "fournisseur", "date", "montant_ttc", "tva", "devise", "description", "confiance"
            ]}
            base["error"] = str(e)
            return base

        try:
            # groq.APIResponse expose .json()
            data = resp.json()
        except Exception:
            # si la réponse n'est pas JSON, renvoyer empty structure
            return {k: None for k in [
                "type_document", "fournisseur", "date", "montant_ttc", "tva", "devise", "description", "confiance"
            ]}

        # Attendre que le modèle retourne un objet JSON contenant les champs
        expected = [
            "type_document", "fournisseur", "date", "montant_ttc", "tva", "devise", "description", "confiance"
        ]
        result = {}
        if isinstance(data, dict):
            candidate = data
            if "output" in data and isinstance(data["output"], dict):
                candidate = data["output"]
            for k in expected:
                result[k] = candidate.get(k) if isinstance(candidate, dict) else None
        else:
            for k in expected:
                result[k] = None

        if result.get("devise") is None:
            result["devise"] = "EUR"

        return result


if __name__ == "__main__":
    import sys
    agent = ExpenseAgent()
    if len(sys.argv) < 2:
        print("Usage: python backend.py path/to/image.jpg")
        sys.exit(1)
    path = sys.argv[1]
    b = Path(path).read_bytes()
    res = agent.extract_from_bytes(b)
    print(json.dumps(res, indent=2, ensure_ascii=False))
