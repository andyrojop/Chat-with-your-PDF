# Chat with your PDF (RAG con Groq)

Aplicación web full-stack para subir un PDF y hacer preguntas sobre su contenido usando un pipeline de retrieval moderno:

`PDF -> chunks -> embeddings -> vector store (FAISS) -> semantic retrieval top-k -> respuesta con LLM`.

## Arquitectura del sistema

- **Frontend (React + Vite)**: UI para subir PDF, preguntar y visualizar chunks recuperados.
- **Backend (FastAPI)**: API para procesar PDF y responder preguntas.
- **Extracción de texto**: `PyPDFLoader` (basado en `pypdf`).
- **Chunking**: `RecursiveCharacterTextSplitter`.
- **Embeddings**: `sentence-transformers/all-MiniLM-L6-v2`.
- **Vector Store**: `FAISS` local.
- **LLM de respuesta**: `Groq` (modelo configurable por `.env`).

## Flujo de funcionamiento

1. El usuario sube un PDF desde la UI.
2. El backend extrae texto del PDF.
3. El texto se divide en fragmentos (chunks).
4. Se generan embeddings para cada chunk.
5. Los embeddings se almacenan en FAISS.
6. El usuario hace una pregunta.
7. Se realiza búsqueda semántica top-k en FAISS.
8. Se arma contexto con chunks recuperados.
9. Groq genera la respuesta final basada en contexto.
10. La UI muestra respuesta + chunks recuperados.

## Estructura del proyecto

- `backend/app/main.py`: endpoints `/upload` y `/ask`
- `backend/app/rag_service.py`: pipeline RAG
- `backend/app/config.py`: variables y rutas
- `frontend/src/App.jsx`: interfaz principal

## Requisitos

- Python 3.10+
- Node.js 18+
- Clave de API de Groq

## Configuración (Groq)

1. Edita `backend/.env`:

```env
GROQ_API_KEY=tu_api_key_real
GROQ_MODEL=llama-3.3-70b-versatile
```

## Ejecución

### 1) Backend

```bash
cd backend
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Servidor en: `http://127.0.0.1:8000`

### 2) Frontend

```bash
cd frontend
npm install
npm run dev
```

App en: `http://127.0.0.1:5173`

## Uso

1. En la UI, selecciona un PDF y pulsa **Procesar documento**.
2. Espera confirmación de chunks indexados.
3. Escribe una pregunta y pulsa **Preguntar**.
4. Revisa:
   - Respuesta generada por el LLM.
   - Lista de chunks recuperados (top-k) con su score.

## Casos esperados

- **Pregunta respondible**: responde claro y muestra chunks relevantes.
- **Pregunta no respondible**: indica falta de contexto suficiente.
- **Archivo inválido/vacío**: error controlado sin romper la app.

## Notas

- El vector store se guarda localmente en `backend/data/vectorstore`.
- Este proyecto evita alucinaciones básicas al exigir contexto recuperado para responder.
