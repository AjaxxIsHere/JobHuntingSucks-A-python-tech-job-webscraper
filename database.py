import sqlite3
import json
from datetime import datetime
import pandas as pd

DB_NAME = "jobs.db"

class JobDatabase:
    def __init__(self, db_name=DB_NAME):
        self.conn = sqlite3.connect(db_name, check_same_thread=False)
        self.cursor = self.conn.cursor()
        self.init_db()

    def init_db(self):
        """Initialize the database schema."""
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS jobs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT,
                company TEXT,
                location TEXT,
                url TEXT UNIQUE,
                description TEXT,
                skills TEXT,
                source TEXT,
                job_type TEXT,
                timestamp DATETIME
            )
        ''')
        
        # Migration: Add job_type column if it doesn't exist
        try:
            self.cursor.execute("ALTER TABLE jobs ADD COLUMN job_type TEXT")
            self.conn.commit()
        except sqlite3.OperationalError:
            # Column already exists
            pass

        self.conn.commit()

    def save_job(self, job_data):
        """
        Save a job to the database.
        job_data: dict containing title, company, location, url, description, skills (list), source
        """
        try:
            # Convert skills list to JSON string for storage
            skills_str = json.dumps(job_data.get('skills', []))
            
            self.cursor.execute('''
                INSERT OR IGNORE INTO jobs (title, company, location, url, description, skills, source, job_type, timestamp)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                job_data.get('title'),
                job_data.get('company'),
                job_data.get('location'),
                job_data.get('url'),
                job_data.get('description'),
                skills_str,
                job_data.get('source'),
                job_data.get('job_type'),
                datetime.now()
            ))
            self.conn.commit()
            return True
        except Exception as e:
            print(f"Error saving job {job_data.get('url')}: {e}")
            return False

    def fetch_jobs(self, location_filter=None, skill_filter=None):
        """
        Fetch jobs based on filters.
        Returns a pandas DataFrame.
        """
        query = "SELECT * FROM jobs"
        params = []
        conditions = []

        if location_filter and location_filter != "All":
            conditions.append("location LIKE ?")
            params.append(f"%{location_filter}%")

        # Note: Skill filtering in SQL with JSON text is tricky. 
        # We'll fetch and filter in Python for simplicity given the scale.
        
        if conditions:
            query += " WHERE " + " AND ".join(conditions)
            
        query += " ORDER BY timestamp DESC"

        df = pd.read_sql_query(query, self.conn, params=params)
        
        # Post-process skills from JSON string to list
        if not df.empty:
            df['skills'] = df['skills'].apply(lambda x: json.loads(x) if x else [])
            
            if skill_filter:
                # Filter rows where at least one selected skill is present
                # skill_filter is a list of selected skills
                def has_skill(job_skills):
                    return any(skill in job_skills for skill in skill_filter)
                
                df = df[df['skills'].apply(has_skill)]
                
        return df

    def get_unique_locations(self):
        self.cursor.execute("SELECT DISTINCT location FROM jobs")
        return [row[0] for row in self.cursor.fetchall() if row[0]]

    def get_all_skills(self):
        """Return a set of all unique skills found in the DB."""
        self.cursor.execute("SELECT skills FROM jobs")
        all_skills = set()
        for row in self.cursor.fetchall():
            if row[0]:
                skills = json.loads(row[0])
                all_skills.update(skills)
        return sorted(list(all_skills))

    def close(self):
        self.conn.close()
