# MediCare AI - Healthcare Assistant Platform

> Privacy-first AI-powered healthcare management system with local LLM processing, RAG-enhanced responses, multilingual support, and comprehensive health tracking.

[![Python](https://img.shields.io/badge/Python-3.11+-blue.svg)](https://www.python.org/)
[![React](https://img.shields.io/badge/React-18.2-61dafb.svg)](https://reactjs.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.109-009688.svg)](https://fastapi.tiangolo.com/)
[![MongoDB](https://img.shields.io/badge/MongoDB-7.0-47a248.svg)](https://www.mongodb.com/)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

---

## 🎯 Overview

**MediCare AI** is a comprehensive healthcare management platform designed specifically for Indian users. It combines local AI processing with medical knowledge retrieval, report analysis, medicine tracking, and healthcare facility discovery - all while maintaining complete privacy through local-first architecture.

### Key Differentiators

- **🔒 100% Local AI Processing** - No cloud APIs, complete privacy control
- **📚 RAG-Enhanced Intelligence** - Grounded responses from trusted medical sources
- **🌐 Multilingual Support** - 12 Indian languages with medical term preservation
- **🗣️ Voice Interface** - Speech-to-text and text-to-speech accessibility
- **📊 Complete Health Platform** - Beyond chatbot: reports, medicines, facilities, timeline

---

## ✨ Features

### 1. AI-Powered Health Assistant
- Local LLM inference via **Ollama (Llama2 7B)**
- **RAG system** with 20+ medical knowledge chunks from trusted sources
- **Source citations** (MedlinePlus, NIH, CDC, WHO, AHA)
- **Emergency detection** with immediate guidance
- **Medical safety guardrails** - never diagnoses, always recommends consultation

### 2. Multilingual Support
- **12 Languages**: English, Hindi, Kannada, Telugu, Tamil, Malayalam, Marathi, Bengali, Gujarati, Punjabi, Odia, Urdu
- **Medical term preservation** during translation
- **Automatic language detection**
- **Bidirectional translation** between user language and AI

### 3. Voice Interface
- **Speech-to-text** using Web Speech API
- **Text-to-speech** for AI responses
- **Multilingual voice support** for all 12 languages
- **Real-time transcription** with interim results

### 4. Medical Report Scanner
- **Multi-format support**: PDF, JPG, PNG (max 10MB)
- **OCR processing** with Tesseract
- **Automatic extraction**: Test parameters, patient info, lab details
- **AI-powered analysis**: Simple explanations of results
- **Report comparison**: Track changes over time with visual charts
- **Status determination**: Automatic normal/high/low detection

### 5. Medicine Management
- **Comprehensive tracking**: Dosage, frequency, timing, duration
- **Smart reminders**: Calculated based on schedule
- **Drug interaction detection**: Severity levels and descriptions
- **Adherence tracking**: Weekly rate calculation
- **Browser notifications**: Take, skip, or snooze reminders

### 6. Healthcare Facility Locator
- **Location-based search**: Hospitals, clinics, pharmacies, diagnostics
- **Real data** from OpenStreetMap
- **Distance calculation** from current location
- **Emergency mode**: Filter 24/7 facilities
- **Quick actions**: Call, directions, website

### 7. Unified Dashboard
- **Health summary**: BMI, conditions, allergies
- **Medicine overview**: Active count, next reminder, adherence
- **Reports overview**: Latest results, abnormal values
- **Health timeline**: Chronological medical events
- **Quick access**: AI assistant, facilities, emergency

---

## 🏗️ Technology Stack

### Frontend
- **React.js 18.2** - UI framework
- **React Router 6.22** - Client-side routing
- **Axios 1.6** - HTTP client with interceptors
- **CSS Modules** - Scoped component styling
- **Web Speech API** - Voice input/output

### Backend
- **FastAPI 0.109** - Modern async web framework
- **Python 3.11** - Programming language
- **Motor 3.3** - Async MongoDB driver
- **Pydantic 2.6** - Data validation
- **JWT (python-jose)** - Authentication tokens
- **bcrypt (passlib)** - Password hashing

### AI/ML
- **Ollama** - Local LLM inference (Llama2 7B)
- **SentenceTransformers** - Embeddings (all-MiniLM-L6-v2)
- **deep-translator** - Language translation
- **langdetect** - Language detection

### OCR & Processing
- **Tesseract OCR** - Text extraction
- **OpenCV** - Image preprocessing
- **pdf2image** - PDF to image conversion
- **Pillow** - Image manipulation

### Database
- **MongoDB 7.0** - NoSQL document database
- **7 Collections**: users, health_profiles, conversations, messages, medical_reports, medicines, knowledge_base

### Deployment
- **Docker** - Containerization
- **Docker Compose** - Multi-container orchestration
- **nginx** - Frontend web server
- **Uvicorn** - ASGI server for FastAPI

---

## 🚀 Quick Start

### Prerequisites

- **Python 3.11+**
- **Node.js 18+**
- **MongoDB 7.0+**
- **Ollama** with Llama2 model
- **Tesseract OCR**

### Local Development

#### 1. Clone Repository
```bash
git clone <repository-url>
cd AI-Health-Assistant
```

#### 2. Start MongoDB
```bash
# Windows
net start MongoDB

# Linux/macOS
sudo systemctl start mongodb
```

#### 3. Setup Ollama
```bash
ollama serve
ollama pull llama2
```

#### 4. Backend Setup
```bash
cd backend
python -m venv venv

# Windows
venv\Scripts\activate

# Linux/macOS
source venv/bin/activate

pip install -r requirements.txt
cp .env.example .env
# Edit .env: Set SECRET_KEY and MONGODB_URI

python main.py
# Backend: http://localhost:8000
# API Docs: http://localhost:8000/docs
```

#### 5. Frontend Setup (New Terminal)
```bash
cd frontend
npm install
cp .env.example .env
npm start
# Frontend: http://localhost:3000
```

### Docker Deployment

#### 1. Configure Environment
```bash
cp backend/.env.example backend/.env
# Edit backend/.env with SECRET_KEY
```

#### 2. Start Ollama (Host Machine)
```bash
ollama serve
ollama pull llama2
```

#### 3. Build and Run
```bash
docker-compose up -d --build
```

#### 4. Access Application
- **Frontend**: http://localhost:80
- **Backend API**: http://localhost:8000
- **API Docs**: http://localhost:8000/docs

#### Docker Commands
```bash
# View logs
docker-compose logs -f

# Check status
docker-compose ps

# Stop services
docker-compose down

# Rebuild
docker-compose up -d --build
```

---

## 📊 Project Structure

```
AI-Health-Assistant/
├── frontend/                 # React application
│   ├── src/
│   │   ├── components/      # Reusable UI components
│   │   ├── pages/           # Page components (Dashboard, Chat, Reports, Medicines, etc.)
│   │   ├── services/        # API client, Voice service
│   │   ├── context/         # Auth context
│   │   └── App.js
│   ├── Dockerfile
│   └── nginx.conf
│
├── backend/                  # FastAPI application
│   ├── app/
│   │   ├── api/v1/          # API routes
│   │   │   └── endpoints/   # Auth, Chat, Reports, Medicines, Healthcare, etc.
│   │   ├── core/            # Config, Database, Security
│   │   ├── models/          # Database models
│   │   ├── schemas/         # Pydantic schemas
│   │   ├── services/        # AI, OCR, Translation services
│   │   └── main.py
│   ├── uploads/             # File storage
│   ├── Dockerfile
│   └── requirements.txt
│
├── ai/                       # AI/ML components
│   └── knowledge_base/       # RAG system
│       ├── embeddings/      # Embedding service
│       ├── retrieval/       # Vector store
│       └── ingestion/       # Knowledge ingestion
│
├── scripts/                  # Utility scripts
├── docker-compose.yml        # Docker orchestration
├── README.md                 # This file
└── PROJECT_SUMMARY.md        # Complete project details
```

---

## 🔐 Security & Privacy

### Authentication
- **JWT tokens** with 30-minute access, 7-day refresh expiration
- **bcrypt password hashing** (10 rounds)
- **Protected routes** requiring valid authentication
- **Token-based API access** with Bearer scheme

### Data Security
- **User isolation**: All queries filter by user_id
- **Input validation**: Pydantic schemas and file validation
- **Secure file storage**: User-owned, access-controlled
- **No plain-text secrets**: Environment variables for sensitive data

### AI Security
- **Prompt injection protection**: Detection and sanitization
- **Medical safety guardrails**: Never diagnoses, always recommends consultation
- **Emergency detection**: Immediate response for critical situations
- **Source citations**: Transparent information sourcing

### Privacy
- **100% Local AI**: Ollama processes all LLM requests locally
- **No third-party AI APIs**: Zero data sent to OpenAI, Google AI, etc.
- **Minimal external services**: Only OSM (facility data) and Google Translate (optional, replaceable)
- **User data control**: Complete ownership of health information

---

## 📈 API Endpoints

### Authentication
- `POST /api/v1/auth/register` - User registration
- `POST /api/v1/auth/login` - User login
- `POST /api/v1/auth/refresh` - Token refresh
- `POST /api/v1/auth/logout` - Logout
- `GET /api/v1/auth/me` - Current user info

### Chat
- `POST /api/v1/chat/send` - Send message to AI
- `GET /api/v1/chat/conversations` - List conversations
- `GET /api/v1/chat/conversations/{id}/history` - Message history
- `POST /api/v1/chat/conversations` - Create conversation
- `DELETE /api/v1/chat/conversations/{id}` - Delete conversation

### Health Profile
- `GET /api/v1/health-profile` - Get profile
- `POST /api/v1/health-profile` - Create profile
- `PUT /api/v1/health-profile` - Update profile
- `DELETE /api/v1/health-profile` - Delete profile

### Medical Reports
- `POST /api/v1/medical-reports/upload` - Upload report
- `GET /api/v1/medical-reports` - List reports
- `GET /api/v1/medical-reports/{id}` - Report details
- `GET /api/v1/medical-reports/{id}/download` - Download file
- `DELETE /api/v1/medical-reports/{id}` - Delete report

### Medicines
- `POST /api/v1/medicines` - Add medicine
- `GET /api/v1/medicines` - List medicines
- `GET /api/v1/medicines/{id}` - Medicine details
- `PUT /api/v1/medicines/{id}` - Update medicine
- `DELETE /api/v1/medicines/{id}` - Delete medicine

### Healthcare Facilities
- `GET /api/v1/healthcare/nearby` - Search nearby facilities
- `GET /api/v1/healthcare/emergency` - Emergency facilities
- `GET /api/v1/healthcare/directions` - Get directions

### Dashboard
- `GET /api/v1/users/dashboard` - Unified dashboard data

**Full API Documentation**: http://localhost:8000/docs (when running)

---

## ⚙️ Configuration

### Backend Environment Variables

Create `backend/.env` from `backend/.env.example`:

```env
# Database
MONGODB_URI=mongodb://localhost:27017/healthcare_assistant

# Security (REQUIRED - Generate strong key)
SECRET_KEY=your-secret-key-here
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30

# AI/LLM
LLM_PROVIDER=ollama
LLM_MODEL=llama2
OLLAMA_BASE_URL=http://localhost:11434

# CORS
CORS_ORIGINS=http://localhost:3000,http://localhost:80

# File Upload
MAX_UPLOAD_SIZE=10485760
UPLOAD_DIR=./uploads
```

**Generate SECRET_KEY**:
```bash
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

### Frontend Environment Variables

Create `frontend/.env` from `frontend/.env.example`:

```env
REACT_APP_API_URL=http://localhost:8000
REACT_APP_API_TIMEOUT=30000
REACT_APP_APP_NAME=MediCare AI
```

---

## 💻 Hardware Requirements

### Minimum (CPU-Only)
- **CPU**: 4 cores
- **RAM**: 8 GB
- **Storage**: 20 GB SSD
- **Model**: phi (2.7B)
- **Performance**: Slow (2-5 tokens/sec)

### Recommended (Development)
- **CPU**: 6-8 cores (Intel i7/AMD Ryzen 7)
- **RAM**: 16 GB
- **Storage**: 50 GB SSD
- **Model**: llama2 (7B)
- **Performance**: Moderate (5-10 tokens/sec)

### Optimal (Production)
- **CPU**: 8+ cores
- **RAM**: 32 GB
- **GPU**: NVIDIA RTX 3060+ (12 GB VRAM)
- **Storage**: 100 GB NVMe SSD
- **Model**: llama2:13b
- **Performance**: Fast (30-60 tokens/sec)

---

## 🧪 Testing

### Run Backend Tests
```bash
cd backend
python test_api.py
```

### Test Coverage
- ✅ Authentication & Authorization
- ✅ Health Profiles & Medical Records
- ✅ Chat & AI Responses (RAG, safety)
- ✅ Medical Reports (OCR, analysis, comparison)
- ✅ Medicines & Reminders
- ✅ Healthcare Facilities Search
- ✅ Dashboard Aggregation
- ✅ User Isolation & Security

### Manual Testing
1. **Register/Login**: Create account, authenticate
2. **Health Profile**: Add personal health information
3. **AI Chat**: Ask health questions in different languages
4. **Voice**: Test speech input/output
5. **Reports**: Upload PDF/image, verify OCR extraction
6. **Medicines**: Add medicines, test reminders
7. **Facilities**: Search nearby hospitals
8. **Dashboard**: Verify data aggregation

---

## ⚠️ Medical Safety Disclaimer

**IMPORTANT**: This application is for **informational and educational purposes only**.

### What MediCare AI Does ✅
- Provides general health information
- Explains medical terms and lab results
- Assists with health record organization
- Tracks medications and reminders
- Locates healthcare facilities
- Detects emergency situations

### What MediCare AI NEVER Does ❌
- **Does NOT diagnose** medical conditions
- **Does NOT prescribe** treatments or medications
- **Does NOT replace** healthcare professionals
- **Does NOT provide** emergency medical services
- **Does NOT make** medical decisions

### Critical Guidelines
- ⚠️ Always consult qualified healthcare providers for medical advice
- ⚠️ In emergencies, call 108 (India) immediately
- ⚠️ AI can make mistakes - verify all information
- ⚠️ OCR may misread reports - check against originals
- ⚠️ Drug interactions database is not comprehensive

**This platform supplements, not replaces, professional medical care.**

---

## 🤝 Contributing

Contributions are welcome! Please follow these guidelines:

1. **Fork** the repository
2. **Create** a feature branch (`git checkout -b feature/AmazingFeature`)
3. **Commit** changes (`git commit -m 'Add AmazingFeature'`)
4. **Push** to branch (`git push origin feature/AmazingFeature`)
5. **Open** a Pull Request

### Development Guidelines
- Follow existing code style and patterns
- Add tests for new features
- Update documentation
- Ensure all tests pass
- Maintain medical safety guidelines

---

## 📝 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

## 🔗 Additional Resources

- **Project Summary**: [PROJECT_SUMMARY.md](PROJECT_SUMMARY.md) - Complete technical details
- **API Documentation**: http://localhost:8000/docs (interactive Swagger UI)
- **Frontend**: http://localhost:3000 (development)
- **Backend**: http://localhost:8000 (API server)

---

## 📞 Support

### Common Issues

**MongoDB Connection Failed**:
```bash
# Check if MongoDB is running
sudo systemctl status mongodb  # Linux
net start MongoDB  # Windows
```

**Ollama Unavailable**:
```bash
# Start Ollama
ollama serve
# Verify
curl http://localhost:11434/api/tags
```

**Tesseract Not Found**:
```bash
# Install Tesseract
sudo apt install tesseract-ocr  # Ubuntu
brew install tesseract  # macOS
choco install tesseract  # Windows
```

**Port Already in Use**:
```bash
# Change ports in .env files
# Frontend: REACT_APP_API_URL
# Backend: Run on different port
```

### Documentation
- Check [PROJECT_SUMMARY.md](PROJECT_SUMMARY.md) for detailed troubleshooting
- Review backend logs: `docker-compose logs backend`
- Check frontend console: Browser DevTools (F12)

---

## 📊 Project Statistics

- **32,000+** lines of code
- **100+** files
- **35+** API endpoints
- **15+** React components
- **12** languages supported
- **7** database collections
- **20+** technologies integrated

---

## 🎯 Project Status

**Status**: ✅ **Production Ready**

All features implemented and tested. Complete documentation provided. Security audited. Ready for deployment.

---

## 👨‍💻 Author

Developed as a comprehensive healthcare management platform demonstrating:
- Full-stack development (React + FastAPI)
- AI/ML integration (RAG, LLM, embeddings)
- Healthcare domain expertise
- Security best practices
- Privacy-first architecture
- Indian healthcare context awareness

---

## 🙏 Acknowledgments

- **Ollama** - Local LLM inference
- **MedlinePlus, NIH, CDC, WHO, AHA** - Trusted medical knowledge sources
- **OpenStreetMap** - Healthcare facility data
- **Tesseract OCR** - Open-source OCR engine
- **SentenceTransformers** - Embedding models
- **FastAPI & React** - Excellent frameworks

---

**Built with ❤️ for better healthcare accessibility in India**

For detailed technical information, see [PROJECT_SUMMARY.md](PROJECT_SUMMARY.md)
