import re

from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.utils import timezone

from .models import StudentProfile, Task, TaskAssignment


def _split_full_name(full_name):
    parts = full_name.strip().split(None, 1)
    first_name = parts[0] if parts else ''
    last_name = parts[1] if len(parts) > 1 else ''
    return first_name[:150], last_name[:150]


def _validate_phone(phone):
    cleaned = phone.strip()
    if not re.fullmatch(r'[\d+\-\s()]{7,15}', cleaned):
        raise ValidationError('Enter a valid phone number (7 to 15 digits).')
    digits_only = re.sub(r'\D', '', cleaned)
    if len(digits_only) < 7:
        raise ValidationError('Phone number must contain at least 7 digits.')
    return cleaned


class LoginForm(forms.Form):
    username = forms.CharField(
        max_length=150,
        widget=forms.TextInput(
            attrs={
                'class': 'form-control',
                'placeholder': 'Enter your username',
                'autocomplete': 'username',
                'required': True,
            }
        ),
    )
    password = forms.CharField(
        widget=forms.PasswordInput(
            attrs={
                'class': 'form-control',
                'placeholder': 'Enter your password',
                'autocomplete': 'current-password',
                'required': True,
            }
        ),
    )


class StudentCreateForm(forms.ModelForm):
    username = forms.CharField(
        max_length=150,
        widget=forms.TextInput(
            attrs={
                'class': 'form-control',
                'placeholder': 'e.g. john_doe',
                'required': True,
            }
        ),
    )
    password = forms.CharField(
        widget=forms.PasswordInput(
            attrs={
                'class': 'form-control',
                'placeholder': 'Minimum 8 characters',
                'required': True,
            }
        ),
    )
    confirm_password = forms.CharField(
        widget=forms.PasswordInput(
            attrs={
                'class': 'form-control',
                'placeholder': 'Re-enter password',
                'required': True,
            }
        ),
    )

    class Meta:
        model = StudentProfile
        fields = [
            'student_id',
            'full_name',
            'email',
            'phone_number',
            'course_name',
            'joining_date',
            'account_status',
        ]
        widgets = {
            'student_id': forms.TextInput(
                attrs={'class': 'form-control', 'placeholder': 'e.g. STU-101', 'required': True}
            ),
            'full_name': forms.TextInput(
                attrs={'class': 'form-control', 'placeholder': 'Full name', 'required': True}
            ),
            'email': forms.EmailInput(
                attrs={'class': 'form-control', 'placeholder': 'student@example.com', 'required': True}
            ),
            'phone_number': forms.TextInput(
                attrs={'class': 'form-control', 'placeholder': 'e.g. 9876543210', 'required': True}
            ),
            'course_name': forms.TextInput(
                attrs={'class': 'form-control', 'placeholder': 'e.g. Python Full Stack', 'required': True}
            ),
            'joining_date': forms.DateInput(
                attrs={'class': 'form-control', 'type': 'date', 'required': True}
            ),
            'account_status': forms.Select(attrs={'class': 'form-select'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['joining_date'].initial = timezone.localdate()

    def clean_username(self):
        username = self.cleaned_data['username'].strip()
        if User.objects.filter(username__iexact=username).exists():
            raise ValidationError('This username is already taken.')
        return username

    def clean_student_id(self):
        student_id = self.cleaned_data['student_id'].strip().upper()
        if StudentProfile.objects.filter(student_id__iexact=student_id).exists():
            raise ValidationError('A student with this Student ID already exists.')
        return student_id

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        if StudentProfile.objects.filter(email__iexact=email).exists():
            raise ValidationError('This email address is already registered.')
        return email

    def clean_phone_number(self):
        return _validate_phone(self.cleaned_data['phone_number'])

    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get('password')
        confirm_password = cleaned_data.get('confirm_password')

        if password and confirm_password:
            if password != confirm_password:
                self.add_error('confirm_password', 'Passwords do not match.')
            else:
                temp_user = User(
                    username=cleaned_data.get('username', ''),
                    email=cleaned_data.get('email', ''),
                )
                try:
                    validate_password(password, user=temp_user)
                except ValidationError as exc:
                    self.add_error('password', exc)
        return cleaned_data

    def save(self, commit=True):
        profile = super().save(commit=False)
        first_name, last_name = _split_full_name(profile.full_name)
        user = User.objects.create_user(
            username=self.cleaned_data['username'],
            email=profile.email,
            password=self.cleaned_data['password'],
            first_name=first_name,
            last_name=last_name,
            is_staff=False,
            is_superuser=False,
            is_active=(profile.account_status == StudentProfile.STATUS_ACTIVE),
        )
        profile.user = user
        if commit:
            profile.save()
        return profile


class StudentEditForm(forms.ModelForm):
    new_password = forms.CharField(
        required=False,
        widget=forms.PasswordInput(
            attrs={
                'class': 'form-control',
                'placeholder': 'Leave blank to keep current password',
            }
        ),
        help_text='Optional. Fill only if you want to reset the student password.',
    )
    confirm_password = forms.CharField(
        required=False,
        widget=forms.PasswordInput(
            attrs={
                'class': 'form-control',
                'placeholder': 'Confirm new password',
            }
        ),
    )

    class Meta:
        model = StudentProfile
        fields = [
            'student_id',
            'full_name',
            'email',
            'phone_number',
            'course_name',
            'joining_date',
            'account_status',
        ]
        widgets = {
            'student_id': forms.TextInput(attrs={'class': 'form-control', 'required': True}),
            'full_name': forms.TextInput(attrs={'class': 'form-control', 'required': True}),
            'email': forms.EmailInput(attrs={'class': 'form-control', 'required': True}),
            'phone_number': forms.TextInput(attrs={'class': 'form-control', 'required': True}),
            'course_name': forms.TextInput(attrs={'class': 'form-control', 'required': True}),
            'joining_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date', 'required': True}),
            'account_status': forms.Select(attrs={'class': 'form-select'}),
        }

    def clean_student_id(self):
        student_id = self.cleaned_data['student_id'].strip().upper()
        qs = StudentProfile.objects.filter(student_id__iexact=student_id).exclude(pk=self.instance.pk)
        if qs.exists():
            raise ValidationError('A student with this Student ID already exists.')
        return student_id

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        qs = StudentProfile.objects.filter(email__iexact=email).exclude(pk=self.instance.pk)
        if qs.exists():
            raise ValidationError('This email address is already registered.')
        return email

    def clean_phone_number(self):
        return _validate_phone(self.cleaned_data['phone_number'])

    def clean(self):
        cleaned_data = super().clean()
        new_password = cleaned_data.get('new_password')
        confirm_password = cleaned_data.get('confirm_password')

        if new_password or confirm_password:
            if new_password != confirm_password:
                self.add_error('confirm_password', 'Passwords do not match.')
            else:
                try:
                    validate_password(new_password, user=self.instance.user)
                except ValidationError as exc:
                    self.add_error('new_password', exc)
        return cleaned_data

    def save(self, commit=True):
        profile = super().save(commit=False)
        user = profile.user
        first_name, last_name = _split_full_name(profile.full_name)
        user.first_name = first_name
        user.last_name = last_name
        user.email = profile.email
        user.is_active = profile.account_status == StudentProfile.STATUS_ACTIVE

        new_password = self.cleaned_data.get('new_password')
        if new_password:
            user.set_password(new_password)

        if commit:
            user.save()
            profile.save()
        return profile


class TaskCreateForm(forms.Form):
    title = forms.CharField(
        max_length=150,
        widget=forms.TextInput(
            attrs={'class': 'form-control', 'placeholder': 'Enter task title', 'required': True}
        ),
    )
    description = forms.CharField(
        widget=forms.Textarea(
            attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': 'Describe the task instructions and expected outcome',
                'required': True,
            }
        ),
    )
    student = forms.ModelChoiceField(
        queryset=StudentProfile.objects.filter(account_status=StudentProfile.STATUS_ACTIVE),
        empty_label='-- Select Student --',
        label='Assigned Student',
        widget=forms.Select(attrs={'class': 'form-select', 'required': True}),
    )
    assigned_date = forms.DateField(
        initial=timezone.localdate,
        widget=forms.DateInput(attrs={'class': 'form-control', 'type': 'date', 'required': True}),
    )
    due_date = forms.DateField(
        widget=forms.DateInput(attrs={'class': 'form-control', 'type': 'date', 'required': True}),
    )
    status = forms.ChoiceField(
        choices=TaskAssignment.STATUS_CHOICES,
        initial=TaskAssignment.STATUS_PENDING,
        label='Task Status',
        widget=forms.Select(attrs={'class': 'form-select'}),
    )

    def clean(self):
        cleaned_data = super().clean()
        assigned_date = cleaned_data.get('assigned_date')
        due_date = cleaned_data.get('due_date')
        if assigned_date and due_date and due_date < assigned_date:
            self.add_error('due_date', 'Due date cannot be earlier than the assigned date.')
        return cleaned_data


