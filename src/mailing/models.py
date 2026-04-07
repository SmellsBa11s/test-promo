from django.db import models


class MailingRecord(models.Model):
    external_id = models.CharField(max_length=128, unique=True, db_index=True)
    user_id = models.PositiveBigIntegerField(db_index=True)
    email = models.EmailField()
    subject = models.CharField(max_length=255)
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    sent_at = models.DateTimeField(null=True, blank=True)

    def __str__(self) -> str:
        return f"MailingRecord({self.external_id})"
