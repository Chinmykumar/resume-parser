import re

SKILL_DATABASE = {
    'languages': [
        'Python', 'Java', 'C', 'C++', 'C#', 'Go', 'Rust', 'Kotlin', 'Swift',
        'TypeScript', 'JavaScript', 'Ruby', 'PHP', 'Scala', 'Perl', 'R',
        'MATLAB', 'Dart', 'Elixir', 'Haskell', 'Clojure', 'Shell', 'Bash'
    ],
    'frontend': [
        'HTML', 'CSS', 'React', 'Vue.js', 'Angular', 'Next.js', 'Svelte',
        'jQuery', 'Bootstrap', 'Tailwind', 'Sass', 'Webpack', 'Redux',
        'GraphQL', 'REST API', 'AJAX'
    ],
    'backend': [
        'Node.js', 'Express.js', 'Flask', 'Django', 'FastAPI', 'Spring',
        'Spring Boot', 'ASP.NET', 'Laravel', 'Rails', 'Ktor', 'Gin'
    ],
    'databases': [
        'SQL', 'MySQL', 'PostgreSQL', 'MongoDB', 'Redis', 'SQLite',
        'Oracle', 'Cassandra', 'Elasticsearch', 'DynamoDB', 'Firebase',
        'MSSQL', 'MariaDB', 'CouchDB'
    ],
    'cloud_devops': [
        'AWS', 'Azure', 'GCP', 'Docker', 'Kubernetes', 'Terraform',
        'Ansible', 'Jenkins', 'CI/CD', 'GitHub Actions', 'GitLab CI',
        'Nginx', 'Apache', 'Prometheus', 'Grafana'
    ],
    'ml_ai': [
        'Machine Learning', 'Deep Learning', 'TensorFlow', 'PyTorch',
        'scikit-learn', 'NLP', 'Computer Vision', 'OpenCV', 'Pandas',
        'NumPy', 'Data Science', 'LLM', 'LangChain', 'Hugging Face',
        'Reinforcement Learning', 'Neural Networks', 'Keras'
    ],
    'tools': [
        'Git', 'Linux', 'JIRA', 'Confluence', 'Agile', 'Scrum',
        'Tableau', 'Power BI', 'Excel', 'Figma', 'Postman', 'Docker Compose',
        'Kafka', 'RabbitMQ', 'Spark', 'Hadoop', 'Airflow'
    ],
    'mobile': [
        'Flutter', 'React Native', 'Android', 'iOS', 'SwiftUI', 'Jetpack Compose'
    ]
}

CACHE = {}


def detect_skills(text, category=None):
    if not text:
        return []
    text_lower = text.lower()
    matched = []
    for cat, skills in SKILL_DATABASE.items():
        if category and cat != category:
            continue
        for skill in skills:
            if skill not in CACHE:
                CACHE[skill] = re.compile(re.escape(skill.lower()))
            if CACHE[skill].search(text_lower):
                matched.append(skill)
    return matched


def get_skills_by_category(category):
    return SKILL_DATABASE.get(category, [])


def get_all_skills():
    result = []
    for skills in SKILL_DATABASE.values():
        result.extend(skills)
    return result


def get_categories():
    return list(SKILL_DATABASE.keys())
