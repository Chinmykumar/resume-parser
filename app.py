import os
import csv
import io
import json
from datetime import datetime
from flask import (
    Flask, render_template, request, jsonify,
    send_file, redirect, url_for, session
)

from models.database import (
    init_db, insert_candidate, get_candidate, get_all_candidates,
    search_candidates, delete_candidate, update_candidate,
    add_version, get_versions, find_duplicate,
    insert_job, get_jobs, get_job,
    save_questions, get_questions
)
from utils.parser import parse_resume
from utils.skill_extractor import detect_skills, get_all_skills, get_categories
from utils.scorer import calculate_match_score, calculate_ats_score, missing_skills
from utils.analysis import (
    analyze_candidate, generate_improvement_tips,
    generate_interview_questions, generate_candidate_summary
)

app = Flask(__name__)
app.secret_key = 'ats-resumeai-secret-key'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024

UPLOAD_FOLDER = os.path.join('static', 'uploads')
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

ALLOWED = {'pdf'}


def allowed_file(name):
    return '.' in name and name.rsplit('.', 1)[1].lower() in ALLOWED


@app.route('/')
def index():
    recent = get_all_candidates(sort='timestamp', order='DESC')[:10]
    return render_template('index.html', recent=recent)


@app.route('/candidates')
def candidates_page():
    return render_template('dashboard.html')


@app.route('/candidate/<int:cid>')
def profile_page(cid):
    return render_template('profile.html', cid=cid)


@app.route('/compare')
def compare_page():
    ids = request.args.getlist('id')
    return render_template('comparison.html', ids=ids)


# ---- API Routes ----

@app.route('/api/upload', methods=['POST'])
def upload_resume():
    if 'file' not in request.files:
        return jsonify({'error': 'No file provided'}), 400
    file = request.files['file']
    if not file.filename or not allowed_file(file.filename):
        return jsonify({'error': 'Only PDF files are allowed'}), 400

    try:
        ts = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"{ts}_{file.filename}"
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)

        parsed = parse_resume(filepath)
        if 'error' in parsed:
            return jsonify({'error': parsed['error']}), 400

        skills = detect_skills(parsed.get('text', ''))
        skills_str = ', '.join(skills)

        dup = find_duplicate(parsed.get('file_hash', ''))
        is_dup = 1 if dup else 0
        dup_of = dup['id'] if dup else None

        ats_score = calculate_ats_score(
            skills, parsed.get('total_exp_years', 0),
            has_education=bool(parsed.get('education')),
            sections={'summary': parsed.get('summary'), 'experience': parsed.get('experience_list'),
                      'education': parsed.get('education'), 'skills': skills_str}
        )

        strengths, weaknesses = analyze_candidate({
            'resume_text': parsed.get('text', ''),
            'summary': parsed.get('summary', ''),
            'skills': skills_str,
            'education': ', '.join(parsed.get('education', [])),
            'projects_list': parsed.get('projects_list', []),
            'total_exp_years': parsed.get('total_exp_years', 0),
            'organizations': '; '.join(parsed.get('organizations', []))
        })

        candidate_data = {
            'name': parsed.get('name', ''),
            'email': parsed.get('email', ''),
            'phone': parsed.get('phone', ''),
            'linkedin': parsed.get('linkedin', ''),
            'github': parsed.get('github', ''),
            'portfolio': parsed.get('portfolio', ''),
            'summary': parsed.get('summary', ''),
            'skills': skills_str,
            'experience_list': parsed.get('experience_list', []),
            'education': '; '.join(parsed.get('education', [])),
            'projects_list': parsed.get('projects_list', []),
            'organizations': '; '.join(parsed.get('organizations', [])),
            'locations': '; '.join(parsed.get('locations', [])),
            'total_exp_years': parsed.get('total_exp_years', 0),
            'ats_score': ats_score,
            'match_score': 0,
            'resume_text': parsed.get('text', '')[:3000],
            'resume_filename': filename,
            'file_hash': parsed.get('file_hash', ''),
            'status': 'parsed',
            'parsing_log': parsed.get('parsing_log', ''),
            'is_duplicate': is_dup,
            'duplicate_of': dup_of,
            'strengths': json.dumps(strengths),
            'weaknesses': json.dumps(weaknesses),
            'improvement_tips': json.dumps(generate_improvement_tips([], weaknesses)),
            'missing_skills': '',
            'certifications': '',
            'achievements': ''
        }

        cid = insert_candidate(candidate_data)
        add_version(cid, filename, parsed.get('file_hash', ''), 'Initial upload')

        return jsonify({
            'success': True,
            'candidate_id': cid,
            'candidate': candidate_data,
            'skills_detected': skills,
            'is_duplicate': bool(is_dup),
            'duplicate_of': dup
        }), 201

    except Exception as e:
        return jsonify({'error': f'Processing failed: {str(e)}'}), 500


@app.route('/api/candidates')
def list_candidates():
    sort = request.args.get('sort', 'timestamp')
    order = request.args.get('order', 'DESC')
    status = request.args.get('status')
    candidates = get_all_candidates(sort, order, status)
    return jsonify({'candidates': candidates})


@app.route('/api/candidates/<int:cid>')
def get_candidate_detail(cid):
    c = get_candidate(cid)
    if not c:
        return jsonify({'error': 'Not found'}), 404
    return jsonify({'candidate': c})


@app.route('/api/candidates/<int:cid>', methods=['DELETE'])
def remove_candidate(cid):
    delete_candidate(cid)
    return jsonify({'success': True})


