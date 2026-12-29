import tempfile
import unittest
from pathlib import Path

from PIL import Image

from scripts import bdf_cli as cli


class BdfRoundTripTest(unittest.TestCase):
    def check_round_trip(self, image, expected_mode):
        self.assertEqual(cli.guess_mode_from_image(image), expected_mode)
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "source.png"
            archive = Path(tmp) / "sample.bdf"
            output = Path(tmp) / "output.png"
            image.save(source)
            for order in [*cli.ORDER_PATTERNS, "auto"]:
                with self.subTest(order=order):
                    if expected_mode == "binary":
                        metadata, nodes, _ = cli.build_bdd_from_image(source, order)
                    elif expected_mode == "grayscale":
                        metadata, nodes = cli.compress_grayscale(source, order)
                    else:
                        metadata, nodes = cli.compress_rgb(source, order)
                    self.assertEqual(len({n.node_id for n in nodes}), len(nodes))
                    cli.write_bdf(archive, metadata, nodes, use_varint=True)
                    cli.reconstruct_image(*cli.read_bdf(archive), output)
                    with Image.open(output) as decoded:
                        self.assertEqual(decoded.size, image.size)
                        self.assertEqual(decoded.tobytes(), image.tobytes())

    def test_stripes_skip_decision_levels(self):
        self.check_round_trip(Image.frombytes("L", (4, 2), bytes([0, 255] * 4)), "binary")

    def test_two_nonbinary_intensities(self):
        self.check_round_trip(Image.frombytes("L", (2, 1), bytes([64, 192])), "grayscale")

    def test_constant_plane_between_varying_planes(self):
        self.check_round_trip(Image.frombytes("L", (4, 1), bytes([0, 1, 4, 5])), "grayscale")

    def test_constant_channel_between_varying_channels(self):
        self.check_round_trip(Image.frombytes("RGB", (2, 1), bytes([0, 0, 1, 1, 0, 0])), "rgb")

    def test_gray_pixel_after_first_2048_pixels(self):
        image = Image.frombytes("L", (2049, 1), bytes(2048) + b"\x80")
        self.assertEqual(cli.guess_mode_from_image(image), "grayscale")
