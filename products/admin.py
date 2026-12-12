from django.contrib import admin

from crm.admin import ReadOnlyAdmin

from .models import Product

admin.site.register(Product, ReadOnlyAdmin)
