import os

def env_bool(name):
  value = os.environ[name].strip().lower()
  if value in ("true", "1", "yes"):
    return True
  if value in ("false", "0", "no"):
    return False
  raise ValueError(f"{name} must be true or false, got {value!r}")