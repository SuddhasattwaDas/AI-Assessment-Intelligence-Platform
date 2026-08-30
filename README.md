# Veda AI - AI Assessment Intelligence Platform

[![Python](https://img.shields.io/badge/Python-3.12+-blue.svg)](https://www.python.org/downloads/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.109+-green.svg)](https://fastapi.tiangolo.com/)
[![Next.js](https://img.shields.io/badge/Next.js-14-black.svg)](https://nextjs.org/)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

Veda AI is an AI-powered assessment intelligence platform that automates the extraction, mapping, and grading of student answer sheets against question papers. The system uses a combination of OCR, Vision Language Models (VLM), and semantic embeddings to accurately map student answers to questions and provide AI-powered grading with visual highlighting.

## 🎯 Features

### Core Capabilities
- **Question Paper Processing**: Extracts questions with structure, marks, types (MCQ, short/long answer, diagram, case study, internal choice)
- **Answer Sheet Processing**: HTR (Handwritten Text Recognition) using Tesseract OCR + Nemotron VLM for handwriting recognition
- **Intelligent Mapping**: Hybrid approach combining question-number matching, semantic embeddings, and spatial analysis
- **Visual Highlighting**: Exact bounding box overlays on original answer-sheet PDF
- **AI Grading**: Semantic grading with confidence scores and detailed feedback
- **Multi-page Support**: Handles answers spanning multiple pages

### Technical Architecture

```
┌─────────────────┐     ┌──────────────────┐     ┌──────────────────┐
│ Question Paper  │     │  Answer Sheet    │     │  AI Pipeline     │
│    (PDF)        │     │     (PDF)        │     │                  │
└────────┬────────┘     └────────┬─────────┘     └────────┬─────────┘
         │                       │                        │
         ▼                       ▼                        ▼
┌─────────────────┐     ┌──────────────────┐     ┌──────────────────┐
│ PDF Normalization│     │ PDF Normalization│     │                  │
│ Layout Analysis  │     │ Layout Analysis  │     │                  │
│ Text Extraction  │     │ OCR + VLM HTR    │     │                  │
│ Question Seg.    │     │ Answer Detection │     │                  │
└────────┬────────┘     └────────┬─────────┘     └────────┬─────────┘
         │                       │                        │
         └───────────────────────┼────────────────────────┘
                                 │
                                 ▼
                    ┌──────────────────────┐
                    │ Question-Answer      │
                    │ Mapping Engine       │
                    │ • Number Matching    │
                    │ • Semantic Embeddings│
                    │ • Spatial Analysis   │
                    │ • VLM Verification   │
                    └──────────┬───────────┘
                               │
                               ▼
                    ┌──────────────────────┐
                    │ AI Grading Engine    │
                    │ • Semantic Scoring   │
                    │ • Feedback Generation│
                    │ • Confidence Scoring │
                    └──────────┬───────────┘
                               │
                               ▼
                    ┌──────────────────────┐
                    │ Frontend Dashboard   │
                    │ • Question Sidebar   │
                    │ • PDF Viewer         │
                    │ • BBox Highlighting  │
                    │ • Grade Review       │
                    └──────────────────────┘
```

## 🚀 Quick Start

### Prerequisites
- Python 3.12+
- Node.js 18+
- Tesseract OCR
- Poppler (for PDF processing)

### Backend Setup

```bash
cd backend

# Create virtual environment
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Install Tesseract OCR
# Ubuntu: sudo apt-get install tesseract-ocr poppler-utils
# macOS: brew install tesseract poppler
# Windows: Download from https://github.com/UB-Mannheim/tesseract/wiki

# Configure environment
cp .env.example .env
# Edit .env with your API keys

# Start backend server
python -m uvicorn app.main:app --reload --port 8002
```

### Frontend Setup

```bash
cd frontend

# Install dependencies
npm install

# Start development server
npm run dev
```

### Environment Variables

Create `.env` files in both `backend/` and `frontend/`:

**Backend (.env)**
```env
# API Configuration
API_HOST=0.0.0.0
API_PORT=8002

# AI Services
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

**Frontend (.env.local)**
```env
NEXT_PUBLIC_API_URL=http://localhost:8002
```

## 📁 Project Structure

```
AI-Assessment-Extraction-and-Answer-Mapping/
├── backend/
│   ├── app/
│   │   ├── api/v1/endpoints/     # API endpoints
│   │   ├── core/                 # Config, exceptions
│   │   ├── domain/               # Domain models
│   │   ├── models/               # Pydantic schemas
│   │   ├── pipelines/            # Processing pipelines
│   │   ├── providers/            # External providers (OCR, PDF)
│   │   ├── repositories/         # Data persistence
│   │   ├── schemas/              # Pydantic models
│   │   ├── services/             # Business logic
│   │   ├── storage/              # File storage
│   │   └── utils/                # Utilities
│   ├── tests/                    # Test suite
│   ├── requirements.txt
│   └── .env
├── frontend/
│   ├── app/                      # Next.js App Router
│   ├── components/               # React components
│   │   ├── assessment/           # Assessment views
│   │   ├── layout/               # Layout components
│   │   └── ui/                   # Shadcn/UI components
│   ├── lib/                      # Utilities & API client
│   ├── types/                    # TypeScript types
│   └── .env.local
└── docker-compose.yml
```

## 🔧 API Endpoints

### Assessment Management
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/assessments` | Create new assessment |
| GET | `/api/v1/assessments/{id}` | Get assessment details |
| GET | `/api/v1/assessments/{id}/status` | Get processing status |
| POST | `/api/v1/assessments/{id}/process` | Start processing |
| GET | `/api/v1/assessments/{id}/questions` | Get extracted questions |
| GET | `/api/v1/assessments/{id}/answers` | Get extracted answers |
| GET | `/api/v1/assessments/{id}/mappings` | Get question-answer mappings |
| GET | `/api/v1/assessments/{id}/visual-regions` | Get highlight regions |
| GET | `/api/v1/assessments/{id}/grade` | Get grading results |
| GET | `/api/v1/assessments/{id}/answer-sheet/pdf` | Stream answer sheet PDF |

### Processing Pipeline Stages
1. **Upload** - PDF validation and storage
2. **Classification** - Document type detection
3. **Normalization** - PDF rendering to images
3. **Layout Analysis** - Block detection, text/visual separation
4. **Text Normalization** - OCR correction, line joining
5. **Structural Extraction** - Question segmentation, hierarchy
6. **AI Validation** - Rule-based confidence scoring
7. **Visual Analysis** - Diagram/label detection via VLM
8. **Answer Sheet Normalization** - Answer sheet processing
9. **Answer Extraction** - HTR + block-based extraction
10. **Answer Mapping** - Number matching + semantic + spatial
11. **Answer Generation** - AI reference answers
12. **Grading** - Semantic grading with feedback
13. **Finalization** - Visual regions, persistence

## 🧪 Testing

```bash
# Backend tests
cd backend
pytest tests/ -v

# Frontend tests
cd frontend
npm test

# Full pipeline test
cd backend
python test_pipeline.py
```

## 📦 Deployment

### Docker (Recommended)
```bash
docker-compose up -d
```

### Manual Production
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

## 🔑 Configuration

### AI Service Providers
| Provider | Models | Use Case |
|----------|--------|----------|
| Groq | Llama-3, Mixtral | Grading, validation, answer generation |
| NVIDIA Nemotron | Nemotron-3-Ultra | VLM for diagrams, handwriting |
| Local (Sentence Transformers) | all-MiniLM-L6-v2 | Semantic embeddings |
| Tesseract | - | OCR fallback |

### Processing Configuration
```python
# In app/core/config.py
MAX_CONCURRENT_PROCESSING = 2
PAGE_RENDER_DPI = 200
OCR_MIN_CONFIDENCE = 50
AI_VALIDATION_ENABLED = False  # Set True for production
MAX_CONCURRENT_PROCESSING = 2
```

## 📊 Monitoring

- **Health Check**: `GET /health`
- **Job Stats**: `GET /api/v1/jobs/stats/overview`
- **Processing Logs**: Structured JSON logs via stdout

## 🤝 Contributing

1. Fork the repository
2. Create feature branch: `git checkout -b feature/amazing-feature`
2. Commit changes: `git commit -m 'Add amazing feature'`
3. Push to branch: `git push origin feature/amazing-feature`
3. Open Pull Request

### Code Style
- **Backend**: Black, isort, mypy
- **Frontend**: ESLint, Prettier, TypeScript strict mode
- **Commits**: Conventional commits

## 📄 License

MIT License - see [LICENSE](LICENSE) for details.

## 🙏 Acknowledgments

- [Groq](https://groq.com/) for LLM inference
- [NVIDIA Nemotron](https://www.nvidia.com/en-us/ai-data-science/) for VLM
- [Sentence Transformers](https://www.sbert.net/) for embeddings
- [Tesseract OCR](https://github.com/tesseract-ocr/tesseract) for OCR
- [PyMuPDF](https://pymupdf.readthedocs.io/) for PDF processing
- [Next.js](https://nextjs.org/) + [Shadcn/UI](https://ui.shadcn.com/) for frontend

---

**Built with ❤️ for educators and students everywhere.**#   A I - A s s e s s m e n t - I n t e l l i g e n c e - P l a t f o r m  
 