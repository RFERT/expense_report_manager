import os
import io
from datetime import datetime
from typing import Optional

import gspread
from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseUpload


class GoogleSheetsClient:
    """Encapsule l'interaction avec Google Sheets et Drive."""

    def __init__(self):
        sa_path = os.environ.get("GOOGLE_SERVICE_ACCOUNT_JSON")
        sheet_id = os.environ.get("GOOGLE_SHEET_ID")
        if not sa_path or not sheet_id:
            raise RuntimeError("Environment variables GOOGLE_SERVICE_ACCOUNT_JSON and GOOGLE_SHEET_ID must be set")

        scopes = [
            "https://www.googleapis.com/auth/drive",
            "https://www.googleapis.com/auth/spreadsheets",
        ]
        creds = service_account.Credentials.from_service_account_file(sa_path, scopes=scopes)
        self.gc = gspread.authorize(creds)
        self.sheet = self.gc.open_by_key(sheet_id)
        try:
            self.worksheet = self.sheet.worksheet("Notes de frais")
        except Exception:
            self.worksheet = self.sheet.sheet1

        # client Drive
        self.drive = build("drive", "v3", credentials=creds)

    def upload_image(self, filename: str, image_bytes: bytes, mime_type: str = "image/jpeg") -> Optional[str]:
        """Upload l'image sur Drive et rend une URL publique (webContentLink or webViewLink).

        Retourne None en cas d'échec.
        """
        try:
            fh = io.BytesIO(image_bytes)
            media = MediaIoBaseUpload(fh, mimetype=mime_type, resumable=False)
            file_metadata = {"name": filename}
            file = self.drive.files().create(body=file_metadata, media_body=media, fields="id, webContentLink, webViewLink").execute()
            file_id = file.get("id")
            # Rendre public
            self.drive.permissions().create(fileId=file_id, body={"type": "anyone", "role": "reader"}).execute()
            # Favoriser webViewLink sinon webContentLink
            return file.get("webViewLink") or file.get("webContentLink")
        except Exception:
            return None

    def append_expense(self, data: dict, image_url: Optional[str] = None):
        """Ajoute une ligne dans la feuille Notes de frais.

        Ordre des colonnes attendu : Horodatage, Type, Fournisseur, Date, Montant TTC (€), TVA (€), Devise, Description, Confiance, Image
        """
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        row = [
            timestamp,
            data.get("type_document"),
            data.get("fournisseur"),
            data.get("date"),
            data.get("montant_ttc"),
            data.get("tva"),
            data.get("devise", "EUR"),
            data.get("description"),
            data.get("confiance"),
            f'=IMAGE("{image_url}")' if image_url else "",
        ]
        try:
            self.worksheet.append_row(row, value_input_option="USER_ENTERED")
        except Exception as e:
            raise
