# Veda AI — AI Assessment Intelligence Platform

[![Python](https://img.shields.io/badge/Python-3.12+-blue.svg)](https://www.python.org/downloads/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.109+-green.svg)](https://fastapi.tiangolo.com/)
[![Next.js](https://img.shields.io/badge/Next.js-14-black.svg)](https://nextjs.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

Veda AI automates the extraction, mapping, and grading of student answer sheets against question papers. It combines OCR, Vision Language Models (VLM), and semantic embeddings to accurately map handwritten answers to questions and deliver AI-powered grading with visual highlighting on the original scanned sheet.

---

## Table of Contents

- [Features](#-features)
- [Architecture](#-architecture)
- [Quick Start](#-quick-start)
- [Environment Variables](#-environment-variables)
- [Project Structure](#-project-structure)
- [API Reference](#-api-reference)
- [Processing Pipeline](#-processing-pipeline)
- [Configuration](#-configuration)
- [Testing](#-testing)
- [Deployment](#-deployment)
- [Monitoring](#-monitoring)
- [Contributing](#-contributing)
- [License](#-license)
- [Acknowledgments](#-acknowledgments)

---

## ✨ Features

| Capability | Description |
|---|---|
| **Question Paper Processing** | Extracts questions with structure, marks, and type (MCQ, short/long answer, diagram, case study, internal choice) |
| **Answer Sheet Processing** | Handwritten Text Recognition (HTR) via Tesseract OCR + NVIDIA Nemotron VLM |
| **Intelligent Mapping** | Hybrid engine combining question-number matching, semantic embeddings, and spatial layout analysis |
| **Visual Highlighting** | Exact bounding-box overlays rendered on the original answer-sheet PDF |
| **AI Grading** | Semantic grading with confidence scores and detailed, per-answer feedback |
| **Multi-page Support** | Correctly handles answers that span multiple pages |

## 🏗 Architecture

```
┌─────────────────┐     ┌──────────────────┐     ┌──────────────────┐
│ Question Paper  │     │  Answer Sheet    │     │                  │
│    (PDF)        │     │     (PDF)        │     │                  │
└────────┬────────┘     └────────┬─────────┘     └──────────────────┘
         │                       │
         ▼                       ▼
┌─────────────────┐     ┌──────────────────┐
│ PDF Normalization│     │ PDF Normalization│
│ Layout Analysis  │     │ Layout Analysis  │
│ Text Extraction  │     │ OCR + VLM (HTR)  │
│ Question Seg.    │     │ Answer Detection │
└────────┬────────┘     └────────┬─────────┘
         │                       │
         └───────────┬───────────┘
                      ▼
         ┌──────────────────────┐
         │ Question–Answer      │
         │ Mapping Engine       │
         │ • Number matching    │
         │ • Semantic embeddings│
         │ • Spatial analysis   │
         │ • VLM verification   │
         └──────────┬───────────┘
                     ▼
         ┌──────────────────────┐
         │ AI Grading Engine    │
         │ • Semantic scoring   │
         │ • Feedback generation│
         │ • Confidence scoring │
         └──────────┬───────────┘
                     ▼
         ┌──────────────────────┐
         │ Frontend Dashboard   │
         │ • Question sidebar   │
         │ • PDF viewer         │
         │ • BBox highlighting  │
         │ • Grade review       │
         └──────────────────────┘
```

## 🚀 Quick Start

### Prerequisites

- Python 3.12+
- Node.js 18+
- Tesseract OCR
- Poppler (for PDF rendering)

### Backend

```bash
cd backend

# Create and activate a virtual environment
python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Install Tesseract OCR + Poppler
#   Ubuntu: sudo apt-get install tesseract-ocr poppler-utils
#   macOS:  brew install tesseract poppler
#   Windows: https://github.com/UB-Mannheim/tesseract/wiki

# Configure environment
cp .env.example .env
# then edit .env with your API keys

# Run the API server
python -m uvicorn app.main:app --reload --port 8002
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

The app will be available at `http://localhost:3000`, talking to the API at `http://localhost:8002`.

## 🔐 Environment Variables

**`backend/.env`**

```env
# API
API_HOST=0.0.0.0
API_PORT=8002

# AI services
GROQ_API_KEY=your_groq_api_key
NVIDIA_API_KEY=your_nvidia_api_key

# Storage
UPLOAD_DIR=./uploads
ASSESSMENTS_DIR=./data/assessments

# Processing
MAX_CONCURRENT_PROCESSING=2
AI_VALIDATION_ENABLED=false

# Embeddings
EMBEDDING_PROVIDER=local
EMBEDDING_MODEL=all-MiniLM-L6-v2
```

**`frontend/.env.local`**

```env
NEXT_PUBLIC_API_URL=http://localhost:8002
```

## 📁 Project Structure

```
AI-Assessment-Extraction-and-Answer-Mapping/
├── backend/
│   ├── app/
│   │   ├── api/v1/endpoints/     # API route handlers
│   │   ├── core/                 # Config, exceptions
│   │   ├── domain/                # Domain models
│   │   ├── models/                # Pydantic schemas
│   │   ├── pipelines/            # Processing pipelines
│   │   ├── providers/            # External providers (OCR, PDF, VLM)
│   │   ├── repositories/         # Data persistence
│   │   ├── schemas/               # Pydantic models
│   │   ├── services/              # Business logic
│   │   ├── storage/                # File storage
│   │   └── utils/                  # Utilities
│   ├── tests/                     # Test suite
│   ├── requirements.txt
│   └── .env
├── frontend/
│   ├── app/                       # Next.js App Router
│   ├── components/
│   │   ├── assessment/            # Assessment views
│   │   ├── layout/                 # Layout components
│   │   └── ui/                     # Shadcn/UI components
│   ├── lib/                        # Utilities & API client
│   ├── types/                      # TypeScript types
│   └── .env.local
└── docker-compose.yml
```

## 🔧 API Reference

### Assessment Management

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/api/v1/assessments` | Create a new assessment |
| `GET` | `/api/v1/assessments/{id}` | Get assessment details |
| `GET` | `/api/v1/assessments/{id}/status` | Get processing status |
| `POST` | `/api/v1/assessments/{id}/process` | Start processing |
| `GET` | `/api/v1/assessments/{id}/questions` | Get extracted questions |
| `GET` | `/api/v1/assessments/{id}/answers` | Get extracted answers |
| `GET` | `/api/v1/assessments/{id}/mappings` | Get question–answer mappings |
| `GET` | `/api/v1/assessments/{id}/visual-regions` | Get highlight regions |
| `GET` | `/api/v1/assessments/{id}/grade` | Get grading results |
| `GET` | `/api/v1/assessments/{id}/answer-sheet/pdf` | Stream the answer-sheet PDF |

## ⚙️ Processing Pipeline

1. **Upload** — PDF validation and storage
2. **Classification** — Document type detection
3. **Normalization** — PDF rendering to images
4. **Layout Analysis** — Block detection, text/visual separation
5. **Text Normalization** — OCR correction, line joining
6. **Structural Extraction** — Question segmentation and hierarchy
7. **AI Validation** — Rule-based confidence scoring
8. **Visual Analysis** — Diagram/label detection via VLM
9. **Answer Sheet Normalization** — Answer sheet preprocessing
10. **Answer Extraction** — HTR + block-based extraction
11. **Answer Mapping** — Number matching + semantic + spatial fusion
12. **Answer Generation** — AI-generated reference answers
13. **Grading** — Semantic grading with feedback
14. **Finalization** — Visual region generation and persistence

## 🔑 Configuration

### AI Service Providers

| Provider | Models | Use Case |
|---|---|---|
| Groq | Llama-3, Mixtral | Grading, validation, answer generation |
| NVIDIA Nemotron | Nemotron-3-Ultra | VLM for diagrams and handwriting |
| Sentence Transformers (local) | all-MiniLM-L6-v2 | Semantic embeddings |
| Tesseract | — | OCR fallback |

### Processing Settings

`app/core/config.py`:

```python
MAX_CONCURRENT_PROCESSING = 2      # Parallel assessment jobs
PAGE_RENDER_DPI = 200               # PDF → image render resolution
OCR_MIN_CONFIDENCE = 50             # Minimum Tesseract confidence threshold
AI_VALIDATION_ENABLED = False       # Enable rule-based AI validation (set True in production)
```

## 🧪 Testing

```bash
# Backend
cd backend
pytest tests/ -v

# Frontend
cd frontend
npm test

# End-to-end pipeline test
cd backend
python test_pipeline.py
```

## 📦 Deployment

### Docker (recommended)

```bash
docker-compose up -d
```

### Manual

```bash
# Backend
cd backend
pip install gunicorn
gunicorn app.main:app --workers 4 --bind 0.0.0.0:8002

# Frontend
cd frontend
npm run build
npm start
```

## 📊 Monitoring

- **Health check** — `GET /health`
- **Job stats** — `GET /api/v1/jobs/stats/overview`
- **Logs** — structured JSON logs via stdout

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/amazing-feature`
3. Commit your changes: `git commit -m 'feat: add amazing feature'`
4. Push the branch: `git push origin feature/amazing-feature`
5. Open a Pull Request

### Code Style

- **Backend** — Black, isort, mypy
- **Frontend** — ESLint, Prettier, TypeScript strict mode
- **Commits** — [Conventional Commits](https://www.conventionalcommits.org/)

## 📄 License

Released under the [MIT License](LICENSE).

## 🙏 Acknowledgments

- [Groq](https://groq.com/) — LLM inference
- [NVIDIA Nemotron](https://www.nvidia.com/en-us/ai-data-science/) — Vision Language Model
- [Sentence Transformers](https://www.sbert.net/) — Semantic embeddings
- [Tesseract OCR](https://github.com/tesseract-ocr/tesseract) — OCR engine
- [PyMuPDF](https://pymupdf.readthedocs.io/) — PDF processing
- [Next.js](https://nextjs.org/) + [Shadcn/UI](https://ui.shadcn.com/) — Frontend framework

---

**Built with ❤️ for educators and students everywhere.**
