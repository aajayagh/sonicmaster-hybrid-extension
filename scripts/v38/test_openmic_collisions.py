"""Tests of manifest joins, independent of the local metadata cache."""
import unittest
from .openmic_collisions import pairs, parse, report


class ManifestTests(unittest.TestCase):
    def test_exact_key_not_prefix(self):
        header = ',md5\n'
        row = '000001_13,'+'f'*32+'\n'
        key = {'000001_13'}
        self.assertEqual(parse(header+row,key), {'000001_13':'f'*32})
        for text in (header,header+row*2,header+row.replace('_13','_26'),header+row[:-3],
                     header+row.replace('ff','0z'),row):
            with self.assertRaises(ValueError):
                parse(text,key)

    def test_group_not_pair_count(self):
        self.assertEqual(pairs({'a':1,'b':1,'c':1,'d':2}),{('a','b'),('a','c'),('b','c')})

    def test_join_on_source_and_keep_all_comparators(self):
        a,b,c='000001_1','000002_2','000003_3'
        data=report({a,c},{b},{a:'x',b:'y',c:'z'},{a:'p',b:'p',c:'p'},
                    {1:'i',2:'j',3:'i',4:'j'}, {1:'a',2:'a',3:'b',4:'b'}, {1,4})
        self.assertEqual(data['feature_file'],dict(pairs=3,ids=3,ids_with_license_field=1,
                                                  crossing_example_splits=2))
        self.assertEqual(data['feature_and_full']['crossing_example_splits'],0)
        self.assertEqual(data['feature_and_large']['crossing_example_splits'],1)
        self.assertEqual(data['full_without_feature']['ids'],0)
        self.assertEqual(data['feature_without_full']['pairs'],2)
        self.assertEqual(data['audio_file']['pairs'],0)

    def test_disallow_shared_keys_or_ambiguous_prefix(self):
        a,b='000001_1','000001_2'
        for left,right in (({a,b},{b}),({a},{b})):
            with self.assertRaises(ValueError):
                report(left,right,{a:'x',b:'y'},{a:'p',b:'q'},{1:'i'},{1:'k'},set())
