from rest_framework import serializers
from .models import Event, Ticket


class EventListSerializer(serializers.ModelSerializer):
    class Meta:
        model = Event
        fields = ['event_id', 'name']


class TicketSerializer(serializers.ModelSerializer):
    class Meta:
        model = Ticket
        fields = ['ticket_id', 'details']


class EventDetailSerializer(serializers.ModelSerializer):
    class Meta:
        model = Event
        fields = ['event_id', 'name', 'venue', 'location', 'date', 'duration', 'details']
