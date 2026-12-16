"""Metadata-only regressions, including cross-length aliases and scoped name ambiguity."""
import unittest
from .fma_attribution import EXTRA,URLS,compare

FLAGS=(True,True,False,False)


class Attribution(unittest.TestCase):
    def test_license_collision_and_cross_length(self):
        rows={1:(1,'one','w',URLS[0],FLAGS),2:(2,'two','x',EXTRA,FLAGS),
              3:(3,'three','y',EXTRA,FLAGS),4:(4,'four','z',EXTRA,FLAGS)}
        full={1:'aa',2:'bb',3:'cc',4:'dd',5:'ee'}
        cut={1:'ff',2:'aa',3:'ee',4:'hh',5:'jj'}
        names={k:v[:2] for k,v in rows.items()}
        out=compare(rows,set(),set(),full,cut,names)
        self.assertEqual(out['union_all_names']['repeated_digest'],3)
        self.assertEqual(out['union_all_names']['conflicting_license'],2)
        self.assertEqual(out['by3_all_names']['unambiguous']['tracks'],1)

    def test_wider_name_universe_only_affects_ambiguity(self):
        rows={1:(1,'one','t',URLS[0],FLAGS),2:(2,'one','a',EXTRA,FLAGS)}
        names={k:v[:2] for k,v in rows.items()}
        out=compare(rows,set(),set(),{1:'a',2:'b'},{1:'c',2:'d'},names)
        self.assertEqual(out['original_label_universe']['unambiguous']['tracks'],1)
        self.assertEqual(out['original_all_names']['unambiguous']['tracks'],0)
        self.assertEqual(out['union_all_names']['flagged'],0)
        self.assertEqual(out['union_all_names']['unmarked']['tracks'],2)

    def test_one_artist_with_multiple_license_versions(self):
        rows={1:(7,'one','a',URLS[0],FLAGS),2:(7,'one','b',EXTRA,FLAGS)}
        keys={k:v[:2] for k,v in rows.items()}
        out=compare(rows,set(),set(),{1:'a',2:'b'},{1:'a',2:'b'},keys)
        union=out['union_all_names']
        self.assertEqual(union['repeated_digest'],0)
        self.assertEqual(union['unambiguous'],dict(tracks=2,artist_ids=1,name_keys=1))


if __name__=='__main__':
    unittest.main()
