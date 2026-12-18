from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("solicitudes", "0002_adjuntosolicitud_eventosolicitud_intento_and_more"),
    ]
    operations = [
        migrations.AddField(
            model_name="adjuntosolicitud",
            name="analisis",
            field=models.JSONField(blank=True, editable=False, null=True),
        ),
    ]
