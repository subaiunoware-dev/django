from datetime import timedelta

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import StudentProfile, Task, TaskAssignment


class StudentTaskSystemTests(TestCase):
    def setUp(self):
        self.admin_user = User.objects.create_superuser(
            username='admin1',
            email='admin@example.com',
            password='StrongAdminPassword!123',
        )

        self.student_user_1 = User.objects.create_user(
            username='student1',
            email='s1@example.com',
            password='StrongStudentPassword!123',
            first_name='Alice',
            last_name='Smith',
        )
        self.student_1 = StudentProfile.objects.create(
            user=self.student_user_1,
            student_id='STU-001',
            full_name='Alice Smith',
            email='s1@example.com',
            phone_number='9876543210',
            course_name='Python Full Stack',
            joining_date=timezone.localdate(),
            account_status=StudentProfile.STATUS_ACTIVE,
        )

        self.student_user_2 = User.objects.create_user(
            username='student2',
            email='s2@example.com',
            password='StrongStudentPassword!123',
            first_name='Bob',
            last_name='Jones',
        )
        self.student_2 = StudentProfile.objects.create(
            user=self.student_user_2,
            student_id='STU-002',
            full_name='Bob Jones',
            email='s2@example.com',
            phone_number='9876543211',
            course_name='Django Basics',
            joining_date=timezone.localdate(),
            account_status=StudentProfile.STATUS_ACTIVE,
        )

        self.task = Task.objects.create(
            title='Build Login Form',
            description='Create a responsive HTML login form using Bootstrap 5.',
            assigned_date=timezone.localdate(),
            due_date=timezone.localdate() + timedelta(days=5),
            created_by=self.admin_user,
        )
        self.assignment_1 = TaskAssignment.objects.create(
            task=self.task,
            student=self.student_1,
            assigned_date=timezone.localdate(),
            status=TaskAssignment.STATUS_PENDING,
        )

    def test_public_pages_load(self):
        self.assertEqual(self.client.get(reverse('home')).status_code, 200)
        self.assertEqual(self.client.get(reverse('admin_login')).status_code, 200)
        self.assertEqual(self.client.get(reverse('student_login')).status_code, 200)

    def test_admin_login_and_dashboard(self):
        response = self.client.post(
            reverse('admin_login'),
            {'username': 'admin1', 'password': 'StrongAdminPassword!123'},
        )
        self.assertRedirects(response, reverse('admin_dashboard'))

        for url_name in ('admin_dashboard', 'student_list', 'student_add', 'task_list', 'task_add', 'task_assign', 'progress_reports'):
            page = self.client.get(reverse(url_name))
            self.assertEqual(page.status_code, 200, f'{url_name} failed to render')

    def test_student_cannot_login_via_admin_page(self):
        response = self.client.post(
            reverse('admin_login'),
            {'username': 'student1', 'password': 'StrongStudentPassword!123'},
            follow=True,
        )
        self.assertFalse(response.context['user'].is_authenticated)
        self.assertContains(response, 'does not have admin access')

    def test_student_cannot_access_admin_pages(self):
        self.client.force_login(self.student_user_1)
        response = self.client.get(reverse('admin_dashboard'))
        self.assertRedirects(response, reverse('student_dashboard'))

        response = self.client.get(reverse('student_list'))
        self.assertRedirects(response, reverse('student_dashboard'))

    def test_student_login_and_pages(self):
        response = self.client.post(
            reverse('student_login'),
            {'username': 'student1', 'password': 'StrongStudentPassword!123'},
        )
        self.assertRedirects(response, reverse('student_dashboard'))

        for url_name in ('student_dashboard', 'student_profile', 'student_tasks'):
            page = self.client.get(reverse(url_name))
            self.assertEqual(page.status_code, 200, f'{url_name} failed to render')

        detail = self.client.get(reverse('student_task_detail', args=[self.assignment_1.pk]))
        self.assertEqual(detail.status_code, 200)
        self.assertContains(detail, 'Build Login Form')

    def test_student_cannot_view_or_update_other_student_task(self):
        self.client.force_login(self.student_user_2)
        response = self.client.get(reverse('student_task_detail', args=[self.assignment_1.pk]))
        self.assertEqual(response.status_code, 404)

        response = self.client.post(
            reverse('student_task_update_status', args=[self.assignment_1.pk]),
            {'status': TaskAssignment.STATUS_COMPLETED},
        )
        self.assertEqual(response.status_code, 404)
        self.assignment_1.refresh_from_db()
        self.assertEqual(self.assignment_1.status, TaskAssignment.STATUS_PENDING)

    def test_student_can_update_own_task_status(self):
        self.client.force_login(self.student_user_1)
        response = self.client.post(
            reverse('student_task_update_status', args=[self.assignment_1.pk]),
            {'status': TaskAssignment.STATUS_IN_PROGRESS},
        )
        self.assertRedirects(response, reverse('student_tasks'))
        self.assignment_1.refresh_from_db()
        self.assertEqual(self.assignment_1.status, TaskAssignment.STATUS_IN_PROGRESS)

    def test_inactive_student_cannot_login(self):
        self.student_1.account_status = StudentProfile.STATUS_INACTIVE
        self.student_1.save()
        self.student_user_1.is_active = False
        self.student_user_1.save()

        response = self.client.post(
            reverse('student_login'),
            {'username': 'student1', 'password': 'StrongStudentPassword!123'},
            follow=True,
        )
        self.assertFalse(response.context['user'].is_authenticated)
        self.assertContains(response, 'account is inactive')

    def test_admin_can_create_edit_and_delete_student(self):
        self.client.force_login(self.admin_user)

        create_res = self.client.post(
            reverse('student_add'),
            {
                'student_id': 'stu-003',
                'full_name': 'Charlie Brown',
                'email': 'charlie@example.com',
                'phone_number': '9998887776',
                'course_name': 'Python Full Stack',
                'joining_date': str(timezone.localdate()),
                'account_status': 'Active',
                'username': 'charlie_b',
                'password': 'SafePassword!987',
                'confirm_password': 'SafePassword!987',
            },
        )
        self.assertRedirects(create_res, reverse('student_list'))
        new_student = StudentProfile.objects.get(student_id='STU-003')
        self.assertTrue(new_student.user.check_password('SafePassword!987'))

        # Edit student
        edit_res = self.client.post(
            reverse('student_edit', args=[new_student.pk]),
            {
                'student_id': 'STU-003',
                'full_name': 'Charlie Brown Jr',
                'email': 'charlie@example.com',
                'phone_number': '9998887776',
                'course_name': 'Django Mastery',
                'joining_date': str(timezone.localdate()),
                'account_status': 'Active',
            },
        )
        self.assertRedirects(edit_res, reverse('student_detail', args=[new_student.pk]))
        new_student.refresh_from_db()
        self.assertEqual(new_student.course_name, 'Django Mastery')

        # Delete student
        del_res = self.client.post(reverse('student_delete', args=[new_student.pk]))
        self.assertRedirects(del_res, reverse('student_list'))
        self.assertFalse(StudentProfile.objects.filter(pk=new_student.pk).exists())
        self.assertFalse(User.objects.filter(username='charlie_b').exists())

    def test_admin_can_create_assign_edit_and_delete_task(self):
        self.client.force_login(self.admin_user)
        today = timezone.localdate()
        due = today + timedelta(days=7)

        # Create task
        create_res = self.client.post(
            reverse('task_add'),
            {
                'title': 'MySQL Schema Design',
                'description': 'Design normalized tables.',
                'student': self.student_1.pk,
                'assigned_date': str(today),
                'due_date': str(due),
                'status': 'Pending',
            },
        )
        self.assertRedirects(create_res, reverse('task_list'))
        assignment = TaskAssignment.objects.get(task__title='MySQL Schema Design')

        # Assign existing task to student_2
        assign_res = self.client.post(
            reverse('task_assign'),
            {
                'task': assignment.task.pk,
                'student': self.student_2.pk,
                'assigned_date': str(today),
                'status': 'In Progress',
            },
        )
        self.assertRedirects(assign_res, reverse('task_list'))
        self.assertEqual(assignment.task.assignments.count(), 2)

        # Edit assignment
        edit_res = self.client.post(
            reverse('task_edit', args=[assignment.pk]),
            {
                'title': 'MySQL Schema Design v2',
                'description': 'Updated instructions.',
                'student': self.student_1.pk,
                'assigned_date': str(today),
                'due_date': str(due),
                'status': 'Completed',
            },
        )
        self.assertRedirects(edit_res, reverse('task_list'))
        assignment.refresh_from_db()
        self.assertEqual(assignment.status, 'Completed')
        self.assertEqual(assignment.task.title, 'MySQL Schema Design v2')

        # Delete first assignment; task should still exist because student_2 has it
        task_pk = assignment.task.pk
        del_res = self.client.post(reverse('task_delete', args=[assignment.pk]))
        self.assertRedirects(del_res, reverse('task_list'))
        self.assertTrue(Task.objects.filter(pk=task_pk).exists())

        # Delete second assignment; orphaned task should now be cleaned up
        other = TaskAssignment.objects.get(task_id=task_pk)
        self.client.post(reverse('task_delete', args=[other.pk]))
        self.assertFalse(Task.objects.filter(pk=task_pk).exists())

    def test_task_due_date_validation(self):
        self.client.force_login(self.admin_user)
        today = timezone.localdate()
        response = self.client.post(
            reverse('task_add'),
            {
                'title': 'Invalid Dates Task',
                'description': 'Should fail validation.',
                'student': self.student_1.pk,
                'assigned_date': str(today),
                'due_date': str(today - timedelta(days=2)),
                'status': 'Pending',
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Due date cannot be earlier than the assigned date.')
        self.assertFalse(Task.objects.filter(title='Invalid Dates Task').exists())

    def test_logout_requires_post(self):
        self.client.force_login(self.admin_user)
        self.assertEqual(self.client.get(reverse('logout')).status_code, 405)
        response = self.client.post(reverse('logout'))
        self.assertRedirects(response, reverse('home'))
