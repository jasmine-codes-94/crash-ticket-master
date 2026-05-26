from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.utils import timezone

from events.models import Event, Ticket

User = get_user_model()

EVENTS = [
    {
        'name': 'Arctic Monkeys — World Tour',
        'venue': 'Madison Square Garden',
        'location': 'New York, NY',
        'details': 'An Evening with Arctic Monkeys.',
        'duration': timedelta(hours=2, minutes=30),
        'days': 14,
    },
    {
        'name': 'Kendrick Lamar — GNX Tour',
        'venue': 'Crypto.com Arena',
        'location': 'Los Angeles, CA',
        'details': 'Kendrick Lamar live in support of GNX.',
        'duration': timedelta(hours=2),
        'days': 21,
    },
    {
        'name': 'Beyoncé — Renaissance World Tour',
        'venue': 'SoFi Stadium',
        'location': 'Los Angeles, CA',
        'details': 'Renaissance Act II World Tour.',
        'duration': timedelta(hours=3),
        'days': 30,
    },
    {
        'name': 'Radiohead — OK Computer 30th Anniversary',
        'venue': 'Hollywood Bowl',
        'location': 'Los Angeles, CA',
        'details': 'Full performance of OK Computer.',
        'duration': timedelta(hours=2, minutes=15),
        'days': 45,
    },
    {
        'name': 'Daft Punk Reunion — One More Time',
        'venue': 'United Center',
        'location': 'Chicago, IL',
        'details': 'The robots are back.',
        'duration': timedelta(hours=2),
        'days': 60,
    },
]

SECTIONS = ['Floor', 'Section 100', 'Section 200']
ROWS = range(1, 6)       # 5 rows
SEATS_PER_ROW = range(1, 11)  # 10 seats  → 150 tickets per event


class Command(BaseCommand):
    help = 'Seed the database with sample events, tickets, and test users'

    def handle(self, *args, **options):
        self._seed_users()
        self._seed_events()

    def _seed_users(self):
        test_users = [
            {'username': 'alice', 'password': 'pass1234'},
            {'username': 'bob',   'password': 'pass1234'},
            {'username': 'carol', 'password': 'pass1234'},
        ]
        for u in test_users:
            if not User.objects.filter(username=u['username']).exists():
                User.objects.create_user(**u)
                self.stdout.write(f"  Created user: {u['username']}")

    def _seed_events(self):
        if Event.objects.exists():
            self.stdout.write('Events already seeded — skipping.')
            return

        for e in EVENTS:
            event = Event.objects.create(
                name=e['name'],
                venue=e['venue'],
                location=e['location'],
                details=e['details'],
                duration=e['duration'],
                date=timezone.now() + timedelta(days=e['days']),
            )
            tickets = [
                Ticket(event=event, details=f'{section}, Row {row}, Seat {seat}')
                for section in SECTIONS
                for row in ROWS
                for seat in SEATS_PER_ROW
            ]
            Ticket.objects.bulk_create(tickets)
            self.stdout.write(f"  Created event '{event.name}' with {len(tickets)} tickets")
