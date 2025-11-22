from fastapi import APIRouter, HTTPException
from bson import ObjectId
from datetime import datetime
from app.core.db import get_collection
from app.services.offer_matcher import (
    match_job_with_all_cvs,
    match_job_with_one_cv,
)

router = APIRouter()


# ---------------------------------------
# Utility: Convert Mongo documents safely
# ---------------------------------------
def make_json_safe(doc):
    """Convert ObjectId and datetime to JSON-safe types."""
    safe = {}
    for k, v in doc.items():
        if isinstance(v, ObjectId):
            safe[k] = str(v)
        elif isinstance(v, datetime):
            safe[k] = v.isoformat()
        else:
            safe[k] = v
    return safe


# ---------------------------------------
# 1️⃣ Get all job offers
# ---------------------------------------
@router.get("/offers")
async def get_all_job_offers():
    """
    Retrieve all job offers stored in the 'job_offers' collection.
    """
    job_offers = await get_collection("job_offers")
    cursor = job_offers.find({}, {"fit_scores": 0})  # exclude fit_scores for readability
    jobs = []
    async for job in cursor:
        job_doc = make_json_safe(job)
        jobs.append({
            "job_id": job_doc.get("_id"),
            "job_title": job_doc.get("job_title"),
            "department": job_doc.get("department"),
            "location": job_doc.get("location"),
            "created_at": job_doc.get("created_at"),
        })
    return {"total": len(jobs), "job_offers": jobs}


# ---------------------------------------
# 2️⃣ Get a single job offer by ID
# ---------------------------------------
@router.get("/offers/{job_id}")
async def get_job_offer_by_id(job_id: str):
    """Retrieve a single job offer by its ID."""
    if not ObjectId.is_valid(job_id):
        raise HTTPException(status_code=400, detail="Invalid job ID format")

    job_offers = await get_collection("job_offers")
    job = await job_offers.find_one({"_id": ObjectId(job_id)})

    if not job:
        raise HTTPException(status_code=404, detail="Job offer not found")

    return make_json_safe(job)


# ---------------------------------------
# 3️⃣ Get all CVs (for browsing)
# ---------------------------------------
@router.get("/cvs")
async def get_all_cvs():
    """Retrieve all CVs stored in the 'cvs' collection."""
    cvs_collection = await get_collection("cvs")
    cursor = cvs_collection.find({}, {"embedding": 0})  # omit large vectors if stored
    cvs_list = []
    async for cv in cursor:
        cvs_list.append(make_json_safe(cv))

    return {"total": len(cvs_list), "cvs": cvs_list}


# ---------------------------------------
# 4️⃣ Get a single CV by ID
# ---------------------------------------
@router.get("/cvs/{cv_id}")
async def get_cv_by_id(cv_id: str):
    """Retrieve one CV by its ID."""
    if not ObjectId.is_valid(cv_id):
        raise HTTPException(status_code=400, detail="Invalid CV ID format")

    cvs_collection = await get_collection("cvs")
    cv = await cvs_collection.find_one({"_id": ObjectId(cv_id)})

    if not cv:
        raise HTTPException(status_code=404, detail="CV not found")

    return make_json_safe(cv)


# ---------------------------------------
# Existing Offer–CV Matching Endpoints
# ---------------------------------------
@router.get("/offers/{job_id}/match_all")
async def match_offer_with_all_cvs(job_id: str):
    """Compare one job offer with all CVs in the database."""
    job_offers = await get_collection("job_offers")
    cvs = await get_collection("cvs")

    result = await match_job_with_all_cvs(job_id, job_offers, cvs)
    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    return result


@router.get("/offers/{job_id}/match_cv/{cv_id}")
async def match_offer_with_single_cv(job_id: str, cv_id: str):
    """Compare one job offer with a single CV."""
    job_offers = await get_collection("job_offers")
    cvs = await get_collection("cvs")

    result = await match_job_with_one_cv(job_id, cv_id, job_offers, cvs)
    if "error" in result:
        raise HTTPException(status_code=400, detail=result["error"])
    return result