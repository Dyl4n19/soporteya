import json
import tempfile
from pathlib import Path

from django.conf import settings
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError

from soporte.infrastructure.firebase_backup import BUSINESS_MODELS, get_firestore_client


class Command(BaseCommand):
    help = "Restaura una copia completa de Firestore en una base de negocio vacía."

    def add_arguments(self, parser):
        parser.add_argument("snapshot_id")

    def handle(self, *args, **options):
        if settings.BUSINESS_DB_ENGINE != "oracle":
            raise CommandError("La restauración requiere BUSINESS_DB_ENGINE=oracle.")

        client = get_firestore_client()
        snapshot_id = options["snapshot_id"]
        snapshot = client.collection("soporteya_backups").document(snapshot_id)
        metadata = snapshot.get()
        if not metadata.exists or metadata.to_dict().get("status") != "COMPLETE":
            raise CommandError("El respaldo no existe o no figura como completo.")

        for model in BUSINESS_MODELS:
            if model.objects.using("negocio").exists():
                raise CommandError(
                    "La base Oracle no está vacía. La restauración no sobrescribe datos existentes."
                )

        tables = metadata.to_dict().get("counts", {})
        with tempfile.TemporaryDirectory(prefix="soporteya-restore-") as temp_dir:
            fixtures = []
            for model in BUSINESS_MODELS:
                table_name = model._meta.db_table.lower()
                rows = snapshot.collection("tables").document(table_name).collection("rows").stream()
                objects = [document.to_dict()["fixture"] for document in rows]
                objects.sort(key=lambda item: int(item["pk"]))
                if len(objects) != tables.get(table_name, -1):
                    raise CommandError(f"El respaldo de {table_name} está incompleto.")
                fixtures.extend(objects)
                self.stdout.write(f"{table_name}: {len(objects)} filas leídas")
            fixture_path = Path(temp_dir) / "respaldo.json"
            fixture_path.write_text(json.dumps(fixtures, ensure_ascii=False), encoding="utf-8")
            if fixtures:
                call_command("loaddata", str(fixture_path), database="negocio", verbosity=0)

        self.stdout.write(self.style.SUCCESS(f"Restauración completada desde {snapshot_id}"))
