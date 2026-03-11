from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import CustomUser


@admin.register(CustomUser)
class CustomUserAdmin(UserAdmin):
    list_display = ['username', 'email', 'role', 'first_name', 'last_name', 'is_active']
    list_filter = ['role', 'is_active']
    fieldsets = UserAdmin.fieldsets + (
        ('HMS Info', {'fields': ('role', 'phone', 'specialization', 'google_credentials')}),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        ('HMS Info', {'fields': ('role', 'email', 'phone', 'specialization')}),
    )
