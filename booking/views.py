from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status

from events.models import Ticket, TicketStatus
from .redis_client import redis_client

PENDING_TTL = 600  # 10 minutes


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def reserve(request):
    ticket_id = request.data.get('ticket_id')
    if not ticket_id:
        return Response({'error': 'ticket_id required'}, status=status.HTTP_400_BAD_REQUEST)

    # Verify the ticket exists and is not CONFIRMED in Postgres.
    if not Ticket.objects.filter(ticket_id=ticket_id, status=TicketStatus.AVAILABLE).exists():
        return Response({'error': 'Ticket not available'}, status=status.HTTP_404_NOT_FOUND)

    user_id = str(request.user.id)
    key = f'pending:{ticket_id}'

    # Atomic set-if-not-exists. Only one caller can win this across all threads/processes.
    reserved = redis_client.set(key, user_id, nx=True, ex=PENDING_TTL)

    if reserved:
        return Response({'message': 'Ticket reserved for 10 minutes', 'ticket_id': ticket_id})
    return Response({'error': 'Ticket is already reserved'}, status=status.HTTP_409_CONFLICT)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def confirm(request):
    ticket_id = request.data.get('ticket_id')
    ticket_holder_name = request.data.get('ticket_holder_name')

    if not ticket_id or not ticket_holder_name:
        return Response(
            {'error': 'ticket_id and ticket_holder_name are required'},
            status=status.HTTP_400_BAD_REQUEST,
        )

    user_id = str(request.user.id)
    key = f'pending:{ticket_id}'

    # Verify this user owns the Redis reservation.
    pending_user = redis_client.get(key)
    if pending_user != user_id:
        return Response(
            {'error': 'No active reservation found for this ticket'},
            status=status.HTTP_403_FORBIDDEN,
        )

    # Guarded Postgres write: WHERE status='AVAILABLE' is the safety net even if
    # the Redis TTL expires between the GET above and this UPDATE.
    updated = Ticket.objects.filter(
        ticket_id=ticket_id,
        status=TicketStatus.AVAILABLE,
    ).update(
        status=TicketStatus.CONFIRMED,
        user_id=user_id,
        ticket_holder_name=ticket_holder_name,
    )

    if not updated:
        return Response(
            {'error': 'Ticket could not be confirmed — it may have expired'},
            status=status.HTTP_409_CONFLICT,
        )

    redis_client.delete(key)
    return Response({'message': 'Ticket confirmed', 'ticket_id': ticket_id})
