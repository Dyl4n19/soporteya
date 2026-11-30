import django.utils.timezone
import uuid
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
    ]

    operations = [
        migrations.CreateModel(
            name='Evento',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('fecha', models.DateTimeField(db_index=True, default=django.utils.timezone.now)),
                ('solicitud', models.UUIDField(db_index=True, default=uuid.uuid4)),
                ('usuario_id', models.BigIntegerField(blank=True, null=True)),
                ('usuario', models.CharField(max_length=150)),
                ('rol', models.CharField(max_length=20)),
                ('accion', models.CharField(db_index=True, max_length=32)),
                ('entidad', models.CharField(blank=True, db_index=True, max_length=64)),
                ('registro', models.CharField(blank=True, db_index=True, max_length=150)),
                ('campos', models.JSONField(default=list)),
                ('anterior', models.JSONField(default=dict)),
                ('nuevo', models.JSONField(default=dict)),
                ('metodo', models.CharField(max_length=10)),
                ('ruta', models.CharField(max_length=512)),
                ('ip', models.GenericIPAddressField(blank=True, null=True)),
                ('origen', models.CharField(max_length=12)),
                ('resultado', models.CharField(db_index=True, max_length=24)),
                ('codigo_http', models.PositiveSmallIntegerField()),
            ],
            options={
                'ordering': ['-fecha', '-id'],
                'default_permissions': ('view',),
                'indexes': [models.Index(fields=['entidad', 'registro', '-fecha'], name='auditoria_registro_fecha')],
            },
        ),
    ]
