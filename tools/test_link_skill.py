"""Exercise both agent layouts without touching the user's home folder."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from link_skill import ROOT, link


class LinkTest(unittest.TestCase):
    def test_cli_from_workspace(self):
        with tempfile.TemporaryDirectory(prefix='PlaceForge test ') as tmp:
            for claude, folder in [(False, '.agents'), (True, '.claude')]:
                target = Path(tmp) / folder / 'skills' / 'placeforge-landmark'
                self.assertEqual(link(tmp, claude).resolve(), ROOT)
                self.assertEqual(link(tmp, claude).resolve(), ROOT)
                self.assertTrue((target / 'SKILL.md').samefile(ROOT / 'SKILL.md'))
                project = folder + ' example'
                subprocess.run([sys.executable, str(target / 'bin/pf'), 'init', project,
                                '--name', 'Kyoto', '--lat', '34.994842', '--lon', '135.784987'],
                               cwd=tmp, check=True, stdout=subprocess.PIPE)
                self.assertEqual(json.loads((Path(tmp) / project / 'place.json').read_text())['name'], 'Kyoto')

    def test_conflicts(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / '.agents/skills/placeforge-landmark'
            path.mkdir(parents=True)
            with self.assertRaises(FileExistsError):
                link(tmp)
            path.rmdir()
            path.symlink_to('absent')
            with self.assertRaises(FileExistsError):
                link(tmp)
            self.assertTrue(path.is_symlink())


if __name__ == '__main__':
    unittest.main()
