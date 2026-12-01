from django.db import models


class Metric(models.Model):
    """Fixed-label installation aggregates only, with constant-size histogram buckets."""

    phase = models.CharField(max_length=16)
    mode = models.CharField(max_length=10)
    status = models.CharField(max_length=32)
    count = models.PositiveBigIntegerField(default=0)
    duration_count = models.PositiveBigIntegerField(default=0)
    total_ms = models.FloatField(default=0)
    buckets = models.JSONField(default=list)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["phase", "mode", "status"], name="metric_series")
        ]
