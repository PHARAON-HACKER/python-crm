from django.contrib import admin

from crm.admin import ReadOnlyAdmin

from .models import Customer

admin.site.register(Customer, ReadOnlyAdmin)
