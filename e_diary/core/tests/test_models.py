from django.test import TestCase

from core.models import GradeType, norm_view_for, from_str_to_choise


class GradeTypeHelperTests(TestCase):
    """norm_view_for/from_str_to_choise duplicate what GradeType (a Django
    IntegerChoices) already provides via .label - these just lock down that
    they still agree with GradeType.choices."""

    def test_norm_view_for_matches_choices_label(self):
        for value, label in GradeType.choices:
            self.assertEqual(norm_view_for(value), label)

    def test_from_str_to_choise_is_inverse_of_norm_view_for(self):
        for value, label in GradeType.choices:
            self.assertEqual(from_str_to_choise(label), value)
