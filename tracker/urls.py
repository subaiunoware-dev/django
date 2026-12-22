from django.urls import path

from . import views

urlpatterns = [
    # Public & Auth
    path('', views.home, name='home'),
    path('admin-login/', views.admin_login_view, name='admin_login'),
    path('student-login/', views.student_login_view, name='student_login'),
    path('logout/', views.logout_view, name='logout'),

    # Admin Panel
    path('admin-panel/dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('admin-panel/students/', views.student_list, name='student_list'),
    path('admin-panel/students/add/', views.student_add, name='student_add'),
    path('admin-panel/students/<int:pk>/', views.student_detail, name='student_detail'),
    path('admin-panel/students/<int:pk>/edit/', views.student_edit, name='student_edit'),
    path('admin-panel/students/<int:pk>/delete/', views.student_delete, name='student_delete'),
    path('admin-panel/tasks/', views.task_list, name='task_list'),
    path('admin-panel/tasks/add/', views.task_add, name='task_add'),
    path('admin-panel/tasks/assign/', views.task_assign, name='task_assign'),
    path('admin-panel/tasks/<int:pk>/edit/', views.task_edit, name='task_edit'),
    path('admin-panel/tasks/<int:pk>/delete/', views.task_delete, name='task_delete'),
    path('admin-panel/reports/', views.progress_reports, name='progress_reports'),

    # Student Panel
    path('student/dashboard/', views.student_dashboard, name='student_dashboard'),
    path('student/profile/', views.student_profile, name='student_profile'),
    path('student/tasks/', views.student_tasks, name='student_tasks'),
    path('student/tasks/<int:pk>/', views.student_task_detail, name='student_task_detail'),
    path(
        'student/tasks/<int:pk>/status/',
        views.student_task_update_status,
        name='student_task_update_status',
    ),
]
