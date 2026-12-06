
import subprocess
import sys
from pathlib import Path

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

router = APIRouter(prefix="/api/simulation", tags=["Simulation"])

PROJECT_ROOT = Path(__file__).resolve().parents[3]
ATTACKER_DIR = PROJECT_ROOT / "attacker"
ATTACKER_SCRIPT = ATTACKER_DIR / "main.py"


class SimulationRequest(BaseModel):
    mode: str
    duration: int = Field(default=5, ge=1, le=10)


@router.post("/run")
def run_simulation(data: SimulationRequest):
    if data.mode not in ("normal", "attack"):
        raise HTTPException(
            status_code=400,
            detail="Mode must be normal or attack"
        )

    if not ATTACKER_SCRIPT.is_file():
        raise HTTPException(
            status_code=500,
            detail=f"Attacker script not found: {ATTACKER_SCRIPT}"
        )

    choice = "1" if data.mode == "normal" else "2"

    try:
        result = subprocess.run(
            [sys.executable, str(ATTACKER_SCRIPT)],
            input=f"{choice}\n{data.duration}\n",
            capture_output=True,
            text=True,
            timeout=30,
            cwd=str(ATTACKER_DIR)
        )

        if result.returncode != 0:
            raise HTTPException(
                status_code=500,
                detail=result.stderr or result.stdout
            )

        return {
            "status": "completed",
            "mode": data.mode,
            "duration": data.duration,
            "output": result.stdout
        }

    except subprocess.TimeoutExpired:
        raise HTTPException(
            status_code=504,
            detail="Simulation timed out"
        )
