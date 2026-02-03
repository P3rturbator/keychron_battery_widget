import unittest

class TestBatteryParsing(unittest.TestCase):
    def test_parsing(self):
        # Mock report data where index 20 is the battery level
        report = bytearray([0] * 64)
        report[20] = 0x50 # 80%

        hex_data = report.hex()
        data_array = [hex_data[x:x+2] for x in range(0, len(hex_data), 2)]
        battery_level = int(data_array[20], 16)

        self.assertEqual(battery_level, 80)

        # Test charging (> 100)
        report[20] = 0x65 # 101%
        hex_data = report.hex()
        data_array = [hex_data[x:x+2] for x in range(0, len(hex_data), 2)]
        battery_level = int(data_array[20], 16)
        self.assertEqual(battery_level, 101)

if __name__ == "__main__":
    unittest.main()
