from utils.skill_extractor import detect_skills, get_all_skills


def calculate_match_score(candidate_skills, job_description):
    if not job_description or not job_description.strip():
        return 0.0
    if not candidate_skills:
        return 0.0

    required = detect_skills(job_description)
    if not required:
        return 0.0

    cs_lower = {s.lower() for s in candidate_skills}
    req_lower = {s.lower() for s in required}
    matched = cs_lower & req_lower

    return round((len(matched) / len(req_lower)) * 100, 1)


def rank_candidates(candidates, job_description):
    if not job_description:
        for c in candidates:
            c['match_score'] = 0.0
        return candidates

    for c in candidates:
        skills = [s.strip() for s in c.get('skills','').split(',') if s.strip()]
        c['match_score'] = calculate_match_score(skills, job_description)

    return sorted(candidates, key=lambda x: x['match_score'], reverse=True)


def calculate_ats_score(candidate_skills, experience_years, has_education=True, sections=None):
    score = 0.0
    all_skills = get_all_skills()
    skill_count = len(candidate_skills)
    skill_ratio = skill_count / max(len(all_skills), 1)
    score += min(skill_ratio * 40, 40)

    exp_score = min(experience_years / 10 * 25, 25)
    score += exp_score

    if has_education:
        score += 15

    section_score = 0
    if sections:
        present = sum(1 for s in ['summary','experience','education','skills','projects'] if s in sections)
        section_score = (present / 5) * 20
    score += section_score

    return round(min(score, 100), 1)


def missing_skills(candidate_skills, job_description):
    if not job_description:
        return []
    required = detect_skills(job_description)
    cs_lower = {s.lower() for s in candidate_skills}
    return [s for s in required if s.lower() not in cs_lower]
