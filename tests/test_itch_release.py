"""itch.io upload: a page to choose a world, the city and every world offline, and one tagged way to the editor in each. No network."""
import hashlib,re,tempfile,unittest,zipfile
from pathlib import Path

from app.backend.worlds import worlds
from release.crazygames.build import VENDOR
from release.itch.build import build

ROOT=Path(__file__).resolve().parents[1]
SLUGS=['city',*(world['slug'] for world in worlds())]


class ItchZip(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as folder:
            target=Path(folder)/'itch.zip';build(target);cls.size=target.stat().st_size
            with zipfile.ZipFile(target) as archive:cls.files={info.filename:archive.read(info) for info in archive.infolist()}
        cls.menu=cls.files['index.html'].decode();cls.games={slug:cls.files[slug+'.html'].decode() for slug in SLUGS}

    def test_the_zip_holds_the_menu_every_game_its_picture_and_the_licenses(self):
        self.assertGreater(len(SLUGS),10)
        self.assertEqual(sorted(self.files),sorted(['OPENWORLD-LICENSE.txt','THREE-LICENSE.txt','index.html','vendor/three/addons/utils/BufferGeometryUtils.js','vendor/three/three.module.min.js',
                                                    *(slug+ending for slug in SLUGS for ending in ('.html','.webp'))]))
        for path,(_,digest) in VENDOR.items():self.assertEqual(hashlib.sha256(self.files[path]).hexdigest(),digest,path)
        self.assertLess(self.size,8_000_000)

    def test_the_menu_opens_every_world_and_shows_its_name_and_picture(self):
        self.assertEqual(re.findall(r'<a href="([a-z0-9-]+)\.html"><img src="([a-z0-9-]+)\.webp"',self.menu),[(slug,slug) for slug in SLUGS])
        for world in worlds():self.assertIn(f"<b>{world['title']}</b>",self.menu)
        self.assertNotIn('<!-- worlds -->',self.menu)

    def test_no_game_calls_a_server_and_each_leads_back_to_the_menu(self):
        for slug,html in self.games.items():
            with self.subTest(slug):
                for banned in ['/api/','fetch(','cdn.jsdelivr.net','unpkg.com','window.open','location.href=']:self.assertNotIn(banned,html)
                self.assertEqual(html.count('<a class="ow-editor" href="index.html">All worlds</a>'),2)

    def test_the_only_way_out_is_the_tagged_link_that_changes_this_very_world(self):
        out=re.compile(r'https?://[^"\'\s)]*open-world\.gg[^"\'\s)]*')
        tag='?utm_source=itch&amp;utm_medium=game&amp;utm_campaign='
        for slug,html in self.games.items():
            with self.subTest(slug):
                path='' if slug=='city' else 'remix/'+slug
                self.assertEqual(out.findall(html),[f'https://open-world.gg/{path}{tag}{place}' for place in ('start','pause')])
                self.assertEqual(html.count('class="ow-editor" target="_blank" rel="noopener"'),2)
        self.assertEqual(out.findall(self.menu),[f'https://open-world.gg/{tag}menu'])

    def test_blocked_storage_is_replaced_before_the_game_reads_it(self):
        for slug,html in self.games.items():
            with self.subTest(slug):self.assertLess(html.index("localStorage.getItem('ow')"),html.index('<script type="importmap">'))


if __name__=='__main__':unittest.main()
