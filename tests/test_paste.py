from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import paste


class ReaderPatchTest(unittest.TestCase):
    # Only the relevant anchors from the Windows console reader.
    source = """    fn read_available(&mut self) -> std::io::Result<()> {
        if !vt {
            self.push_record(self.console.read_single_input_event()?, false);
        }
        self.push_record(InputRecord::from(*record), true);
    }
    fn try_read() {
        loop {
            if ready {
                self.read_available()?;
            } else {
                self.input.flush_escape();
            }
        }
    }
    fn probe() { self.read_available()?; }
    fn handoff() { self.read_available()?; }
"""

    def test_only_normal_reads_batch_native_input(self):
        result = paste.patch_reader(self.source)
        self.assertEqual(result.count("self.read_batch(true)?;"), 1)
        self.assertIn("self.read_batch(false)", result)
        self.assertIn("if !vt && !batch_native", result)
        self.assertIn("self.push_record(InputRecord::from(*record), vt);", result)
        for name in ("probe", "handoff"):
            self.assertIn(f"fn {name}() {{ self.read_available()?; }}", result)

    def test_refuse_ambiguous_changed_or_repeated_patch(self):
        for source in (self.source * 2, self.source.replace("!vt", "!native"),
                       paste.patch_reader(self.source)):
            with self.assertRaises(ValueError):
                paste.patch_reader(source)
