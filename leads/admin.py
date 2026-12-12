from django.contrib import admin

from crm.admin import ReadOnlyAdmin

from .models import Lead

admin.site.register(Lead, ReadOnlyAdmin)
