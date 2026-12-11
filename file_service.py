from pathlib import Path

OUTPUT_DIR = Path("./output")
DATA_DIR = Path("./data")
CACHE_DIR = OUTPUT_DIR / "api_cache"

class FileService:

    def __init__(self):
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
