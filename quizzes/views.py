from django.db import transaction
from django.db.models import Count
from django.shortcuts import get_object_or_404, redirect, render

from .forms import QuestionForm, QuizForm, make_choice_formset
from .models import Question, Quiz


# ---------- Quiz: CRUD ----------

def quiz_list(request):
    quizzes = Quiz.objects.annotate(question_count=Count("questions"))
    return render(request, "quizzes/quiz_list.html", {"quizzes": quizzes})


def quiz_detail(request, id):
    quiz = get_object_or_404(Quiz, id=id)
    questions = quiz.questions.prefetch_related("choices")
    return render(request, "quizzes/quiz_detail.html", {"quiz": quiz, "questions": questions})


def quiz_create(request):
    form = QuizForm(request.POST or None)
    if form.is_valid():
        quiz = form.save()
        return redirect("quizzes:quiz_detail", id=quiz.id)
    return render(request, "quizzes/quiz_form.html", {"form": form, "title": "New Quiz"})


def quiz_update(request, id):
    quiz = get_object_or_404(Quiz, id=id)
    form = QuizForm(request.POST or None, instance=quiz)
    if form.is_valid():
        form.save()
        return redirect("quizzes:quiz_detail", id=quiz.id)
    return render(request, "quizzes/quiz_form.html", {"form": form, "title": "Edit Quiz", "quiz": quiz})


def quiz_delete(request, id):
    quiz = get_object_or_404(Quiz, id=id)
    if request.method == "POST":
        quiz.delete()  # also deletes its questions and answers (on_delete=CASCADE)
        return redirect("quizzes:quiz_list")
    return render(request, "quizzes/confirm_delete.html", {
        "object_name": quiz.title,
        "what": "quiz",
        "warning": "All its questions and answers will be deleted too.",
        "quiz": quiz,
    })


# ---------- Question (with its answers): CRUD ----------

def _save_question(request, quiz, question=None):
    """Shared by create and update: one Question form + its answer rows."""
    existing = question.choices.count() if question else 0
    ChoiceFormSet = make_choice_formset(extra=max(0, 4 - existing))

    form = QuestionForm(request.POST or None, instance=question)
    formset = ChoiceFormSet(request.POST or None, instance=question or Question(quiz=quiz))

    if request.method == "POST" and form.is_valid() and formset.is_valid():
        with transaction.atomic():  # save question + answers together, or nothing
            question = form.save(commit=False)
            question.quiz = quiz
            question.save()
            formset.instance = question
            formset.save()
        return redirect("quizzes:quiz_detail", id=quiz.id)

    return render(request, "quizzes/question_form.html", {
        "quiz": quiz,
        "form": form,
        "formset": formset,
        "title": "Edit Question" if question else "New Question",
    })


def question_create(request, quiz_id):
    quiz = get_object_or_404(Quiz, id=quiz_id)
    return _save_question(request, quiz)


def question_update(request, id):
    question = get_object_or_404(Question, id=id)
    return _save_question(request, question.quiz, question)


def question_delete(request, id):
    question = get_object_or_404(Question, id=id)
    quiz = question.quiz
    if request.method == "POST":
        question.delete()
        return redirect("quizzes:quiz_detail", id=quiz.id)
    return render(request, "quizzes/confirm_delete.html", {
        "object_name": question.text,
        "what": "question",
        "warning": "Its answers will be deleted too.",
        "quiz": quiz,
    })


# ---------- Take the quiz ----------

def quiz_take(request, id):
    quiz = get_object_or_404(Quiz, id=id)
    questions = list(quiz.questions.prefetch_related("choices"))

    if request.method != "POST":
        return render(request, "quizzes/quiz_take.html", {"quiz": quiz, "questions": questions})

    # Grade: each radio group is named "q<question id>" and its value is the chosen answer id
    results = []
    score = 0
    for question in questions:
        picked_id = request.POST.get(f"q{question.id}")
        picked = next((c for c in question.choices.all() if str(c.id) == picked_id), None)
        correct = next((c for c in question.choices.all() if c.is_correct), None)
        is_right = picked is not None and picked == correct
        score += is_right
        results.append({"question": question, "picked": picked, "correct": correct, "is_right": is_right})

    total = len(questions)
    percent = round(score * 100 / total) if total else 0
    return render(request, "quizzes/quiz_result.html", {
        "quiz": quiz, "results": results, "score": score, "total": total, "percent": percent,
    })
