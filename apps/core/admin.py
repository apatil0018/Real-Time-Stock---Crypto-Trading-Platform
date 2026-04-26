from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User

@admin.register(User)
class CustomUserAdmin(UserAdmin):
    list_display = ['username', 'display_name', 'currency', 'created_at']
    fieldsets = UserAdmin.fieldsets + (
        ('TradeFlow', {'fields': ('display_name', 'avatar_color', 'currency')}),
    )
