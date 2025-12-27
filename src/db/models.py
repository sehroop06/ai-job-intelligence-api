import mysql.connector
from mysql.connector import Error
import os
from dotenv import load_dotenv

load_dotenv()

class Database:
    def __init__(self):
        self.connection = None
        self.cursor = None
    
    def connect(self):
        try:
            self.connection = mysql.connector.connect(
                host=os.getenv('DB_HOST', 'localhost'),
                user=os.getenv('DB_USER', 'root'),
                password=os.getenv('DB_PASSWORD', ''),
                database=os.getenv('DB_NAME', 'job_market_intel')
            )
            self.cursor = self.connection.cursor(dictionary=True)
            print("✅ Database connected!")
            return True
        except Error as e:
            print(f"❌ Connection error: {e}")
            return False
    
    def create_tables(self):
        """Create database tables for job postings"""
        queries = [
            """
            CREATE TABLE IF NOT EXISTS jobs (
                id INT AUTO_INCREMENT PRIMARY KEY,
                job_id VARCHAR(255) UNIQUE NOT NULL,
                title VARCHAR(255) NOT NULL,
                company VARCHAR(255) NOT NULL,
                location VARCHAR(255),
                salary_min INT,
                salary_max INT,
                description LONGTEXT NOT NULL,
                url VARCHAR(500),
                posted_date DATETIME,
                source VARCHAR(100),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                INDEX idx_title (title),
                INDEX idx_company (company),
                INDEX idx_location (location)
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS job_skills (
                id INT AUTO_INCREMENT PRIMARY KEY,
                job_id INT NOT NULL,
                skill VARCHAR(255) NOT NULL,
                confidence FLOAT,
                FOREIGN KEY (job_id) REFERENCES jobs(id) ON DELETE CASCADE,
                INDEX idx_skill (skill)
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS job_stats (
                id INT AUTO_INCREMENT PRIMARY KEY,
                date DATE UNIQUE,
                total_jobs INT,
                avg_salary FLOAT,
                top_location VARCHAR(255),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        ]
        
        for query in queries:
            try:
                self.cursor.execute(query)
                self.connection.commit()
                print(f"✅ Table created/exists")
            except Error as e:
                print(f"❌ Error creating table: {e}")
    
    def insert_job(self, job_data):
        """Insert a job posting"""
        query = """
        INSERT INTO jobs (job_id, title, company, location, salary_min, salary_max, description, url, posted_date, source)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """
        try:
            self.cursor.execute(query, (
                job_data.get('job_id'),
                job_data.get('title'),
                job_data.get('company'),
                job_data.get('location'),
                job_data.get('salary_min'),
                job_data.get('salary_max'),
                job_data.get('description'),
                job_data.get('url'),
                job_data.get('posted_date'),
                job_data.get('source')
            ))
            self.connection.commit()
            return self.cursor.lastrowid
        except Error as e:
            print(f"❌ Error inserting job: {e}")
            return None
    
    def get_jobs(self, limit=100, offset=0):
        """Fetch jobs with pagination"""
        query = "SELECT * FROM jobs ORDER BY posted_date DESC LIMIT %s OFFSET %s"
        try:
            self.cursor.execute(query, (limit, offset))
            return self.cursor.fetchall()
        except Error as e:
            print(f"❌ Error fetching jobs: {e}")
            return []
    
    def close(self):
        if self.connection:
            self.cursor.close()
            self.connection.close()
            print("✅ Database disconnected")

# Initialize database
db = Database()
 
