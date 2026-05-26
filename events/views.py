from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework import status

from booking.redis_client import redis_client
from .models import Event, Ticket
from .serializers import EventListSerializer, EventDetailSerializer, TicketSerializer


@api_view(['GET'])
@permission_classes([AllowAny])
def event_list(request):
    events = Event.objects.filter(active=True).only('event_id', 'name')
    return Response(EventListSerializer(events, many=True).data)


@api_view(['GET'])
@permission_classes([AllowAny])
def event_detail(request, event_id):
    try:
        event = Event.objects.get(event_id=event_id, active=True)
    except Event.DoesNotExist:
        return Response({'error': 'Event not found'}, status=status.HTTP_404_NOT_FOUND)

    # Fetch AVAILABLE tickets from Postgres, then strip any that are PENDING in Redis.
    db_available = list(event.tickets.filter(status='AVAILABLE'))
    available = [t for t in db_available if not redis_client.exists(f'pending:{t.ticket_id}')]

    data = EventDetailSerializer(event).data
    data['available_tickets'] = TicketSerializer(available, many=True).data
    data['available_count'] = len(available)
    return Response(data)
