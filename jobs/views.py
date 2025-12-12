from django.shortcuts import render, redirect, get_object_or_404
from django.db import connection, transaction
from django.db.models import Avg, Count
from .models import Application, Company, Job, AuditLog
from .forms import ApplicationForm, ReportFilterForm


def home(request):
    # redirecting to the main application list
    return redirect("app_list")


def app_list(request):
    # list applications, eager-load to reduce queries
    apps = (
        Application.objects.select_related("applicant", "job__company")
        .order_by("-applied_at")
    )
    return render(request, "jobs/app_list.html", {"apps": apps})


@transaction.atomic
def app_create(request):
    """
    Create a new Application inside an atomic transaction.
    Also writes an AuditLog entry in the same transaction (all-or-nothing).
    """
    set_tx_isolation("SERIALIZABLE")
    if request.method == "POST":
        form = ApplicationForm(request.POST)
        if form.is_valid():
            app_obj = form.save()
            AuditLog.objects.create(
                application=app_obj,
                action="CREATE",
                old_status=None,
                new_status=app_obj.status,
            )
            return redirect("app_list")
    else:
        form = ApplicationForm()
    return render(request, "jobs/app_form.html", {"form": form, "title": "New Application"})


@transaction.atomic
def app_edit(request, pk):
    """
    Edit an Application atomically.
    If status changes, log a STATUS_CHANGE; otherwise, an UPDATE.
    """
    set_tx_isolation("SERIALIZABLE")
    app = get_object_or_404(Application, pk=pk)

    if request.method == "POST":
        old_status = app.status
        form = ApplicationForm(request.POST, instance=app)
        if form.is_valid():
            updated_app = form.save()
            action = "STATUS_CHANGE" if old_status != updated_app.status else "UPDATE"
            AuditLog.objects.create(
                application=updated_app,
                action=action,
                old_status=old_status,
                new_status=updated_app.status,
            )
            return redirect("app_list")
    else:
        form = ApplicationForm(instance=app)

    return render(request, "jobs/app_form.html", {"form": form, "title": "Edit Application"})


@transaction.atomic
def app_delete(request, pk):
    """
    Delete an Application atomically; log the DELETE just before removing it.
    """
    set_tx_isolation("SERIALIZABLE")
    app = get_object_or_404(Application, pk=pk)

    if request.method == "POST":
        AuditLog.objects.create(
            application=app,
            action="DELETE",
            old_status=app.status,
            new_status=None,
        )
        app.delete()
        return redirect("app_list")

    return render(request, "jobs/app_confirm_delete.html", {"app": app})


# def report(request):
#     """
#     Report with typed, validated filters (ReportFilterForm) for input sanitization.
#     ORM filters are parameterized by default (SQL injection-safe).
#     Also demonstrates a small parameterized raw SQL helper when company is chosen.
#     """
#     form = ReportFilterForm(request.GET or None)

#     # Base queryset with eager loads
#     qs = Application.objects.select_related("applicant", "job__company")

#     company_app_count_sql = None  # for demo: parameterized raw SQL count

#     if form.is_valid():
#         cd = form.cleaned_data

#         gmin, gmax = cd.get("gpa_min"), cd.get("gpa_max")
#         ymin, ymax = cd.get("year_min"), cd.get("year_max")
#         company = cd.get("company")
#         job = cd.get("job")
#         status = cd.get("status")

#         if gmin is not None:
#             qs = qs.filter(applicant__gpa__gte=gmin)
#         if gmax is not None:
#             qs = qs.filter(applicant__gpa__lte=gmax)
#         if ymin is not None:
#             qs = qs.filter(applicant__grad_year__gte=ymin)
#         if ymax is not None:
#             qs = qs.filter(applicant__grad_year__lte=ymax)
#         if company is not None:
#             qs = qs.filter(job__company=company)
#             company_app_count_sql = count_apps_for_company_safe(company.id)
#         if job is not None:
#             qs = qs.filter(job=job)
#         if status:
#             qs = qs.filter(status=status)

#     print(qs.query)  # For the demo, this prints out the raw SQL
#     # Stats
#     stats = {
#         "count": qs.count(),
#         "avg_gpa": qs.aggregate(avg=Avg("applicant__gpa"))["avg"],
#         "by_status": qs.values("status").annotate(n=Count("id")).order_by("status"),
#     }

