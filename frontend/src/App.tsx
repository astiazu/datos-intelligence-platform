import { useEffect, useState } from "react";

function App() {
  const [backendStatus, setBackendStatus] = useState("Comprobando...");

  useEffect(() => {
    fetch("http://127.0.0.1:8000/health")
      .then((response) => {
        if (!response.ok) {
          throw new Error("Error al conectar con el backend");
        }
        return response.json();
      })
      .then((data) => {
        if (data.status === "healthy") {
          setBackendStatus("🟢 Conectado");
        } else {
          setBackendStatus("🟡 Estado desconocido");
        }
      })
      .catch(() => {
        setBackendStatus("🔴 Sin conexión");
      });
  }, []);

  return (
    <main style={{ padding: "40px", fontFamily: "Arial, sans-serif" }}>
      <h1>DATOS CONSULTORA</h1>

      <h2>Intelligence Platform</h2>

      <p>
        Plataforma de investigación, escucha y análisis para transformar datos
        en decisiones.
      </p>

      <hr />

      <p>
        <strong>Backend:</strong> {backendStatus}
      </p>
    </main>
  );
}

export default App;