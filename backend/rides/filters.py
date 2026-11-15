import django_filters

from .models import Ride


class RideFilter(django_filters.FilterSet):
    source = django_filters.CharFilter(lookup_expr="icontains")
    destination = django_filters.CharFilter(lookup_expr="icontains")
    date = django_filters.DateFilter(field_name="departure_datetime", lookup_expr="date")
    min_price = django_filters.NumberFilter(field_name="price_per_seat", lookup_expr="gte")
    max_price = django_filters.NumberFilter(field_name="price_per_seat", lookup_expr="lte")
    seats = django_filters.NumberFilter(field_name="available_seats", lookup_expr="gte")
    status = django_filters.ChoiceFilter(choices=Ride.Status.choices)

    class Meta:
        model = Ride
        fields = []
