from django.contrib import admin
from .models import District, MemberProfile, CommunionService, CommunionRecord, CommunionOffering
from .models import District, MemberProfile, CommunionService, CommunionRecord, CommunionOffering, AuthorizedElder

admin.site.register(District)
admin.site.register(MemberProfile)
admin.site.register(CommunionService)
admin.site.register(CommunionRecord)
admin.site.register(CommunionOffering)

@admin.register(AuthorizedElder)
class AuthorizedElderAdmin(admin.ModelAdmin):
    list_display = ('full_name', 'phone_number', 'district', 'added_on')
    list_filter = ('district',)
    search_fields = ('full_name', 'phone_number')
