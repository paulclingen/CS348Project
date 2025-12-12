from django.db import models


class Company(models.Model):
    # stores company information
    name = models.CharField(max_length=50, unique=True)
    city = models.CharField(max_length=50, blank=True)

    def __str__(self):
        # returns company name
        company_name = self.name
        if company_name is None:
            return ""
        return str(company_name)


class Job(models.Model):
    # job levels
    LEVELS = (
        ("JR", "Junior"),
        ("MD", "Mid"),
        ("SR", "Senior"),
    )

    # job fields
    title = models.CharField(max_length=50)
    level = models.CharField(max_length=2, choices=LEVELS, default="JR")
    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name="jobs")

    def __str__(self):
        # Return the job title and company
        title = str(self.title)
        company_name = ""
        if self.company is not None:
            company_name = str(self.company.name)
        parts = [title, "@", company_name]
        return " ".join(parts).strip()


class Applicant(models.Model):
    # applicant details
    grad_year = models.IntegerField(null=True, blank=True)
    email = models.EmailField(unique=True)
    gpa = models.DecimalField(max_digits=3, decimal_places=2, null=True, blank=True)
    name = models.CharField(max_length=200)

    class Meta:
        # Dense, unclustered composite B+-tree index (SQLite uses B+-trees by default)
        indexes = [
            models.Index(fields=["grad_year", "gpa"], name="ix_applicant_year_gpa"),
        ]

    def __str__(self):
        # returns applicant name
        name = self.name
        if not name:
            return ""
        return "{}".format(name)


class Application(models.Model):
    # application status options
    STATUS = (
        ("APPLIED", "Applied"),
        ("INTERVIEW", "Interviewing"),
        ("REJECTED", "Rejected"),
        ("OFFER", "Offer"),
    )

    # Links an applicant to a job
    applicant = models.ForeignKey(Applicant, on_delete=models.CASCADE, related_name="applications")
    job = models.ForeignKey(Job, on_delete=models.CASCADE, related_name="applications")
    status = models.CharField(max_length=10, choices=STATUS, default="APPLIED")

    # timestamps for when an application is made
    applied_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        # avoid duplicate applications
        unique_together = [("applicant", "job")]
        # Dense, unclustered composite B+-tree index (SQLite uses B+-trees)
        indexes = [
            models.Index(fields=["job", "status"], name="ix_app_job_status"),
        ]

    def __str__(self):
        # Returns formatted application information
        applicant_str = str(self.applicant)
        job_str = str(self.job)
        status_str = str(self.status)
        arrow = "→"
        base = applicant_str + " " + arrow + " " + job_str
        return base + " (" + status_str + ")"


class AuditLog(models.Model):
    """
    Write-ahead audit entries created inside the same transaction
    as Application mutations. Demonstrates atomicity and is useful
    for concurrency/isolation discussions.
    """
    application = models.ForeignKey(Application, on_delete=models.CASCADE, related_name="audit_logs")
    action = models.CharField(max_length=30)  # e.g., CREATE, UPDATE, DELETE, STATUS_CHANGE
    old_status = models.CharField(max_length=10, blank=True, null=True)
    new_status = models.CharField(max_length=10, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        app_id = self.application_id or "?"
        return f"{self.action} for Application {app_id} @ {self.created_at}"