#     context = {
#         "form": form,
#         "apps": qs,
#         "stats": stats,
#         "companies": Company.objects.order_by("name"),
#         "jobs": Job.objects.select_related("company").order_by("title"),
#         "statuses": getattr(Application, "STATUS", []),
#         "company_app_count_sql": company_app_count_sql,  # optional to display in template
#     }

#     return render(request, "jobs/report.html", context)


def report(request):
    form = ReportFilterForm(request.GET or None)

    with transaction.atomic():
        set_tx_isolation("READ COMMITTED")

        qs = Application.objects.select_related("applicant", "job__company")
        company_app_count_sql = None
        if form.is_valid():
            cd = form.cleaned_data
            gmin, gmax = cd.get("gpa_min"), cd.get("gpa_max")
            ymin, ymax = cd.get("year_min"), cd.get("year_max")
            company = cd.get("company"); job = cd.get("job"); status = cd.get("status")

            if gmin is not None: qs = qs.filter(applicant__gpa__gte=gmin)
            if gmax is not None: qs = qs.filter(applicant__gpa__lte=gmax)
            if ymin is not None: qs = qs.filter(applicant__grad_year__gte=ymin)
            if ymax is not None: qs = qs.filter(applicant__grad_year__lte=ymax)
            if company is not None:
                qs = qs.filter(job__company=company)
                company_app_count_sql = count_apps_for_company_safe(company.id)
            if job is not None: qs = qs.filter(job=job)
            if status: qs = qs.filter(status=status)
        
        print("ORM SQL:", str(qs.query)) # For the demo, printing the SQL
        
        stats = {
            "count": qs.count(),
            "avg_gpa": qs.aggregate(avg=Avg("applicant__gpa"))["avg"],
            "by_status": qs.values("status").annotate(n=Count("id")).order_by("status"),
        }

    context = {
        "form": form, "apps": qs, "stats": stats,
        "companies": Company.objects.order_by("name"),
        "jobs": Job.objects.select_related("company").order_by("title"),
        "statuses": getattr(Application, "STATUS", []),
        "company_app_count_sql": company_app_count_sql,
    }
    return render(request, "jobs/report.html", context)


# -----------------------
# Helpers for the demo
# -----------------------

def count_apps_for_company_safe(company_id: int) -> int:
    """
    Demonstrates parameterized raw SQL to avoid SQL injection.
    Used by the report ONLY when a company filter is active.
    """
    sql = """
        SELECT COUNT(*)
        FROM jobs_application a
        JOIN jobs_job j ON j.id = a.job_id
        WHERE j.company_id = %s
    """
    with connection.cursor() as cur:
        cur.execute(sql, [company_id])  # parameterized! never string-joined
        (count,) = cur.fetchone()
        return int(count)


def set_tx_isolation(level: str) -> None:
    """
    Best-effort per-transaction isolation level hint.
    - For PostgreSQL/MySQL we issue SET TRANSACTION ISOLATION LEVEL ...
    - SQLite ignores this (no effect), but the code is demo-ready for a multi-DB future.
    Valid levels: 'READ COMMITTED', 'READ UNCOMMITTED', 'REPEATABLE READ', 'SERIALIZABLE'
    """
    vendor = connection.vendor  # 'sqlite', 'postgresql', 'mysql', 'oracle'
    if vendor in ("postgresql", "mysql"):
        stmt = f"SET TRANSACTION ISOLATION LEVEL {level}"
        with connection.cursor() as cur:
            cur.execute(stmt)
    # For SQLite/Oracle here we do nothing (or you could add vendor-specific logic).


def advance_application_status_safe(app_id: int, new_status: str, isolation: str = "SERIALIZABLE") -> None:
    """
    Example of a concurrency-safe status transition.
    - Opens an atomic block.
    - On DBs that support it, sets a strict isolation level and acquires a row lock.
    - Updates Application and writes an AuditLog entry together.
    On SQLite, SELECT FOR UPDATE is ignored; we still demonstrate the pattern.
    """
    with transaction.atomic():
        set_tx_isolation(isolation)

        app = (
            Application.objects.select_for_update()
            .select_related("applicant", "job__company")
            .get(pk=app_id)
        )
        old_status = app.status
        app.status = new_status
        app.save(update_fields=["status"])

        AuditLog.objects.create(
            application=app,
            action="STATUS_CHANGE",
            old_status=old_status,
            new_status=new_status,
        )
