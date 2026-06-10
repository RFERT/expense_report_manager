# Application Agentique de Gestion des Notes de Frais

Ce dépôt contient une application web pour analyser des justificatifs (tickets, factures, billets), extraire des champs structurés via un modèle (Groq), permettre l'édition manuelle et synchroniser les données dans un Google Sheet tout en stockant l'image sur Google Drive.

## Objectifs

- Extraire automatiquement les champs suivants depuis une photo : `type_document`, `fournisseur`, `date`, `montant_ttc`, `tva`, `devise`, `description`, `confiance`.
- Afficher un formulaire éditable (HTMX) pré-rempli par l'extraction.
- Publier la ligne validée dans un Google Sheet et héberger l'image dans Google Drive (URL ou formule =IMAGE()).

## Arborescence principale

- [backend.py](backend.py) — `ExpenseAgent` : appelle le modèle via Groq et normalise la réponse.
- [app.py](app.py) — serveur FastAPI et routes HTMX (`/`, `/api/analyze`, `/api/submit`).
- [sheets.py](sheets.py) — `GoogleSheetsClient` : authentification et opérations Sheets/Drive.
- [context.txt](context.txt) / [prompt.txt](prompt.txt) — prompts système et utilisateur pour le modèle.
- [requirements.txt](requirements.txt) — dépendances Python.
- [.env.example](.env.example) — variables d'environnement attendues.
- [static/](static/) — frontend : `index.html`, `style.css`, `app.js`.

## Prérequis

- Python 3.10+ (utiliser un `venv`).
- Compte Google Cloud avec droits pour activer Google Sheets API et Google Drive API.

## Configuration Google Cloud (résumé)

1. Créer un projet sur https://console.cloud.google.com.
2. Activer : _Google Sheets API_ et _Google Drive API_.
3. Créer un compte de service (IAM → Service Accounts) et lui attribuer le rôle **Éditeur** (ou accès Sheets/Drive minimal).
4. Télécharger la clé JSON du compte de service (ne pas committer ce fichier).
5. Créer un Google Sheet, renommer la première feuille en **Notes de frais** et ajouter la première ligne d'en-têtes :
   `Horodatage, Type, Fournisseur, Date, Montant TTC (€), TVA (€), Devise, Description, Confiance, Image`.
6. Partager le Sheet (bouton Partager) avec l'adresse du compte de service (ex: `expense-agent@...iam.gserviceaccount.com`) et lui donner le rôle Éditeur.
7. Récupérer l'ID du Sheet depuis l'URL (`https://docs.google.com/spreadsheets/d/<ID>/edit`).

## Variables d'environnement

- `GROQ_API_KEY` : clé API pour Groq (modèle meta-llama/llama-4-scout).
- `GOOGLE_SHEET_ID` : ID du Google Sheet.
- `GOOGLE_SERVICE_ACCOUNT_JSON` : chemin absolu vers le fichier JSON du compte de service.

Copier `.env.example` vers `.env` ou exporter directement ces variables dans votre shell.

## Installation et exécution

1. Créer et activer un environnement virtuel :

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

2. Installer les dépendances :

```powershell
pip install -r requirements.txt
```

3. Lancer le serveur en développement :

```powershell
uvicorn app:app --reload --port 8000
```

4. Ouvrir `http://localhost:8000/`.

## Endpoints

- `GET /` : page frontend (static/index.html).
- `POST /api/analyze` : reçoit une image (`multipart/form-data`), retourne un fragment HTML (formulaire pré-rempli) pour HTMX.
- `POST /api/submit` : reçoit les champs du formulaire (Form data), upload l'image sur Drive, insère la ligne dans le Sheet, retourne un fragment HTML de confirmation.

## Frontend

- Utilise HTMX (CDN) pour les interactions serveur → DOM swaps.
- `static/app.js` gère : prévisualisation de l'image, envoi multipart vers `/api/analyze`, gestion des erreurs HTMX (`htmx:responseError`).
- Le formulaire contient un champ caché `image_data` avec l'image encodée en base64 pour permettre l'upload au moment de la soumission.

## Tests manuels recommandés

- Ticket de restaurant lisible : tous les champs extraits, `confiance` haute.
- Billet de train : `fournisseur` = SNCF, `type_document` = transport.
- Photo floue / mal cadrée : certains champs `null`, `confiance` basse.
- Soumission sans image : la ligne doit être ajoutée sans URL d'image.

## Développement & Git

- Branches recommandées : `main` (stable), `feature/<nom>` pour chaque fonctionnalité.
- Convention de commit : `feature: ...`, `fix: ...`, `doc: ...`.

## Dépannage rapide

- `gspread` ou erreurs d'authentification : vérifier la valeur de `GOOGLE_SERVICE_ACCOUNT_JSON` et que le Sheet est partagé avec le compte de service.
- Erreur Groq : vérifier `GROQ_API_KEY` et les quotas.
- HTMX n'affiche pas l'erreur automatiquement pour les réponses 4xx/5xx — le frontend écoute `htmx:responseError` et injecte le fragment d'erreur.

## Limitations & sécurité

- L'approche actuelle encode l'image en base64 dans le formulaire — acceptable pour un TP mais pas recommandée en production (préférer upload direct ou URL signée).
- Ne pas committer les credentials ou fichiers `.env`.

## Aller plus loin

- Ajouter tests unitaires et E2E, CI, scripts d'initialisation pour créer automatiquement l'onglet et les en-têtes du Sheet.
