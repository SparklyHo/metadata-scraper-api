from dotenv import load_dotenv
load_dotenv()

import os
from app.auth import create_key

tier = os.getenv("TIER", "free")
key = create_key(tier=tier)
print("API key created:")
print(key)
print(f"Tier: {tier}")
