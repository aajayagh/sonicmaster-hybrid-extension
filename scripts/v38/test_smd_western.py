"""Mutation tests on invented catalog markup."""
import unittest
from . import smd_western as w


def row(i,name,link=True):
    media = ('<a download href="'+w.BASE+name+'.mp3">mp3</a>') if link else 'mp3'
    return f'<tr><td>{i}</td><td>{name}</td><td>piano</td><td>{media}</td></tr>'


def table(*rows):
    return '<tbody>'+'\n'.join(rows)+'</tbody>'


class Western(unittest.TestCase):
    a = 'Example_Op023-01_011_20091012-SMD'
    b = 'Example_Op023-01_012_20101012-SMD'
    c = 'Example_Unknown_011_20091012-SMD'

    def test_plain_text_stays_in_denominator(self):
        data = w.parse(table(row(1,self.a),row(2,self.b,False)))
        self.assertEqual(data,{self.a:('piano',True),self.b:('piano',False)})
        self.assertEqual(w.links(data,[self.c])['performer_code']['pairs'],1)

    def test_bad_reference(self):
        raw = table(row(1,self.a))
        for change in (raw.replace(self.a+'.mp3',self.b+'.mp3'),raw.replace(w.BASE,''),
                       raw.replace('download ','').replace('href','data-url'),raw+'<tbody/> </tbody>'):
            with self.assertRaises(ValueError):
                w.parse(change)

    def test_coverage(self):
        for bad in (table(row(2,self.a)), table(row(1,self.a),row(2,self.a)),
                    table(row(1,self.a),'<tr><td>2</td></tr>'), table(),table(row(1,self.a.replace('1012','0230')))):
            with self.assertRaises(ValueError):
                w.parse(bad)

    def test_multiplicity(self):
        stats = w.links([self.a,self.b,self.c],[self.a,self.b])
        self.assertEqual(stats['composer_work'],dict(groups=1,pairs=4,western=2,piano=2))
        self.assertEqual(stats['filename']['pairs'],2)
        self.assertEqual(stats['date']['pairs'],3)

    def test_unparsed_titles_are_kept(self):
        data = w.parse(table(row(1,self.a),row(2,self.c,False)))
        sample = dict(year='2009',canonical_composer='A. Example',canonical_title='Op. 23')
        panel = w.describe(data,[self.b],[sample])
        self.assertEqual(panel['marker_coverage'],1)
        self.assertEqual(panel['maestro_comparison']['same_year_and_composer']['pairs'],2)
        self.assertEqual(panel['maestro_comparison']['both']['pairs'],1)
        self.assertEqual(panel['maestro_comparison']['either']['pairs'],2)
