from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("users", "0002_alumniqualificationdeclaration_declaration_status")]
    operations = [
        migrations.AddField(model_name="user", name="google_sub",
                            field=models.CharField(max_length=255, null=True, blank=True, unique=True)),
        migrations.AddField(model_name="user", name="is_banned", field=models.BooleanField(default=False)),
    ]
