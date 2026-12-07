from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import User


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    list_display = ("email", "name", "role", "is_approved", "is_active", "created_at")
    list_filter = ("role", "is_approved", "is_active")
    search_fields = ("email", "name")
    ordering = ("-created_at",)
    fieldsets = UserAdmin.fieldsets + (
        ("CareerConnect", {"fields": ("name", "phone", "role", "is_approved")}),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        ("CareerConnect", {"fields": ("email", "name", "phone", "role", "is_approved")}),
    )
    actions = ["approve_selected"]

    @admin.action(description="Approve selected companies")
    def approve_selected(self, request, queryset):
        queryset.filter(role=User.Role.COMPANY).update(is_approved=True)
        

from .models import ContactMessage

admin.site.register(ContactMessage)