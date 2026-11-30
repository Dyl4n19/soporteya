import django.db.models.deletion
import django.utils.timezone
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('auditoria', '0001_initial'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='ActividadAcceso',
            fields=[
                ('clave', models.CharField(max_length=64, primary_key=True, serialize=False)),
                ('canal', models.CharField(max_length=10)),
                ('ultimo', models.DateTimeField(default=django.utils.timezone.now)),
                ('vencido', models.BooleanField(default=False)),
                ('usuario', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to=settings.AUTH_USER_MODEL)),
            ],
        ),
    ]
