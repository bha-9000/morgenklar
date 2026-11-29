import json
import sys
import unittest
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from generate_briefing import normalized, valid_date, validate_result, TODAY


class BriefingValidationTests(unittest.TestCase):
    def sample(self):
        return {
            'important': [{
                'category': 'WISSENSCHAFT',
                'headline': 'Neuer, unabhängig überprüfter wissenschaftlicher Fortschritt',
                'summary': 'Eine Forschungsgruppe beschreibt einen klar abgegrenzten, nachvollziehbaren Fortschritt.',
                'why_it_matters': 'Neue Überprüfungsmöglichkeiten für weitere Forschung.',
                'event_date': TODAY.isoformat(),
                'sources': [{'label': 'Primärquelle', 'url': 'https://example.org/research?id=abc'}]
            }],
            'positive': [], 'closing': 'Was heute zählt: Quellen prüfen.'
        }

    def test_removes_trackers_and_fragments(self):
        self.assertEqual(normalized('https://EXAMPLE.org/research?utm_source=ad#ref'), 'https://example.org/research')

    def test_refuses_future_dates(self):
        self.assertFalse(valid_date((TODAY + timedelta(days=1)).isoformat()))

    def test_accepts_current_date(self):
        self.assertTrue(valid_date(TODAY.isoformat()))

    def test_rejects_unsourced_web_claims(self):
        with self.assertRaises(ValueError):
            validate_result(self.sample(), set())
        with self.assertRaises(ValueError):
            validate_result(self.sample(), {'https://different.org'})

    def test_preserves_only_urls_in_search_results(self):
        article = self.sample()['important'][0]
        article['sources'].append({'label': 'Erfunden', 'url': 'https://fake.example/tale'})
        valid = validate_result(self.sample(), {normalized('https://example.org/research')})
        self.assertEqual(valid['important'][0]['sources'], [{'label': 'Primärquelle', 'url': 'https://example.org/research?id=abc'}])
        self.assertFalse(valid['demo'])

    def test_too_old_stories_filtered_out(self):
        sample=self.sample()
        sample['important'][0]['event_date']=(TODAY-timedelta(days=9)).isoformat()
        with self.assertRaises(ValueError):
            validate_result(sample, {normalized('https://example.org/research')})


if __name__ == '__main__':
    unittest.main()
