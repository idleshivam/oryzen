from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.models.job import Job
from app.models.organization import Organization
from app.models.customer import Customer
from app.schemas.job import JobCreate, JobResponse

router = APIRouter()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.post("/jobs", response_model=JobResponse)
def create_job(job: JobCreate, db: Session = Depends(get_db)):
    # Verify organization exists
    organization = db.query(Organization).filter(Organization.id == job.organization_id).first()
    if not organization:
        raise HTTPException(
            status_code=404,
            detail="Organization not found"
        )

    # Verify customer exists
    customer = db.query(Customer).filter(Customer.id == job.customer_id).first()
    if not customer:
        raise HTTPException(
            status_code=404,
            detail="Customer not found"
        )

    # Verify customer belongs to the organization
    if customer.organization_id != job.organization_id:
        raise HTTPException(
            status_code=400,
            detail="Customer does not belong to specified organization"
        )

    new_job = Job(
        organization_id=job.organization_id,
        customer_id=job.customer_id,
        origin=job.origin,
        destination=job.destination,
        transport_mode=job.transport_mode,
        cargo_profile=job.cargo_profile,
        status=job.status or "New"
    )

    db.add(new_job)
    db.commit()
    db.refresh(new_job)

    return new_job


@router.get("/jobs", response_model=list[JobResponse])
def get_jobs(organization_id: int | None = None, db: Session = Depends(get_db)):
    query = db.query(Job)
    if organization_id:
        query = query.filter(Job.organization_id == organization_id)
    jobs = query.all()

    return jobs


@router.get("/jobs/{job_id}", response_model=JobResponse)
def get_job(job_id: int, db: Session = Depends(get_db)):
    job = db.query(Job).filter(Job.id == job_id).first()

    if not job:
        raise HTTPException(
            status_code=404,
            detail="Job not found"
        )

    return job
