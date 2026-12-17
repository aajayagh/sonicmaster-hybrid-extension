"""Catalog fixtures only, no external requests."""
import io
import unittest
from unittest.mock import patch
import zipfile

from . import ensemble_catalog as ec


class TestEnsemble(unittest.TestCase):
    def setUp(self):
        self.players=[dict(musician_id=str(i)) for i in range(4)]
        self.songs=[{'song_id':str(i),'title':'Title '+str(i),'synchronous':str(i>0),
                     'playing.musician_ids':s,'copyright':'NA' if i==1 else 'notice',
                     'song_subdir_basename':str(i)}
                    for i,s in enumerate(('0-1','1-2','2-3'))]

    def test_lineup_edges_are_not_song_ids(self):
        d=ec.roster(self.songs,self.players)
        self.assertEqual(d['shared_players_per_pair'],{'0':1,'1':2})
        self.assertEqual(d['common_to_all'],0)
        self.assertEqual(d['unresolved_na'],1)
        self.assertEqual(d['non_na_notices'],{'sync':1,'async':1})
        self.songs[2]['playing.musician_ids']='0-1'
        d=ec.roster(self.songs,self.players)
        self.assertEqual(d['lineups'],2)
        self.assertEqual(d['common_to_all'],1)
        self.assertEqual(d['shared_players_per_pair'],{'1':2,'2':1})

    def test_reject_unresolved_or_duplicate_identifiers(self):
        for update in ({'playing.musician_ids':'1-4'},{'playing.musician_ids':'1-1'},
                       {'synchronous':'unknown'},{'song_id':'0'},{'copyright':''}):
            with self.subTest(update=update),patch.dict(self.songs[1],update),self.assertRaises(ValueError):
                ec.roster(self.songs,self.players)
        with self.assertRaises(ValueError):
            ec.roster(self.songs,self.players+self.players)

    def test_no_media_in_catalog(self):
        f=io.BytesIO()
        with zipfile.ZipFile(f,'w') as z:
            for filename in sorted(ec.MEMBERS|{'mixture.flac'}):
                z.writestr(filename,b'x')
        with self.assertRaisesRegex(ValueError,'catalog members'):
            ec.catalog(f.getvalue())

    def test_concept_release_and_rights(self):
        z=dict(id=2,metadata=dict(title='Names',creators=[],publication_date='2026-01-01',
               license=dict(id='cc-by-4.0'),access_right='open',version='1'),
               doi='10.5281/zenodo.2',conceptdoi='10.5281/zenodo.1',files=[])
        d=dict(doi=z['doi'],titles=[dict(title='names')],creators=[],publicationYear=2026,
               types=dict(resourceTypeGeneral='Dataset'),
               relatedIdentifiers=[dict(relationType='IsVersionOf',relatedIdentifier=z['conceptdoi'])],
               rightsList=[dict(rightsUri='https://creativecommons.org/licenses/by/4.0')])
        r=ec.identity(z,d,2,1,'by')
        self.assertFalse(r['identical_title'])
        self.assertIsNone(r['datacite_version'])
        for change in (dict(doi=z['conceptdoi']),dict(relatedIdentifiers=[]),
                       dict(rightsList=[]),dict(creators=[{'name':'other'}])):
            with self.assertRaises(ValueError):
                ec.identity(z,dict(d,**change),2,1,'by')
