from django.contrib import admin

from .models import StudentProfile, Task, TaskAssignment


@admin.register(StudentProfile)
class StudentProfileAdmin(admin.ModelAdmin):
    list_display = (
        'student_id',
        'full_name',
        'email',
        'course_name',
        'joining_date',
        'account_status',
    )
    list_filter = ('account_status', 'course_name')
    search_fields = ('student_id', 'full_name', 'email', 'course_name')


@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    list_display = ('title', 'assigned_date', 'due_date', 'created_by', 'created_at')
    list_filter = ('assigned_date', 'due_date')
    search_fields = ('title', 'description')


@admin.register(TaskAssignment)
class TaskAssignmentAdmin(admin.ModelAdmin):
    list_display = ('task', 'student', 'assigned_date', 'status', 'updated_at')
    list_filter = ('status', 'assigned_date')
    search_fields = ('task__title', 'student__student_id', 'student__full_name')