class TaskEditForm(forms.Form):
    title = forms.CharField(
        max_length=150,
        widget=forms.TextInput(attrs={'class': 'form-control', 'required': True}),
    )
    description = forms.CharField(
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 4, 'required': True}),
    )
    student = forms.ModelChoiceField(
        queryset=StudentProfile.objects.all(),
        empty_label='-- Select Student --',
        label='Assigned Student',
        widget=forms.Select(attrs={'class': 'form-select', 'required': True}),
    )
    assigned_date = forms.DateField(
        widget=forms.DateInput(attrs={'class': 'form-control', 'type': 'date', 'required': True}),
    )
    due_date = forms.DateField(
        widget=forms.DateInput(attrs={'class': 'form-control', 'type': 'date', 'required': True}),
    )
    status = forms.ChoiceField(
        choices=TaskAssignment.STATUS_CHOICES,
        label='Task Status',
        widget=forms.Select(attrs={'class': 'form-select'}),
    )

    def __init__(self, *args, assignment=None, **kwargs):
        self.assignment = assignment
        super().__init__(*args, **kwargs)

    def clean(self):
        cleaned_data = super().clean()
        assigned_date = cleaned_data.get('assigned_date')
        due_date = cleaned_data.get('due_date')
        student = cleaned_data.get('student')

        if assigned_date and due_date and due_date < assigned_date:
            self.add_error('due_date', 'Due date cannot be earlier than the assigned date.')

        if self.assignment and student:
            duplicate = TaskAssignment.objects.filter(
                task=self.assignment.task,
                student=student,
            ).exclude(pk=self.assignment.pk)
            if duplicate.exists():
                self.add_error(
                    'student',
                    'This task is already assigned to the selected student.',
                )
        return cleaned_data


