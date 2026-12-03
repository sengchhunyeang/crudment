from django.core.paginator import Paginator
from django.db.models import Q
from django.http import Http404
from django.shortcuts import redirect, render

from .forms import StudentForm
from .models import Student


def student_list(request):
    q = request.GET.get("q", "").strip()  # text typed in the search box
    students = Student.objects.all()
    if q:
        # match name OR class, case-insensitive, anywhere in the text
        search = Q(name__icontains=q) | Q(class_name__icontains=q)
        if q.isdigit():
            search |= Q(id=int(q))  # a number also matches the exact ID
        students = students.filter(search)

    paginator = Paginator(students, 10)  # 10 students per page
    page_obj = paginator.get_page(request.GET.get("page"))
    context = {
        "title": "Student List",
        "q": q,
        "students": page_obj,
        "page_obj": page_obj,
        "page_range": paginator.get_elided_page_range(page_obj.number, on_each_side=2, on_ends=1),
    }
    return render(request, "students/student_list.html", context)


def student_detail(request, id):
    # id comes from the URL: students/details/<int:id>/
    try:
        student = Student.objects.get(id=id)  # get exactly one student
    except Student.DoesNotExist:
        raise Http404("Student not found")
    return render(request, "students/student_detail.html", {"student": student})


def student_create(request):
    if request.method == "POST":
        form = StudentForm(request.POST)
        if form.is_valid():
            student = form.save()
            return redirect("students:student_detail", id=student.id)
    else:
        form = StudentForm()
    return render(request, "students/student_form.html", {"form": form})
