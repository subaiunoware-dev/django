from django.contrib.auth.models import User
from django.db import models
from django.utils import timezone


class StudentProfile(models.Model):
    STATUS_ACTIVE = 'Active'
    STATUS_INACTIVE = 'Inactive'
    STATUS_CHOICES = [
        (STATUS_ACTIVE, 'Active'),
        (STATUS_INACTIVE, 'Inactive'),
    ]

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='student_profile',
    )
    student_id = models.CharField(max_length=20, unique=True)
    full_name = models.CharField(max_length=120)
    email = models.EmailField(unique=True)
    phone_number = models.CharField(max_length=15)
    course_name = models.CharField(max_length=120)
    joining_date = models.DateField(default=timezone.localdate)
    account_status = models.CharField(
        max_length=10,
        choices=STATUS_CHOICES,
        default=STATUS_ACTIVE,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['student_id']
        verbose_name = 'Student Profile'
        verbose_name_plural = 'Student Profiles'

    def __str__(self):
        return f"{self.student_id} - {self.full_name}"

    @property
    def is_active_account(self):
        return self.account_status == self.STATUS_ACTIVE

    @property
    def status_badge_class(self):
        return 'success' if self.is_active_account else 'secondary'


class Task(models.Model):
    title = models.CharField(max_length=150)
    description = models.TextField()
    assigned_date = models.DateField(default=timezone.localdate)
    due_date = models.DateField()
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='created_tasks',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Task'
        verbose_name_plural = 'Tasks'

    def __str__(self):
        return self.title


class TaskAssignment(models.Model):
    STATUS_PENDING = 'Pending'
    STATUS_IN_PROGRESS = 'In Progress'
    STATUS_COMPLETED = 'Completed'
    STATUS_CHOICES = [
        (STATUS_PENDING, 'Pending'),
        (STATUS_IN_PROGRESS, 'In Progress'),
        (STATUS_COMPLETED, 'Completed'),
    ]

    task = models.ForeignKey(
        Task,
        on_delete=models.CASCADE,
        related_name='assignments',
    )
    student = models.ForeignKey(
        StudentProfile,
        on_delete=models.CASCADE,
        related_name='task_assignments',
    )
    assigned_date = models.DateField(default=timezone.localdate)
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default=STATUS_PENDING,
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-assigned_date', '-id']
        verbose_name = 'Task Assignment'
        verbose_name_plural = 'Task Assignments'
        constraints = [
            models.UniqueConstraint(
                fields=['task', 'student'],
                name='unique_task_student_assignment',
            )
        ]

    def __str__(self):
        return f"{self.task.title} -> {self.student.student_id} ({self.status})"

    @property
    def is_overdue(self):
        return (
            self.status != self.STATUS_COMPLETED
            and self.task.due_date < timezone.localdate()
        )

    @property
    def status_badge_class(self):
        badge_map = {
            self.STATUS_PENDING: 'warning',
            self.STATUS_IN_PROGRESS: 'info',
            self.STATUS_COMPLETED: 'success',
        }
        return badge_map.get(self.status, 'secondary')
