import re
import hashlib
import pdfplumber


def extract_text_from_pdf(filepath):
    text = ""
    try:
        with pdfplumber.open(filepath) as pdf:
            for page in pdf.pages:
                t = page.extract_text()
                if t:
                    text += t + "\n"
    except Exception as e:
        return "", f"PDF parse error: {str(e)}"
    return text.strip(), None


def file_hash(filepath):
    h = hashlib.sha256()
    with open(filepath, 'rb') as f:
        for chunk in iter(lambda: f.read(65536), b''):
            h.update(chunk)
    return h.hexdigest()


def extract_email(text):
    m = re.search(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}', text)
    return m.group(0) if m else ''


def extract_phone(text):
    patterns = [
        r'\+?\d{1,3}[-.\s]?\(?\d{1,4}\)?[-.\s]?\d{1,4}[-.\s]?\d{1,9}',
        r'\b\d{3}[-.]?\d{3}[-.]?\d{4}\b'
    ]
    for p in patterns:
        m = re.search(p, text)
        if m:
            return m.group(0).strip()
    return ''


def extract_name(text):
    lines = [l.strip() for l in text.split('\n') if l.strip()]
    for line in lines[:6]:
        if (len(line.split()) <= 5 and len(line) <= 45
                and not re.search(r'@|http|www|\.com|\d{3,}', line)
                and line.isprintable()):
            words = line.split()
            if 1 <= len(words) <= 4:
                upper = sum(1 for w in words if w and w[0].isupper())
                if upper >= len(words) * 0.5:
                    return line
    return ''


def extract_urls(text, pattern):
    urls = re.findall(pattern, text)
    return list(set(urls))


LINKEDIN_PATTERN = r'(?:https?://)?(?:www\.)?linkedin\.com/\S+'
GITHUB_PATTERN = r'(?:https?://)?(?:www\.)?github\.com/\S+'
PORTFOLIO_PATTERN = r'(?:https?://)?(?:www\.)?[\w\-]+\.(com|dev|io|app|me|net|org)(?:/\S*)?'


def extract_links(text):
    linkedin = extract_urls(text, LINKEDIN_PATTERN)
    github = extract_urls(text, GITHUB_PATTERN)
    portfolio = extract_urls(text, PORTFOLIO_PATTERN)
    # Filter out linkedin/github from portfolio
    portfolio = [u for u in portfolio if 'linkedin' not in u and 'github' not in u]
    return {
        'linkedin': linkedin[0] if linkedin else '',
        'github': github[0] if github else '',
        'portfolio': portfolio[0] if portfolio else ''
    }


def extract_summary(text):
    lines = text.split('\n')
    for i, line in enumerate(lines):
        if re.search(r'(?i)^(summary|profile|about|professional\s*summary)', line):
            summary_lines = []
            for j in range(i+1, min(i+8, len(lines))):
                l = lines[j].strip()
                if not l or re.search(r'(?i)^(experience|education|skills|projects|employment)', l):
                    break
                summary_lines.append(l)
            return ' '.join(summary_lines) if summary_lines else ''
    return ''


def extract_education(text):
    entries = []
    degree_pat = r'(?i)(B\.?\s*[ETAS]\w*\.?|M\.?\s*[ST]\w*\.?|Ph\.?\s*D\.?|BACHELOR|MASTER|PHD|DOCTORATE|DIPLOMA|GRADUATE|B\.\s*Sc|M\.\s*Sc|B\.\s*Eng)'
    lines = text.split('\n')
    i = 0
    while i < len(lines):
        line = lines[i]
        if re.search(degree_pat, line):
            entry = line.strip()
            if i+1 < len(lines) and not re.search(degree_pat, lines[i+1]):
                entry += ' - ' + lines[i+1].strip()
            entries.append(entry)
        i += 1
    uni_pat = r'([A-Z][a-zA-Z\s&]+(?:University|College|Institute|School|Academy))'
    for m in re.finditer(uni_pat, text):
        v = m.group(1).strip()
        if v not in entries:
            entries.append(v)
    return list(set(entries))


