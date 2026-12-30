"""Metadata and packaged-profile gates; not a game execution test."""
import argparse
import json
from pathlib import Path
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
GAMES = ROOT / 'nxnative' / 'dm' / 'games'
# Known upstream-validated versions. Do not silently replace them with guesses.
TARGETS = {
    '010082400BCC6000': ('Untitled Goose Game', 'v458752'),
    '010065D018172000': ('Moving Out 2', 'v327680'),
    '01006B601380E000': ('Kirby Return to Dream Land Deluxe', 'v0'),
    '010015100B514000': ('Super Mario Bros. Wonder', 'v327680'),
    '0100000000010000': ('Super Mario Odyssey', 'v393216'),
}


def rows(raw):
    return [line.split('\t') for line in raw.splitlines()
            if line.strip() and not line.lstrip().startswith('#')]


def verify_metadata(title_id, android, game):
    ar, gr = rows(android), rows(game)
    fields = dict((r[0], r[1]) for r in ar if len(r) >= 2)
    assert fields.get('status') == 'playable', (title_id, 'status')
    assert fields.get('orientation') == 'landscape', (title_id, 'orientation')
    version = TARGETS[title_id][1]
    assert ['title_id', title_id] in gr, (title_id, 'identity')
    assert any(r[:2] == ['build', version] for r in gr), (title_id, version)
    assert ['package', version] in gr, (title_id, 'default build')
    # Preserve known boot requirements; never lower the memory allowance to tune CPU.
    if title_id == '01006B601380E000':
        assert '0100000000000811' in fields.get('sysdata', ''), (title_id, 'font system data')
        assert '0100000000000810' in fields.get('sysdata', ''), (title_id, 'extension font')
    if title_id == '010065D018172000':
        alias = next(r[1] for r in gr if r[0] == 'mem_alias')
        assert int(alias, 0) >= 0x200000000, (title_id, '8 GiB virtual alias region')
    if title_id == '0100000000010000':
        assert ['core_preempt', 'on'] in gr, (title_id, 'save hang workaround (core_preempt)')


class S24CoopProfiles(unittest.TestCase):
    def test_supported_versions_and_boot_requirements(self):
        for title_id in TARGETS:
            with self.subTest(title_id=title_id):
                verify_metadata(title_id,
                                (GAMES / title_id / 'android.tsv').read_text(encoding='utf-8'),
                                (GAMES / title_id / 'game.tsv').read_text(encoding='utf-8'))


def verify_packages(folder):
    archives = sorted(folder.glob('*.zip'))
    assert archives, f'No profile archives in {folder}'
    # Prefer the rolling profile package: the edge core and its profiles must match.
    rolling = [p for p in archives if '-rolling-' in p.name]
    candidates = rolling or archives
    for archive in candidates:
        with zipfile.ZipFile(archive) as zf:
            manifest = json.loads(zf.read('manifest.json'))
            if not set(TARGETS).issubset(manifest['ids']):
                continue
            for title_id in TARGETS:
                verify_metadata(title_id,
                                zf.read(f'{title_id}/android.tsv').decode(),
                                zf.read(f'{title_id}/game.tsv').decode())
                for entry in ('shader_map.tsv', 'pso_manifest.tsv'):
                    assert zf.getinfo(f'{title_id}/{entry}').file_size > 0, (title_id, entry)
            print(f'{archive.name}: all {len(TARGETS)} target profiles and shader manifests present')
            return
    raise AssertionError(f'No matching package contains all {len(TARGETS)} target profiles')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--packages', type=Path)
    args, remaining = parser.parse_known_args()
    if args.packages:
        verify_packages(args.packages)
    else:
        unittest.main(argv=[__file__, *remaining])
