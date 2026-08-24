from datetime import date, time

from django.contrib.auth.models import User
from django.db import IntegrityError, transaction
from django.test import TestCase

from core.models import Classes, Students, Teachers, Lessons, TimeSlot, OneLesson, Grade, GradeType


class SchemaConstraintTests(TestCase):
    """Locks down the constraints in core/models.py: user<->profile is
    one-to-one, a class number is unique, a lesson can only carry one grade
    of a given type per student, and a teacher can't be double-booked."""

    @classmethod
    def setUpTestData(cls):
        cls.klass = Classes.objects.create(number='5A')
        cls.other_klass = Classes.objects.create(number='5B')
        cls.teacher_user = User.objects.create_user('teacher1')
        cls.teacher = Teachers.objects.create(user=cls.teacher_user, name='Teacher One')
        cls.lesson = Lessons.objects.create(name='Math')
        cls.slot = TimeSlot.objects.create(time_begin=time(9, 0), time_end=time(9, 45))
        cls.day = date(2024, 11, 11)
        cls.student_user = User.objects.create_user('student1')
        cls.student = Students.objects.create(user=cls.student_user, name='Student One', user_class=cls.klass,
                                               year_of_study='2024-2025')

    def test_a_user_can_only_have_one_students_profile(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            Students.objects.create(user=self.student_user, name='Duplicate', user_class=self.klass,
                                     year_of_study='2024-2025')

    def test_class_number_must_be_unique(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            Classes.objects.create(number='5A')

    def test_grade_is_unique_per_student_lesson_and_type(self):
        one_lesson = OneLesson.objects.create(date=self.day, lesson_time=self.slot, lesson=self.lesson,
                                              teacher=self.teacher, a_class=self.klass)
        Grade.objects.create(student=self.student, lesson=one_lesson, grade=4, grade_type=GradeType.lesson_work)
        with self.assertRaises(IntegrityError), transaction.atomic():
            Grade.objects.create(student=self.student, lesson=one_lesson, grade=5, grade_type=GradeType.lesson_work)

    def test_a_teacher_cannot_be_double_booked(self):
        OneLesson.objects.create(date=self.day, lesson_time=self.slot, lesson=self.lesson,
                                 teacher=self.teacher, a_class=self.klass)
        with self.assertRaises(IntegrityError), transaction.atomic():
            OneLesson.objects.create(date=self.day, lesson_time=self.slot, lesson=self.lesson,
                                     teacher=self.teacher, a_class=self.other_klass)
