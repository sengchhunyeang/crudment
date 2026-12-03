from django.contrib import admin

from .models import Student


@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = ["id", "name", "class_name", "score", "created_at"]
    search_fields = ["name", "class_name"]
