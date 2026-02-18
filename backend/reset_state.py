
import asyncio
import os
from motor.motor_asyncio import AsyncIOMotorClient

# Connect to DB
client = AsyncIOMotorClient("mongodb://mongo:27017")
db = client["cra_responde_v2"]

async def reset_state():
    state = await db.state.find_one()
    if not state:
        print("No state found.")
        return

    print(f"Current status: {state.get('status')}")
    
    if state.get('status') == 'processing':
        print("State is stuck in processing. Resetting to ready...")
        await db.state.update_one(
            {"_id": state["_id"]},
            {"$set": {"status": "ready"}}
        )
        print("State reset to ready.")
    else:
        print("State is not stuck.")

if __name__ == "__main__":
    asyncio.run(reset_state())
