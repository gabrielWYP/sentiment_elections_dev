# Termómetro Político Perú 2026

Aplicación para análisis de sentimientos en comentarios de YouTube sobre elecciones políticas peruanas.

Compuesta por dos servicios:

- **sentiment-web**: API backend en FastAPI + frontend React (Vite). Extrae videos y comentarios de YouTube y coordina el análisis de sentimientos.
- **sentiment-service**: microservicio de análisis de sentimientos con modelo ONNX (BERT multilingual) que expone métricas de Prometheus.

## 🚀 Inicio Rápido

### Modo Docker (recomendado)

```bash
cd sentiment_elections_dev
docker compose up
```

- Aplicación (frontend + API): http://localhost:8000
- Sentiment Service: http://localhost:8001

El contenedor del backend compila el frontend React y lo sirve desde `/app/static`.

### Modo Desarrollo Local

```bash
# 1. Backend API (desde sentiment-web/)
cd sentiment-web
pip install -r requirements.txt
uvicorn backend.app:app --reload --port 8000

# 2. Frontend (otra terminal, desde sentiment-web/)
npm install
npm run dev
# Frontend: http://localhost:3000 (proxy /api → localhost:8000)

# 3. Sentiment Service (opcional; sin él, el backend usa análisis local de fallback)
cd ../sentiment-service
pip install -r requirements.txt
uvicorn app:app --port 8001
```

> ⚠️ El modelo ONNX (`sentiment-service/modelo_onnx/`) no está versionado en git: se descarga desde OCI Object Storage durante el CI/CD (workflow de build). El sentiment-service no arranca sin él.

---

## 📁 Estructura del Proyecto

```
sentiment_elections_dev/
├── docker-compose.yml            # Backend (8000) + sentiment-service (8001)
├── .github/workflows/            # CI/CD: build y push a GHCR + deploy a K3S
│
├── sentiment-service/            # 🔬 MICROSERVICIO DE SENTIMIENTOS (puerto 8001)
│   ├── app.py                    # FastAPI + ONNX Runtime (modelo BERT multilingual)
│   ├── requirements.txt
│   ├── Dockerfile                # Multi-stage (builder wheels + runtime)
│   └── modelo_onnx/              # Modelo normal/quantized (descargado en CI, no versionado)
│
└── sentiment-web/                # 🌐 BACKEND API + FRONTEND REACT
    ├── backend/
    │   ├── __init__.py
    │   ├── app.py                # 🔴 APP PRINCIPAL - FastAPI (puerto 8000) + Prometheus
    │   ├── schemas.py            # Modelos Pydantic de request/response
    │   │
    │   ├── api/
    │   │   ├── routes/
    │   │   │   ├── __init__.py
    │   │   │   └── scrapper_routes.py    # Endpoints de scraper y sentimientos
    │   │   └── services/
    │   │       ├── __init__.py
    │   │       └── scrapper_service.py   # Lógica de extracción de comentarios
    │   │
    │   ├── scrapper/
    │   │   ├── __init__.py
    │   │   ├── youtube_scraper.py        # Scraper de YT (yt-dlp + youtube-comment-downloader)
    │   │   ├── comment_processor.py      # Limpieza y validación de comentarios
    │   │   ├── config.py                 # Configuración del scraper (pydantic-settings)
    │   │   └── models.py                 # Modelos de datos (Comment, YouTubeVideo, ...)
    │   │
    │   ├── sentiment_analysis/
    │   │   ├── __init__.py
    │   │   ├── sentiment_client.py       # Cliente HTTP al sentiment-service (con fallback)
    │   │   ├── sentiment_service.py      # ⚠️ DEPRECADO (análisis local de fallback)
    │   │   └── test_sentiment.py
    │   │
    │   └── database/
    │       ├── __init__.py
    │       └── df_config.py              # Conexión Oracle Autonomous DB (thin mode + pool)
    │
    ├── frontend/                  # React + Vite (dev en puerto 3000)
    │   ├── index.html
    │   ├── vite.config.js         # Proxy /api → localhost:8000
    │   └── src/
    │       ├── App.jsx
    │       └── components/        # ScraperForm, CommentsList, SentimentAnalysis
    │
    ├── tests/
    │   └── test_youtube_scraper.py        # Tests de parsing de votos/comentarios
    ├── Dockerfile                # Multi-stage: build React + wheels + runtime
    ├── package.json              # Scripts npm (dev, build, preview, lint)
    └── requirements.txt          # Dependencias del backend
```

---

## 📊 Endpoints Disponibles

### Backend (sentiment-web) — puerto 8000

#### Health

```
GET /health
```

