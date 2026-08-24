from datetime import date, time

from django.contrib.auth.models import User
from django.test import TestCase

from core.models import Classes, Teachers, Lessons, TimeSlot, OneLesson
from teacher.utils import get_timetable, get_timetable_week


class TeacherTimetableTests(TestCase):
    """teacher/utils.py:get_timetable is a near-duplicate of
    core/utils.py:get_timetable, keyed by teacher (via user) instead of by
    class. Covers the same 7-slot-day shape plus the id/date/class fields
    this version additionally exposes for the gradebook UI."""

    @classmethod
    def setUpTestData(cls):
        cls.teacher_user = User.objects.create_user('teacher1')
        cls.teacher = Teachers.objects.create(user=cls.teacher_user, name='Teacher One')
        cls.klass = Classes.objects.create(number='5A')
        cls.lesson = Lessons.objects.create(name='Math')
        cls.slot = TimeSlot.objects.create(time_begin=time(9, 0), time_end=time(9, 45))
        cls.day = date(2024, 11, 11)
        cls.one_lesson = OneLesson.objects.create(
            date=cls.day, lesson_time=cls.slot, lesson=cls.lesson, teacher=cls.teacher, a_class=cls.klass,
            homework='p. 42', comment_teacher='bring calculator')

    def test_empty_slots_use_placeholder_title(self):
        timetable = get_timetable(date(2024, 11, 12), self.teacher_user)
        self.assertTrue(all(slot['title'] == 'нет урока' for slot in timetable))
        self.assertTrue(all(slot['id'] is None for slot in timetable))

    def test_scheduled_slot_is_filled_in(self):
        timetable = get_timetable(self.day, self.teacher_user)
        slot = next(s for s in timetable if s['time'] == '09:00-09:45')
        self.assertEqual(slot['class'], '5A')
        self.assertEqual(slot['homework'], 'p. 42')
        self.assertEqual(slot['comment'], 'bring calculator')
        self.assertEqual(slot['id'], self.one_lesson.id)

    def test_get_timetable_week_covers_monday_to_friday(self):
        # 2024-11-13 is a Wednesday in the same week as self.day (Monday).
        week = get_timetable_week(date(2024, 11, 13), self.teacher_user)
        self.assertEqual(len(week), 5)
        monday_entry = week[0]
        monday_lesson = next(s for s in monday_entry['lessons'] if s['time'] == '09:00-09:45')
        self.assertEqual(monday_lesson['class'], '5A')
