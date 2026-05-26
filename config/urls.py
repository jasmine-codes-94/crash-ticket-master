from django.urls import path, include

urlpatterns = [
    path('auth/', include('accounts.urls')),
    path('events/', include('events.urls')),
    path('booking/', include('booking.urls')),
    path('tickets/', include('tickets.urls')),
]
