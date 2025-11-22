import os, sys

# Add project root + src to Python path
sys.path.append(os.path.dirname(__file__))
sys.path.append(os.path.join(os.path.dirname(__file__), "src"))

from apply_to_job import main
import argparse
import asyncio

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--test-data", required=True)
    parser.add_argument("--resume", required=True)
    args = parser.parse_args()

    asyncio.run(main(args.test_data, args.resume))
