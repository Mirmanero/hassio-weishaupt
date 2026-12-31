"""Every enum state must be a valid option and have a translation in each language."""

from __future__ import annotations

import json
import re
import unittest
from types import SimpleNamespace

from test_sensor_device_info import PACKAGE_ROOT, sensor, sensors

FILES = ["strings.json", *(f"translations/{lang}.json" for lang in ("de", "en", "it"))]
SELECT_KEY = "sg_betriebsart_hk1_vorgabe"
FAULT_KEY = "sg_fehler_warnung_status"
BUTTON_KEY = "sg_warmwasser_push"  # created as a button, which has no state texts


def _entity(definition, raw: int = 0):
    return sensor.WeishauptSensorEntity(
        coordinator=SimpleNamespace(
            data={definition.key: {"value_int": raw, "value_hex": ""}}
        ),
        sensor_def=definition,
        entry=SimpleNamespace(entry_id="entry-123"),
    )


def _states() -> dict[str, list[str]]:
    states = {
        d.key: list(d.value_map.values())
        for d in sensors.ALL_SENSORS
        if d.value_map is not None and d.key != BUTTON_KEY
    }
    states[FAULT_KEY] = sensor.FAULT_STATUS_OPTIONS
    return states


class StateTranslationTests(unittest.TestCase):
    def test_states_are_unique_valid_keys(self) -> None:
        for key, options in _states().items():
            with self.subTest(key=key):
                self.assertEqual(len(options), len(set(options)))
                for option in options:
                    self.assertRegex(option, re.compile(r"^[a-z0-9]+(_[a-z0-9]+)*$"))

    def test_translations_match_states_exactly(self) -> None:
        for file in FILES:
            entity = json.loads((PACKAGE_ROOT / file).read_text(encoding="utf-8"))["entity"]
            translated = {
                key: item["state"]
                for platform in ("sensor", "select")
                for key, item in entity[platform].items()
                if "state" in item
            }
            self.assertIn("state", entity["select"][SELECT_KEY])
            self.assertEqual(set(translated), set(_states()), file)
            for key, options in _states().items():
                with self.subTest(file=file, key=key):
                    self.assertEqual(set(translated[key]), set(options))

    def test_enum_sensors_report_only_declared_options(self) -> None:
        for d in sensors.ALL_SENSORS:
            if d.value_map is None:
                continue
            with self.subTest(key=d.key):
                entity = _entity(d)
                self.assertEqual(entity._attr_device_class, "ENUM")
                self.assertIsNone(d.unit)
                self.assertIsNone(d.state_class)
                for raw, option in d.value_map.items():
                    value = _entity(d, raw).native_value
                    self.assertEqual(value, option)
                    self.assertIn(value, entity._attr_options)
                self.assertIsNone(_entity(d, 250).native_value)
                self.assertEqual(
                    _entity(d, 250).extra_state_attributes["raw_value_int"], 250
                )


if __name__ == "__main__":
    unittest.main()