Respuesta:
```json
{
  "status": "healthy",
  "mode": "DEVELOPMENT"
}
```

#### Info de la API

```
GET /api/v1/info
```

#### Extracción de comentarios

```
POST /api/v1/get-comentarios
{
  "url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
  "max_comments": 300,
  "language": "es",
  "content_type": "auto"
}
```

Acepta videos y shorts. Retorna los comentarios limpiados (sin URLs ni emojis), autor, fecha, likes y tiempo de ejecución.

#### Búsqueda de videos

```
POST /api/v1/search-videos
{
  "query": "elecciones generales 2026 peru",
  "max_results": 10,
  "hours_back": 24
}
```

#### Análisis de sentimientos

```
POST /api/v1/analyze-sentiment
{
  "texts": ["Me encanta Perú", "No estoy de acuerdo con este candidato"],
  "language": "es",
  "use_simplified": true
}
```

Retorna sentimiento (3 clases: positive/negative/neutral, o 5 si `use_simplified=false`), score y confianza. Delega en el sentiment-service y usa análisis local de fallback si este no está disponible.

#### Métricas

```
GET /metrics
```

Métricas de Prometheus expuestas por `prometheus-fastapi-instrumentator`.

### Sentiment Service — puerto 8001

| Método | Ruta | Descripción |
|--------|------|-------------|
| GET | `/health` | Estado del servicio y del modelo |
| POST | `/analyze` | Análisis de sentimiento por batch |
| GET | `/metrics` | Métricas Prometheus (contador por resultado + latencia de inferencia) |

---

## 🔧 Variables de Entorno

Se cargan desde `.env` (via `python-dotenv`). Principales:

```env
# Backend (sentiment-web)
APP_MODE=DEVELOPMENT                 # DEVELOPMENT | PRODUCTION
SENTIMENT_SERVICE_URL=http://localhost:8001

# Oracle Autonomous DB (opcional)
ORACLE_USER=admin
ORACLE_PASSWORD=your_password
ORACLE_CONNECTION_STRING=your_connection

# Sentiment Service
ENVIRONMENT=development              # development → modelo normal | production → modelo cuantizado
```

El scraper también se configura en `sentiment-web/backend/scrapper/config.py` (pydantic-settings): queries de búsqueda, filtros de videos, límites de comentarios y partidos políticos monitoreados.

---

## 📈 Estado Actual / Próximos Pasos

✅ **Implementado:**
- Backend FastAPI con endpoints de scraper y análisis de sentimientos
- Microservicio ONNX de sentimientos (3 o 5 clases) con fallback local
- Frontend React: extracción de comentarios, búsqueda de videos y análisis
- Métricas Prometheus en ambos servicios
- CI/CD: build multi-stage y push a GHCR (linux/arm64) + deploy a K3S

⏭️ **Próximo:**
1. Endpoints de tendencias y partidos (`/api/v1/trends`, `/api/v1/parties`): listados en `/api/v1/info` pero aún sin ruta implementada
2. Uso de Oracle Autonomous DB desde las rutas de la API (módulo de conexión listo en `backend/database/df_config.py`)
3. Job scheduler (dependencia `apscheduler` presente, aún sin usar)

---

## 🆕 Últimos Cambios

- **Dic 2026** — Upgrade de `youtube-comment-downloader` (≥0.1.84) y `yt-dlp` (≥2026.3.13) con fix de parsing de comentarios: votos compactos (`"1.2K"`, `"2.5M"`, `"1,2 mil"`), timestamps, canal del autor y detección de respuestas. Se agregaron tests en `sentiment-web/tests/test_youtube_scraper.py`.
- **Mar 2026** — Monitoreo: métricas Prometheus en el backend web (`prometheus-fastapi-instrumentator`) y en el sentiment-service (`prometheus-client`).

---

## 🐳 Development vs Production

| Aspecto | Development | Production |
|---------|------------|------------|
| **Frontend** | localhost:3000 (Vite) | Servido por el backend en :8000 |
| **API** | localhost:8000 | 0.0.0.0:8000 |
| **Hot Reload** | ✅ Sí (uvicorn --reload + Vite HMR) | ❌ No |
| **Debug** | ✅ Enabled | ❌ Disabled |
| **CORS** | ⭐ Todos | 🔒 localhost/127.0.0.1 |
| **Workers** | 1 | 2 (Dockerfile) |
| **Modo** | APP_MODE=DEVELOPMENT | APP_MODE=PRODUCTION |

---

## 📚 Documentación API (Automática)

Una vez iniciado el backend, accede a:

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

---

**Versión:** 1.0.0  
**Actualizado:** Diciembre 2026  
**Plataforma:** ARM64 Linux
