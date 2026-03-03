import os
import google.generativeai as genai
import pdfplumber
import re
from typing import List, Dict, Any, Tuple
import json
from sklearn.metrics.pairwise import cosine_similarity
import numpy as np

class AIProcessor:
    def __init__(self):
        api_key = os.getenv('GEMINI_API_KEY')
        if not api_key:
            raise ValueError("GEMINI_API_KEY not found in environment variables")
        
        genai.configure(api_key=api_key)
        self.model = genai.GenerativeModel('gemini-pro')
        
    def extract_text_from_pdf(self, pdf_path: str) -> str:
        """Extract text from PDF using pdfplumber"""
        text = ""
        try:
            with pdfplumber.open(pdf_path) as pdf:
                for page in pdf.pages:
                    page_text = page.extract_text()
                    if page_text:
                        text += page_text + "\n"
        except Exception as e:
            print(f"Error extracting PDF: {e}")
            raise
        return text
    
    def parse_resume(self, raw_text: str) -> Dict[str, Any]:
        """Parse resume text and structure it using Gemini"""
        prompt = f"""
        Parse this resume text and return a structured JSON with the following fields:
        - personal_info: dict with name, email, phone, location, linkedin (if available)
        - summary: brief professional summary
        - work_experience: list of dicts with company, title, duration, description
        - education: list of dicts with institution, degree, field, graduation_year
        - skills: list of skills (technical, soft, tools)
        - certifications: list of certifications
        - projects: list of projects with name, description, technologies
        
        Resume Text:
        {raw_text[:5000]}  # Limit text to avoid token limits
        
        Return ONLY valid JSON, no additional text.
        """
        
        try:
            response = self.model.generate_content(prompt)
            # Extract JSON from response
            json_str = re.search(r'\{.*\}', response.text, re.DOTALL).group()
            structured_data = json.loads(json_str)
            return structured_data
        except Exception as e:
            print(f"Error parsing resume with AI: {e}")
            # Fallback to basic parsing
            return self._basic_parse(raw_text)
    
    def _basic_parse(self, text: str) -> Dict[str, Any]:
        """Basic parsing if AI fails"""
        lines = text.split('\n')
        return {
            "personal_info": {"name": lines[0] if lines else ""},
            "summary": "",
            "work_experience": [],
            "education": [],
            "skills": [],
            "certifications": [],
            "projects": []
        }
    
    def polish_profile_text(self, original_text: str) -> str:
        """Rewrite profile text in professional HR style"""
        prompt = f"""
        Rewrite this professional profile text to be more impactful and professional for HR and recruiters.
        Make it concise, highlight achievements, and use action verbs.
        
        Original text: {original_text}
        
        Return only the polished version, no explanations.
        """
        
        try:
            response = self.model.generate_content(prompt)
            return response.text.strip()
        except Exception as e:
            print(f"Error polishing text: {e}")
            return original_text
    
    def extract_skills_from_jd(self, job_description: str) -> List[str]:
        """Extract skills from job description"""
        prompt = f"""
        Extract all technical and soft skills mentioned in this job description.
        Return as a JSON array of skill names.
        
        Job Description:
        {job_description}
        
        Return ONLY valid JSON array, no additional text.
        """
        
        try:
            response = self.model.generate_content(prompt)
            json_str = re.search(r'\[.*\]', response.text, re.DOTALL).group()
            skills = json.loads(json_str)
            return skills
        except Exception as e:
            print(f"Error extracting skills: {e}")
            return []
    
    def calculate_match_score(self, resume_text: str, job_description: str, 
                            candidate_skills: List[str], job_skills: List[str]) -> Dict[str, Any]:
        """Calculate match score between candidate and job"""
        
        # Get semantic similarity using Gemini embeddings
        similarity_prompt = f"""
        Compare the resume and job description and calculate a match score from 0-100.
        
        Resume Summary: {resume_text[:1000]}
        Job Description: {job_description[:1000]}
        
        Consider:
        1. Skill match (weight: 40%)
        2. Experience relevance (weight: 30%)
        3. Domain fit (weight: 20%)
        4. Education requirements (weight: 10%)
        
        Return JSON with:
        - overall_score: number 0-100
        - skill_match_score: number 0-100
        - experience_match_score: number 0-100
        - missing_skills: array of skills from job not in resume
        - matching_skills: array of skills that match
        - explanation: brief explanation of score
        """
        
        try:
            response = self.model.generate_content(similarity_prompt)
            json_str = re.search(r'\{.*\}', response.text, re.DOTALL).group()
            match_data = json.loads(json_str)
            return match_data
        except Exception as e:
            print(f"Error calculating match: {e}")
            # Fallback to simple skill matching
            return self._simple_match(candidate_skills, job_skills)
    
    def _simple_match(self, candidate_skills: List[str], job_skills: List[str]) -> Dict[str, Any]:
        """Simple skill-based matching"""
        candidate_skills_set = set(s.lower() for s in candidate_skills)
        job_skills_set = set(s.lower() for s in job_skills)
        
        matching = candidate_skills_set.intersection(job_skills_set)
        missing = job_skills_set - candidate_skills_set
        
        if job_skills_set:
            skill_score = len(matching) / len(job_skills_set) * 100
        else:
            skill_score = 0
        
        return {
            "overall_score": skill_score * 0.7 + 30,  # Base score + skill component
            "skill_match_score": skill_score,
            "experience_match_score": 70,
            "missing_skills": list(missing),
            "matching_skills": list(matching),
            "explanation": f"Matched {len(matching)} out of {len(job_skills)} required skills."
        }
    
    def generate_interview_questions(self, resume_text: str, job_description: str) -> List[Dict[str, str]]:
        """Generate interview questions based on resume and job"""
        prompt = f"""
        Generate 5 relevant interview questions for this candidate applying for this job.
        
        Resume Summary: {resume_text[:1500]}
        Job Description: {job_description[:1000]}
        
        Include:
        - 2 technical questions specific to the role
        - 2 behavioral questions
        - 1 situational question
        
        For each question, provide:
        - question: the interview question
        - type: technical/behavioral/situational
        - difficulty: easy/medium/hard
        - focus_area: what it assesses
        
        Return as JSON array of objects.
        """
        
        try:
            response = self.model.generate_content(prompt)
            json_str = re.search(r'\[.*\]', response.text, re.DOTALL).group()
            questions = json.loads(json_str)
            return questions
        except Exception as e:
            print(f"Error generating questions: {e}")
            return []
    
    def generate_job_description(self, title: str, company: str, requirements: str) -> str:
        """Generate professional job description"""
        prompt = f"""
        Write a professional job description for:
        
        Position: {title}
        Company: {company}
        Key Requirements: {requirements}
        
        Include:
        - Company overview section
        - Role responsibilities
        - Required qualifications
        - Preferred qualifications
        - Benefits (if applicable)
        
        Make it professional and compelling.
        """
        
        try:
            response = self.model.generate_content(prompt)
            return response.text
        except Exception as e:
            print(f"Error generating JD: {e}")
            return f"Job Description for {title} at {company}"