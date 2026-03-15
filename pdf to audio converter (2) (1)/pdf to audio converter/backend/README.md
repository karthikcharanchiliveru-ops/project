# PDF to Audio Converter – Backend (Flask)

## Project Structure

```
backend/
├── app.py                  # Flask app factory & entry point
├── config.py               # All configuration settings
├── models.py               # SQLAlchemy database models
├── requirements.txt        # Python dependencies
├── routes/
│   ├── auth.py             # Register / Login / JWT
│   ├── converter.py        # Upload PDF → Translate → Audio
│   ├── history.py          # View & delete conversion history
│   ├── storage.py          # Storage stats & bulk delete
│   └── admin.py            # Admin dashboard, user management
└── services/
    ├── pdf_service.py      # PDF text extraction (PyMuPDF / pdfplumber)
    ├── translation_service.py  # Translation (deep-translator / googletrans)
    └── tts_service.py      # Text-to-Speech (gTTS / pyttsx3)
```

## Quick Start

### 1. Install dependencies
```bash
cd backend
pip install -r requirements.txt
```

### 2. Set environment variables (optional)
Create a `.env` file:
```env
SECRET_KEY=your-very-secret-key
JWT_SECRET_KEY=your-jwt-secret-key
DATABASE_URL=sqlite:///pdf_audio.db       # or postgresql://...
GOOGLE_TRANSLATE_API_KEY=                 # leave blank to use free translator
```

### 3. Run the server
```bash
python app.py
```
Server starts at `http://localhost:5000`

---

## API Endpoints

### Authentication  (`/api/auth`)
| Method | URL | Description |
|--------|-----|-------------|
| POST | `/register` | Create new account |
| POST | `/login` | Login & get JWT token |
| GET  | `/me` | Get current user profile |
| PUT  | `/change-password` | Update password |

### Converter  (`/api/converter`)
| Method | URL | Description |
|--------|-----|-------------|
| POST | `/upload` | Upload PDF + select language → get audio |
| GET  | `/audio/<id>` | Stream / download audio file |
| GET  | `/status/<id>` | Poll conversion status |
| GET  | `/languages` | List supported languages |

### History  (`/api/history`)
| Method | URL | Description |
|--------|-----|-------------|
| GET    | `/` | List your conversions (paginated) |
| GET    | `/<id>` | Get single conversion details |
| DELETE | `/<id>` | Delete a conversion |
| GET    | `/stats` | Personal usage statistics |

### Storage  (`/api/storage`)
| Method | URL | Description |
|--------|-----|-------------|
| GET    | `/` | List files with storage usage |
| DELETE | `/delete-bulk` | Delete multiple files by ID list |

### Admin  (`/api/admin`)  — Admin role required
| Method | URL | Description |
|--------|-----|-------------|
| GET    | `/dashboard` | System overview & stats |
| GET    | `/users` | List all users |
| PUT    | `/users/<id>/suspend` | Toggle user suspension |
| DELETE | `/users/<id>` | Delete user & all their files |
| GET    | `/conversions` | List all conversions |
| GET    | `/logs` | View system logs |

---

## Connecting to the Frontend

Add this header to every request after login:
```
Authorization: Bearer <token>
```

For the upload endpoint, send a `multipart/form-data` POST:
- `file` — the PDF file
- `target_language` — language code (e.g. `es`, `fr`, `hi`)

---

## Supported Languages
`en`, `es`, `fr`, `de`, `zh`, `ar`, `hi`, `ja`, `pt`, `ru`, `te`, `ta`, `ur`
