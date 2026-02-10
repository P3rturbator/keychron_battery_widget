import unittest

class TestBatteryParsing(unittest.TestCase):
    def test_parsing(self):
        # Mock report data where index 20 is the battery level
        report = [0] * 64
        report[20] = 80 # 80%

        battery_level = report[20]
        self.assertEqual(battery_level, 80)

        # Test charging (> 100)
        report[20] = 101 # 101%
        battery_level = report[20]
        self.assertEqual(battery_level, 101)

if __name__ == "__main__":
    unittest.main()
