from django import forms
from django.forms import inlineformset_factory

from .models import Choice, Question, Quiz


class QuizForm(forms.ModelForm):
    class Meta:
        model = Quiz
        fields = ["title", "subject", "description"]
        widgets = {"description": forms.Textarea(attrs={"rows": 3})}


class QuestionForm(forms.ModelForm):
    class Meta:
        model = Question
        fields = ["text"]
        labels = {"text": "Question"}


class BaseChoiceFormSet(forms.BaseInlineFormSet):
    """Checks the answers as a group: at least 2 answers, exactly 1 correct."""

    def clean(self):
        super().clean()
        if any(self.errors):
            return
        answers = [
            f.cleaned_data
            for f in self.forms
            if f.cleaned_data.get("text") and not f.cleaned_data.get("DELETE")
        ]
        if len(answers) < 2:
            raise forms.ValidationError("Add at least 2 answers.")
        correct = sum(1 for a in answers if a.get("is_correct"))
        if correct != 1:
            raise forms.ValidationError("Tick exactly 1 correct answer.")


def make_choice_formset(extra=4):
    """A set of answer rows (Choice forms) shown under a Question form.

    extra = how many empty rows to show. New question: 4. Editing: enough to reach 4.
    """
    return inlineformset_factory(
        Question,
        Choice,
        formset=BaseChoiceFormSet,
        fields=["text", "is_correct"],
        labels={"text": "Answer", "is_correct": "Correct"},
        extra=extra,
        max_num=6,
        can_delete=True,
    )
