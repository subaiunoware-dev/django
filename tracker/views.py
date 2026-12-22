from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.db import transaction
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from .decorators import admin_required, is_admin_user, student_required
from .forms import (
    LoginForm,
    StudentCreateForm,
    StudentEditForm,
    StudentTaskStatusForm,
    TaskAssignForm,
    TaskCreateForm,
    TaskEditForm,
)
from .models import StudentProfile, Task, TaskAssignment


def _safe_redirect(request, fallback_url_name):
    next_url = request.POST.get('next') or request.GET.get('next')
    if next_url and url_has_allowed_host_and_scheme(
        url=next_url,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        return redirect(next_url)
    return redirect(fallback_url_name)


def _calc_percentage(completed, total):
    if total == 0:
        return 0
    return round((completed / total) * 100)


# ---------------------------------------------------------------------------
# Public & Authentication Views
# ---------------------------------------------------------------------------

def home(request):
    if request.user.is_authenticated:
        if is_admin_user(request.user):
            return redirect('admin_dashboard')
        if hasattr(request.user, 'student_profile'):
            return redirect('student_dashboard')
    return render(request, 'tracker/home.html')


def admin_login_view(request):
    if request.user.is_authenticated and is_admin_user(request.user):
        return redirect('admin_dashboard')

    form = LoginForm(request.POST or None)
    next_url = request.POST.get('next') or request.GET.get('next', '')

    if request.method == 'POST' and form.is_valid():
        username = form.cleaned_data['username'].strip()
        password = form.cleaned_data['password']
        user = authenticate(request, username=username, password=password)

        if user is None:
            messages.error(request, 'Invalid admin username or password.')
        elif not (user.is_staff or user.is_superuser):
            messages.error(
                request,
                'This account does not have admin access. Please use Student Login.',
            )
        else:
            login(request, user)
            messages.success(request, f'Welcome back, {user.username}!')
            return _safe_redirect(request, 'admin_dashboard')

    return render(
        request,
        'tracker/auth/login.html',
        {
            'form': form,
            'role_title': 'Admin Login',
            'role_subtitle': 'Sign in to manage students, tasks, and progress reports.',
            'role_type': 'admin',
            'next': next_url,
        },
    )


def student_login_view(request):
    if request.user.is_authenticated:
        if is_admin_user(request.user):
            return redirect('admin_dashboard')
        if hasattr(request.user, 'student_profile') and request.user.student_profile.is_active_account:
            return redirect('student_dashboard')

    form = LoginForm(request.POST or None)
    next_url = request.POST.get('next') or request.GET.get('next', '')

    if request.method == 'POST' and form.is_valid():
        username = form.cleaned_data['username'].strip()
        password = form.cleaned_data['password']
        user = authenticate(request, username=username, password=password)

        if user is None:
            # Show a specific message if the password is correct but the student account is inactive.
            candidate = User.objects.filter(username=username).first()
            if (
                candidate is not None
                and not candidate.is_active
                and hasattr(candidate, 'student_profile')
                and candidate.check_password(password)
            ):
                messages.error(
                    request,
                    'Your student account is inactive. Please contact the administrator.',
                )
            else:
                messages.error(request, 'Invalid student username or password.')
        elif is_admin_user(user):
            messages.error(
                request,
                'Admin accounts must sign in through the Admin Login page.',
            )
        elif not hasattr(user, 'student_profile'):
            messages.error(request, 'No student profile is linked to this account.')
        elif not user.student_profile.is_active_account:
            messages.error(
                request,
                'Your student account is inactive. Please contact the administrator.',
            )
        else:
            login(request, user)
            messages.success(request, f'Welcome, {user.student_profile.full_name}!')
            return _safe_redirect(request, 'student_dashboard')

    return render(
        request,
        'tracker/auth/login.html',
        {
            'form': form,
            'role_title': 'Student Login',
            'role_subtitle': 'Sign in to view your assigned tasks and track your progress.',
            'role_type': 'student',
            'next': next_url,
        },
    )


@require_POST
def logout_view(request):
    logout(request)
    messages.info(request, 'You have been logged out successfully.')
    return redirect('home')


# ---------------------------------------------------------------------------
# Admin Panel Views
# ---------------------------------------------------------------------------

@admin_required
def admin_dashboard(request):
    total_students = StudentProfile.objects.count()
    active_students = StudentProfile.objects.filter(
        account_status=StudentProfile.STATUS_ACTIVE
    ).count()

    assignments = TaskAssignment.objects.all()
    total_tasks = assignments.count()
    pending_tasks = assignments.filter(status=TaskAssignment.STATUS_PENDING).count()
    in_progress_tasks = assignments.filter(status=TaskAssignment.STATUS_IN_PROGRESS).count()
    completed_tasks = assignments.filter(status=TaskAssignment.STATUS_COMPLETED).count()
    completion_rate = _calc_percentage(completed_tasks, total_tasks)

    recent_assignments = TaskAssignment.objects.select_related('task', 'student')[:6]
    recent_students = StudentProfile.objects.order_by('-created_at')[:5]

    chart_data = {
        'labels': ['Pending', 'In Progress', 'Completed'],
        'values': [pending_tasks, in_progress_tasks, completed_tasks],
    }

    return render(
        request,
        'tracker/admin/dashboard.html',
        {
            'total_students': total_students,
            'active_students': active_students,
            'total_tasks': total_tasks,
            'pending_tasks': pending_tasks,
            'in_progress_tasks': in_progress_tasks,
            'completed_tasks': completed_tasks,
            'completion_rate': completion_rate,
            'recent_assignments': recent_assignments,
            'recent_students': recent_students,
            'chart_data': chart_data,
        },
    )


@admin_required
def student_list(request):
    search_query = request.GET.get('q', '').strip()
    status_filter = request.GET.get('status', '').strip()

    students = StudentProfile.objects.annotate(
        total_tasks=Count('task_assignments'),
        completed_tasks=Count(
            'task_assignments',
            filter=Q(task_assignments__status=TaskAssignment.STATUS_COMPLETED),
        ),
    )

    if search_query:
        students = students.filter(
            Q(student_id__icontains=search_query)
            | Q(full_name__icontains=search_query)
            | Q(email__icontains=search_query)
            | Q(course_name__icontains=search_query)
        )

    if status_filter in (StudentProfile.STATUS_ACTIVE, StudentProfile.STATUS_INACTIVE):
        students = students.filter(account_status=status_filter)

    students = students.order_by('student_id')

    return render(
        request,
        'tracker/admin/student_list.html',
        {
            'students': students,
            'search_query': search_query,
            'status_filter': status_filter,
        },
    )


@admin_required
def student_add(request):
    form = StudentCreateForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        with transaction.atomic():
            student = form.save()
        messages.success(
            request,
            f'Student "{student.full_name}" ({student.student_id}) has been added.',
        )
        return redirect('student_list')

    return render(
        request,
        'tracker/admin/student_form.html',
        {
            'form': form,
            'page_title': 'Add New Student',
            'submit_label': 'Create Student',
            'is_edit': False,
        },
    )


@admin_required
def student_detail(request, pk):
    student = get_object_or_404(StudentProfile.objects.select_related('user'), pk=pk)
    assignments = student.task_assignments.select_related('task')

    total_tasks = assignments.count()
    pending_tasks = assignments.filter(status=TaskAssignment.STATUS_PENDING).count()
    in_progress_tasks = assignments.filter(status=TaskAssignment.STATUS_IN_PROGRESS).count()
    completed_tasks = assignments.filter(status=TaskAssignment.STATUS_COMPLETED).count()
    completion_rate = _calc_percentage(completed_tasks, total_tasks)

    return render(
        request,
        'tracker/admin/student_detail.html',
        {
            'student': student,
            'assignments': assignments,
            'total_tasks': total_tasks,
            'pending_tasks': pending_tasks,
            'in_progress_tasks': in_progress_tasks,
            'completed_tasks': completed_tasks,
            'completion_rate': completion_rate,
        },
    )


@admin_required
def student_edit(request, pk):
    student = get_object_or_404(StudentProfile.objects.select_related('user'), pk=pk)
    form = StudentEditForm(request.POST or None, instance=student)

    if request.method == 'POST' and form.is_valid():
        with transaction.atomic():
            form.save()
        messages.success(request, f'Student "{student.full_name}" has been updated.')
        return redirect('student_detail', pk=student.pk)

    return render(
        request,
        'tracker/admin/student_form.html',
        {
            'form': form,
            'student': student,
            'page_title': f'Edit Student: {student.student_id}',
            'submit_label': 'Save Changes',
            'is_edit': True,
        },
    )


@admin_required
@require_POST
def student_delete(request, pk):
    student = get_object_or_404(StudentProfile.objects.select_related('user'), pk=pk)
    student_name = student.full_name
    student_id = student.student_id
    with transaction.atomic():
        student.user.delete()  # Cascades to StudentProfile and TaskAssignment.
    messages.success(request, f'Student "{student_name}" ({student_id}) has been deleted.')
    return redirect('student_list')


@admin_required
def task_list(request):
    search_query = request.GET.get('q', '').strip()
    status_filter = request.GET.get('status', '').strip()
    student_filter = request.GET.get('student', '').strip()

    assignments = TaskAssignment.objects.select_related('task', 'student')

    if search_query:
        assignments = assignments.filter(
            Q(task__title__icontains=search_query)
            | Q(task__description__icontains=search_query)
            | Q(student__full_name__icontains=search_query)
            | Q(student__student_id__icontains=search_query)
        )

    valid_statuses = {choice[0] for choice in TaskAssignment.STATUS_CHOICES}
    if status_filter in valid_statuses:
        assignments = assignments.filter(status=status_filter)

    if student_filter.isdigit():
        assignments = assignments.filter(student_id=int(student_filter))

    students = StudentProfile.objects.all()

    return render(
        request,
        'tracker/admin/task_list.html',
        {
            'assignments': assignments,
            'students': students,
            'search_query': search_query,
            'status_filter': status_filter,
            'student_filter': student_filter,
            'status_choices': TaskAssignment.STATUS_CHOICES,
        },
    )


@admin_required
def task_add(request):
    form = TaskCreateForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        with transaction.atomic():
            task = Task.objects.create(
                title=form.cleaned_data['title'].strip(),
                description=form.cleaned_data['description'].strip(),
                assigned_date=form.cleaned_data['assigned_date'],
                due_date=form.cleaned_data['due_date'],
                created_by=request.user,
            )
            TaskAssignment.objects.create(
                task=task,
                student=form.cleaned_data['student'],
                assigned_date=form.cleaned_data['assigned_date'],
                status=form.cleaned_data['status'],
            )
        messages.success(request, f'Task "{task.title}" created and assigned successfully.')
        return redirect('task_list')

    return render(
        request,
        'tracker/admin/task_form.html',
        {
            'form': form,
            'page_title': 'Create & Assign Task',
            'submit_label': 'Create Task',
            'is_edit': False,
        },
    )


@admin_required
def task_assign(request):
    form = TaskAssignForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        assignment = form.save()
        messages.success(
            request,
            f'Task "{assignment.task.title}" assigned to {assignment.student.full_name}.',
        )
        return redirect('task_list')

    return render(
        request,
        'tracker/admin/task_assign.html',
        {'form': form},
    )


@admin_required
def task_edit(request, pk):
    assignment = get_object_or_404(
        TaskAssignment.objects.select_related('task', 'student'),
        pk=pk,
    )
    initial_data = {
        'title': assignment.task.title,
        'description': assignment.task.description,
        'student': assignment.student,
        'assigned_date': assignment.assigned_date,
        'due_date': assignment.task.due_date,
        'status': assignment.status,
    }
    form = TaskEditForm(
        request.POST or None,
        initial=initial_data,
        assignment=assignment,
    )

    if request.method == 'POST' and form.is_valid():
        with transaction.atomic():
            task = assignment.task
            task.title = form.cleaned_data['title'].strip()
            task.description = form.cleaned_data['description'].strip()
            task.due_date = form.cleaned_data['due_date']
            task.save()

            assignment.student = form.cleaned_data['student']
            assignment.assigned_date = form.cleaned_data['assigned_date']
            assignment.status = form.cleaned_data['status']
            assignment.save()

        messages.success(request, f'Task "{task.title}" updated successfully.')
        return redirect('task_list')

    return render(
        request,
        'tracker/admin/task_form.html',
        {
            'form': form,
            'assignment': assignment,
            'page_title': f'Edit Task: {assignment.task.title}',
            'submit_label': 'Save Changes',
            'is_edit': True,
        },
    )


@admin_required
@require_POST
def task_delete(request, pk):
    assignment = get_object_or_404(TaskAssignment.objects.select_related('task'), pk=pk)
    task = assignment.task
    task_title = task.title

    with transaction.atomic():
        assignment.delete()
        if not task.assignments.exists():
            task.delete()

    messages.success(request, f'Task "{task_title}" has been deleted.')
    return redirect('task_list')


@admin_required
def progress_reports(request):
    course_filter = request.GET.get('course', '').strip()
    status_filter = request.GET.get('status', '').strip()

    students_qs = StudentProfile.objects.annotate(
        total_tasks=Count('task_assignments'),
        pending_tasks=Count(
            'task_assignments',
            filter=Q(task_assignments__status=TaskAssignment.STATUS_PENDING),
        ),
        in_progress_tasks=Count(
            'task_assignments',
            filter=Q(task_assignments__status=TaskAssignment.STATUS_IN_PROGRESS),
        ),
        completed_tasks=Count(
            'task_assignments',
            filter=Q(task_assignments__status=TaskAssignment.STATUS_COMPLETED),
        ),
    )

    if course_filter:
        students_qs = students_qs.filter(course_name=course_filter)

    if status_filter in (StudentProfile.STATUS_ACTIVE, StudentProfile.STATUS_INACTIVE):
        students_qs = students_qs.filter(account_status=status_filter)

    report_rows = []
    overall_total = 0
    overall_pending = 0
    overall_in_progress = 0
    overall_completed = 0

    for student in students_qs:
        rate = _calc_percentage(student.completed_tasks, student.total_tasks)
        student.completion_rate = rate
        report_rows.append(student)
        overall_total += student.total_tasks
        overall_pending += student.pending_tasks
        overall_in_progress += student.in_progress_tasks
        overall_completed += student.completed_tasks

    courses = (
        StudentProfile.objects.values_list('course_name', flat=True)
        .distinct()
        .order_by('course_name')
    )

    chart_data = {
        'labels': [row.student_id for row in report_rows[:12]],
        'completed': [row.completed_tasks for row in report_rows[:12]],
        'in_progress': [row.in_progress_tasks for row in report_rows[:12]],
        'pending': [row.pending_tasks for row in report_rows[:12]],
    }

    return render(
        request,
        'tracker/admin/reports.html',
        {
            'report_rows': report_rows,
            'courses': courses,
            'course_filter': course_filter,
            'status_filter': status_filter,
            'overall_total': overall_total,
            'overall_pending': overall_pending,
            'overall_in_progress': overall_in_progress,
            'overall_completed': overall_completed,
            'overall_rate': _calc_percentage(overall_completed, overall_total),
            'chart_data': chart_data,
        },
    )


# ---------------------------------------------------------------------------
# Student Panel Views
# ---------------------------------------------------------------------------

@student_required
def student_dashboard(request):
    student = request.user.student_profile
    assignments = student.task_assignments.select_related('task')

    total_tasks = assignments.count()
    completed_tasks = assignments.filter(status=TaskAssignment.STATUS_COMPLETED).count()
    pending_tasks = assignments.filter(status=TaskAssignment.STATUS_PENDING).count()
    in_progress_tasks = assignments.filter(status=TaskAssignment.STATUS_IN_PROGRESS).count()
    completion_rate = _calc_percentage(completed_tasks, total_tasks)

    recent_assignments = assignments[:6]

    chart_data = {
        'labels': ['Pending', 'In Progress', 'Completed'],
        'values': [pending_tasks, in_progress_tasks, completed_tasks],
    }

    return render(
        request,
        'tracker/student/dashboard.html',
        {
            'student': student,
            'total_tasks': total_tasks,
            'completed_tasks': completed_tasks,
            'pending_tasks': pending_tasks,
            'in_progress_tasks': in_progress_tasks,
            'completion_rate': completion_rate,
            'recent_assignments': recent_assignments,
            'chart_data': chart_data,
        },
    )


@student_required
def student_profile(request):
    student = request.user.student_profile
    assignments = student.task_assignments.all()
    total_tasks = assignments.count()
    completed_tasks = assignments.filter(status=TaskAssignment.STATUS_COMPLETED).count()

    return render(
        request,
        'tracker/student/profile.html',
        {
            'student': student,
            'total_tasks': total_tasks,
            'completed_tasks': completed_tasks,
            'completion_rate': _calc_percentage(completed_tasks, total_tasks),
        },
    )


@student_required
def student_tasks(request):
    student = request.user.student_profile
    status_filter = request.GET.get('status', '').strip()
    search_query = request.GET.get('q', '').strip()

    assignments = student.task_assignments.select_related('task')

    if search_query:
        assignments = assignments.filter(
            Q(task__title__icontains=search_query)
            | Q(task__description__icontains=search_query)
        )

    valid_statuses = {choice[0] for choice in TaskAssignment.STATUS_CHOICES}
    if status_filter in valid_statuses:
        assignments = assignments.filter(status=status_filter)

    return render(
        request,
        'tracker/student/tasks.html',
        {
            'student': student,
            'assignments': assignments,
            'status_filter': status_filter,
            'search_query': search_query,
            'status_choices': TaskAssignment.STATUS_CHOICES,
        },
    )


@student_required
def student_task_detail(request, pk):
    student = request.user.student_profile
    assignment = get_object_or_404(
        TaskAssignment.objects.select_related('task'),
        pk=pk,
        student=student,
    )
    form = StudentTaskStatusForm(request.POST or None, instance=assignment)

    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(
            request,
            f'Status for "{assignment.task.title}" updated to "{assignment.status}".',
        )
        return redirect('student_task_detail', pk=assignment.pk)

    return render(
        request,
        'tracker/student/task_detail.html',
        {
            'student': student,
            'assignment': assignment,
            'form': form,
        },
    )


@student_required
@require_POST
def student_task_update_status(request, pk):
    student = request.user.student_profile
    assignment = get_object_or_404(
        TaskAssignment.objects.select_related('task'),
        pk=pk,
        student=student,
    )
    form = StudentTaskStatusForm(request.POST, instance=assignment)

    if form.is_valid():
        form.save()
        messages.success(
            request,
            f'Status for "{assignment.task.title}" updated to "{assignment.status}".',
        )
    else:
        messages.error(request, 'Invalid status selected.')

    return _safe_redirect(request, 'student_tasks')
