import json

from django.core import serializers
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone
from google.cloud import firestore

from soporte.infrastructure.firebase_backup import BUSINESS_MODELS, get_firestore_client


class Command(BaseCommand):
    help = "Guarda una copia de los datos Oracle en Firestore."

    def handle(self, *args, **options):
        client = get_firestore_client()
        snapshot_id = timezone.now().strftime("%Y%m%dT%H%M%S%fZ")
        snapshot = client.collection("soporteya_backups").document(snapshot_id)
        counts = {}
        snapshot.set({
            "snapshot_id": snapshot_id,
            "source": "oracle",
            "status": "IN_PROGRESS",
            "created_at": firestore.SERVER_TIMESTAMP,
            "counts": {},
        })

        try:
            for model in BUSINESS_MODELS:
                table_name = model._meta.db_table.lower()
                rows = snapshot.collection("tables").document(table_name).collection("rows")
                batch = client.batch()
                pending = 0
                total = 0
                for instance in model.objects.using("negocio").order_by(model._meta.pk.name).iterator(chunk_size=200):
                    document = rows.document(str(instance.pk))
                    batch.set(document, {
                        "primary_key": str(instance.pk),
                        "fixture": json.loads(serializers.serialize("json", [instance]))[0],
                    })
                    pending += 1
                    total += 1
                    if pending == 400:
                        batch.commit()
                        batch = client.batch()
                        pending = 0
                if pending:
                    batch.commit()
                counts[table_name] = total
                self.stdout.write(f"{table_name}: {total} filas")

            snapshot.update({
                "status": "COMPLETE",
                "completed_at": firestore.SERVER_TIMESTAMP,
                "counts": counts,
            })
        except Exception as error:
            snapshot.update({
                "status": "FAILED",
                "failed_at": firestore.SERVER_TIMESTAMP,
                "error_type": type(error).__name__,
                "counts": counts,
            })
            raise CommandError("La copia no terminó. Revisa la conexión Oracle y Firebase.") from error

        self.stdout.write(self.style.SUCCESS(f"Respaldo completado: {snapshot_id}"))
