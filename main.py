from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import uvicorn
from src.db.models import db
from src.scraper.scraper import JobScraper
import os
from dotenv import load_dotenv
from transformers import pipeline


load_dotenv()

app = FastAPI(
    title="Job Market Intelligence API",
    description="AI-powered job market analytics for Canada",
    version="1.0.0"
)

# Enable CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize database on startup
@app.on_event("startup")
async def startup_event():
    print("🚀 Starting Job Market Intelligence API...")
    print("📦 Loading NLP models...")
    global ner_pipeline
    ner_pipeline = pipeline("ner", model="dbmdz/bert-large-cased-finetuned-conll03-english", aggregation_strategy="simple")
    print("✅ NLP models loaded!")
    
    db.connect()
    db.create_tables()


@app.on_event("shutdown")
async def shutdown_event():
    print("🛑 Shutting down...")
    db.close()

# Routes
@app.get("/")
async def root():
    return {
        "message": "Welcome to Job Market Intelligence API",
        "version": "1.0.0",
        "endpoints": {
            "jobs": "/api/jobs",
            "stats": "/api/stats",
            "scrape": "/api/scrape",
            "health": "/health"
        }
    }

@app.get("/health")
async def health_check():
    return {"status": "✅ Healthy", "service": "Job Market Intelligence API"}

