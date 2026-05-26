from rest_framework import serializers
from events.models import Ticket


class UserTicketSerializer(serializers.ModelSerializer):
    event_name = serializers.CharField(source='event.name', read_only=True)
    event_date = serializers.DateTimeField(source='event.date', read_only=True)

    class Meta:
        model = Ticket
        fields = ['ticket_id', 'event_name', 'event_date', 'ticket_holder_name', 'details']
