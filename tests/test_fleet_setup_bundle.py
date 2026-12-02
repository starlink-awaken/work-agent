"""Portable delivery builds never modify their verified input packet."""
import hashlib
import importlib.util
from pathlib import Path
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / 'ops/fleet-setup/build_bundle.py'


def load_builder():
    spec = importlib.util.spec_from_file_location('fleet_setup_bundle', SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class AppleDoubleDirectoryTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name).resolve()
        legacy = self.base / 'legacy'
        legacy.mkdir()
        (legacy / 'README.md').write_bytes(b'legacy fixture\n')
        manifest = (hashlib.sha256((legacy / 'README.md').read_bytes()).hexdigest()
                    + '  README.md\n').encode()
        (legacy / 'SHA256SUMS').write_bytes(manifest)
        self.bundle = self.base / 'bundle'
        load_builder().build_bundle(SCRIPT.parents[2], legacy, self.bundle,
                                    hashlib.sha256(manifest).hexdigest())
        spec = importlib.util.spec_from_file_location('fleet_sidecar_fs_ops', self.bundle / 'fs_ops.py')
        self.fs_ops = importlib.util.module_from_spec(spec)
        exec(compile((self.bundle / 'fs_ops.py').read_bytes(), str(self.bundle / 'fs_ops.py'), 'exec'),
             self.fs_ops.__dict__)
        bounded_spec = importlib.util.spec_from_file_location(
            'fleet_sidecar_bounded', SCRIPT.parents[2] / 'scripts/_bounded_read.py')
        self.bounded = importlib.util.module_from_spec(bounded_spec)
        bounded_spec.loader.exec_module(self.bounded)

    def sidecar(self, buddy='legacy-v1', offset=38):
        header = bytes.fromhex('0005160700020000') + bytes(16) + (1).to_bytes(2, 'big')
        entry = (9).to_bytes(4, 'big') + offset.to_bytes(4, 'big') + (1).to_bytes(4, 'big')
        path = self.bundle / ('._' + buddy)
        path.write_bytes(header + entry + b'X')
        return path

    def entrypoint(self):
        return self.bounded.run_bounded(
            ['bash', str(self.bundle / 'setup.sh'), '--help'], timeout=20)

    def assert_rejected_by_both(self):
        with self.assertRaises(ValueError):
            self.fs_ops.integrity(self.bundle)
        result = self.entrypoint()
        self.assertNotEqual(result['returncode'], 0, result)
        self.assertIn('AppleDouble', result['stderr'])

    def test_directory_sidecar_passes_integrity(self):
        self.sidecar()
        self.assertEqual(self.fs_ops.integrity(self.bundle)['state'], 'VERIFIED')

    def test_directory_sidecar_passes_real_entrypoint(self):
        self.sidecar()
        result = self.entrypoint()
        self.assertEqual(result['returncode'], 0, result)

    def test_directory_sidecar_bad_header_rejected(self):
        self.sidecar().write_bytes(b'invalid metadata')
        self.assert_rejected_by_both()

    def test_directory_sidecar_out_of_bounds_entry_rejected(self):
        self.sidecar(offset=999)
        self.assert_rejected_by_both()

    def test_sidecar_without_buddy_rejected(self):
        self.sidecar(buddy='missing-directory')
        self.assert_rejected_by_both()

    def test_sidecar_with_symlink_directory_buddy_rejected(self):
        outside = self.base / 'outside'
        outside.mkdir()
        (self.bundle / 'linked-directory').symlink_to(outside, target_is_directory=True)
        self.sidecar(buddy='linked-directory')
        with self.assertRaises(ValueError):
            self.fs_ops.integrity(self.bundle)
        result = self.entrypoint()
        self.assertNotEqual(result['returncode'], 0, result)

    def test_sidecar_with_special_file_buddy_rejected(self):
        import os
        os.mkfifo(self.bundle / 'special-buddy')
        self.sidecar(buddy='special-buddy')
        self.assert_rejected_by_both()


class BundleTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.repo = self.base / 'repo'
        self.source = self.repo / 'ops/fleet-setup'
        self.source.mkdir(parents=True)
        for name in ('setup.sh', 'fleet_setup.py', 'setup_core.py', 'fs_ops.py', 'README.md'):
            (self.source / name).write_text('# fixture delivery bytes\n')
        (self.source / 'resources').mkdir()
        (self.source / 'resources/packages.txt').write_text('curl\n')
        (self.repo / 'scripts').mkdir()
        (self.repo / 'scripts/_bounded_read.py').write_text('# canonical fixture bytes\n')
        self.legacy = self.base / 'legacy'
        self.legacy.mkdir()
        (self.legacy / 'README.md').write_text('verified original packet\n')
        digest = hashlib.sha256((self.legacy / 'README.md').read_bytes()).hexdigest()
        manifest = f'{digest}  README.md\n'.encode()
        (self.legacy / 'SHA256SUMS').write_bytes(manifest)
        self.expected = hashlib.sha256(manifest).hexdigest()
        self.dest = self.base / 'FLEET-SETUP-20261124'

    def build(self):
        return load_builder().build_bundle(self.repo, self.legacy, self.dest, self.expected)

    def test_build_preserves_original_and_canonical_runtime(self):
        result = self.build()
        self.assertEqual((self.dest / 'legacy-v1/README.md').read_bytes(),
                         (self.legacy / 'README.md').read_bytes())
        self.assertEqual((self.dest / 'lib/_bounded_read.py').read_bytes(),
                         (self.repo / 'scripts/_bounded_read.py').read_bytes())
        self.assertGreater(result['verified_files'], 5)
        for line in (self.dest / 'SHA256SUMS').read_text().splitlines():
            sha, name = line.split('  ', 1)
            self.assertEqual(hashlib.sha256((self.dest / name).read_bytes()).hexdigest(), sha)

    def test_rejects_changed_legacy_before_creating_output(self):
        (self.legacy / 'README.md').write_text('changed')
        with self.assertRaises(ValueError):
            self.build()
        self.assertFalse(self.dest.exists())

    def test_missing_required_runtime_refused_before_output(self):
        (self.source / 'fs_ops.py').unlink()
        with self.assertRaises((ValueError, FileNotFoundError)):
            self.build()
        self.assertFalse(self.dest.exists())

    def test_rejects_manifest_traversal(self):
        bad = b'0' * 64 + b'  ../README.md\n'
        (self.legacy / 'SHA256SUMS').write_bytes(bad)
        self.expected = hashlib.sha256(bad).hexdigest()
        with self.assertRaises(ValueError):
            self.build()

    def test_rejects_symlink_resource(self):
        (self.source / 'resources/leak').symlink_to(self.legacy / 'README.md')
        with self.assertRaises(ValueError):
            self.build()

    def test_rejects_runtime_parent_symlink(self):
        moved = self.base / 'runtime-outside'
        self.source.rename(moved)
        self.source.symlink_to(moved, target_is_directory=True)
        with self.assertRaises(ValueError):
            self.build()
        self.assertFalse(self.dest.exists())

    def test_rejects_canonical_dependency_parent_symlink(self):
        scripts = self.repo / 'scripts'
        moved = self.base / 'scripts-outside'
        scripts.rename(moved)
        scripts.symlink_to(moved, target_is_directory=True)
        with self.assertRaises(ValueError):
            self.build()
        self.assertFalse(self.dest.exists())

    def test_refuses_existing_output_including_symlink(self):
        self.dest.symlink_to(self.legacy, target_is_directory=True)
        with self.assertRaises((ValueError, FileExistsError)):
            self.build()
        self.assertTrue(self.dest.is_symlink())

    def test_unrelated_secrets_and_bytecode_not_exported(self):
        (self.source / '.secrets').mkdir()
        (self.source / '.secrets/token').write_text('fixture-not-for-export')
        (self.source / '__pycache__').mkdir()
        (self.source / '__pycache__/cached.pyc').write_bytes(b'cache')
        self.build()
        self.assertFalse((self.dest / '.secrets').exists())
        self.assertFalse((self.dest / '__pycache__').exists())


if __name__ == '__main__':
    unittest.main()