@app.get("/api/jobs")
async def get_jobs(limit: int = 20, offset: int = 0):
    """Get paginated list of jobs"""
    try:
        jobs = db.get_jobs(limit=limit, offset=offset)
        return {
            "status": "success",
            "count": len(jobs),
            "data": jobs
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/scrape")
async def scrape_jobs(keyword: str = "software engineer", location: str = "Toronto, ON", pages: int = 2):
    """Trigger job scraping"""
    try:
        scraper = JobScraper()
        jobs = scraper.scrape_indeed(keyword=keyword, location=location, pages=pages)
        
        # Insert into database
        inserted_count = 0
        for job in jobs:
            job_id = db.insert_job(job)
            if job_id:
                inserted_count += 1
        
        return {
            "status": "success",
            "scraped": len(jobs),
            "inserted": inserted_count,
            "message": f"Scraped {len(jobs)} jobs, inserted {inserted_count} to database"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/stats")
async def get_stats():
    """Get job market statistics"""
    try:
        jobs = db.get_jobs(limit=1000)
        
        if not jobs:
            return {"message": "No jobs in database"}
        
        total_jobs = len(jobs)
        avg_salary = sum([j.get('salary_max', 0) or 0 for j in jobs]) / total_jobs if total_jobs > 0 else 0
        
        locations = {}
        for job in jobs:
            loc = job.get('location', 'Unknown')
            locations[loc] = locations.get(loc, 0) + 1
        
        top_location = max(locations, key=locations.get) if locations else 'Unknown'
        
        return {
            "status": "success",
            "total_jobs": total_jobs,
            "avg_salary": round(avg_salary, 2),
            "top_location": top_location,
            "location_breakdown": locations
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/search")
async def search_jobs(keyword: str = "python"):
    """Search jobs by keyword in title"""
    try:
        jobs = db.get_jobs(limit=100)
        results = [j for j in jobs if keyword.lower() in j.get('title', '').lower()]
        
        return {
            "status": "success",
            "search_term": keyword,
            "results_count": len(results),
            "data": results
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/seed")
def seed_database():
    try:
        mock_jobs = [
            {
                "job_id": "job_001",
                "title": "Python Developer",
                "company": "Salesforce",
                "location": "Toronto",
                "salary_min": 110000,
                "salary_max": 130000,
                "description": "FastAPI MySQL ETL pipelines Python Django",
                "url": "https://example.com/job1",
                "posted_date": "2025-12-27",
                "source": "mock"
            },
            {
                "job_id": "job_002",
                "title": "Data Engineer",
                "company": "Shopify",
                "location": "Ottawa",
                "salary_min": 100000,
                "salary_max": 120000,
                "description": "Snowflake Airflow pipelines SQL optimization",
                "url": "https://example.com/job2",
                "posted_date": "2025-12-27",
                "source": "mock"
            },
            {
                "job_id": "job_003",
                "title": "Backend SWE",
                "company": "RBC",
                "location": "London ON",
                "salary_min": 95000,
                "salary_max": 115000,
                "description": "Java Spring Boot Microservices AWS",
                "url": "https://example.com/job3",
                "posted_date": "2025-12-27",
                "source": "mock"
            },
            {
                "job_id": "job_004",
                "title": "Fullstack Developer",
                "company": "TD Bank",
                "location": "Toronto",
                "salary_min": 105000,
                "salary_max": 125000,
                "description": "React Node.js PostgreSQL TypeScript",
                "url": "https://example.com/job4",
                "posted_date": "2025-12-27",
                "source": "mock"
            },
            {
                "job_id": "job_005",
                "title": "ML Engineer",
                "company": "Google",
                "location": "Waterloo",
                "salary_min": 130000,
                "salary_max": 150000,
                "description": "TensorFlow PyTorch HuggingFace NLP",
                "url": "https://example.com/job5",
                "posted_date": "2025-12-27",
                "source": "mock"
            }
        ]
        
        inserted_count = 0
        for job in mock_jobs:
            job_id = db.insert_job(job)
            if job_id:
                inserted_count += 1
        
        return {"message": f"Seeded {inserted_count} jobs successfully"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/analyze-skills")
def analyze_skills(job_id: int):
    """Extract skills from job description using NER"""
    try:
        jobs = db.get_jobs(limit=1000)
        job = next((j for j in jobs if j.get('id') == job_id), None)
        
        if not job:
            raise HTTPException(status_code=404, detail="Job not found")
        
        # Extract entities (skills, technologies, tools)
        text = f"{job['title']}. {job['description']}"
        entities = ner_pipeline(text)
        
        # Convert entities to clean dict format
        skills = []
        for entity in entities:
            skills.append({
                "skill": str(entity.get('word', '')).strip(),
                "confidence": float(round(entity.get('score', 0), 2)),
                "type": str(entity.get('entity_group', ''))
            })
        
        return {
            "job_id": int(job_id),
            "title": str(job.get("title", "")),
            "description": str(job.get("description", "")[:200]),
            "skills_found": len(skills),
            "skills": skills
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/salary-analytics")
def salary_analytics():
    """Salary statistics with min/max/avg"""
    try:
        jobs = db.get_jobs(limit=1000)
        
        if not jobs:
            return {"message": "No jobs in database"}
        
        salaries = [j.get('salary_max', 0) or 0 for j in jobs if j.get('salary_max')]
        
        if not salaries:
            return {"message": "No salary data available"}
        
        avg_salary = sum(salaries) / len(salaries)
        min_salary = min(salaries)
        max_salary = max(salaries)
        
        # Salary ranges
        salary_ranges = {
            "80k-100k": len([s for s in salaries if 80000 <= s <= 100000]),
            "100k-120k": len([s for s in salaries if 100000 < s <= 120000]),
            "120k-150k": len([s for s in salaries if 120000 < s <= 150000]),
            "150k+": len([s for s in salaries if s > 150000])
        }
        
        return {
            "total_jobs": len(jobs),
            "salary_stats": {
                "average": round(avg_salary, 2),
                "minimum": min_salary,
                "maximum": max_salary,
                "median": sorted(salaries)[len(salaries)//2]
            },
            "salary_distribution": salary_ranges
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/location-insights")
def location_insights():
    """Top locations by job count + salary"""
    try:
        jobs = db.get_jobs(limit=1000)
        
        locations_data = {}
        for job in jobs:
            loc = job.get('location', 'Unknown')
            if loc not in locations_data:
                locations_data[loc] = {
                    "count": 0,
                    "avg_salary": 0,
                    "salaries": []
                }
            locations_data[loc]["count"] += 1
            if job.get('salary_max'):
                locations_data[loc]["salaries"].append(job['salary_max'])
        
        # Calculate averages
        for loc in locations_data:
            if locations_data[loc]["salaries"]:
                locations_data[loc]["avg_salary"] = round(
                    sum(locations_data[loc]["salaries"]) / len(locations_data[loc]["salaries"]), 2
                )
            del locations_data[loc]["salaries"]  # Remove temp list
        
        # Sort by count
        top_locations = sorted(locations_data.items(), key=lambda x: x[1]["count"], reverse=True)
        
        return {
            "total_locations": len(locations_data),
            "top_locations": [
                {
                    "location": loc[0],
                    "job_count": loc[1]["count"],
                    "avg_salary": loc[1]["avg_salary"]
                }
                for loc in top_locations[:10]
            ]
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True
    )
 
