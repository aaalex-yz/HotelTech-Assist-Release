
from django.db import migrations, models
import django.utils.timezone


def backfill_created_at(apps, schema_editor):
    SupportRequest = apps.get_model("support", "SupportRequest")
    RequestActivity = apps.get_model("support", "RequestActivity")

    database = schema_editor.connection.alias

    # Retrieve CREATED activities chronologically.
    # The first CREATED activity is the original submission timestamp.
    created_activities = (
        RequestActivity.objects.using(database)
        .filter(activity_type="CREATED")
        .order_by("request_id", "recorded_at", "id")
        .values_list("request_id", "recorded_at")
        .iterator(chunk_size=2000)
    )

    original_timestamps = {}

    for request_id, recorded_at in created_activities:
        original_timestamps.setdefault(request_id, recorded_at)

    # Leave requests without a CREATED activity as NULL.
    batch = []

    requests = SupportRequest.objects.using(database).all().iterator(
        chunk_size=2000
    )

    for support_request in requests:
        recorded_at = original_timestamps.get(support_request.pk)

        if recorded_at is not None:
            support_request.created_at = recorded_at
            batch.append(support_request)

        if len(batch) >= 500:
            SupportRequest.objects.using(database).bulk_update(
                batch,
                ["created_at"],
            )
            batch.clear()

    if batch:
        SupportRequest.objects.using(database).bulk_update(
            batch,
            ["created_at"],
        )


class Migration(migrations.Migration):

    dependencies = [
        ("support", "0002_alter_requestactivity_options"),
    ]

    operations = [
        migrations.AddField(
            model_name="supportrequest",
            name="created_at",
            field=models.DateTimeField(
                null=True,
            ),
        ),
        migrations.RunPython(
            backfill_created_at,
            reverse_code=migrations.RunPython.noop,
        ),
        migrations.AlterField(
            model_name="supportrequest",
            name="created_at",
            field=models.DateTimeField(
                default=django.utils.timezone.now,
                editable=False,
                null=True,
            ),
        ),
    ]
