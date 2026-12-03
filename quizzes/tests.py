import json

from django.test import TestCase
from django.urls import reverse

from .models import Choice, Question, Quiz


def answer_rows(texts, correct_index, prefix="choices", existing_ids=None):
    """Build the POST data for the answer rows of the question form."""
    existing_ids = existing_ids or []
    data = {
        f"{prefix}-TOTAL_FORMS": str(len(texts)),
        f"{prefix}-INITIAL_FORMS": str(len(existing_ids)),
        f"{prefix}-MIN_NUM_FORMS": "0",
        f"{prefix}-MAX_NUM_FORMS": "6",
    }
    for i, text in enumerate(texts):
        data[f"{prefix}-{i}-text"] = text
        if i < len(existing_ids):
            data[f"{prefix}-{i}-id"] = str(existing_ids[i])
        if i == correct_index:
            data[f"{prefix}-{i}-is_correct"] = "on"
    return data


class QuizCrudTests(TestCase):
    def test_create_read_update_delete_quiz(self):
        # Create
        r = self.client.post(reverse("quizzes:quiz_create"), {"title": "Times tables", "subject": "Math"})
        quiz = Quiz.objects.get()
        self.assertRedirects(r, reverse("quizzes:quiz_detail", args=[quiz.id]))
        # Read
        self.assertContains(self.client.get(reverse("quizzes:quiz_list")), "Times tables")
        # Update
        self.client.post(reverse("quizzes:quiz_update", args=[quiz.id]), {"title": "Multiplication", "subject": "Math"})
        quiz.refresh_from_db()
        self.assertEqual(quiz.title, "Multiplication")
        # Delete (GET shows confirm page, POST deletes)
        self.assertContains(self.client.get(reverse("quizzes:quiz_delete", args=[quiz.id])), "Yes, delete")
        self.client.post(reverse("quizzes:quiz_delete", args=[quiz.id]))
        self.assertFalse(Quiz.objects.exists())


class QuestionCrudTests(TestCase):
    def setUp(self):
        self.quiz = Quiz.objects.create(title="Times tables", subject="Math")

    def test_create_question_with_answers(self):
        data = {"text": "What is 3 x 5?", **answer_rows(["15", "9", "36", ""], correct_index=0)}
        r = self.client.post(reverse("quizzes:question_create", args=[self.quiz.id]), data)
        self.assertRedirects(r, reverse("quizzes:quiz_detail", args=[self.quiz.id]))
        q = Question.objects.get()
        self.assertEqual([c.text for c in q.choices.all()], ["15", "9", "36"])  # empty row ignored
        self.assertEqual(q.correct_choice().text, "15")

    def test_must_tick_exactly_one_correct(self):
        data = {"text": "What is 3 x 5?", **answer_rows(["15", "9", "36", ""], correct_index=None)}
        r = self.client.post(reverse("quizzes:question_create", args=[self.quiz.id]), data)
        self.assertContains(r, "Tick exactly 1 correct answer.")
        self.assertFalse(Question.objects.exists())

    def test_needs_at_least_two_answers(self):
        data = {"text": "What is 3 x 5?", **answer_rows(["15", "", "", ""], correct_index=0)}
        r = self.client.post(reverse("quizzes:question_create", args=[self.quiz.id]), data)
        self.assertContains(r, "Add at least 2 answers.")

    def test_update_and_delete_question(self):
        q = Question.objects.create(quiz=self.quiz, text="What is 3 x 5?")
        ids = [Choice.objects.create(question=q, text=t, is_correct=(t == "15")).id for t in ["15", "9", "36"]]
        # Update: change text and one answer, add a 4th answer
        data = {"text": "What is 5 x 3?", **answer_rows(["15", "8", "36", "53"], 0, existing_ids=ids)}
        r = self.client.post(reverse("quizzes:question_update", args=[q.id]), data)
        self.assertRedirects(r, reverse("quizzes:quiz_detail", args=[self.quiz.id]))
        q.refresh_from_db()
        self.assertEqual(q.text, "What is 5 x 3?")
        self.assertEqual([c.text for c in q.choices.all()], ["15", "8", "36", "53"])
        # Delete
        self.client.post(reverse("quizzes:question_delete", args=[q.id]))
        self.assertFalse(Question.objects.exists())
        self.assertFalse(Choice.objects.exists())  # answers deleted too