class TaskAssignForm(forms.ModelForm):
    class Meta:
        model = TaskAssignment
        fields = ['task', 'student', 'assigned_date', 'status']
        labels = {
            'task': 'Select Existing Task',
            'student': 'Assign to Student',
            'status': 'Initial Status',
        }
        widgets = {
            'task': forms.Select(attrs={'class': 'form-select', 'required': True}),
            'student': forms.Select(attrs={'class': 'form-select', 'required': True}),
            'assigned_date': forms.DateInput(
                attrs={'class': 'form-control', 'type': 'date', 'required': True}
            ),
            'status': forms.Select(attrs={'class': 'form-select'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['task'].queryset = Task.objects.all()
        self.fields['student'].queryset = StudentProfile.objects.filter(
            account_status=StudentProfile.STATUS_ACTIVE
        )
        self.fields['assigned_date'].initial = timezone.localdate()

    def clean(self):
        cleaned_data = super().clean()
        task = cleaned_data.get('task')
        student = cleaned_data.get('student')
        assigned_date = cleaned_data.get('assigned_date')

        if task and student:
            if TaskAssignment.objects.filter(task=task, student=student).exists():
                raise ValidationError('This task is already assigned to the selected student.')

        if task and assigned_date and task.due_date < assigned_date:
            self.add_error(
                'assigned_date',
                f'Assigned date cannot be after the task due date ({task.due_date}).',
            )
        return cleaned_data


class StudentTaskStatusForm(forms.ModelForm):
    class Meta:
        model = TaskAssignment
        fields = ['status']
        labels = {'status': 'Update Task Status'}
        widgets = {
            'status': forms.Select(attrs={'class': 'form-select'}),
        }
