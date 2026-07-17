from utils.skill_extractor import detect_skills, get_categories


STRENGTH_PATTERNS = [
    ('Strong technical background', lambda s: len(detect_skills(s)) >= 8),
    ('Excellent project portfolio', lambda s: 'project' in s.lower() or s.count('built') > 2),
    ('Good ATS formatting', lambda s: _check_ats_formatting(s) > 0.7),
    ('Relevant industry experience', lambda s: 'engineer' in s.lower() or 'developer' in s.lower()),
    ('Leadership potential', lambda s: 'lead' in s.lower() or 'manager' in s.lower() or 'team' in s.lower()),
    ('Strong educational background', lambda s: any(d in s.lower() for d in ['bachelor','master','phd','bs','ms','mba'])),
    ('Cloud platform expertise', lambda s: any(c in detect_skills(s) for c in ['AWS','Azure','GCP','Docker','Kubernetes'])),
    ('Full-stack capabilities', lambda s: _is_fullstack(detect_skills(s))),
    ('Data-driven mindset', lambda s: any(d in detect_skills(s) for d in ['SQL','Python','R','Tableau','Excel'])),
    ('Open source contributions', lambda s: 'github' in s.lower() or 'open source' in s.lower()),
    ('Certifications in the field', lambda s: any(c in s.lower() for c in ['certified','certification','aws certified','pmp','scrum master'])),
    ('Strong communication skills', lambda s: 'communicat' in s.lower() or 'present' in s.lower()),
]

WEAKNESS_PATTERNS = [
    ('No cloud experience', lambda s: not any(c in detect_skills(s) for c in ['AWS','Azure','GCP'])),
    ('No modern framework experience', lambda s: not any(c in detect_skills(s) for c in ['React','Django','Flask','Spring','Node.js'])),
    ('Limited years of experience', lambda s: s.get('total_exp_years', 0) < 2),
    ('No leadership experience', lambda s: not any(w in s.get('summary','').lower() for w in ['lead','manage','mentor','head','senior'])),
    ('No formal education listed', lambda s: not any(d in s.get('education','').lower() for d in ['bachelor','master','bs','ms','ba','ma','phd'])),
    ('Missing version control mention', lambda s: 'Git' not in detect_skills(s)),
    ('No project portfolio', lambda s: 'project' not in s.get('summary','').lower() and len(s.get('projects_list',[])) == 0),
    ('No certifications', lambda s: not any(c in s.get('certifications','').lower() for c in ['certified','certification','cert'])),
    ('Limited technical depth', lambda s: len(detect_skills(s)) < 5),
    ('Job hopping pattern', lambda s: s.get('total_exp_years', 0) > 0 and s.get('total_exp_years', 1) / max(len(s.get('organizations','').split(';')), 1) < 1),
]


def _check_ats_formatting(text):
    score = 0.0
    checks = 0
    if re_search(r'\b[A-Z][a-z]+ [A-Z][a-z]+\b', text): score += 1; checks += 1
    if re_search(r'\w+@\w+', text): score += 1; checks += 1
    if re_search(r'\d{3}[-.\s]?\d{3}[-.\s]?\d{4}', text): score += 1; checks += 1
    if re_search(r'(?i)(experience|education|skills|projects)', text): score += 1; checks += 1
    if re_search(r'(?i)(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s+\d{4}', text): score += 1; checks += 1
    return score / max(checks, 1)


def _is_fullstack(skills):
    frontend = any(s in skills for s in ['React','Vue.js','Angular','HTML','CSS','JavaScript'])
    backend = any(s in skills for s in ['Flask','Django','Node.js','Express.js','Spring'])
    return frontend and backend


def re_search(pattern, text):
    import re
    return re.search(pattern, text) is not None


def analyze_candidate(candidate):
    text = candidate.get('resume_text','')
    summary = candidate.get('summary','')
    all_text = text + ' ' + summary
    skills = candidate.get('skills','')

    strengths = []
    weaknesses = []

    for label, checker in STRENGTH_PATTERNS:
        try:
            if checker(all_text):
                strengths.append(label)
        except Exception:
            pass

    for label, checker in WEAKNESS_PATTERNS:
        try:
            if checker(candidate):
                weaknesses.append(label)
        except Exception:
            pass

    return strengths[:5], weaknesses[:5]


