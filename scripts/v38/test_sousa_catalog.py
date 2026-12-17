"""Check all six category snapshots by an independent parse. Never open a recording."""
from collections import Counter
import html
import re
import unittest
from urllib.parse import unquote
from . import sousa_catalog as s


class BandTests(unittest.TestCase):
    def test_independent_extension_counts(self):
        by_format=Counter()
        pairs=Counter()
        for i in range(1,7):
            raw=(s.old.SOURCE/f'r3-sousa-band-v{i}.html').read_text()
            links=set(re.findall(r'href="(/wiki/File:[^"]+)"',raw))
            names={unquote(html.unescape(x)).split(':',1)[-1] for x in links}
            self.assertEqual(len(names),len(links))
            self.assertEqual(sum(x.endswith('.png') for x in names),1)
            rows=s.listing(raw)
            self.assertEqual(len(rows),len(names)-1)
            for name in names:
                base,dot,ext=name.rpartition('.')
                if ext!='png':
                    self.assertTrue(dot)
                    by_format[ext]+=1
                    pairs[i,base]+=1
        self.assertEqual(by_format,dict(mp3=106,oga=2,ogg=102))
        self.assertEqual(Counter(pairs.values()),{2:96,1:18})

    def test_spelling_and_missing_role(self):
        plain='Sousa Transit of Venus United States Marine Band'
        self.assertEqual(s.work(plain),s.work('Sousa’s "Transit of Venus" - United States Marine Band (2016)'))
        self.assertEqual(s.work('"Anchor & Star"'),s.work('"Anchor and Star"'))
        with self.assertRaises(ValueError):
            s.work('Unknown version')
        with self.assertRaises(ValueError):
            s.work('"a" or "b"')

    def test_malformed_or_incomplete_page(self):
        text=(s.old.SOURCE/'r3-sousa-band-v1.html').read_text()
        for raw in (text.replace('class="gallerytext"','class="removed"',1),
                    text.replace('2 min 13 s;','2 min 93 s;'),
                    text+'<a href="/wiki/File:Unlisted.mp3"></a>'):
            self.assertNotEqual(raw,text)
            with self.assertRaises(ValueError):
                s.listing(raw)

    def test_formats_do_not_prove_identity(self):
        first=dict(title='test',format='mp3',seconds=130,base='opaque')
        other=dict(first,format='ogg',seconds=128)
        third=dict(other,base='alias')
        out=s.counts(dict(a=first,b=other,c=third))
        self.assertEqual((out['entries'],out['bases'],out['title_keys']),(3,2,1))
        self.assertEqual((out['pairs'],out['paired_same_duration']),(1,0))
        with self.assertRaises(ValueError):
            s.counts(dict(a=first,b=first))
