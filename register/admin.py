from django.contrib import admin
from .models import District, MemberProfile, CommunionService, CommunionRecord, CommunionOffering

admin.site.register(District)
admin.site.register(MemberProfile)
admin.site.register(CommunionService)
admin.site.register(CommunionRecord)
admin.site.register(CommunionOffering)
