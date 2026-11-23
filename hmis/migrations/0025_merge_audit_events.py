from django.db import migrations


class Migration(migrations.Migration):
    """Joins the audit-events branch (from dev) with the OPD vitals branch."""

    dependencies = [
        ("hmis", "0020_audit_events"),
        ("hmis", "0024_merge_opd_vitals"),
    ]

    operations = []
