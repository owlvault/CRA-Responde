
import asyncio
import os
from motor.motor_asyncio import AsyncIOMotorClient
from passlib.context import CryptContext
from server import pwd_context  # Import the actual context being used

# Mock Env Vars if needed, but we rely on existing ones or will set them in exec
# Ideally we import from server, but server has side effects (connecting to DB at module level?)
# server.py connects to DB at module level. Importing it might be messy if env vars aren't set in the script context the same way.
# But inside docker exec, env vars should be available if we use the same environment? No, exec doesn't inherit container env vars automatically explicitly in all shells depending on how we invoke. 
# Better to replicate the minimal logic.

import bcrypt
# Re-apply monkeypatch just in case (though server.py imports passlib after patching?)
# Actually I'll just import pwd_context from server if possible, OR recreate it.
# To be safe and test exact same config, I should try to import.
# But server.py has global code that runs on import.

import logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def test_auth():
    print("Connecting to DB...")
    # Get MONGODB_URL from env
    mongo_url = os.environ.get("MONGO_URL", "mongodb://mongo:27017")
    db_name = os.environ.get("DB_NAME", "cra_responde_v2")
    
    client = AsyncIOMotorClient(mongo_url)
    db = client[db_name]
    
    print(f"Querying user admin@sabia.com in {db_name}...")
    user = await db.users.find_one({"email": "admin@sabia.com"})
    
    if not user:
        print("User NOT FOUND via async driver.")
        return

    hashed = user['hashed_password']
    print(f"Found user. Hash starts with: {hashed[:15]}...")
    
    password = "admin123"
    print(f"Verifying password '{password}'...")
    
    try:
        # Recreate context exactly as in server.py
        # pwd_context = CryptContext(schemes=["argon2", "bcrypt"], deprecated="auto")
        # BUT we want to use the one from server.py if possible to match monkeypatching.
        # Let's try to verify with a fresh context first, assuming monkeypatch isn't needed for argon2 verification 
        # (unless passlib tries to load bcrypt backend even for argon2?)
        
        # We need the monkeypatch if we use passlib at all and bcrypt is installed?
        import bcrypt
        try:
            bcrypt.__about__
        except AttributeError:
             pass # We are in the script, we might need to patch it if we import server
        
        # Let's blindly apply patch
        try:
            bcrypt.__about__
        except AttributeError:
            class Attr:
                __version__ = bcrypt.__version__
            bcrypt.__about__ = Attr()
            
        from passlib.context import CryptContext
        pwd_context = CryptContext(schemes=["argon2", "bcrypt"], deprecated="auto")
        
        result = pwd_context.verify(password, hashed)
        print(f"Verification Result: {result}")
        
    except Exception as e:
        print(f"Verification FAILED with error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    loop.run_until_complete(test_auth())
