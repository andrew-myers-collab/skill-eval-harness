"""Write the synthetic sample set. Usage: python scripts/make_sample_data.py [OUT_DIR]"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from skeval import sampledata  # noqa: E402

if __name__ == "__main__":
    for path in sampledata.write(sys.argv[1] if len(sys.argv) > 1 else "sample_data"):
        print(f"wrote {path}")
