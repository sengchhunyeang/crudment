from django.urls import path

from . import api, views

app_name = "quizzes"

urlpatterns = [
    # Quiz CRUD
    path("", views.quiz_list, name="quiz_list"),
    path("create/", views.quiz_create, name="quiz_create"),
    path("<int:id>/", views.quiz_detail, name="quiz_detail"),
    path("<int:id>/edit/", views.quiz_update, name="quiz_update"),
    path("<int:id>/delete/", views.quiz_delete, name="quiz_delete"),

    # Take the quiz
    path("<int:id>/take/", views.quiz_take, name="quiz_take"),

    # Question CRUD (answers are edited together with their question)
    path("<int:quiz_id>/questions/create/", views.question_create, name="question_create"),
    path("questions/<int:id>/edit/", views.question_update, name="question_update"),
    path("questions/<int:id>/delete/", views.question_delete, name="question_delete"),

    # Single web page version (everything on one page, no reloads)
    path("app/", api.app, name="app"),
    path("api/quizzes/", api.quizzes, name="api_quizzes"),
    path("api/quizzes/<int:id>/", api.quiz, name="api_quiz"),
    path("api/quizzes/<int:id>/grade/", api.grade, name="api_grade"),
    path("api/quizzes/<int:quiz_id>/questions/", api.questions, name="api_questions"),
    path("api/questions/<int:id>/", api.question, name="api_question"),
]
