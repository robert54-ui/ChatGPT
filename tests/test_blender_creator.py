import importlib.util
import pathlib
import unittest

SCRIPT = pathlib.Path(__file__).resolve().parents[1] / "scripts" / "blender_creator.py"
spec = importlib.util.spec_from_file_location("blender_creator", SCRIPT)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class BlenderSpecTests(unittest.TestCase):
    def valid_spec(self):
        return {
            "title": "Test Scene",
            "duration_seconds": 3,
            "fps": 24,
            "resolution": [1280, 720],
            "objects": [{
                "name": "Test Cube",
                "type": "cube",
                "location": [0, 0, 0],
                "scale": [1, 1, 1],
                "rotation": [0, 0, 0],
                "color": [0.2, 0.4, 0.8],
                "motion": "spin",
            }],
        }

    def test_valid_scene_is_normalized(self):
        result = module.validate_spec(self.valid_spec())
        self.assertEqual(result["fps"], 24)
        self.assertEqual(result["objects"][0]["type"], "cube")

    def test_rejects_unknown_top_level_fields(self):
        data = self.valid_spec()
        data["python"] = "print('not allowed')"
        with self.assertRaises(ValueError):
            module.validate_spec(data)

    def test_rejects_unsupported_object_types(self):
        data = self.valid_spec()
        data["objects"][0]["type"] = "arbitrary_script"
        with self.assertRaises(ValueError):
            module.validate_spec(data)

    def test_rejects_out_of_range_coordinates(self):
        data = self.valid_spec()
        data["objects"][0]["location"] = [999, 0, 0]
        with self.assertRaises(ValueError):
            module.validate_spec(data)

    def test_rejects_too_many_frames(self):
        data = self.valid_spec()
        data["duration_seconds"] = 60
        with self.assertRaises(ValueError):
            module.validate_spec(data)


if __name__ == "__main__":
    unittest.main()
