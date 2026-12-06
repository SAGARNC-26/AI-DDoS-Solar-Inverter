from fastapi import FastAPI
from app.api.events import router as events_router
from app.api.telemetry import router as telemetry_router
from app.database.database import Base, engine
from app.database import models
from fastapi.middleware.cors import CORSMiddleware
from app.api.simulation import router as simulation_router
from app.api.ip_blocks import router as ip_blocks_router
Base.metadata.create_all(bind=engine)


app = FastAPI(
    title="AI DDoS Solar Inverter Security System",
    description="Backend API for solar-inverter cybersecurity monitoring",
    version="1.0.0"
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/api/health")
def health_check():
    return {
        "status": "online",
        "service": "solar-inverter-security-backend"
    }


app.include_router(telemetry_router)
app.include_router(events_router)
app.include_router(simulation_router)
app.include_router(ip_blocks_router)