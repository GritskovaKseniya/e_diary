from datetime import date, time

from django.contrib.auth.models import User
from django.test import TestCase

from core.models import Classes, Students, Teachers, Lessons, TimeSlot, OneLesson, Grade, DateSlot, GradeType
from parent.utils import get_grades_for_quarter_p


class GetGradesForQuarterPTests(TestCase):
    """parent/utils.py:get_grades_for_quarter_p is the parent-facing
    equivalent of core/utils.py:get_grades_for_quarter2 (same GPA
    calculation, looked up by student directly instead of by user)."""

    @classmethod
    def setUpTestData(cls):
        cls.klass = Classes.objects.create(number='5A')
        cls.student = Students.objects.create(
            user=User.objects.create_user('student1'), name='Student One', user_class=cls.klass,
            year_of_study='2024-2025')
        cls.teacher = Teachers.objects.create(user=User.objects.create_user('teacher1'), name='Teacher One')
        cls.lesson = Lessons.objects.create(name='Math')
        cls.slot = TimeSlot.objects.create(time_begin=time(9, 0), time_end=time(9, 45))

        cls.day1 = date(2024, 11, 11)
        cls.day2 = date(2024, 11, 12)
        lesson1 = OneLesson.objects.create(date=cls.day1, lesson_time=cls.slot, lesson=cls.lesson,
                                           teacher=cls.teacher, a_class=cls.klass)
        lesson2 = OneLesson.objects.create(date=cls.day2, lesson_time=cls.slot, lesson=cls.lesson,
                                           teacher=cls.teacher, a_class=cls.klass)
        Grade.objects.create(student=cls.student, lesson=lesson1, grade=3, grade_type=GradeType.lesson_work)
        Grade.objects.create(student=cls.student, lesson=lesson2, grade=5, grade_type=GradeType.control_test)

        cls.lessons_qs = [{'lesson__name': 'Math'}]
        cls.quarter = DateSlot(quarter_number=1, date_begin=cls.day1, date_end=cls.day2)

    def test_gpa_averages_the_students_grades(self):
        result = get_grades_for_quarter_p(self.lessons_qs, self.quarter, self.student)
        self.assertEqual(len(result), 1)
        # Grades 3 and 5 -> average 4.0
        self.assertEqual(result[0]['GPA'], 4.0)

    def test_grades_are_attributed_to_the_right_day(self):
        result = get_grades_for_quarter_p(self.lessons_qs, self.quarter, self.student)
        days_and_grades = result[0]['days_and_grades']
        day1_grades = next(d for d in days_and_grades if d['date'] == self.day1)['grades']
        day2_grades = next(d for d in days_and_grades if d['date'] == self.day2)['grades']
        self.assertEqual(day1_grades, [{'type': GradeType.lesson_work, 'value': 3}])
        self.assertEqual(day2_grades, [{'type': GradeType.control_test, 'value': 5}])
