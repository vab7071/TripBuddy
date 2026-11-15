from rest_framework import serializers

from users.models import User

from .models import Review


class ReviewPersonSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["id", "full_name", "profile_image"]


class ReviewCreateSerializer(serializers.Serializer):
    """Validates the shape of the input; eligibility rules live in services.py."""

    ride = serializers.IntegerField(min_value=1)
    reviewed_user = serializers.IntegerField(min_value=1)
    rating = serializers.IntegerField(min_value=1, max_value=5)
    comment = serializers.CharField(required=False, allow_blank=True, max_length=1000)


class ReviewSerializer(serializers.ModelSerializer):
    reviewer = ReviewPersonSerializer(read_only=True)
    reviewed_user = ReviewPersonSerializer(read_only=True)
    ride_summary = serializers.SerializerMethodField()

    class Meta:
        model = Review
        fields = [
            "id", "reviewer", "reviewed_user", "ride", "ride_summary",
            "rating", "comment", "created_at",
        ]
        read_only_fields = fields

    def get_ride_summary(self, obj):
        return f"{obj.ride.source} → {obj.ride.destination}"