@app.route('/api/candidates/<int:cid>', methods=['PATCH'])
def patch_candidate(cid):
    data = request.get_json()
    if not data:
        return jsonify({'error': 'No data'}), 400
    update_candidate(cid, data)
    return jsonify({'success': True})


@app.route('/api/search')
def search():
    q = request.args.get('q', '')
    min_score = float(request.args.get('min_score', 0))
    skill = request.args.get('skill', '')
    results = search_candidates(q, int(min_score), skill)
    return jsonify({'candidates': results})


@app.route('/api/score', methods=['POST'])
def score_all():
    data = request.get_json() or {}
    jd = data.get('job_description', '')
    candidates = get_all_candidates()
    from utils.scorer import rank_candidates
    ranked = rank_candidates(candidates, jd)
    for c in ranked:
        update_candidate(c['id'], {'match_score': c['match_score']})
    return jsonify({'candidates': ranked})


@app.route('/api/score/<int:cid>', methods=['POST'])
def score_single(cid):
    data = request.get_json() or {}
    jd = data.get('job_description', '')
    candidate = get_candidate(cid)
    if not candidate:
        return jsonify({'error': 'Not found'}), 404
    skills = [s.strip() for s in candidate.get('skills', '').split(',') if s.strip()]
    score = calculate_match_score(skills, jd)
    missing = missing_skills(skills, jd)
    update_candidate(cid, {'match_score': score, 'missing_skills': ', '.join(missing)})
    return jsonify({'score': score, 'missing_skills': missing, 'candidate': get_candidate(cid)})


@app.route('/api/analyze/<int:cid>', methods=['GET'])
def analyze(cid):
    candidate = get_candidate(cid)
    if not candidate:
        return jsonify({'error': 'Not found'}), 404

    jd = request.args.get('jd', '')

    strengths, weaknesses = analyze_candidate(candidate)
    summary = generate_candidate_summary(candidate, jd)
    missing = [s for s in detect_skills(jd) if s not in candidate.get('skills', '')] if jd else []
    tips = generate_improvement_tips(missing, weaknesses)
    questions = generate_interview_questions(
        [s.strip() for s in candidate.get('skills', '').split(',') if s.strip()],
        candidate.get('total_exp_years', 0),
        jd
    )

    update_candidate(cid, {
        'strengths': json.dumps(strengths),
        'weaknesses': json.dumps(weaknesses),
        'missing_skills': ', '.join(missing),
        'improvement_tips': json.dumps(tips)
    })

    return jsonify({
        'strengths': strengths,
        'weaknesses': weaknesses,
        'summary': summary,
        'missing_skills': missing,
        'improvement_tips': tips,
        'interview_questions': questions
    })


@app.route('/api/compare', methods=['POST'])
def compare():
    data = request.get_json() or {}
    ids = data.get('ids', [])
    jd = data.get('job_description', '')
    candidates = []
    for cid in ids:
        c = get_candidate(int(cid))
        if c:
            candidates.append(c)
    if jd:
        from utils.scorer import rank_candidates
        candidates = rank_candidates(candidates, jd)
    return jsonify({'candidates': candidates})


@app.route('/api/jobs', methods=['GET', 'POST'])
def jobs():
    if request.method == 'POST':
        data = request.get_json()
        jid = insert_job(
            data.get('title', ''),
            data.get('description', ''),
            data.get('required_skills', []),
            data.get('preferred_skills', []),
            data.get('min_experience', 0)
        )
        return jsonify({'id': jid}), 201
    return jsonify({'jobs': get_jobs()})


@app.route('/api/jobs/<int:jid>')
def get_job_detail(jid):
    job = get_job(jid)
    if not job:
        return jsonify({'error': 'Not found'}), 404
    return jsonify({'job': job})


@app.route('/api/questions/<int:cid>', methods=['GET', 'POST'])
def questions(cid):
    if request.method == 'POST':
        data = request.get_json()
        save_questions(cid, data.get('questions', []))
        return jsonify({'success': True})
    return jsonify({'questions': get_questions(cid)})


@app.route('/api/export/csv')
def export_csv():
    candidates = get_all_candidates()
    out = io.StringIO()
    w = csv.writer(out)
    w.writerow(['Name', 'Email', 'Phone', 'Skills', 'Experience_Yrs',
                 'ATS_Score', 'Match_Score', 'Education', 'Organizations',
                 'Locations', 'LinkedIn', 'GitHub', 'Upload_Date'])
    for c in candidates:
        w.writerow([
            c.get('name',''), c.get('email',''), c.get('phone',''),
            c.get('skills',''), c.get('total_exp_years',0),
            c.get('ats_score',0), c.get('match_score',0),
            c.get('education',''), c.get('organizations',''),
            c.get('locations',''), c.get('linkedin',''), c.get('github',''),
            c.get('timestamp','')
        ])
    out.seek(0)
    return send_file(
        io.BytesIO(out.getvalue().encode('utf-8-sig')),
        mimetype='text/csv',
        as_attachment=True,
        download_name=f'candidates_{datetime.now().strftime("%Y%m%d")}.csv'
    )


@app.route('/api/skills')
def skills_list():
    return jsonify({'skills': get_all_skills(), 'categories': get_categories()})


@app.route('/api/versions/<int:cid>')
def versions(cid):
    return jsonify({'versions': get_versions(cid)})


@app.route('/api/duplicate_check', methods=['POST'])
def check_dup():
    data = request.get_json() or {}
    name = data.get('name', '')
    email = data.get('email', '')
    if not name and not email:
        return jsonify({'duplicate': False})
    results = search_candidates(email or name)
    return jsonify({'duplicate': len(results) > 0, 'matches': results})


if __name__ == '__main__':
    init_db()
    app.run(debug=True, port=5000)
