from django.contrib.auth.models import User, Group
from django.test import TestCase
from django.urls import reverse

from core.models import Classes, Students


class GroupRequiredAccessTests(TestCase):
    """core.views.main is decorated with @login_required and group_required
    ('student') (core/decorators.py); this exercises that gate end-to-end
    through the real URL."""

    @classmethod
    def setUpTestData(cls):
        cls.klass = Classes.objects.create(number='5A')
        cls.student_group = Group.objects.create(name='student')

        cls.student_user = User.objects.create_user('student1', password='pw')
        cls.student_user.groups.add(cls.student_group)
        Students.objects.create(user=cls.student_user, name='Student One', user_class=cls.klass,
                                 year_of_study='2024-2025')

        cls.other_user = User.objects.create_user('other1', password='pw')

        cls.superuser = User.objects.create_superuser('admin1', password='pw')
        Students.objects.create(user=cls.superuser, name='Admin as student', user_class=cls.klass,
                                 year_of_study='2024-2025')

    def test_anonymous_is_redirected_to_login(self):
        response = self.client.get(reverse('core:main'))
        self.assertEqual(response.status_code, 302)
        self.assertIn('/form', response.url)

    def test_user_in_student_group_can_access(self):
        self.client.login(username='student1', password='pw')
        response = self.client.get(reverse('core:main'))
        self.assertEqual(response.status_code, 200)

    def test_user_without_student_group_is_redirected(self):
        self.client.login(username='other1', password='pw')
        response = self.client.get(reverse('core:main'))
        self.assertEqual(response.status_code, 302)

    def test_superuser_bypasses_group_check(self):
        self.client.login(username='admin1', password='pw')
        response = self.client.get(reverse('core:main'))
        self.assertEqual(response.status_code, 200)
