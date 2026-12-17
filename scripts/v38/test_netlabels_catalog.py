"""Metadata only. Reject partial searches and confusing derivative or repeated titles."""
from copy import deepcopy
import unittest
from urllib.parse import urlencode

from . import netlabels_catalog as n


def row(name='a',title='Tune'):
    return dict(identifier=name, title=title, creator='Quartet', mediatype='audio',
                licenseurl='https://creativecommons.org/publicdomain/zero/1.0/',
                collection=['netlabels'], format=['Flac','WAVE'])


def page(rows):
    args = {'q':n.QUERY, 'fl[]':n.COLUMNS.split(','), 'sort[]':'identifier asc',
            'rows':15, 'page':1, 'output':'json'}
    url = 'https://archive.org/advancedsearch.php?'+urlencode(args,doseq=True)
    params = dict(query=n.QUERY, qin=n.QUERY, fields=n.COLUMNS, wt='json', sort='identifier asc',
                  rows=15, start=0)
    return (dict(responseHeader=dict(status=0,params=params),
                 response=dict(start=0,numFound=len(rows),docs=rows)),url,n.QUERY,15)


class TestNetlabels(unittest.TestCase):
    def test_pagination_and_identity(self):
        data = page([row()])
        self.assertEqual(n.index(*data),{'a':row()})
        data[0]['response']['numFound'] = 2
        with self.assertRaisesRegex(ValueError,'partial'):
            n.index(*data)
        with self.assertRaisesRegex(ValueError,'repeated'):
            n.index(*page([row(),row()]))

    def test_licence_and_query(self):
        for key, value in [('licenseurl','https://creativecommons.org/licenses/by/4.0/'),
                           ('licenseurl','https://creativecommons.org.example/publicdomain/zero/1.0/'),
                           ('creator',['Unknown']),('collection',['test'])]:
            with self.assertRaisesRegex(ValueError,'label'):
                n.index(*page([dict(row(),**{key:value})]))
        data = page([row()])
        data[0]['responseHeader']['params']['query'] += ' OR other'
        with self.assertRaisesRegex(ValueError,'response query'):
            n.index(*data)
        with self.assertRaisesRegex(ValueError,'URL'):
            n.index(data[0],data[1]+'&page=2',*data[2:])

    def test_missing_is_not_a_duplicate(self):
        rows = [row('b','Étude'),row('a','ETUDE!'),row('z','...'),row('x',' ')]
        self.assertEqual(n.duplicates({r['identifier']:r for r in rows}),{('a','b')})
        self.assertEqual(n.compare({},{}),{})

    def test_only_original_can_be_parent(self):
        a = dict(name='a.wav',source='original',format='WAVE',sha1='a'*40,md5='b'*32,
                 size='120',crc32='f'*8)
        b = dict(a,name='a.flac',source='derivative',original='a.wav',format='Flac')
        data = dict(files_count=2,files=[a,b],metadata=row())
        sig = n.files(row(),data)
        self.assertEqual(set(sig),{('original','WAVE'),('derivative','Flac')})
        for key,value in [('original','a.flac'),('original','missing'),('md5','A'),('size','0')]:
            bad = deepcopy(data)
            bad['files'][1][key] = value
            with self.assertRaises(ValueError):
                n.files(row(),bad)
        with self.assertRaisesRegex(ValueError,'manifest'):
            n.files(row(),dict(data,files=[a,a]))

    def test_multiplicity_and_size(self):
        key = 'derivative','VBR MP3'
        x,y = (90,'a','b','c'),(90,'d','e','f')
        result = n.compare({key:[x,x]},{key:[x,y]})
        self.assertEqual(result['derivative/VBR MP3'],
                         dict(first=2,second=2,same_size=2,shared_signatures=1))
