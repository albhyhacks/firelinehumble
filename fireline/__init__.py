"""Fireline: offline wildfire simulation and decision tool."""
from pathlib import Path

import yaml

CONFIG = yaml.safe_load((Path(__file__).parent.parent / "config.yaml").read_text())
