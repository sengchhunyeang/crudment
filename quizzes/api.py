"""JSON API used by the single-page quiz app (templates/quizzes/app.html).

Every view returns JSON, so the page can update itself with fetch() - no page reloads.
"""
import json

from django.db import transaction
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, render
from django.views.decorators.http import require_http_methods

from .models import Choice, Question, Quiz


def app(request):
    """The single web page. Everything else happens through the API below."""
    return render(request, "quizzes/app.html")


# ---------- helpers ----------

def body(request):
    try:
        return json.loads(request.body or "{}")
    except json.JSONDecodeError:
        return {}


def error(message, status=400):
    return JsonResponse({"error": message}, status=status)


def quiz_json(quiz, with_questions=False):
    data = {
        "id": quiz.id,
        "title": quiz.title,
        "subject": quiz.subject,
        "description": quiz.description,
    }
    if with_questions:
        data["questions"] = [question_json(q) for q in quiz.questions.prefetch_related("choices")]
    else:
        data["question_count"] = quiz.questions.count()
    return data


def question_json(question):
    return {
        "id": question.id,
        "text": question.text,
        "choices": [{"id": c.id, "text": c.text, "is_correct": c.is_correct} for c in question.choices.all()],
    }


def clean_quiz(data):
    title = str(data.get("title", "")).strip()
    subject = str(data.get("subject", "")).strip()
    if not title or not subject:
        return None, "Title and subject are required."
    return {"title": title, "subject": subject, "description": str(data.get("description", "")).strip()}, None


def clean_question(data):
    """Same rules as the normal form: question text, >= 2 answers, exactly 1 correct."""
    text = str(data.get("text", "")).strip()
    choices = [
        {"text": str(c.get("text", "")).strip(), "is_correct": bool(c.get("is_correct"))}
        for c in data.get("choices", [])
    ]
    choices = [c for c in choices if c["text"]]  # ignore empty answer boxes
    if not text:
        return None, "Write the question."
    if len(choices) < 2:
        return None, "Add at least 2 answers."
    if sum(c["is_correct"] for c in choices) != 1:
        return None, "Tick exactly 1 correct answer."
    return {"text": text, "choices": choices}, None


def save_question(question, cleaned):
    with transaction.atomic():
        question.text = cleaned["text"]
        question.save()
        question.choices.all().delete()  # simplest: replace all answers
        Choice.objects.bulk_create(Choice(question=question, **c) for c in cleaned["choices"])
    return question_json(question)


# ---------- quizzes ----------

@require_http_methods(["GET", "POST"])
def quizzes(request):
    if request.method == "GET":
        return JsonResponse({"quizzes": [quiz_json(q) for q in Quiz.objects.all()]})
    cleaned, err = clean_quiz(body(request))
    if err:
        return error(err)
    quiz = Quiz.objects.create(**cleaned)
    return JsonResponse(quiz_json(quiz, with_questions=True), status=201)


@require_http_methods(["GET", "PUT", "DELETE"])
def quiz(request, id):
    quiz = get_object_or_404(Quiz, id=id)
    if request.method == "DELETE":
        quiz.delete()
        return JsonResponse({"deleted": id})
    if request.method == "PUT":
        cleaned, err = clean_quiz(body(request))
        if err:
            return error(err)
        for field, value in cleaned.items():
            setattr(quiz, field, value)
        quiz.save()
    return JsonResponse(quiz_json(quiz, with_questions=True))


@require_http_methods(["POST"])
def grade(request, id):
    """Body: {"answers": {"<question id>": <choice id>, ...}}"""
    quiz = get_object_or_404(Quiz, id=id)
    answers = body(request).get("answers", {})
    results, score = [], 0
    questions = list(quiz.questions.prefetch_related("choices"))
    for q in questions:
        correct = next((c.id for c in q.choices.all() if c.is_correct), None)
        picked = answers.get(str(q.id))
        picked = int(picked) if str(picked).isdigit() else None
        score += picked is not None and picked == correct
        results.append({"question": q.id, "picked": picked, "correct": correct})
    total = len(questions)
    return JsonResponse({
        "score": score,
        "total": total,
        "percent": round(score * 100 / total) if total else 0,
        "results": results,
    })


# ---------- questions ----------

@require_http_methods(["POST"])
def questions(request, quiz_id):
    quiz = get_object_or_404(Quiz, id=quiz_id)
    cleaned, err = clean_question(body(request))
    if err:
        return error(err)
    return JsonResponse(save_question(Question(quiz=quiz), cleaned), status=201)


@require_http_methods(["PUT", "DELETE"])
def question(request, id):
    question = get_object_or_404(Question, id=id)
    if request.method == "DELETE":
        question.delete()
        return JsonResponse({"deleted": id})
    cleaned, err = clean_question(body(request))
    if err:
        return error(err)
    return JsonResponse(save_question(question, cleaned))
