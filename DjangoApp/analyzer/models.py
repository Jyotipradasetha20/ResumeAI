from django.db import models
from django.contrib.auth.models import User


class ResumeAnalysis(models.Model):

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='resume_analyses'
    )

    uploaded_filename = models.CharField(max_length=255)

    predicted_category = models.CharField(max_length=100)

    resume_skills = models.JSONField(default=list)

    recommendations = models.JSONField(default=list)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username} - {self.predicted_category}"

    class Meta:
        ordering = ['-created_at']

# Create your models here.
