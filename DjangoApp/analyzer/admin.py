
from django.contrib import admin
from .models import ResumeAnalysis


@admin.register(ResumeAnalysis)
class ResumeAnalysisAdmin(admin.ModelAdmin):

    list_display = (
        'id',
        'user',
        'uploaded_filename',
        'predicted_category',
        'created_at',
    )

    list_filter = (
        'predicted_category',
        'created_at',
    )

    search_fields = (
        'user__username',
        'uploaded_filename',
        'predicted_category',
    )

    readonly_fields = (
        'created_at',
    )

    ordering = ('-created_at',)


# Register your models here.
