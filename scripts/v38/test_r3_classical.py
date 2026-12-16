"""Check exact-match metadata policy. These tests neither select titles nor open recordings."""
import unittest
from .r3_classical import comparisons


class CatalogLabels(unittest.TestCase):
    def test_preserve_spelling_and_credit_multiplicity(self):
        music=[dict(source=x,composition='Allegro') for x in [' Paul  ', 'Paul','Museopen']]
        original=[dict(artist='PAUL',title='Andante'),dict(artist='Musopen',title='Overture')]
        out=comparisons(music,original,{'unrelated'},{'allegro'})
        self.assertEqual(out['common_source_artist_labels'],1)
        self.assertEqual((out['musicnet_rows_at_intersection'],out['musopen_rows_at_intersection']),(2,1))
        self.assertEqual(out['musicnet_exact_museopen'],1)
        self.assertEqual(out['musicnet_exact_musopen'],0)
        self.assertEqual(out['musicnet_composition_rows_matching_known_titles'],3)
        self.assertEqual(out['musopen_artist_rows_matching_known_credits'],0)

    def test_do_not_treat_missing_information_as_an_artist(self):
        with self.assertRaisesRegex(ValueError,'blank credit'):
            comparisons([dict(source='',composition='w')],[dict(artist='B',title='T')],set(),set())
