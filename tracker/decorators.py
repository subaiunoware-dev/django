from functools import wraps

from django.contrib import messages
from django.contrib.auth import logout
from django.shortcuts import redirect
from django.urls import reverse


def is_admin_user(user):
    return user.is_authenticated and (user.is_staff or user.is_superuser)


def admin_required(view_func):
    """Restrict access to authenticated admin/staff users only."""

    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            messages.warning(request, 'Please log in as an administrator to continue.')
            login_url = reverse('admin_login')
            return redirect(f'{login_url}?next={request.path}')

        if not is_admin_user(request.user):
            messages.error(request, 'Access denied. Students cannot access admin pages.')
            if hasattr(request.user, 'student_profile'):
                return redirect('student_dashboard')
            return redirect('home')

        return view_func(request, *args, **kwargs)

    return wrapper


def student_required(view_func):
    """Restrict access to authenticated active students only."""

    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            messages.warning(request, 'Please log in with your student account to continue.')
            login_url = reverse('student_login')
            return redirect(f'{login_url}?next={request.path}')

        if is_admin_user(request.user):
            messages.info(request, 'You are signed in as an administrator.')
            return redirect('admin_dashboard')

        student_profile = getattr(request.user, 'student_profile', None)
        if student_profile is None:
            logout(request)
            messages.error(request, 'No student profile is linked to this account.')
            return redirect('student_login')

        if not student_profile.is_active_account:
            logout(request)
            messages.error(
                request,
                'Your student account is inactive. Please contact the administrator.',
            )
            return redirect('student_login')

        return view_func(request, *args, **kwargs)

    return wrapper
