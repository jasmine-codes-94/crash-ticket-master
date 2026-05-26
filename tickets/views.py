from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from events.models import Ticket, TicketStatus
from .serializers import UserTicketSerializer


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def my_tickets(request):
    tickets = (
        Ticket.objects
        .filter(user=request.user, status=TicketStatus.CONFIRMED)
        .select_related('event')
    )
    return Response(UserTicketSerializer(tickets, many=True).data)
