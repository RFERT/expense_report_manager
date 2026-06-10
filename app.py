import os
import base64
from fastapi import FastAPI, UploadFile, File, Form, Request
from fastapi.responses import HTMLResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware

from backend import ExpenseAgent
from sheets import GoogleSheetsClient

app = FastAPI()
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

BASE = os.path.dirname(__file__)
STATIC_DIR = os.path.join(BASE, "static")
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

agent = ExpenseAgent()
gs_client = None
try:
    gs_client = GoogleSheetsClient()
except Exception:
    gs_client = None


@app.get("/", response_class=FileResponse)
def index():
    return FileResponse(os.path.join(STATIC_DIR, "index.html"), media_type="text/html")


def _render_form_fragment(data: dict, image_b64: str = "") -> str:
    # Construit un fragment HTML minimaliste pour HTMX
    def v(name, value=""):
        return f"value=\"{value or ''}\""

    html = ["<div id='form-container'>", "<form hx-post='/api/submit' hx-target='#confirmation-container' hx-swap='innerHTML'>"]
    # champs
    html.append(f"<label>Type: <select name='type_document'><option value='restaurant' {'selected' if data.get('type_document')=='restaurant' else ''}>restaurant</option><option value='transport' {'selected' if data.get('type_document')=='transport' else ''}>transport</option><option value='hôtel' {'selected' if data.get('type_document')=='hôtel' else ''}>hôtel</option><option value='autre' {'selected' if data.get('type_document')=='autre' else ''}>autre</option></select></label>")
    html.append(f"<label>Fournisseur: <input name='fournisseur' {v('fournisseur', data.get('fournisseur') or '')}></label>")
    html.append(f"<label>Date: <input name='date' type='text' {v('date', data.get('date') or '')}></label>")
    html.append(f"<label>Montant TTC (€): <input name='montant_ttc' type='text' {v('montant_ttc', data.get('montant_ttc') or '')}></label>")
    html.append(f"<label>TVA (€): <input name='tva' type='text' {v('tva', data.get('tva') or '')}></label>")
    html.append(f"<label>Devise: <input name='devise' {v('devise', data.get('devise') or 'EUR')}></label>")
    html.append(f"<label>Description: <input name='description' {v('description', data.get('description') or '')}></label>")
    html.append(f"<label>Confiance: <select name='confiance'><option value='haute' {'selected' if data.get('confiance')=='haute' else ''}>haute</option><option value='moyen' {'selected' if data.get('confiance')=='moyen' else ''}>moyen</option><option value='basse' {'selected' if data.get('confiance')=='basse' else ''}>basse</option></select></label>")
    # champ image encodée
    html.append(f"<input type='hidden' name='image_data' value='{image_b64}'>")
    html.append("<button type='submit'>Envoyer vers le Google Sheet</button>")
    html.append("</form>")
    html.append("</div>")
    return "\n".join(html)


@app.post("/api/analyze", response_class=HTMLResponse)
async def analyze(file: UploadFile = File(...)):
    # validations simples
    if not file.content_type.startswith("image/"):
        return HTMLResponse("<div class='error'>Fichier non supporté</div>", status_code=400)
    data = await file.read()
    # taille max 6MB
    if len(data) > 6 * 1024 * 1024:
        return HTMLResponse("<div class='error'>Fichier trop volumineux</div>", status_code=400)

    extracted = agent.extract_from_bytes(data, media_type=file.content_type)
    image_b64 = base64.b64encode(data).decode("utf-8")
    fragment = _render_form_fragment(extracted, image_b64)
    return HTMLResponse(fragment)


@app.post("/api/submit", response_class=HTMLResponse)
async def submit(
    request: Request,
    type_document: str = Form(None),
    fournisseur: str = Form(None),
    date: str = Form(None),
    montant_ttc: str = Form(None),
    tva: str = Form(None),
    devise: str = Form(None),
    description: str = Form(None),
    confiance: str = Form(None),
    image_data: str = Form(None),
):
    # reconstruire dict
    data = {
        "type_document": type_document,
        "fournisseur": fournisseur,
        "date": date,
        "montant_ttc": montant_ttc,
        "tva": tva,
        "devise": devise,
        "description": description,
        "confiance": confiance,
    }

    image_url = None
    if image_data and gs_client:
        try:
            header, b64 = (image_data.split(",", 1) + [image_data])[:2]
            # support data URL ou raw base64
            raw = b64 if ',' in image_data else image_data
            img_bytes = base64.b64decode(raw)
            image_url = gs_client.upload_image("expense_image.jpg", img_bytes)
        except Exception:
            image_url = None

    if gs_client:
        try:
            gs_client.append_expense(data, image_url=image_url)
            return HTMLResponse("<div class='ok'>Dépense enregistrée avec succès.</div>")
        except Exception as e:
            return HTMLResponse(f"<div class='error'>Erreur lors de l'enregistrement: {e}</div>", status_code=500)
    else:
        return HTMLResponse("<div class='error'>GoogleSheetsClient non configuré</div>", status_code=500)
