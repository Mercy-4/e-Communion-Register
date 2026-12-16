from django.db import models
from django.contrib.auth.models import User


class District(models.Model):
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)

    def __str__(self):
        return self.name


class MemberProfile(models.Model):
    ROLE_CHOICES = (
        ('member', 'Confirmed Member'),
        ('elder', 'District Elder'),
    )
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    district = models.ForeignKey(District, on_delete=models.SET_NULL, null=True, related_name='members')
    phone_number = models.CharField(max_length=15)
    card_number = models.CharField(max_length=30, blank=True)
    role = models.CharField(max_length=10, choices=ROLE_CHOICES, default='member')

    def __str__(self):
        return f"{self.user.get_full_name() or self.user.username} ({self.district})"

    @property
    def missed_consecutive_count(self):
        # Only count closed/completed services held on or after the member joined
        services = CommunionService.objects.filter(
            is_active=False,
            service_date__gte=self.user.date_joined.date()
        ).order_by('-service_date')

        missed = 0
        for service in services:
            attended = CommunionRecord.objects.filter(
                member=self, service=service, status='verified'
            ).exists()
            if attended:
                break
            missed += 1
        return missed

    @property
    def needs_reinstatement_review(self):
        return self.missed_consecutive_count > 3


class CommunionService(models.Model):
    title = models.CharField(max_length=150)
    service_date = models.DateField(unique=True)
    service_code = models.CharField(max_length=4)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['-service_date']

    def __str__(self):
        return f"{self.title} ({self.service_date})"


class CommunionRecord(models.Model):
    STATUS_CHOICES = (
        ('pending', 'Pending Elder Verification'),
        ('verified', 'Verified by Elder'),
    )
    member = models.ForeignKey(MemberProfile, on_delete=models.CASCADE, related_name='communion_records')
    service = models.ForeignKey(CommunionService, on_delete=models.CASCADE, related_name='records')
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='pending')
    checked_in_at = models.DateTimeField(auto_now_add=True)
    verified_by = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True, related_name='verified_records'
    )
    verified_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        unique_together = ('member', 'service')
        ordering = ['-checked_in_at']

    def __str__(self):
        return f"{self.member} - {self.service.service_date} ({self.status})"


class CommunionOffering(models.Model):
    PAYMENT_STATUS = (
        ('pending', 'Pending'),
        ('paid', 'Paid'),
        ('failed', 'Failed'),
    )
    member = models.ForeignKey(MemberProfile, on_delete=models.CASCADE, related_name='offerings')
    service = models.ForeignKey(CommunionService, on_delete=models.SET_NULL, null=True, blank=True)
    phone_number = models.CharField(max_length=15)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    checkout_request_id = models.CharField(max_length=100, blank=True)
    mpesa_receipt_number = models.CharField(max_length=50, blank=True)
    status = models.CharField(max_length=15, choices=PAYMENT_STATUS, default='pending')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.member} - KES {self.amount} ({self.status})"
class AuthorizedElder(models.Model):
    full_name = models.CharField(max_length=100)
    phone_number = models.CharField(max_length=15, unique=True, help_text="e.g. 0712345678")
    district = models.ForeignKey(District, on_delete=models.CASCADE)
    added_on = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.full_name} ({self.phone_number} - {self.district.name})"
