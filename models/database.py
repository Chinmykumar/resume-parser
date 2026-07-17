import sqlite3
import os
import json
from collections import Counter

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'database.db')


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def init_db():
    conn = get_db()
    cur = conn.cursor()
    cur.executescript('''
        CREATE TABLE IF NOT EXISTS candidates (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            name            TEXT DEFAULT '',
            email           TEXT DEFAULT '',
            phone           TEXT DEFAULT '',
            linkedin        TEXT DEFAULT '',
            github          TEXT DEFAULT '',
            portfolio       TEXT DEFAULT '',
            summary         TEXT DEFAULT '',
            skills          TEXT DEFAULT '',
            experience      TEXT DEFAULT '[]',
            education       TEXT DEFAULT '',
            certifications  TEXT DEFAULT '',
            projects        TEXT DEFAULT '[]',
            achievements    TEXT DEFAULT '',
            organizations   TEXT DEFAULT '',
            locations       TEXT DEFAULT '',
            total_exp_years REAL DEFAULT 0,
            ats_score       REAL DEFAULT 0,
            match_score     REAL DEFAULT 0,
            resume_text     TEXT DEFAULT '',
            resume_html     TEXT DEFAULT '',
            resume_filename TEXT DEFAULT '',
            file_hash       TEXT DEFAULT '',
            status          TEXT DEFAULT 'new',
            parsing_log     TEXT DEFAULT '',
            is_duplicate    INTEGER DEFAULT 0,
            duplicate_of    INTEGER DEFAULT NULL,
            strengths       TEXT DEFAULT '',
            weaknesses      TEXT DEFAULT '',
            missing_skills  TEXT DEFAULT '',
            improvement_tips TEXT DEFAULT '',
            timestamp       DATETIME DEFAULT CURRENT_TIMESTAMP,
            updated_at      DATETIME DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS versions (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            candidate_id    INTEGER NOT NULL,
            resume_filename TEXT DEFAULT '',
            file_hash       TEXT DEFAULT '',
            change_summary  TEXT DEFAULT '',
            created_at      DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (candidate_id) REFERENCES candidates(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS job_descriptions (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            title           TEXT DEFAULT '',
            description     TEXT DEFAULT '',
            required_skills TEXT DEFAULT '[]',
            preferred_skills TEXT DEFAULT '[]',
            min_experience  REAL DEFAULT 0,
            created_at      DATETIME DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS interview_questions (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            candidate_id    INTEGER NOT NULL,
            question        TEXT DEFAULT '',
            category        TEXT DEFAULT '',
            difficulty      TEXT DEFAULT 'medium',
            created_at      DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (candidate_id) REFERENCES candidates(id) ON DELETE CASCADE
        );
    ''')
    conn.commit()
    conn.close()


def insert_candidate(data):
    conn = get_db()
    cur = conn.cursor()
    cur.execute('''
        INSERT INTO candidates (
            name, email, phone, linkedin, github, portfolio,
            summary, skills, experience, education, certifications,
            projects, achievements, organizations, locations,
            total_exp_years, ats_score, match_score,
            resume_text, resume_html, resume_filename, file_hash,
            status, parsing_log, is_duplicate, duplicate_of,
            strengths, weaknesses, missing_skills, improvement_tips
        ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
    ''', (
        data.get('name',''), data.get('email',''), data.get('phone',''),
        data.get('linkedin',''), data.get('github',''), data.get('portfolio',''),
        data.get('summary',''),
        data.get('skills',''),
        json.dumps(data.get('experience_list',[])),
        data.get('education',''),
        data.get('certifications',''),
        json.dumps(data.get('projects_list',[])),
        data.get('achievements',''),
        data.get('organizations',''),
        data.get('locations',''),
        data.get('total_exp_years',0),
        data.get('ats_score',0),
        data.get('match_score',0),
        data.get('resume_text',''),
        data.get('resume_html',''),
        data.get('resume_filename',''),
        data.get('file_hash',''),
        data.get('status','parsed'),
        data.get('parsing_log',''),
        data.get('is_duplicate',0),
        data.get('duplicate_of',None),
        data.get('strengths',''),
        data.get('weaknesses',''),
        data.get('missing_skills',''),
        data.get('improvement_tips','')
    ))
    conn.commit()
    cid = cur.lastrowid
    conn.close()
    return cid


