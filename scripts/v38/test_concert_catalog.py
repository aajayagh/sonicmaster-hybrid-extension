"""Synthetic metadata and object identities. No media or network."""
import hashlib
import unittest

from . import concert_catalog as c


class ConcertChecks(unittest.TestCase):
    def test_protocol_is_not_identity(self):
        refs=[prefix+'archive.org/details/One_Title' for prefix in ('','http://','https://')]
        self.assertEqual(set(map(c.archive_key,refs)),{'One_Title'})
        for x in ('https://example.org/details/One_Title','archive.org/details/../x',
                  'https://archive.org/details/..',refs[1]+'?a=1',refs[0]+'/item'):
            with self.assertRaises(ValueError):
                c.archive_key(x)

    def test_latest_end_not_last_element(self):
        def interval(a,b):
            return dict(start_time='00:00:'+a,end_time='00:00:'+b)
        v=c.times([interval('12','20'),interval('01','11'),interval('10','12')])
        self.assertEqual(v['latest_end_s'],20)
        self.assertTrue(v['unsorted'] and v['last_not_max'])
        self.assertEqual(v['overlaps'],[1])
        self.assertEqual(c.times([interval('01','08'),interval('08','10')])['overlaps'],[])
        with self.assertRaises(ValueError):
            c.times([interval('12','12')])
        with self.assertRaises(ValueError):
            c.times([interval('01','60')])

    def test_duplicate_keys(self):
        item={'mbid':'00'*4+'-0000-0000-0000-'+'00'*6}
        self.assertIn(item['mbid'],c.index([item],'mbid'))
        with self.assertRaisesRegex(ValueError,'repeated'):
            c.index([item,item],'mbid')

    def test_tree_hash_and_incomplete_hierarchy(self):
        identifier=c.blob(b'abc')
        self.assertEqual(identifier,'f2ba8f84ab5c1bce84a7b441cb1959cfc7093b7f')
        def tree(mode,name,h):
            b=mode+b' '+name+b'\0'+bytes.fromhex(h)
            return hashlib.sha1(b'tree %d\0'%len(b)+b).hexdigest()
        leaf=tree(b'100644',b'item.json',identifier)
        root=tree(b'40000',b'session',leaf)
        rows=[dict(path='session',mode='040000',type='tree',sha=leaf),
              dict(path='session/item.json',mode='100644',type='blob',sha=identifier)]
        c.tree_proof(root,rows)
        with self.assertRaisesRegex(ValueError,'hierarchy'):
            c.tree_proof(root,rows[1:])
        rows[1]['path']='session/other.json'
        with self.assertRaisesRegex(ValueError,'SHA'):
            c.tree_proof(root,rows)
