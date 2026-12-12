from django.contrib import admin

from crm.admin import ReadOnlyAdmin

from .models import Contract

admin.site.register(Contract, ReadOnlyAdmin)