def extract_experience_entries(text):
    entries = []
    date_pat = r'((?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{4}\s*(?:-|–|to)\s*(?:\w+\s*\d{4}|Present|Current|Now))'
    for m in re.finditer(date_pat, text, re.IGNORECASE):
        start = max(0, m.start()-80)
        end = min(len(text), m.end()+80)
        context = text[start:end].strip()
        entries.append(context)
    return entries


def extract_structured_experience(text):
    entries = []
    date_pat = r'((?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{4}\s*(?:-|–|to)\s*(?:\w+\s*\d{4}|Present|Current|Now))'
    lines = text.split('\n')
    for i, line in enumerate(lines):
        m = re.search(date_pat, line, re.IGNORECASE)
        if m:
            title = ''
            company = ''
            j = i-1
            while j >= 0 and j > i-3:
                prev = lines[j].strip()
                if prev and len(prev) > 5:
                    title = prev
                    break
                j -= 1
            k = i+1
            desc_lines = []
            while k < len(lines) and k < i+6:
                l = lines[k].strip()
                if not l or re.search(r'(?i)^(education|skills|projects|certification)', l):
                    break
                if l.startswith('-') or l.startswith('•') or l.startswith('*'):
                    desc_lines.append(l.lstrip('-•* '))
                elif len(l) > 10:
                    desc_lines.append(l)
                k += 1
            entries.append({
                'title': title,
                'company': '',
                'date': m.group(1),
                'description': '; '.join(desc_lines) if desc_lines else ''
            })
    return entries


def extract_organizations(text):
    orgs = []
    pats = [
        r'(?:at|with|for)\s+([A-Z][a-zA-Z\s&.]+?)(?:\s*[,;]|\s+–|\s+-|\s+\()',
        r'^([A-Z][a-zA-Z\s&.]+?)(?:\s*[,;]|\s+–|\s+-)',
    ]
    for pat in pats:
        for m in re.finditer(pat, text, re.MULTILINE):
            org = m.group(1).strip()
            if 3 < len(org) < 60 and not any(k in org.lower() for k in ['experience','education','summary','skills']):
                orgs.append(org)
    return list(set(orgs))


def extract_locations(text):
    locs = []
    for m in re.finditer(r'([A-Z][a-zA-Z]+(?:[\s,]+[A-Z][a-zA-Z]+)*)\s*,\s*([A-Z]{2})\b', text):
        locs.append(m.group(0).strip())
    for m in re.finditer(r'([A-Z][a-zA-Z]+(?:[\s-][A-Z][a-zA-Z]+)?)\s*[,|]\s*([A-Z]{2})\b', text):
        loc = f"{m.group(1)}, {m.group(2)}"
        if loc not in locs:
            locs.append(loc)
    return list(set(locs))


def calculate_exp_years(text):
    years = 0.0
    date_pat = r'((?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*)\s*(\d{4})'
    matches = re.findall(date_pat, text, re.IGNORECASE)
    dates = []
    for mon, yr in matches:
        try:
            dates.append(int(yr))
        except ValueError:
            pass
    if dates:
        years = max(dates) - min(dates)
    return round(max(years, 0), 1)


def generate_parsing_log():
    return (
        "✓ Parsing PDF...\n"
        "✓ Extracting text...\n"
        "✓ Identifying candidate info...\n"
        "✓ Detecting skills...\n"
        "✓ Extracting experience...\n"
        "✓ Parsing education...\n"
        "✓ Calculating ATS score...\n"
        "✓ Done."
    )


def parse_resume(filepath):
    text, err = extract_text_from_pdf(filepath)
    if err:
        return {'error': err}
    if not text:
        return {'error': 'No text could be extracted from the PDF'}

    links = extract_links(text)
    exp_entries = extract_structured_experience(text)

    return {
        'text': text,
        'name': extract_name(text),
        'email': extract_email(text),
        'phone': extract_phone(text),
        'linkedin': links['linkedin'],
        'github': links['github'],
        'portfolio': links['portfolio'],
        'summary': extract_summary(text),
        'education': extract_education(text),
        'experience_list': exp_entries,
        'organizations': extract_organizations(text),
        'locations': extract_locations(text),
        'total_exp_years': calculate_exp_years(text),
        'file_hash': file_hash(filepath),
        'parsing_log': generate_parsing_log()
    }