class TakeQuizTests(TestCase):
    def test_grading(self):
        quiz = Quiz.objects.create(title="Times tables", subject="Math")
        q1 = Question.objects.create(quiz=quiz, text="3 x 5?")
        right1 = Choice.objects.create(question=q1, text="15", is_correct=True)
        Choice.objects.create(question=q1, text="9")
        q2 = Question.objects.create(quiz=quiz, text="6 x 6?")
        Choice.objects.create(question=q2, text="36", is_correct=True)
        wrong2 = Choice.objects.create(question=q2, text="12")
        q3 = Question.objects.create(quiz=quiz, text="2 x 2?")
        Choice.objects.create(question=q3, text="4", is_correct=True)

        self.assertContains(self.client.get(reverse("quizzes:quiz_take", args=[quiz.id])), 'type="radio"')
        r = self.client.post(reverse("quizzes:quiz_take", args=[quiz.id]), {
            f"q{q1.id}": right1.id,   # right
            f"q{q2.id}": wrong2.id,   # wrong
            # q3 not answered
        })
        self.assertEqual(r.context["score"], 1)
        self.assertEqual(r.context["total"], 3)
        self.assertContains(r, "1 / 3")
        self.assertContains(r, "You did not answer this question.")


class SinglePageApiTests(TestCase):
    """The JSON API behind /quizzes/app/."""

    def call(self, method, url, data=None):
        return getattr(self.client, method)(url, data=json.dumps(data or {}), content_type="application/json")

    def test_page_loads(self):
        self.assertContains(self.client.get(reverse("quizzes:app")), "Quiz App")

    def test_full_crud_and_grading(self):
        # Create quiz
        r = self.call("post", reverse("quizzes:api_quizzes"), {"title": "Times tables", "subject": "Math"})
        self.assertEqual(r.status_code, 201)
        quiz_id = r.json()["id"]
        # Update quiz
        r = self.call("put", reverse("quizzes:api_quiz", args=[quiz_id]), {"title": "Multiplication", "subject": "Math"})
        self.assertEqual(r.json()["title"], "Multiplication")
        # Create question: 15 (correct), 9, 36, plus an empty row that is ignored
        url = reverse("quizzes:api_questions", args=[quiz_id])
        answers = [{"text": "15", "is_correct": True}, {"text": "9"}, {"text": "36"}, {"text": ""}]
        r = self.call("post", url, {"text": "What is 3 x 5?", "choices": answers})
        self.assertEqual(r.status_code, 201)
        question = r.json()
        self.assertEqual([c["text"] for c in question["choices"]], ["15", "9", "36"])
        # Validation errors
        r = self.call("post", url, {"text": "Q", "choices": [{"text": "1"}, {"text": "2"}]})
        self.assertEqual(r.json()["error"], "Tick exactly 1 correct answer.")
        r = self.call("post", url, {"text": "Q", "choices": [{"text": "1", "is_correct": True}]})
        self.assertEqual(r.json()["error"], "Add at least 2 answers.")
        # Update question
        answers[1]["text"] = "8"
        r = self.call("put", reverse("quizzes:api_question", args=[question["id"]]), {"text": "What is 5 x 3?", "choices": answers})
        self.assertEqual(r.json()["text"], "What is 5 x 3?")
        choices = r.json()["choices"]
        # Grade: pick the wrong answer "8"
        r = self.call("post", reverse("quizzes:api_grade", args=[quiz_id]), {"answers": {str(question["id"]): choices[1]["id"]}})
        self.assertEqual((r.json()["score"], r.json()["total"]), (0, 1))
        # Read list
        self.assertEqual(self.client.get(reverse("quizzes:api_quizzes")).json()["quizzes"][0]["question_count"], 1)
        # Delete question, then quiz
        self.call("delete", reverse("quizzes:api_question", args=[question["id"]]))
        self.assertFalse(Question.objects.exists())
        self.call("delete", reverse("quizzes:api_quiz", args=[quiz_id]))
        self.assertFalse(Quiz.objects.exists())
