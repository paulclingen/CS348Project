# from django.contrib import admin
# from .models import Company, Job, Applicant, Application
# admin.site.register(Company)
# admin.site.register(Job)
# admin.site.register(Applicant)
# admin.site.register(Application)

from django.contrib import admin
from .models import Company, Job, Applicant, Application, AuditLog


@admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):
    search_fields = ("name", "city")
    list_display = ("name", "city")


@admin.register(Job)
class JobAdmin(admin.ModelAdmin):
    list_display = ("title", "level", "company")
    list_filter = ("level", "company")
    search_fields = ("title", "company__name")


class AuditLogInline(admin.TabularInline):
    model = AuditLog
    extra = 0
    readonly_fields = ("action", "old_status", "new_status", "created_at")
    can_delete = False


@admin.register(Application)
class ApplicationAdmin(admin.ModelAdmin):
    list_display = ("applicant", "job", "status", "applied_at")
    list_filter = ("status", "job__company")
    search_fields = ("applicant__name", "job__title", "job__company__name")
    date_hierarchy = "applied_at"
    inlines = [AuditLogInline]


@admin.register(Applicant)
class ApplicantAdmin(admin.ModelAdmin):
    list_display = ("name", "email", "gpa", "grad_year")
    list_filter = ("grad_year",)
    search_fields = ("name", "email")
