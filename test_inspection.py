import unittest

from PIL import Image

from inspection import BrightnessInspector, BrightnessSettings, ROI, roi_preview


class InspectionTests(unittest.TestCase):
    def test_brightness_boundaries_and_score(self):
        for brightness, verdict in [(79, "NG"), (80, "OK"), (180, "OK"), (181, "NG")]:
            with self.subTest(brightness=brightness):
                image = Image.new("RGB", (4, 4), (brightness,) * 3)
                result = BrightnessInspector().inspect(image, ROI(0, 0, 4, 4), BrightnessSettings())
                self.assertEqual(result.verdict, verdict)
                self.assertAlmostEqual(result.score, brightness / 255 * 100)

    def test_roi_and_settings_validation(self):
        image = Image.new("RGB", (4, 4))
        for roi in [ROI(0, 0, 0, 1), ROI(-1, 0, 1, 1), ROI(3, 0, 2, 1)]:
            with self.subTest(roi=roi), self.assertRaises(ValueError):
                BrightnessInspector().inspect(image, roi, BrightnessSettings())
        with self.assertRaises(ValueError):
            BrightnessInspector().inspect(image, ROI(0, 0, 1, 1), BrightnessSettings(181, 180))

    def test_roi_uses_only_selected_pixels_and_preserves_original(self):
        image = Image.new("RGB", (3, 3), "black")
        image.putpixel((1, 1), (100, 100, 100))
        roi = ROI(1, 1, 1, 1)
        self.assertEqual(BrightnessInspector().inspect(image, roi, BrightnessSettings()).measurements["mean_brightness"], 100)
        roi_preview(image, roi)
        self.assertEqual(image.getpixel((1, 1)), (100, 100, 100))


if __name__ == "__main__":
    unittest.main()
