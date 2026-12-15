"""Keep the capture time of a photo or video across a copy."""

from importlib.metadata import PackageNotFoundError, version

from keptwhen.manifest import build_manifest, diff_manifest
from keptwhen.repair import apply_path
from keptwhen.scan import inspect_path

try:
    __version__ = version("keptwhen")
except PackageNotFoundError:
    __version__ = "0.1.0"

__all__ = ["__version__", "apply_path", "build_manifest", "diff_manifest", "inspect_path"]