def generate_improvement_tips(missing_skills_list, weaknesses):
    tips = []
    for s in missing_skills_list:
        tips.append(f"Add {s} to your skill set to match the job requirements better")
    for w in weaknesses:
        if 'cloud' in w.lower():
            tips.append("Consider getting AWS/Azure certifications to strengthen your cloud profile")
        elif 'framework' in w.lower():
            tips.append("Learn a modern framework like React, Django, or Spring Boot")
        elif 'leadership' in w.lower():
            tips.append("Seek mentorship or team lead opportunities to build leadership experience")
        elif 'education' in w.lower():
            tips.append("Add your educational background - even incomplete degrees add credibility")
        elif 'portfolio' in w.lower():
            tips.append("Build and link a portfolio showcasing your best projects")
        elif 'certification' in w.lower():
            tips.append("Consider industry certifications relevant to your field")
    return tips[:5]


def generate_interview_questions(skills_list, experience_years, job_desc=''):
    questions = []
    difficulty = 'junior' if experience_years < 2 else 'mid' if experience_years < 5 else 'senior'

    skill_questions = {
        'Python': [
            ("Explain Python decorators and provide a use case", 'Python', 'medium'),
            ("How does Python's GIL affect multithreading?", 'Python', 'hard'),
        ],
        'React': [
            ("Explain the virtual DOM and how React uses it", 'React', 'medium'),
            ("What are React hooks and how do they differ from class components?", 'React', 'medium'),
        ],
        'Flask': [
            ("How does Flask handle request routing?", 'Flask', 'easy'),
            ("Explain Flask-SQLAlchemy and its benefits", 'Flask', 'medium'),
        ],
        'Django': [
            ("Explain Django's ORM and how it works", 'Django', 'medium'),
            ("What is the Django REST Framework and how do you use it?", 'Django', 'medium'),
        ],
        'AWS': [
            ("Explain the difference between EC2 and Lambda", 'AWS', 'medium'),
            ("How would you design a scalable architecture on AWS?", 'AWS', 'hard'),
        ],
        'Docker': [
            ("What is the difference between a Docker image and a container?", 'Docker', 'easy'),
            ("How do you manage multi-container applications?", 'Docker', 'medium'),
        ],
        'SQL': [
            ("Explain JOIN types in SQL with examples", 'SQL', 'medium'),
            ("How do you optimize a slow SQL query?", 'SQL', 'hard'),
        ],
        'JavaScript': [
            ("Explain closures in JavaScript", 'JavaScript', 'medium'),
            ("What is the event loop and how does it work?", 'JavaScript', 'medium'),
        ],
        'Node.js': [
            ("Explain the event-driven architecture of Node.js", 'Node.js', 'medium'),
            ("How do you handle errors in Node.js?", 'Node.js', 'medium'),
        ],
        'Machine Learning': [
            ("Explain the bias-variance tradeoff", 'ML', 'medium'),
            ("How do you handle imbalanced datasets?", 'ML', 'hard'),
        ],
    }

    questions.append(("Tell me about yourself and your background", 'General', 'easy'))
    questions.append(("Describe your most challenging project and how you overcame obstacles", 'General', 'medium'))
    questions.append(("How do you stay current with industry trends?", 'General', 'easy'))

    for skill in skills_list:
        if skill in skill_questions:
            for q, cat, diff in skill_questions[skill]:
                # Filter by difficulty appropriate for experience
                if difficulty == 'junior' and diff == 'hard':
                    continue
                if difficulty == 'senior' and diff == 'easy':
                    continue
                questions.append((q, cat, diff))

    if difficulty == 'senior':
        questions.append(("Describe a time you mentored junior developers", 'Leadership', 'medium'))
        questions.append(("How do you approach architectural decisions?", 'System Design', 'hard'))

    if experience_years >= 3:
        questions.append(("Describe a system you designed from scratch", 'System Design', 'hard'))

    return questions[:12]


def generate_candidate_summary(candidate, job_desc=''):
    skills = candidate.get('skills','')
    exp_years = candidate.get('total_exp_years', 0)
    name = candidate.get('name','Candidate')

    skill_count = len([s for s in skills.split(',') if s.strip()])

    if exp_years >= 8:
        exp_desc = "senior-level professional"
    elif exp_years >= 5:
        exp_desc = "experienced professional"
    elif exp_years >= 2:
        exp_desc = "mid-level professional"
    else:
        exp_desc = "early-career professional"

    summary = f"{name} is a {exp_desc} with {skill_count} technical skills and {exp_years} years of experience."

    skill_highlights = []
    for s in skills.split(',')[:3]:
        s = s.strip()
        if s:
            skill_highlights.append(s)
    if skill_highlights:
        summary += f" Key strengths include {', '.join(skill_highlights)}."

    if not job_desc:
        return summary

    missing = [s for s in detect_skills(job_desc) if s not in skills]
    if missing:
        summary += f" Missing desired skills: {', '.join(missing[:3])}."
    else:
        summary += " Strong match for the required technical stack."

    return summary
