import { useState } from "react";

const API_BASE = "http://127.0.0.1:8000";

export default function App() {
  const [file, setFile] = useState(null);
  const [processing, setProcessing] = useState(false);
  const [docPreview, setDocPreview] = useState(null);
  const [question, setQuestion] = useState("");
  const [loadingAnswer, setLoadingAnswer] = useState(false);
  const [answer, setAnswer] = useState("");
  const [chunks, setChunks] = useState([]);
  const [error, setError] = useState("");

  function handleFileChange(event) {
    const next = event.target.files?.[0] || null;
    setFile(next);
    setDocPreview(null);
    setAnswer("");
    setChunks([]);
    setError("");
  }

  async function handleUpload(event) {
    event.preventDefault();
    setError("");
    setAnswer("");
    setChunks([]);

    if (!file) {
      setError("Selecciona un PDF antes de procesar.");
      return;
    }

    const formData = new FormData();
    formData.append("file", file);

    try {
      setProcessing(true);
      const response = await fetch(`${API_BASE}/upload`, {
        method: "POST",
        body: formData
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Error cargando el PDF.");
      setDocPreview({
        pages: data.pages || [],
        pageCount: data.page_count ?? data.pages?.length ?? 0,
        previewTruncated: Boolean(data.preview_truncated),
        chunksIndexed: data.chunks_indexed
      });
    } catch (err) {
      setError(err.message || "No se pudo procesar el PDF.");
    } finally {
      setProcessing(false);
    }
  }

  async function handleAsk(event) {
    event.preventDefault();
    setError("");
    setAnswer("");
    setChunks([]);

    if (!question.trim()) {
      setError("Escribe una pregunta.");
      return;
    }

    try {
      setLoadingAnswer(true);
      const response = await fetch(`${API_BASE}/ask`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question, top_k: 4 })
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || "Error consultando el modelo.");
      setAnswer(data.answer);
      setChunks(data.retrieved_chunks || []);
    } catch (err) {
      setError(err.message || "No se pudo generar la respuesta.");
    } finally {
      setLoadingAnswer(false);
    }
  }

  return (
    <div className="app">
      <header className="app-header">
        <div className="app-header__inner">
          <div>
            <p className="app-kicker">RAG · Groq · FAISS</p>
            <h1 className="app-title">Chat con tu PDF</h1>
          </div>
        </div>
      </header>

      <main className="app-main">
        <div className="app-columns">
          <section className="panel" aria-labelledby="doc-heading">
            <div className="panel__head">
              <h2 id="doc-heading" className="panel__title">
                Documento
              </h2>
              <p className="panel__hint">
                El texto mostrado es el que se indexó para las búsquedas.
              </p>
            </div>

            <form onSubmit={handleUpload} className="upload-form">
              <label className="file-input">
                <input
                  type="file"
                  accept=".pdf,application/pdf"
                  onChange={handleFileChange}
                />
                <span className="file-input__text">
                  {file ? file.name : "Elegir archivo PDF…"}
                </span>
              </label>
              <button type="submit" className="btn btn--primary" disabled={processing}>
                {processing ? "Procesando…" : "Procesar e indexar"}
              </button>
            </form>

            {docPreview && (
              <p className="meta-line">
                {file?.name && (
                  <>
                    <span className="meta-line__name" title={file.name}>
                      {file.name}
                    </span>
                    <span className="meta-line__sep" aria-hidden>
                      ·
                    </span>
                  </>
                )}
                <span>{docPreview.pageCount} páginas</span>
                <span className="meta-line__sep" aria-hidden>
                  ·
                </span>
                <span>{docPreview.chunksIndexed} fragmentos indexados</span>
              </p>
            )}

            <div
              className="doc-preview"
              role="region"
              aria-label="Vista previa del texto del PDF"
            >
              {!docPreview && (
                <div className="empty-state">
                  <p className="empty-state__title">Aún no hay documento</p>
                  <p className="empty-state__text">
                    Cuando proceses un PDF, aquí verás el contenido extraído, página
                    por página.
                  </p>
                </div>
              )}
              {docPreview?.previewTruncated && (
                <p className="notice">
                  Vista previa acortada por tamaño. El índice completo sigue usando todo
                  el texto extraído en el servidor.
                </p>
              )}
              {docPreview?.pages?.map((p) => (
                <article key={p.page} className="doc-page">
                  <header className="doc-page__bar">
                    <span className="doc-page__label">Página {p.page}</span>
                    {p.truncated && (
                      <span className="doc-page__badge">Recortada en vista</span>
                    )}
                  </header>
                  <div className="doc-page__body">
                    {p.content ? (
                      <p className="doc-text">{p.content}</p>
                    ) : (
                      <p className="doc-text doc-text--muted">Sin texto en esta página.</p>
                    )}
                  </div>
                </article>
              ))}
            </div>
          </section>

          <section className="panel" aria-labelledby="chat-heading">
            <div className="panel__head">
              <h2 id="chat-heading" className="panel__title">
                Consultas
              </h2>
              <p className="panel__hint">
                Pregunta sobre el documento ya indexado. Primero debe procesarse un PDF.
              </p>
            </div>

            <form onSubmit={handleAsk} className="ask-form">
              <label className="sr-only" htmlFor="question-field">
                Tu pregunta
              </label>
              <textarea
                id="question-field"
                rows={5}
                className="textarea"
                placeholder="Ej.: ¿Cuál es el resumen de las conclusiones?"
                value={question}
                onChange={(e) => setQuestion(e.target.value)}
              />
              <button type="submit" className="btn btn--primary" disabled={loadingAnswer}>
                {loadingAnswer ? "Generando respuesta…" : "Enviar pregunta"}
              </button>
            </form>

            {answer && (
              <div className="answer-card">
                <h3 className="answer-card__title">Respuesta</h3>
                <p className="answer-card__text">{answer}</p>
              </div>
            )}
          </section>
        </div>

        <section className="panel panel--wide" aria-labelledby="chunks-heading">
          <div className="panel__head">
            <h2 id="chunks-heading" className="panel__title">
              Contexto recuperado
            </h2>
            <p className="panel__hint">
              Fragmentos usados como contexto en la última respuesta (similitud FAISS).
            </p>
          </div>
          {!chunks.length ? (
            <p className="muted">Aparecerán aquí tras hacer una pregunta.</p>
          ) : (
            <ul className="chunk-list">
              {chunks.map((chunk, idx) => (
                <li key={idx} className="chunk-card">
                  <div className="chunk-card__top">
                    <span className="chunk-card__idx">Fragmento {idx + 1}</span>
                    <span className="chunk-card__score">
                      Distancia {Number(chunk.score).toFixed(4)}
                    </span>
                  </div>
                  <p className="chunk-card__text">{chunk.content}</p>
                </li>
              ))}
            </ul>
          )}
        </section>
      </main>

      {error ? (
        <div className="toast toast--error" role="alert">
          {error}
        </div>
      ) : null}
    </div>
  );
}
