from django.contrib import admin

from crm.admin import ReadOnlyAdmin

from .models import Advertisement

admin.site.register(Advertisement, ReadOnlyAdmin)
