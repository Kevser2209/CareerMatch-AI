# CareerMatch AI 2.0

### Intelligent Career Analytics & AI-Powered Career Development Platform

![Version](https://img.shields.io/badge/version-2.0-orange)
![Python](https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-19-61DAFB?logo=react)
![Tailwind CSS](https://img.shields.io/badge/Tailwind_CSS-4-06B6D4?logo=tailwindcss)
![Machine Learning](https://img.shields.io/badge/Machine_Learning-NLP-purple)
![Tests](https://img.shields.io/badge/tests-47%20passed-brightgreen)

CareerMatch AI is a full-stack, AI-powered career analytics platform designed to help job seekers analyze resumes, evaluate job compatibility, identify skill gaps, manage job applications, and prepare for technical interviews.

The platform combines Natural Language Processing (NLP), machine learning, multilingual semantic similarity, and rule-based skill analysis within a modern and responsive web application.

### Live Demo

**Live Demo:** [https://career-match-ai-lime.vercel.app](https://career-match-ai-lime.vercel.app)

**Backend API:** [https://careermatch-ai-backend-mo1g.onrender.com](https://careermatch-ai-backend-mo1g.onrender.com)

**API Documentation:** [https://careermatch-ai-backend-mo1g.onrender.com/docs](https://careermatch-ai-backend-mo1g.onrender.com/docs)

![CareerMatch AI Dashboard](screenshots/dashboard.png)

---

## Table of Contents

- Project Overview
- Key Features
- Application Screenshots
- AI and NLP Engine
- Scoring Methodology
- System Architecture
- Technology Stack
- Project Structure
- API Documentation
- Installation and Setup
- Deployment
- Testing and Validation
- Data Privacy
- Known Limitations
- Future Improvements
- AI-Assisted Development Process
- Developer

---

## Project Overview

Job seekers often struggle to understand how well their resumes match job requirements, which skills they should improve, and how to organize multiple job applications.

CareerMatch AI addresses these challenges by transforming resume and job description data into structured, actionable career insights.

### Project Objectives

- Automate resume analysis.
- Evaluate resume-to-job compatibility.
- Identify technical skill gaps.
- Support career development decisions.
- Compare multiple job opportunities.
- Organize job application processes.
- Generate structured interview preparation plans.
- Produce professional PDF and CSV reports.

The platform is designed as a career decision-support tool rather than an automated hiring or candidate selection system.

---

## Project Highlights

| Metric | Value |
|---|---:|
| Technical Skill Catalog | 667 skills |
| Skill Categories | 30 |
| Interview Question Bank | 41 questions |
| Frontend Pages | 11 |
| Frontend Components | 15 |
| Backend Service Modules | 11 |
| API Endpoints | 11 |
| Automated Backend Tests | 47 passed |
| Supported Analysis Languages | Turkish and English |
| PDF Report Types | 3 |

---

## Key Features

### 1. Career Analytics Dashboard

- Total analysis tracking
- Average job compatibility score
- Active application monitoring
- Upcoming interview tracking
- Compatibility score trends
- Skill distribution visualization
- Career development insights
- Application status overview

### 2. Resume Analysis

- PDF resume text extraction
- Technical skill detection
- Resume section analysis
- Heuristic ATS evaluation
- Strength identification
- Resume improvement recommendations
- Skill categorization
- Downloadable PDF reports

### 3. AI-Powered Job Matching

- Resume and job description comparison
- TF-IDF text similarity
- Technical skill coverage analysis
- Multilingual semantic similarity
- Matched skill identification
- Skills not detected in the resume
- Job requirement classification
- Personalized development recommendations

### 4. Job Comparison

- Compare multiple job opportunities
- Rank jobs by overall compatibility
- Compare technical and textual scores
- Evaluate semantic similarity
- Identify common skill requirements
- Generate skill comparison matrices
- Export PDF and CSV reports

### 5. Application Management

- Kanban-style application tracking
- Table-based application management
- Drag-and-drop status updates
- Interview scheduling
- Application notes
- Local data persistence

Supported application statuses:

- Planned
- Applied
- Under Review
- Interview
- Offer
- Rejected

### 6. Skill Development Center

- Technical skill distribution
- Frequently requested skills
- Skills detected in saved analyses
- Skill gap identification
- Rule-based learning priorities
- Learning progress tracking

### 7. Interview Preparation

- Role-specific interview questions
- Technical questions
- Scenario-based questions
- Behavioral questions
- Difficulty classification
- Expected answer topics
- Interview preparation progress

### 8. Professional Reporting

- Resume Analysis PDF
- Job Matching PDF
- Job Comparison PDF
- Comparison CSV export
- Local data export

PDF reports include score cards, charts, structured tables,
methodology explanations, and analysis limitations.

### 9. User Experience

- Responsive interface
- Light and dark themes
- Interactive charts
- Modern navigation
- Persistent local preferences
- Turkish-language interface

---

## Application Screenshots

### Career Analytics Dashboard

![Dashboard](screenshots/dashboard.png)

### Resume Analysis

![Resume Analysis](screenshots/cv-analysis.png)

### Job Matching Analysis

![Job Analysis](screenshots/job-analysis.png)

### Job Comparison

![Job Comparison](screenshots/job-comparison.png)

### Application Management

![Application Management](screenshots/application-management.png)

### Skill Development Center

![Skill Center](screenshots/skills-center.png)

### Interview Preparation

![Interview Preparation](screenshots/interview-preparation.png)

### Reports and Analytics

![Reports](screenshots/reports.png)

---

## Professional PDF Reports

CareerMatch AI generates structured A4 PDF reports using
ReportLab.

The reporting system includes:

- Consistent visual branding
- Score cards
- Horizontal bar charts
- Donut charts
- Detailed skill tables
- Multi-page report layouts
- Page numbering
- Turkish character support
- Methodology and limitation notes

### Job Matching Report

![Job Matching PDF](screenshots/pdf-match-report.png)

### Job Comparison Report

![Job Comparison PDF](screenshots/pdf-comparison-report.png)

---

## Responsive Design

### Dark Mode

![Dark Mode](screenshots/dark-mode.png)

### Mobile Interface

<img src="screenshots/mobile-view.png" alt="Mobile Interface" width="320">

---

## AI and NLP Engine

CareerMatch AI combines multiple analysis techniques instead
of relying on a single similarity score.

### 1. PDF Text Extraction

Resume documents are processed using PyMuPDF.

Extracted text is used for resume analysis, skill detection,
section identification, and job matching.

### 2. TF-IDF Vectorization

Term Frequency-Inverse Document Frequency (TF-IDF) is used
to represent resume and job description text numerically.

Cosine similarity measures the textual overlap between
the resulting vectors.

This provides a lightweight and interpretable baseline
for text matching.

### 3. Technical Skill Matching

The application uses a structured local catalog containing
667 skills across 30 categories.

Examples of skill categories include:

- Programming
- Artificial Intelligence
- Machine Learning
- SAP and ERP
- Business Analysis
- DevOps
- Frontend Development
- Backend Development
- Database Technologies
- Cybersecurity
- Project Management

The skill matching engine identifies relevant skills in
resume and job description text.

It then separates matched skills from job requirements
that were not detected in the resume.

### 4. Multilingual Semantic Similarity

CareerMatch AI optionally integrates the following
Sentence Transformers model:

`sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`

The model generates semantic embeddings for text comparison.

It supports meaning-based comparisons across Turkish and
English text, including differently worded expressions.

Features include:

- Multilingual text embeddings
- Semantic similarity analysis
- Long-text chunk processing
- Model caching
- Apple MPS acceleration on supported hardware
- Optional semantic model installation
- Offline operation with cached model weights

When the semantic model is unavailable, the application
continues to operate using its standard analysis engine.

Unavailable semantic scores are represented as missing
values rather than fabricated scores.

### 5. ATS Evaluation

The resume analysis engine uses eight heuristic evaluation
criteria to assess resume structure and detectable content.

The ATS score is an informational indicator.

It is not an official ATS certification or a guarantee
of passing commercial recruitment systems.

### 6. Interview Recommendation Engine

The interview preparation module uses a structured
question bank and role-related skill information.

The question bank contains 41 questions.

| Question Type | Count |
|---|---:|
| Technical | 27 |
| Scenario-Based | 11 |
| Behavioral | 3 |
| Total | 41 |

| Difficulty | Count |
|---|---:|
| Easy | 10 |
| Medium | 20 |
| Hard | 11 |

Interview questions are selected from a structured local
question bank rather than generated by a large language model.

---

## Scoring Methodology

CareerMatch AI calculates separate scores to provide
transparent and interpretable analysis results.

### Technical Skill Coverage

```text
Skill Coverage =
(Matched Job Skills / Detected Job Skills) × 100
```

### Textual Similarity

Textual similarity is calculated using TF-IDF vectors
and cosine similarity.

### Overall Compatibility Score

```text
Overall Score =
(Technical Skill Coverage × 0.70)
+
(TF-IDF Text Similarity × 0.30)
```

### Semantic Similarity

Semantic similarity is calculated separately using
multilingual sentence embeddings.

It is intentionally excluded from the overall
compatibility score.

| Metric | Purpose | Overall Score Weight |
|---|---|---:|
| Technical Skill Coverage | Skill requirement overlap | 70% |
| TF-IDF Similarity | Textual overlap | 30% |
| Semantic Similarity | Meaning-based similarity | Independent |

All scores are analytical indicators.

They do not represent hiring probabilities, verified
competency levels, or guaranteed interview outcomes.

---

## System Architecture

```mermaid
flowchart TD
    U[User] --> F[React Frontend]
    F --> API[FastAPI REST API]
    F <--> LS[Browser LocalStorage]

    API --> PDF[PDF Text Extraction]
    PDF --> NLP[NLP Analysis Engine]

    NLP --> TF[TF-IDF Similarity]
    NLP --> SK[Skill Matching Engine]
    NLP --> SM[Optional Semantic Model]

    SK --> CAT[667-Skill Catalog]

    API --> ATS[Resume and ATS Analysis]
    API --> CMP[Job Comparison Engine]
    API --> INT[Interview Engine]

    INT --> QB[41-Question Bank]

    TF --> RES[Structured Analysis Results]
    SK --> RES
    SM --> RES

    RES --> API

    API --> REP[Report Generation Engine]
    REP --> OUT[PDF and CSV Reports]
```

The application follows a modular full-stack architecture
with separate presentation, API, analysis, reporting,
and local persistence responsibilities.

---

## Technology Stack

### Frontend

| Technology | Purpose |
|---|---|
| React 19 | User interface |
| Vite 6 | Development and build tooling |
| Tailwind CSS 4 | Responsive styling |
| React Router 7 | Application routing |
| Axios | API communication |
| Recharts | Data visualization |
| Lucide React | Interface icons |
| LocalStorage | Browser-side persistence |

### Backend

| Technology | Purpose |
|---|---|
| Python | Backend development |
| FastAPI | REST API |
| Uvicorn | ASGI server |
| Pydantic | Data validation |
| scikit-learn | TF-IDF and similarity analysis |
| PyMuPDF | PDF text extraction |
| ReportLab | PDF generation |

### Optional AI Dependencies

| Technology | Purpose |
|---|---|
| Sentence Transformers | Semantic embeddings |
| PyTorch | Model inference |
| Transformers | Pretrained model integration |
| MiniLM | Multilingual semantic analysis |

### Development Tools

- Git and GitHub
- Cursor IDE
- ESLint
- Python unittest
- npm

---

## Project Structure

```text
CareerMatch-AI/
│
├── backend/
│   ├── data/
│   │   ├── skills.json
│   │   └── interview_questions.json
│   │
│   ├── services/
│   │   ├── ats_analyzer.py
│   │   ├── comparison_engine.py
│   │   ├── interview_engine.py
│   │   ├── job_analyzer.py
│   │   ├── nlp_analyzer.py
│   │   ├── pdf_reader.py
│   │   ├── recommendation_engine.py
│   │   ├── report_engine.py
│   │   ├── resume_analyzer.py
│   │   ├── semantic_analyzer.py
│   │   └── skill_analyzer.py
│   │
│   ├── tests/
│   │   ├── test_analysis.py
│   │   ├── test_platform.py
│   │   └── test_semantic_integration.py
│   │
│   ├── main.py
│   ├── schemas.py
│   ├── requirements.txt
│   └── requirements-semantic.txt
│
├── frontend/
│   ├── public/
│   ├── src/
│   │   ├── components/
│   │   ├── hooks/
│   │   ├── layouts/
│   │   ├── pages/
│   │   ├── services/
│   │   ├── utils/
│   │   ├── App.jsx
│   │   ├── main.jsx
│   │   └── index.css
│   │
│   ├── .env.example
│   ├── package.json
│   ├── package-lock.json
│   └── vite.config.js
│
├── screenshots/
├── .gitignore
└── README.md
```

---

## API Documentation

The backend provides REST API endpoints for resume analysis,
job matching, job comparison, interview preparation,
and report generation.

| Method | Endpoint | Description |
|---|---|---|
| GET | `/` | API root |
| GET | `/api/health` | Health check |
| POST | `/api/analyze` | Resume-to-job analysis |
| POST | `/api/resume/analyze` | Resume analysis |
| POST | `/api/jobs/analyze` | Job matching analysis |
| POST | `/api/jobs/compare` | Multiple job comparison |
| POST | `/api/interview/questions` | Interview preparation |
| POST | `/api/reports/resume` | Resume PDF report |
| POST | `/api/reports/match` | Job matching PDF report |
| POST | `/api/reports/comparison` | Comparison PDF report |
| POST | `/api/reports/comparison.csv` | Comparison CSV export |

Interactive API documentation:

- Swagger UI: http://127.0.0.1:8000/docs
- ReDoc: http://127.0.0.1:8000/redoc

---

## Installation and Setup

### Prerequisites

- Python
- Node.js
- npm
- Git
- A compatible system font for PDF generation

### 1. Clone the Repository

```bash
git clone https://github.com/Kevser2209/CareerMatch-AI.git
cd CareerMatch-AI
```

### 2. Backend Setup

```bash
cd backend

python3 -m venv .venv

source .venv/bin/activate

python -m pip install -r requirements.txt
```

For Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

### 3. Optional Semantic AI Setup

To enable multilingual semantic analysis, install
the additional dependencies:

```bash
python -m pip install -r requirements-semantic.txt
```

The pretrained model is downloaded and cached when required.

Model weights are not included in the Git repository.

### 4. Start the Backend

Standard backend:

```bash
python -m uvicorn main:app --reload --port 8000
```

Backend with semantic analysis enabled:

```bash
CAREERMATCH_SEMANTIC=1 python -m uvicorn main:app --reload --port 8000
```

Backend URL:

```text
http://127.0.0.1:8000
```

### 5. Frontend Setup

Open a separate terminal from the project root:

```bash
cd frontend

npm ci
```

Optional environment configuration:

```bash
cp .env.example .env
```

Default API configuration:

```env
VITE_API_BASE_URL=http://127.0.0.1:8000
```

### 6. Start the Frontend

```bash
npm run dev
```

Application URL:

```text
http://localhost:5173
```

---

## Deployment

The public application is deployed separately from the local development setup.

| Component | Value |
|---|---|
| Frontend | Vercel Hobby |
| Backend | Render Free |
| Python | 3.12.12 |
| Production semantic setting | `CAREERMATCH_SEMANTIC=0` |

**Live Demo:** [https://career-match-ai-lime.vercel.app](https://career-match-ai-lime.vercel.app)

**Backend API:** [https://careermatch-ai-backend-mo1g.onrender.com](https://careermatch-ai-backend-mo1g.onrender.com)

**API Documentation:** [https://careermatch-ai-backend-mo1g.onrender.com/docs](https://careermatch-ai-backend-mo1g.onrender.com/docs)

The live demo uses TF-IDF-based analysis. Semantic similarity is not calculated in production because `CAREERMATCH_SEMANTIC=0`. The semantic model remains optional in a local environment and can be enabled there with the optional dependency file.

On Render Free, the service can sleep between requests. The first request may take 50 seconds or longer while the instance starts.

Use a sample CV that does not contain personal data when testing the public demo.

---

## Testing and Validation

The project includes automated backend tests and
frontend quality checks.

### Backend Tests

```bash
cd backend

source .venv/bin/activate

python -m unittest discover -s tests -v
```

### Real Semantic Model Integration Test

After installing the optional semantic dependencies
and caching the pretrained model:

```bash
CAREERMATCH_SEMANTIC=1 \
CAREERMATCH_RUN_SEMANTIC_INTEGRATION=1 \
HF_HUB_OFFLINE=1 \
python -m unittest discover -s tests -v
```

### Final Backend Test Result

```text
Ran 47 tests in 6.649s

OK
```

| Test Metric | Result |
|---|---:|
| Total Tests | 47 |
| Passed | 47 |
| Failed | 0 |
| Skipped | 0 |
| Test Pass Rate | 100% |

Test coverage includes:

- API health and response validation
- Resume analysis
- Skill matching
- Job comparison
- ATS heuristic scoring
- Semantic model integration
- Missing semantic score handling
- Long-text processing
- PDF generation
- Turkish character handling
- Multi-page report generation
- CSV formula injection protection

### Frontend Quality Checks

```bash
cd frontend

npm run lint
npm run build
```

Both checks completed successfully during final validation.

---

## Semantic Model Validation

The optional semantic model was tested using cached
model weights on an Apple Silicon development environment.

| Validation Scenario | Similarity Score |
|---|---:|
| Identical Turkish Text | 100.00 |
| Identical English Text | 100.00 |
| Turkish-English Text Pair | 91.80 |
| Turkish Paraphrase Pair | 94.34 |
| Unrelated Text Pair | 51.66 |

### Observed Local Performance

| Metric | Result |
|---|---:|
| Model Loading | 4.101 seconds |
| Cached Encoding | 0.159 seconds |
| Tested Endpoint Response | 0.072 seconds |
| Inference Device | Apple MPS |

These measurements are specific to the tested hardware,
model cache, and sample inputs.

They are not general model accuracy metrics or
production performance guarantees.

---

## Data Privacy

CareerMatch AI follows a local-first approach for
application records and user preferences.

- Saved analysis records are stored in browser LocalStorage.
- Application tracking data is stored locally.
- Raw resume text is not included in saved analysis records.
- Resume documents are processed by the configured backend.
- Personal resume files are excluded from version control.
- Model weights and virtual environments are excluded.
- Environment configuration files containing secrets are excluded.
- Users can export their locally stored records.

LocalStorage is not an encrypted database.

Users should avoid storing sensitive career information
on shared or untrusted browser profiles.

---

## Known Limitations

- Resume analysis depends on extractable PDF text.
- Image-only or scanned resumes may require OCR preprocessing.
- Skill detection depends on the local catalog and recognized
  text expressions.
- A skill not detected in a resume does not prove that the
  candidate lacks that skill.
- Repeated analyses may count the same resume skill more than
  once in skill frequency statistics.
- Job requirement extraction may not recognize every education,
  experience, or certification expression.
- ATS scoring is heuristic and is not an official ATS evaluation.
- Semantic similarity can produce relatively high scores for
  unrelated text pairs.
- Semantic similarity is not included in the overall score.
- Interview questions are selected from a predefined question bank.
- PDF generation requires a compatible system font.
- Some long PDF reports may contain additional page whitespace.
- Browser-based records are not synchronized across devices.
- The current version does not provide server-side user accounts.

---

## Future Improvements

Potential future development areas include:

- OCR support for scanned resumes
- Expanded multilingual skill recognition
- Improved job requirement extraction
- Larger interview question catalog
- Advanced learning recommendations
- User authentication
- Database-backed application tracking
- Cross-device synchronization
- Semantic similarity calibration
- Improved PDF pagination
- Docker-based deployment
- Continuous integration pipelines

These items represent possible future improvements
and are not part of the current implemented feature set.

---

## AI-Assisted Development Process

CareerMatch AI was built in Cursor. The developer set the product
scope, the approved visual direction, and the scoring rules in that
workspace. Cursor's coding agent drafted and revised the application
code that is now in this repository.

This repository does not contain a ChatGPT prompt archive. Specific
ChatGPT conversations, unused prompts, and unverified tool claims are
therefore not listed here.

### Requirements and architecture

The developer specified the modules, the FastAPI and React split, and
the rule that semantic similarity stays outside the overall score.
Cursor then implemented those boundaries in `backend/` and `frontend/`.
The local skill catalog and the template interview bank were kept as
project data, not replaced with generated questions or invented scores.

### Interface and components

An early interface was not accepted. Later UI work followed the
developer's approved cream, orange, blue, and green direction.
Cursor edited the React pages, charts, and shared layout while that
direction stayed in place. The running local application was checked
after dashboard, chart, and Skill Center changes.

### Backend development and debugging

Cursor edited the FastAPI services for resume analysis, job matching,
comparison, interview selection, and ReportLab PDF reports. API
response fields and the CSV export were left in place when the PDF
layout was rebuilt.

One backend test failed with `AssertionError: 57.8 is not None`.
The optional semantic model was installed and returned that similarity
for the fixture. The cause was identified before the test changed.
The default suite now avoids loading model weights, and a separate test
supplies a stub score to show that a real semantic value is not added
to the overall score. Semantic analysis in the application was not
turned off to make the test pass.

The dashboard hint "Kayıtlı ilan skoru yok" appeared while a valid
average score was already on screen. The hint had required two dated
analyses. The empty wording remains only when no numeric score exists.

The Skill Center count was inspected and not changed. The same skill
is counted once for each saved CV analysis and each saved job analysis.
A short caption was added to say what that count represents.

### Testing and documentation

`python -m unittest discover -s tests` was run in this workspace.
Without the semantic integration flag, the result was 47 tests and
1 skipped integration test. `npm run lint` and `npm run build` were
run after the interface and reporting work, and both completed
successfully. Sample PDF pages were rendered and checked for Turkish
text, a missing semantic score, a supplied semantic score, and
multi-page tables.

The English project README was placed in this file from the
developer's supplied text. This process section was added later for
the TNC submission. The live demo, backend, and API documentation
URLs were added after the Vercel and Render deployment.

### Human review

Generated code was accepted only after the developer's constraints
and the checks above.

- Scoring formulas were not rewritten to satisfy a report or a test.
- The failing semantic assertion was not removed or weakened.
- Missing semantic scores stay empty. They are not stored as zero.
- Local user records were not deleted during the quality checks.
- Screenshots used in this README were reviewed for personal data.
  Findings are recorded with the project submission, not hidden by
  altering the images in this change.

---

## Project Purpose

CareerMatch AI was developed as a full-stack software
engineering and artificial intelligence portfolio project.

The project demonstrates practical experience in:

- Python backend development
- REST API design
- React frontend development
- Natural Language Processing
- Machine learning integration
- Semantic text analysis
- Data visualization
- Automated software testing
- Modular software architecture
- Professional report generation
- Responsive interface design

---

## Developer

**Kevser Ünaldı**

Software Engineer

Fırat University — Faculty of Technology  
Software Engineering

GitHub: [Kevser2209](https://github.com/Kevser2209)

---

## Acknowledgments

This project was developed as part of practical
Python, Artificial Intelligence, and Web Development
project work within the TNC training program.

CareerMatch AI combines software engineering principles
with practical AI applications to support structured
career analysis and professional development.

---

<p align="center">
  <strong>CareerMatch AI 2.0</strong>
  <br>
  Intelligent Career Analytics
  <br>
  Developed by Kevser Ünaldı — 2026
</p>
