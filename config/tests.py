import os
from unittest import mock
from django.test import SimpleTestCase
from config.env import env_bool

class EnvBoolTests(SimpleTestCase):
  def test_true_values(self):
    for raw in ("true", "True", " 1 ", "YES"):
      with self.subTest(raw=raw), mock.patch.dict(os.environ, {"FLAG": raw}):
        self.assertTrue(env_bool("FLAG"))

  def test_invalid_value_raises(self):
    with mock.patch.dict(os.environ, {"FLAG": "maybe"}):
      with self.assertRaises(ValueError):
        env_bool("FLAG")
        
  def test_false_values(self):
    for raw in ('false', "False", "No", " 0 "):
      with self.subTest(raw=raw), mock.patch.dict(os.environ, {"FLAG": raw}):
        self.assertFalse(env_bool("FLAG"))
  
  def test_whitespace_values(self):
    for raw in (" true", " True", " 1 ", " YES", "true ", "True ", " 1 ", "YES "):
      with self.subTest(raw=raw), mock.patch.dict(os.environ, {"FLAG": raw}):
        self.assertTrue(env_bool("FLAG"))
        
  def test_missing_values(self):
    with mock.patch.dict(os.environ, {}, clear=True):
      with self.assertRaises(KeyError):
        env_bool("FLAG")