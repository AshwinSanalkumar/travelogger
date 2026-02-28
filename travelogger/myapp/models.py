from django.db import models
from django.contrib.auth.models import User

class TrustedContact(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='contacts')
    name = models.CharField(max_length=100)
    phone = models.CharField(max_length=20)
    email = models.EmailField()
    # Remove 'placeholder' here
    relationship = models.CharField(
        max_length=50, 
        blank=True, 
        help_text="e.g. Parent, Spouse" # Use help_text instead
    )
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.name} ({self.user.username}'s Contact)"

class SOSAlert(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    location_lat = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    location_lon = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    timestamp = models.DateTimeField(auto_now_add=True)
    message_sent = models.TextField(default="Emergency SOS triggered via Travelogger.")

    def __str__(self):
        return f"Alert by {self.user.username} at {self.timestamp}"