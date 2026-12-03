from django import forms

from .models import Student


class StudentForm(forms.ModelForm):
    class Meta:
        model = Student
        fields = ["name", "class_name", "score"]
        widgets = {
            "score": forms.NumberInput(attrs={"min": 0, "max": 100, "step": "0.01"}),
        }

    def clean_score(self):
        score = self.cleaned_data["score"]
        if not 0 <= score <= 100:
            raise forms.ValidationError("Score must be between 0 and 100.")
        return score
