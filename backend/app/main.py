from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from routes import signaling

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(signaling.router)

@app.get("/")
def read_root():
    return {"message": "Welcome to the Sign Language Communication System API"}