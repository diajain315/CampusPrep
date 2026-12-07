from django.db import migrations


def require_empty_content(apps, schema_editor):
    for label in ('companies', 'drives', 'experiences', 'moderation', 'reviews', 'users', 'universities', 'resources', 'workspace'):
        for model in apps.get_app_config(label).get_models():
            if model._meta.label_lower != "users.user" and model.objects.using(schema_editor.connection.alias).exists():
                raise RuntimeError(f"Unexpected rows in {model._meta.db_table}. Migration stopped.")


class Migration(migrations.Migration):
    dependencies = [('companies', '0003_companyproposal_proposal_status'), ('drives', '0003_alter_jobrole_total_ctc_and_more'), ('experiences', '0002_initial'), ('moderation', '0003_contentreport_report_status_and_more'), ('reviews', '0003_remove_companyreview_job_title_and_more'), ('users', '0003_google_identity'), ('universities', '0001_initial'), ('resources', '0002_initial'), ('workspace', '0001_initial')]
    operations = [migrations.RunPython(require_empty_content, migrations.RunPython.noop)]
