from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from apps.users.models import User, AlumniQualificationDeclaration


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ['username', 'student_id', 'email', 'is_verified_contributor', 'is_alumni_qualified', 'is_moderator']
    readonly_fields = ["username"]
    search_fields = ['username', 'student_id', 'email']
    fieldsets = BaseUserAdmin.fieldsets + (
        ('Platform Roles & Identity', {
            'fields': (
                'student_id',
                'is_verified_contributor',
                'is_alumni_qualified',
                'is_moderator',
                'is_administrator',
                'is_banned',
            )
        }),
    )


@admin.register(AlumniQualificationDeclaration)
class AlumniQualificationDeclarationAdmin(admin.ModelAdmin):
    list_display = ['user', 'employer_name', 'job_title', 'graduation_year', 'declaration_status', 'reviewed_at']
    list_filter = ['declaration_status', 'graduation_year']
