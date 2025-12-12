from django import forms
from .models import Application, Company, Job


class ApplicationForm(forms.ModelForm):
    class Meta:
        model = Application
        fields = ["applicant", "job", "status"]  # dropdowns populated from DB


class ReportFilterForm(forms.Form):
    # Typed, validated inputs (sanitization)
    gpa_min = forms.DecimalField(max_digits=3, decimal_places=2, min_value=0, max_value=4, required=False)
    gpa_max = forms.DecimalField(max_digits=3, decimal_places=2, min_value=0, max_value=4, required=False)
    year_min = forms.IntegerField(required=False)
    year_max = forms.IntegerField(required=False)

    company = forms.ModelChoiceField(queryset=Company.objects.order_by("name"), required=False)
    job = forms.ModelChoiceField(queryset=Job.objects.select_related("company").order_by("title"), required=False)

    # Blank choice allowed so it behaves like "(any)"
    status = forms.ChoiceField(choices=[("", "(any)")] + list(Application.STATUS), required=False)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # Dynamically narrow the Job dropdown when a company is selected
        selected_company_id = None
        if self.is_bound:
            selected_company_id = self.data.get("company") or None
        else:
            selected_company_id = (self.initial or {}).get("company")

        if selected_company_id:
            try:
                self.fields["job"].queryset = Job.objects.filter(company_id=selected_company_id).order_by("title")
            except (ValueError, TypeError):
                # If ID can't be parsed, keep the default queryset
                pass

    def clean(self):
        cleaned = super().clean()
        gmin, gmax = cleaned.get("gpa_min"), cleaned.get("gpa_max")
        if gmin is not None and gmax is not None and gmin > gmax:
            self.add_error("gpa_min", "GPA min must be ≤ GPA max.")

        ymin, ymax = cleaned.get("year_min"), cleaned.get("year_max")
        if ymin is not None and ymax is not None and ymin > ymax:
            self.add_error("year_min", "Grad year min must be ≤ max.")

        return cleaned
