from django.contrib import admin

from .models import Review


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ("id", "reviewer", "reviewed_user", "ride", "rating", "created_at")
    list_filter = ("rating", "created_at")
    search_fields = ("reviewer__email", "reviewed_user__email", "comment")
