
import os
import sys
from pathlib import Path

# Add backend to path
backend_dir = Path(__file__).parent / "backend"
sys.path.append(str(backend_dir))

try:
    print("Loading environment...")
    from dotenv import load_dotenv
    load_dotenv(backend_dir / ".env")
    
    print(f"GOOGLE_API_KEY present: {'Yes' if os.environ.get('GOOGLE_API_KEY') else 'No'}")
    
    print("Importing rag_service...")
    from services import rag_service
    print("rag_service imported successfully.")
    
    print("Importing server...")
    import server
    print("server imported successfully.")
    
    print("Verification complete.")
except Exception as e:
    print(f"Verification failed: {e}")
    import traceback
    traceback.print_exc()
