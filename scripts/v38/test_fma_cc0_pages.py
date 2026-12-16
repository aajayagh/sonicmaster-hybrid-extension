"""Negative cases use invented metadata and HTML fragments only."""
import json
import unittest
from . import fma_cc0_pages as cc


class Pages(unittest.TestCase):
    artist = 'https://freemusicarchive.org/music/Band/'
    track = artist+'Release/Song'
    row = dict(track_id='42', track_title='Song', album_title='Release', artist_name='Band',
               track_url=track, artist_url=artist)
    desc = dict(id=42, title='Song', artistName='Band', albumTitle='Release',
                artistUrl=artist, url=track+'/')

    def markup(self, **changed):
        info = json.dumps(dict(self.desc, **changed))
        return ('<span property="dc:title">Song</span>'+
                f'<a href="{self.artist}" property="cc:attributionName">Band</a>'+
                f'<a rel="license" href="{cc.LABEL}">CC0</a>'*2+
                f"<div data-track-info='{info}'></div>"*2)

    def test_positions_and_uniqueness(self):
        rows = {k:{'track_url':self.track+str(k)} for k in (100,2,5,33)}
        rows[11] = {'track_url':' '}
        self.assertEqual(cc.spots(rows), [2,33,100])
        rows[11] = {'track_url':self.track+'5/'}
        with self.assertRaises(ValueError):
            cc.spots(rows)

    def test_preserve_discordance(self):
        page = self.markup(albumTitle='Other').replace('Band/" property','Band/contact" property')
        r = cc.page(page, self.row)
        self.assertEqual(r['credit_path'],'artist/contact')
        self.assertFalse(r['matching_album_title'])
        self.assertEqual(r['cc0_links'],2)

    def test_identity(self):
        for field in (dict(id=43),dict(title='Else'),dict(artistName='Other'),
                      dict(url=self.track+'?q=1'),dict(artistUrl=self.artist+'contact')):
            with self.subTest(field=field), self.assertRaises(ValueError):
                cc.page(self.markup(**field), self.row)

    def test_duplicate_or_missing(self):
        good = self.markup()
        for bad in (good+good,good.replace('dc:title','title'),good.replace('license','tag',1),
                    good.replace(cc.LABEL,'https://example.org/',1),
                    good.replace('"id": 42','"id": 41',1),good.replace('>Band<','>Other<')):
            with self.assertRaises(ValueError):
                cc.page(bad,self.row)

    def test_link(self):
        self.assertEqual(cc.link('http://freemusicarchive.org/music/Band'),self.artist.rstrip('/'))
        for bad in ('https://freemusicarchive.org.example/music/Band',self.track+'#other',
                    self.track.replace('/music/','/track/')):
            with self.assertRaises(ValueError):
                cc.link(bad)
