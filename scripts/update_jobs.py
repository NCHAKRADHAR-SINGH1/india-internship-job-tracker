
import csv
import json
import re
import time
from datetime import date
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
API = "https://mcp.youth4work.com/api/v1/public/tools/search_jobs"
TODAY = date.today().isoformat()

KEYWORDS = [
    "software developer", "python", "react", "java",
    "machine learning", "data analyst", "full stack",
    "backend", "frontend", "generative AI"
]

TECH = re.compile(
    r"software|developer|engineer|python|java|react|node|"
    r"full.?stack|front.?end|back.?end|machine learning|"
    r"data analyst|artificial intelligence|generative ai|"
    r"llm|cloud|devops|qa|testing", re.I
)

FRESHER = re.compile(
    r"fresher|graduate|trainee|junior|entry.?level|intern", re.I
)

FILES = {
    "internship": "data/internship-links.csv",
    "full-time": "data/fresher-jobs.csv"
}


def search_jobs(keyword, job_type):
    body = json.dumps({
        "query": keyword,
        "type": job_type,
        "page": 1
    }).encode()

    request = Request(
        API,
        data=body,
        headers={
            "Content-Type": "application/json",
            "User-Agent": "IndiaInternshipJobTracker/1.0"
        },
        method="POST"
    )

    try:
        with urlopen(request, timeout=25) as response:
            data = json.loads(response.read().decode())
        return data.get("results", [])
    except Exception as error:
        print(f"API error: {keyword}: {error}")
        return []


def category(title, skills):
    value = f"{title} {skills}".lower()

    if "generative ai" in value or "llm" in value:
        return "Generative AI"
    if "machine learning" in value or "artificial intelligence" in value:
        return "AI/ML"
    if "data analyst" in value:
        return "Data Analytics"
    if "full stack" in value or "fullstack" in value:
        return "Full Stack"
    if "react" in value or "frontend" in value:
        return "Frontend"
    if "backend" in value or "node" in value:
        return "Backend"
    if "cloud" in value or "devops" in value:
        return "Cloud/DevOps"

    return "Software Development"


def eligible_for_fresher(experience, title):
    if not experience:
        return bool(FRESHER.search(title))

    numbers = [
        float(x) for x in
        re.findall(r"[0-9]+(?:\.[0-9]+)?", str(experience))
    ]

    return not numbers or min(numbers) <= 2


def main():
    for job_type, relative_path in FILES.items():
        path = ROOT / relative_path

        with path.open(
            newline="", encoding="utf-8-sig"
        ) as file:
            reader = csv.DictReader(file)
            rows = list(reader)
            fields = reader.fieldnames

        existing = {
            row.get("Application URL", "").strip()
            for row in rows
        }

        added = 0

        for keyword in KEYWORDS:
            jobs = search_jobs(keyword, job_type)

            for job in jobs:
                title = str(job.get("title") or "").strip()
                company = str(job.get("company") or "").strip()
                url = str(job.get("url") or "").strip()
                skills = str(job.get("skills") or "").strip()
                experience = job.get("experienceYears") or job.get("experience")

                if not title or not company:
                    continue

                if not url.startswith("https://"):
                    continue

                if url in existing:
                    continue

                if job.get("government") is True:
                    continue

                if not TECH.search(title + " " + skills):
                    continue

                if job_type == "full-time":
                    if not eligible_for_fresher(experience, title):
                        continue

                location = str(job.get("city") or "India")
                job_mode = (
                    "Remote"
                    if "work-from-home" in str(job.get("type", "")).lower()
                    else "On-site / verify listing"
                )

                salary = job.get("salaryLakhsPerYear")
                salary_text = (
                    f"{salary} lakh/year"
                    if salary else "Not disclosed"
                )

                common = {
                    "Company": company,
                    "Role": title,
                    "Category": category(title, skills),
                    "Location": location,
                    "Work Mode": job_mode,
                    "Application URL": url,
                    "Deadline": "Not specified",
                    "Status": "Unverified",
                    "Source URL": url,
                    "Last Verified": TODAY,
                    "Notes": (
                        "Imported from Youth4work public API. "
                        "Verify listing before applying. "
                        f"Skills: {skills or 'Not specified'}"
                    )
                }

                if job_type == "internship":
                    row = {
                        **common,
                        "Eligible Batch/Experience": (
                            str(experience or "Not specified")
                        ),
                        "Stipend": salary_text
                    }
                else:
                    row = {
                        **common,
                        "Eligibility": str(experience or "Not specified"),
                        "Salary": salary_text
                    }

                rows.append(row)
                existing.add(url)
                added += 1

            time.sleep(0.2)

        with path.open("w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(
                file,
                fieldnames=fields,
                extrasaction="ignore"
            )
            writer.writeheader()
            writer.writerows(rows)

        print(f"{job_type}: added {added} new listings")


if __name__ == "__main__":
    main()