def update_candidate(cid, data):
    conn = get_db()
    fields = []
    vals = []
    for key in ('name','email','phone','linkedin','github','portfolio',
                 'summary','skills','experience','education','certifications',
                 'projects','achievements','organizations','locations',
                 'total_exp_years','ats_score','match_score',
                 'resume_text','resume_html','status','parsing_log',
                 'strengths','weaknesses','missing_skills','improvement_tips'):
        if key in data:
            fields.append(f"{key}=?")
            vals.append(data[key])
    if not fields:
        conn.close()
        return
    fields.append("updated_at=CURRENT_TIMESTAMP")
    vals.append(cid)
    conn.execute(f"UPDATE candidates SET {', '.join(fields)} WHERE id=?", vals)
    conn.commit()
    conn.close()


def get_candidate(cid):
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT * FROM candidates WHERE id=?", (cid,))
    row = cur.fetchone()
    conn.close()
    if row:
        d = dict(row)
        try:
            d['experience_list'] = json.loads(d.get('experience','[]'))
        except (json.JSONDecodeError, TypeError):
            d['experience_list'] = []
        try:
            d['projects_list'] = json.loads(d.get('projects','[]'))
        except (json.JSONDecodeError, TypeError):
            d['projects_list'] = []
        return d
    return None


def get_all_candidates(sort='timestamp', order='DESC', status=None):
    allowed = {'timestamp','name','match_score','total_exp_years','ats_score','status'}
    col = sort if sort in allowed else 'timestamp'
    dir = 'DESC' if order.upper()=='DESC' else 'ASC'
    conn = get_db()
    cur = conn.cursor()
    if status:
        cur.execute(f"SELECT * FROM candidates WHERE status=? ORDER BY {col} {dir}", (status,))
    else:
        cur.execute(f"SELECT * FROM candidates ORDER BY {col} {dir}")
    rows = cur.fetchall()
    conn.close()
    return [dict(r) for r in rows]


def search_candidates(query='', min_score=0, skill=''):
    conn = get_db()
    cur = conn.cursor()
    sql = "SELECT * FROM candidates WHERE match_score>=? AND status='parsed'"
    params = [min_score]
    if query:
        sql += " AND (name LIKE ? OR email LIKE ? OR skills LIKE ?)"
        params.extend([f'%{query}%']*3)
    if skill:
        sql += " AND skills LIKE ?"
        params.append(f'%{skill}%')
    sql += " ORDER BY match_score DESC"
    cur.execute(sql, params)
    rows = cur.fetchall()
    conn.close()
    return [dict(r) for r in rows]


def delete_candidate(cid):
    conn = get_db()
    conn.execute("DELETE FROM candidates WHERE id=?", (cid,))
    conn.commit()
    conn.close()


def add_version(cid, filename, file_hash, summary=''):
    conn = get_db()
    conn.execute("INSERT INTO versions (candidate_id,resume_filename,file_hash,change_summary) VALUES (?,?,?,?)",
                 (cid, filename, file_hash, summary))
    conn.commit()
    conn.close()


def get_versions(cid):
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT * FROM versions WHERE candidate_id=? ORDER BY created_at DESC", (cid,))
    rows = cur.fetchall()
    conn.close()
    return [dict(r) for r in rows]


def find_duplicate(file_hash):
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT id, name, email FROM candidates WHERE file_hash=? AND status='parsed' LIMIT 1", (file_hash,))
    row = cur.fetchone()
    conn.close()
    return dict(row) if row else None


def insert_job(title, description, required, preferred, min_exp):
    conn = get_db()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO job_descriptions (title,description,required_skills,preferred_skills,min_experience) VALUES (?,?,?,?,?)",
        (title, description, json.dumps(required), json.dumps(preferred), min_exp))
    conn.commit()
    jid = cur.lastrowid
    conn.close()
    return jid


def get_jobs():
    conn = get_db()
    rows = conn.execute("SELECT * FROM job_descriptions ORDER BY created_at DESC").fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_job(jid):
    conn = get_db()
    row = conn.execute("SELECT * FROM job_descriptions WHERE id=?", (jid,)).fetchone()
    conn.close()
    return dict(row) if row else None


def save_questions(cid, questions):
    conn = get_db()
    conn.execute("DELETE FROM interview_questions WHERE candidate_id=?", (cid,))
    for q in questions:
        conn.execute(
            "INSERT INTO interview_questions (candidate_id,question,category,difficulty) VALUES (?,?,?,?)",
            (cid, q['question'], q['category'], q['difficulty']))
    conn.commit()
    conn.close()


def get_questions(cid):
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT * FROM interview_questions WHERE candidate_id=? ORDER BY difficulty", (cid,))
    rows = cur.fetchall()
    conn.close()
    return [dict(r) for r in rows]
