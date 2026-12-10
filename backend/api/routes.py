import base64
import binascii
import datetime
import logging
import math
import uuid
from typing import Optional

from fastapi import APIRouter, File, UploadFile, Form, HTTPException, Query
from fastapi.concurrency import run_in_threadpool
from pydantic import BaseModel

from api.ml_engine import process_image, validate_face_fast
from database import insert_scan, get_all_scans, get_scan_by_user_id

logger = logging.getLogger("visage.routes")
router = APIRouter()
MAX_IMAGE_BYTES = 10 * 1024 * 1024
MAX_BASE64_CHARS = (MAX_IMAGE_BYTES * 4 // 3) + 64


async def _read_bounded_upload(upload: UploadFile) -> bytes:
    data = await upload.read(MAX_IMAGE_BYTES + 1)
    if len(data) > MAX_IMAGE_BYTES:
        raise HTTPException(status_code=413, detail="Image payload exceeds 10 MB limit.")
    return data


class VitalsAI(BaseModel):
    heart_rate: float
    hrv: float
    breathing_rate: float
    blood_pressure: str
    stress_index: float

class EmpathicAI(BaseModel):
    dominant_emotion: str
    vocal_tone_stress: float
    sentiment_score: float
    trust_index: float

class DermalHealth(BaseModel):
    skin_tone_hex: str
    fitzpatrick_type: str
    melanin_index: float

class Metrics(BaseModel):
    vitals_ai: VitalsAI
    empathic_ai: EmpathicAI
    dermal_health: DermalHealth

class AnalysisResponse(BaseModel):
    status: str
    timestamp: str
    analysis_id: str
    metrics: Metrics

class FaceBox(BaseModel):
    x: float
    y: float
    width: float
    height: float

class ValidationResponse(BaseModel):
    face_detected: bool
    face_centered: bool
    forehead_visible: bool
    face_box: Optional[FaceBox] = None

@router.post("/analyze/validate_face", response_model=ValidationResponse)
async def validate_face(
    image_payload: UploadFile = File(...)
):
    try:
        image_bytes = await _read_bounded_upload(image_payload)
        if not image_bytes:
            return ValidationResponse(face_detected=False, face_centered=False, forehead_visible=False)
        res = await run_in_threadpool(validate_face_fast, image_bytes)
        return ValidationResponse(**res)
    except HTTPException:
        raise
    except Exception:
        logger.exception("Face validation failed")
        return ValidationResponse(face_detected=False, face_centered=False, forehead_visible=False)

@router.post("/analyze/facial_feature_set", response_model=AnalysisResponse)
async def analyze_facial_features(
    user_id: str = Form(...),
    full_name: str = Form("Unknown"),
    age: str = Form("Unknown"),
    gender: str = Form("Unknown"),
    ambient_lux: float = Form(...),
    calibration_index: int = Form(...),
    image_payload: UploadFile = File(None),
    image_base64: str = Form(None)
):
    try:
        clean_user_id = user_id.strip()
        if not clean_user_id or len(clean_user_id) > 128:
            raise ValueError("user_id must be between 1 and 128 characters.")
        if not math.isfinite(ambient_lux) or ambient_lux < 0:
            raise ValueError("ambient_lux must be a finite non-negative number.")
        if calibration_index < 0:
            raise ValueError("calibration_index must be non-negative.")

        clean_full_name = full_name.strip()[:120] or "Unknown"
        clean_age = age.strip()[:16] or "Unknown"
        clean_gender = gender.strip()[:32] or "Unknown"

        # Resolve image bytes from base64 or file upload
        if image_base64 and image_base64.strip():
            # Strip data URI prefix and embedded whitespace if present
            raw_b64 = image_base64.split(",", 1)[1] if "," in image_base64 else image_base64
            clean_b64 = "".join(raw_b64.split())
            if len(clean_b64) > MAX_BASE64_CHARS:
                raise HTTPException(status_code=413, detail="Image payload exceeds 10 MB limit.")
            try:
                image_bytes = base64.b64decode(clean_b64, validate=True)
            except (binascii.Error, ValueError) as exc:
                raise ValueError("Invalid base64 image payload.") from exc
            if len(image_bytes) > MAX_IMAGE_BYTES:
                raise HTTPException(status_code=413, detail="Image payload exceeds 10 MB limit.")
        elif image_payload:
            image_bytes = await _read_bounded_upload(image_payload)
        else:
            raise ValueError("No image payload provided.")

        if not image_bytes:
            raise ValueError("Empty image payload.")
        
        # Process the image with MediaPipe 100-Point mapping
        ml_results = await run_in_threadpool(process_image, image_bytes)
        
        # Save to database for Admin Portal
        await run_in_threadpool(insert_scan, clean_user_id, clean_full_name, clean_age, clean_gender, image_bytes, ml_results)
        
        return AnalysisResponse(
            status="success",
            timestamp=datetime.datetime.now(datetime.timezone.utc).isoformat().replace("+00:00", "Z"),
            analysis_id=f"req-{clean_user_id[:5]}-{uuid.uuid4().hex[:8]}",
            metrics=Metrics(**ml_results)
        )
    except HTTPException:
        raise
    except ValueError as ve:
        # Catch specific ML engine validation errors (NO_FACE_DETECTED, etc.)
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception:
        logger.exception("ML Engine Error")
        raise HTTPException(status_code=500, detail="Internal AI Engine Error")

@router.get("/admin/records")
def fetch_admin_records(
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
):
    try:
        records = get_all_scans(limit=limit, offset=offset)
        return {"status": "success", "count": len(records), "data": records}
    except Exception:
        logger.exception("DB Error fetching admin records")
        raise HTTPException(status_code=500, detail="Failed to fetch records")

@router.get("/admin/record/{user_id}")
def fetch_single_record(user_id: str):
    clean_user_id = user_id.strip()
    if not clean_user_id or len(clean_user_id) > 128:
        raise HTTPException(status_code=400, detail="user_id must be between 1 and 128 characters")
    try:
        record = get_scan_by_user_id(clean_user_id)
        if not record:
            raise HTTPException(status_code=404, detail="Scan not found")
        return {"status": "success", "data": record}
    except HTTPException:
        raise
    except Exception:
        logger.exception("DB Error fetching single record")
        raise HTTPException(status_code=500, detail="Failed to fetch record")
