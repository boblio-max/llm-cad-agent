from fastapi import FastAPI, WebSocket, WebSocketDisconnect
import cadquery as cq
import litellm
# import g4f  # Uncomment if using g4f directly
from pydantic import BaseModel
import uvicorn
import json

app = FastAPI(title="AgentCAD Backend")

class PromptRequest(BaseModel):
    prompt: str

@app.post("/generate")
async def generate_cad(request: PromptRequest):
    """
    Generate CadQuery code from a natural language prompt using litellm.
    """
    try:
        # Instruction for the LLM
        system_prompt = "You are a CAD assistant. Generate python code using the `cadquery` library based on the user's prompt. Only return the python code."
        
        response = litellm.completion(
            model="gpt-3.5-turbo", # Can be changed or configured
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": request.prompt}
            ]
        )
        code = response.choices[0].message.content
        return {"status": "success", "code": code}
    except Exception as e:
        return {"status": "error", "message": str(e)}

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """
    WebSocket endpoint for real-time interaction or streaming code generation.
    """
    await websocket.accept()
    try:
        while True:
            data = await websocket.receive_text()
            
            # Example response
            # In a real app, you would pass 'data' to litellm stream it back to the client
            await websocket.send_json({
                "type": "message",
                "content": f"Received your command: {data}. Generating CadQuery code..."
            })
            
    except WebSocketDisconnect:
        print("Client disconnected")

if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
