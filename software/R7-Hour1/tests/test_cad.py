"""CAD assembly metadata and quantized mesh blob."""

import gzip
import json
import struct
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WEB = ROOT / "web"
ASSEMBLY_PATH = WEB / "assembly-data.json"
MESH_PATH = WEB / "mesh-blob.bin.gz"

PART_COUNT = 168

# Kinematic pivots from the ReGear R7 CAD, Y-up, millimetres.
# Shoulder to wrist is one 170 mm link; wrist to spindle is +30 mm.
YAW_KINGPIN = (-60.0, 0.907)
YAW_PINION = (-116.45, 0.907)
LIFT_PINION = (-118.4, 151.7)
SHOULDER = (-86.0, 176.0)
LOWER_SHOULDER = (-86.0, 148.0)
WRIST = (84.0, 176.0)
LOWER_WRIST = (84.0, 148.0)
SPINDLE_X = 114.0
LINK_LENGTH = 170.0


def _axis_span(bbox):
    return (bbox[3] - bbox[0], bbox[4] - bbox[1], bbox[5] - bbox[2])


class TestCadAssembly(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.assembly = json.loads(ASSEMBLY_PATH.read_text(encoding="utf-8"))
        cls.parts = cls.assembly["parts"]
        cls.gz_bytes = MESH_PATH.read_bytes()
        cls.blob = gzip.decompress(cls.gz_bytes)

    def test_assembly_has_168_parts(self) -> None:
        self.assertEqual(self.assembly["totalParts"], PART_COUNT)
        self.assertEqual(len(self.parts), PART_COUNT)
        self.assertEqual([part["index"] for part in self.parts], list(range(PART_COUNT)))

        codes = {part["code"] for part in self.parts}
        self.assertIn("P02", codes)
        self.assertTrue(all(part["code"] and part["name"] for part in self.parts))

        categories = [part["category"] for part in self.parts]
        groups = [part["group"] for part in self.parts]
        self.assertEqual(set(categories), {"laser", "print", "ref"})
        self.assertEqual(set(groups), set("ABCDEFGH"))
        self.assertEqual(
            self.assembly["catCounts"],
            {name: categories.count(name) for name in ("laser", "print", "ref")},
        )
        self.assertEqual(
            self.assembly["groupCounts"],
            {name: groups.count(name) for name in "ABCDEFGH"},
        )
        self.assertEqual(sum(self.assembly["catCounts"].values()), PART_COUNT)
        self.assertEqual(sum(self.assembly["groupCounts"].values()), PART_COUNT)
        self.assertEqual(
            sum(self.assembly["thicknessHist"].values()),
            self.assembly["catCounts"]["laser"],
        )
        self.assertEqual(
            self.assembly["totalTriangles"],
            sum(part["triCount"] for part in self.parts),
        )

        bounds = self.assembly["bounds"]
        self.assertEqual(len(bounds["min"]), 3)
        self.assertEqual(len(bounds["max"]), 3)
        for part in self.parts:
            bbox = part["bbox"]
            self.assertEqual(len(bbox), 6)
            self.assertLessEqual(bbox[0], bbox[3])
            self.assertLessEqual(bbox[1], bbox[4])
            self.assertLessEqual(bbox[2], bbox[5])
            # Published bounds are rounded to 0.01 mm.
            for axis in range(3):
                self.assertGreaterEqual(bbox[axis], bounds["min"][axis] - 0.01)
                self.assertLessEqual(bbox[axis + 3], bounds["max"][axis] + 0.01)
            span = _axis_span(bbox)
            for got, expected in zip(part["size"], span):
                self.assertAlmostEqual(got, expected, delta=0.02)
            centroid = part["centroid"]
            self.assertEqual(len(centroid), 3)
            self.assertGreaterEqual(centroid[0], bbox[0] - 0.05)
            self.assertLessEqual(centroid[0], bbox[3] + 0.05)
            self.assertGreaterEqual(centroid[1], bbox[1] - 0.05)
            self.assertLessEqual(centroid[1], bbox[4] + 0.05)
            self.assertGreaterEqual(centroid[2], bbox[2] - 0.05)
            self.assertLessEqual(centroid[2], bbox[5] + 0.05)

    def test_mesh_gzip_matches_offsets(self) -> None:
        self.assertEqual(self.gz_bytes[:2], b"\x1f\x8b")
        self.assertGreater(len(self.blob), 0)
        self.assertLess(len(self.gz_bytes), len(self.blob))

        cursor = 0
        for part in self.parts:
            mesh = part["mesh"]
            vert_count = part["vertCount"]
            self.assertGreater(vert_count, 0)
            self.assertGreater(part["triCount"], 0)
            self.assertEqual(mesh["idxCount"], part["triCount"] * 3)
            self.assertEqual(mesh["idxCount"] % 3, 0)

            use_u32 = vert_count > 65535
            index_type = "u32" if use_u32 else "u16"
            index_stride = 4 if use_u32 else 2
            self.assertEqual(mesh["indexType"], index_type)

            pos_offset = mesh["posOffset"]
            norm_offset = mesh["normOffset"]
            idx_offset = mesh["idxOffset"]
            pos_end = pos_offset + vert_count * 6
            norm_end = norm_offset + vert_count * 3
            idx_end = idx_offset + mesh["idxCount"] * index_stride

            self.assertEqual(pos_offset, cursor)
            self.assertEqual(norm_offset, pos_end)
            self.assertEqual(idx_offset, norm_end)
            self.assertLessEqual(idx_end, len(self.blob))

            quant = struct.unpack_from("<" + "h" * (vert_count * 3), self.blob, pos_offset)
            self.assertGreaterEqual(min(quant), -32767)
            self.assertLessEqual(max(quant), 32767)

            if index_type == "u32":
                indices = struct.unpack_from("<" + "I" * mesh["idxCount"], self.blob, idx_offset)
            else:
                indices = struct.unpack_from("<" + "H" * mesh["idxCount"], self.blob, idx_offset)
            self.assertGreaterEqual(min(indices), 0)
            self.assertLess(max(indices), vert_count)

            bbox = part["bbox"]
            span = _axis_span(bbox)
            for vertex in range(vert_count):
                base = vertex * 3
                for axis in range(3):
                    width = span[axis] or 1.0
                    decoded = bbox[axis] + ((quant[base + axis] + 32767) / 65534.0) * width
                    if span[axis] > 0:
                        self.assertGreaterEqual(decoded, bbox[axis] - 1e-3)
                        self.assertLessEqual(decoded, bbox[axis + 3] + 1e-3)

            normal_bytes = self.blob[norm_offset:norm_end]
            self.assertTrue(any(byte != 0 for byte in normal_bytes))
            for byte in normal_bytes:
                signed = byte if byte < 128 else byte - 256
                self.assertGreaterEqual(signed, -127)
                self.assertLessEqual(signed, 127)

            cursor = idx_end

        self.assertEqual(cursor, len(self.blob))

    def test_pivot_locations(self) -> None:
        by_index = {part["index"]: part for part in self.parts}

        kingpin = next(part for part in self.parts if part["name"] == "P02 kingpin")
        self.assertEqual(kingpin["code"], "P02")
        self.assertAlmostEqual(kingpin["centroid"][0], YAW_KINGPIN[0], delta=1e-6)
        self.assertAlmostEqual(kingpin["centroid"][2], YAW_KINGPIN[1], delta=1e-6)

        cap = next(part for part in self.parts if part["name"] == "B08 kingpin cap")
        self.assertAlmostEqual(cap["centroid"][0], YAW_KINGPIN[0], delta=1e-6)
        self.assertAlmostEqual(cap["centroid"][2], YAW_KINGPIN[1], delta=1e-6)

        yaw_pinion = by_index[16]
        self.assertEqual(yaw_pinion["name"], "REF 28BYJ spindle")
        self.assertAlmostEqual(yaw_pinion["centroid"][0], YAW_PINION[0], delta=1e-6)
        self.assertAlmostEqual(yaw_pinion["centroid"][2], YAW_PINION[1], delta=1e-6)

        lift = next(part for part in self.parts if part["name"] == "P03 horn 18T")
        self.assertEqual(lift["code"], "P03")
        self.assertAlmostEqual(lift["centroid"][0], LIFT_PINION[0], delta=1e-6)
        self.assertAlmostEqual(lift["centroid"][1], LIFT_PINION[1], delta=1e-6)

        shoulder_gears = [part for part in self.parts if part["code"] == "C05"]
        self.assertEqual(len(shoulder_gears), 3)
        for gear in shoulder_gears:
            self.assertAlmostEqual(gear["centroid"][0], SHOULDER[0], delta=1e-6)
            self.assertAlmostEqual(gear["centroid"][1], SHOULDER[1], delta=1e-6)

        long_rivets = [part for part in self.parts if part["code"] == "P04"]
        short_rivets = [part for part in self.parts if part["code"] == "P05"]
        self.assertEqual(len(long_rivets), 4)
        self.assertEqual(len(short_rivets), 4)

        def xy_pairs(parts):
            return {(round(part["centroid"][0], 3), round(part["centroid"][1], 3)) for part in parts}

        self.assertEqual(xy_pairs(long_rivets), {SHOULDER, WRIST})
        self.assertEqual(xy_pairs(short_rivets), {LOWER_SHOULDER, LOWER_WRIST})
        for rivet in long_rivets + short_rivets:
            self.assertIn(rivet["name"], {"P04 long rivet", "P05 short rivet"})

        self.assertAlmostEqual(WRIST[0] - SHOULDER[0], LINK_LENGTH, delta=1e-6)
        self.assertAlmostEqual(LOWER_WRIST[0] - LOWER_SHOULDER[0], LINK_LENGTH, delta=1e-6)
        self.assertAlmostEqual(SPINDLE_X - WRIST[0], 30.0, delta=1e-6)

        spindle = by_index[50]
        self.assertEqual(spindle["name"], "REF 28BYJ spindle")
        self.assertAlmostEqual(spindle["centroid"][0], SPINDLE_X, delta=1e-6)
        self.assertAlmostEqual(spindle["centroid"][2], YAW_KINGPIN[1], delta=1e-6)

        wrist_shelf = next(part for part in self.parts if part["name"] == "E02 wrist shelf")
        self.assertAlmostEqual(wrist_shelf["centroid"][0], SPINDLE_X, delta=1e-6)
        self.assertAlmostEqual(wrist_shelf["centroid"][2], YAW_KINGPIN[1], delta=1e-6)


if __name__ == "__main__":
    unittest.main()
