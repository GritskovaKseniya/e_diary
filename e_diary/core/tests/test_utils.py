from datetime import date, time

from django.contrib.auth.models import User
from django.test import TestCase

from core.models import Classes, Students, Teachers, Lessons, TimeSlot, OneLesson, Grade, DateSlot, GradeType
from core.utils import (
    get_quarter, get_quarter_days, get_week, get_week_date, get_week_with_weekday,
    get_date_to_string, get_date_to_string_for_grade, first_and_last_weekday_string,
    get_grades_for_week, get_grades_for_quarter,
)


class GetQuarterTests(TestCase):
    """core.utils.get_quarter() maps an arbitrary date to the school quarter
    (DateSlot) it falls in, including the holiday gaps between quarters and
    summer before/after the school year."""

    @classmethod
    def setUpTestData(cls):
        cls.q1 = DateSlot.objects.create(quarter_number=1, date_begin=date(2024, 9, 1), date_end=date(2024, 10, 27))
        cls.q2 = DateSlot.objects.create(quarter_number=2, date_begin=date(2024, 11, 5), date_end=date(2024, 12, 29))
        cls.q3 = DateSlot.objects.create(quarter_number=3, date_begin=date(2025, 1, 13), date_end=date(2025, 3, 21))
        cls.q4 = DateSlot.objects.create(quarter_number=4, date_begin=date(2025, 3, 31), date_end=date(2025, 5, 24))

    def test_date_inside_each_quarter(self):
        self.assertEqual(get_quarter(date(2024, 9, 15)), self.q1)
        self.assertEqual(get_quarter(date(2024, 11, 20)), self.q2)
        self.assertEqual(get_quarter(date(2025, 2, 1)), self.q3)
        self.assertEqual(get_quarter(date(2025, 4, 15)), self.q4)

    def test_autumn_break_between_q1_and_q2_resolves_to_q1(self):
        # 2024-10-30 is after Q1 ends (10-27) and before Q2 begins (11-05).
        self.assertEqual(get_quarter(date(2024, 10, 30)), self.q1)

    def test_winter_break_between_q2_and_q3_resolves_to_q2(self):
        self.assertEqual(get_quarter(date(2025, 1, 1)), self.q2)

    def test_spring_break_between_q3_and_q4_resolves_to_q3(self):
        self.assertEqual(get_quarter(date(2025, 3, 25)), self.q3)

    def test_before_school_year_defaults_to_q1(self):
        self.assertEqual(get_quarter(date(2024, 8, 1)), self.q1)

    def test_after_school_year_defaults_to_q4(self):
        self.assertEqual(get_quarter(date(2025, 7, 1)), self.q4)

    def test_integer_input_looks_up_by_quarter_number(self):
        self.assertEqual(get_quarter(3), self.q3)


class GetQuarterDaysTests(TestCase):
    def test_returns_one_entry_per_day_inclusive(self):
        quarter = DateSlot(quarter_number=1, date_begin=date(2024, 9, 1), date_end=date(2024, 9, 3))
        days = get_quarter_days(quarter)
        self.assertEqual(
            [d['date'] for d in days],
            ['01.09.2024', '02.09.2024', '03.09.2024'],
        )


class WeekHelpersTests(TestCase):
    """The week-boundary helpers in core/utils.py all key off date.weekday(),
    with Monday=0. 2024-11-13 is a Wednesday, so the containing week runs
    Mon 2024-11-11 through Sun 2024-11-17."""

    wednesday = date(2024, 11, 13)

    def test_get_week_returns_monday_to_sunday(self):
        week = get_week(self.wednesday)
        self.assertEqual(week[0], date(2024, 11, 11))
        self.assertEqual(week[-1], date(2024, 11, 17))
        self.assertEqual(len(week), 7)

    def test_get_week_date_formats_range(self):
        self.assertEqual(get_week_date(self.wednesday), '11.11.2024-17.11.2024')

    def test_first_and_last_weekday_string_matches_get_week_date(self):
        week = get_week(self.wednesday)
        self.assertEqual(first_and_last_weekday_string(week), '11.11.2024-17.11.2024')

    def test_get_date_to_string_for_grade(self):
        self.assertEqual(get_date_to_string_for_grade(date(2024, 11, 11)), 'понедельник 11.11.2024')
        self.assertEqual(get_date_to_string_for_grade(self.wednesday), 'среда 13.11.2024')

    def test_get_week_with_weekday(self):
        week = get_week_with_weekday(self.wednesday)
        self.assertEqual(len(week), 7)
        self.assertEqual(week[0]['date'], 'понедельник 11.11.2024')
        self.assertEqual(week[2]['date'], 'среда 13.11.2024')

    def test_get_date_to_string_uses_accusative_weekday_forms(self):
        # Distinct from get_date_to_string_for_grade: this one is used on the
        # homework page and uses grammatically different weekday forms
        # (accusative case) for everything except monday/thursday.
        self.assertEqual(get_date_to_string(self.wednesday), 'среду 13.11.2024')


class GradeCalculationTests(TestCase):
    """get_grades_for_week / get_grades_for_quarter compute a per-lesson GPA
    from Grade rows tied to OneLesson occurrences on specific dates."""

    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user('student1')
        cls.klass = Classes.objects.create(number='5A')
        cls.student = Students.objects.create(user=cls.user, name='Student One', user_class=cls.klass,
                                               year_of_study='2024-2025')
        cls.teacher_user = User.objects.create_user('teacher1')
        cls.teacher = Teachers.objects.create(user=cls.teacher_user, name='Teacher One')
        cls.lesson = Lessons.objects.create(name='Math')
        cls.slot = TimeSlot.objects.create(time_begin=time(9, 0), time_end=time(9, 45))

        cls.monday = date(2024, 11, 11)
        cls.tuesday = date(2024, 11, 12)
        cls.one_lesson_mon = OneLesson.objects.create(
            date=cls.monday, lesson_time=cls.slot, lesson=cls.lesson, teacher=cls.teacher, a_class=cls.klass)
        cls.one_lesson_tue = OneLesson.objects.create(
            date=cls.tuesday, lesson_time=cls.slot, lesson=cls.lesson, teacher=cls.teacher, a_class=cls.klass)

        Grade.objects.create(student=cls.student, lesson=cls.one_lesson_mon, grade=4,
                              grade_type=GradeType.lesson_work)
        Grade.objects.create(student=cls.student, lesson=cls.one_lesson_tue, grade=5,
                              grade_type=GradeType.test)

        cls.lessons_qs = [{'lesson__name': 'Math'}]

    def test_get_grades_for_week_collects_grades_per_day(self):
        week = get_week(self.monday)[:5]  # Mon-Fri, as views.py always does
        result = get_grades_for_week(self.lessons_qs, week, self.user)
        self.assertEqual(len(result), 1)
        days_and_grades = result[0]['days_and_grades']
        monday_grades = next(d for d in days_and_grades if d['date'] == self.monday)['grades']
        tuesday_grades = next(d for d in days_and_grades if d['date'] == self.tuesday)['grades']
        self.assertEqual(monday_grades, [{'type': GradeType.lesson_work, 'value': 4}])
        self.assertEqual(tuesday_grades, [{'type': GradeType.test, 'value': 5}])

    def test_get_grades_for_quarter_computes_gpa(self):
        quarter = DateSlot(quarter_number=1, date_begin=self.monday, date_end=self.tuesday)
        result = get_grades_for_quarter(self.lessons_qs, quarter, self.user)
        self.assertEqual(len(result), 1)
        # Two grades, 4 and 5 -> average 4.5
        self.assertEqual(result[0]['GPA'], 4.5)
