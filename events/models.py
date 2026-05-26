import uuid
from django.conf import settings
from django.db import models


class Event(models.Model):
    event_id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200)
    venue = models.CharField(max_length=200)
    location = models.CharField(max_length=200)
    date = models.DateTimeField()
    duration = models.DurationField()
    details = models.TextField(blank=True)
    active = models.BooleanField(default=True)

    def __str__(self):
        return self.name


class TicketStatus(models.TextChoices):
    AVAILABLE = 'AVAILABLE'
    CONFIRMED = 'CONFIRMED'


class Ticket(models.Model):
    ticket_id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name='tickets')
    status = models.CharField(
        max_length=20,
        choices=TicketStatus.choices,
        default=TicketStatus.AVAILABLE,
        db_index=True,
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='tickets',
    )
    ticket_holder_name = models.CharField(max_length=200, blank=True, null=True)
    details = models.CharField(max_length=200, blank=True)  # e.g. "Section A, Row 3, Seat 7"

    def __str__(self):
        return f"{self.event.name} — {self.details}"
