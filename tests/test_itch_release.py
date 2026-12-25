"""itch.io upload: the offline base game with a tagged link to the editor on the start and pause screens. No network."""
import hashlib,re,tempfile,unittest,zipfile
from pathlib import Path

from release.crazygames.build import VENDOR
from release.itch.build import build

ROOT=Path(__file__).resolve().parents[1]


class ItchZip(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as folder:
            target=Path(folder)/'itch.zip';build(target)
            with zipfile.ZipFile(target) as archive:cls.files={info.filename:archive.read(info) for info in archive.infolist()}
        cls.html=cls.files['index.html'].decode()

    def test_the_zip_is_the_offline_game_with_its_licenses(self):
        self.assertEqual(sorted(self.files),['OPENWORLD-LICENSE.txt','THREE-LICENSE.txt','index.html','vendor/three/addons/utils/BufferGeometryUtils.js','vendor/three/three.module.js'])
        for path,(_,digest) in VENDOR.items():self.assertEqual(hashlib.sha256(self.files[path]).hexdigest(),digest,path)
        for banned in ['/api/','fetch(','cdn.jsdelivr.net','unpkg.com','window.open','location.href=']:self.assertNotIn(banned,self.html)

    def test_the_only_way_out_is_the_tagged_editor_link(self):
        links=re.findall(r'https?://[^"\'\s)]*open-world\.gg[^"\'\s)]*',self.html)
        self.assertEqual(links,['https://open-world.gg/?utm_source=itch&amp;utm_medium=game&amp;utm_campaign=start','https://open-world.gg/?utm_source=itch&amp;utm_medium=game&amp;utm_campaign=pause'])
        self.assertEqual(self.html.count('class="ow-editor" target="_blank" rel="noopener"'),2)

    def test_blocked_storage_is_replaced_before_the_game_reads_it(self):
        self.assertLess(self.html.index("localStorage.getItem('ow')"),self.html.index('<script type="importmap">'))


if __name__=='__main__':unittest.main()
