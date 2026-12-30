"""Run pytest and print results — avoids PowerShell pipe/redirect issues."""
import subprocess
import sys

result = subprocess.run(
    [
        sys.executable, "-m", "pytest",
        "tests/test_stage7.py",
        "tests/test_audio_utils.py",
        "tests/test_json_parser.py",
        "tests/test_piper_service.py",
        "-v", "--tb=short",
    ],
    capture_output=True,
    text=True,
)
print(result.stdout)
if result.stderr:
    print(result.stderr)
sys.exit(result.returncode)
