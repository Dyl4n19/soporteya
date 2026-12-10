from pathlib import Path

import firebase_admin
from django.conf import settings
from django.core.management.base import CommandError
from firebase_admin import credentials, firestore

from soporte.infrastructure.models import (
    CategoriaModel,
    ComentarioModel,
    EmpresaModel,
    TecnicoModel,
    TicketModel,
)


BUSINESS_MODELS = (
    EmpresaModel,
    CategoriaModel,
    TecnicoModel,
    TicketModel,
    ComentarioModel,
)


def get_firestore_client():
    service_account = getattr(settings, "FIREBASE_SERVICE_ACCOUNT_FILE", "")
    project_id = getattr(settings, "FIREBASE_PROJECT_ID", "")
    if not service_account:
        raise CommandError("Configura FIREBASE_SERVICE_ACCOUNT_FILE en el archivo .env.")
    credential_path = Path(service_account)
    if not credential_path.is_absolute():
        credential_path = settings.BASE_DIR.parent / credential_path
    if not credential_path.is_file():
        raise CommandError(f"No se encontró el archivo de credenciales: {credential_path}")

    try:
        app = firebase_admin.get_app()
    except ValueError:
        options = {"projectId": project_id} if project_id else None
        app = firebase_admin.initialize_app(
            credentials.Certificate(str(credential_path)), options=options
        )
    return firestore.client(app=app)
