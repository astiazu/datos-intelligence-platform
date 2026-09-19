import { useState } from "react";
import type { SyntheticEvent } from "react";
import "./styles/app.css";

import type {
  MeResponse,
  Membresia,
  Cliente,
} from "./types";

import { login, obtenerUsuario } from "./api/auth";
import { obtenerMembresias } from "./api/membresias";
import { obtenerCliente } from "./api/clientes";
import { LoginPage } from "./pages/LoginPage";
import { AppLayout } from "./layouts/AppLayout";

function App() {
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [message, setMessage] = useState("");

  const [user, setUser] = useState<MeResponse | null>(null);
  const [memberships, setMemberships] = useState<Membresia[]>([]);
  const [cliente, setCliente] = useState<Cliente | null>(null);

  const [enPanel, setEnPanel] = useState(false);

  async function handleLogin(
    event: SyntheticEvent<HTMLFormElement>
  ) {
    event.preventDefault();

    setMessage("Ingresando...");

    try {
      const loginData = await login(username, password);

      localStorage.setItem(
        "access_token",
        loginData.access_token
      );

      const meData = await obtenerUsuario(
        loginData.access_token
      );

      setUser(meData);

      if (meData.tipo === "USUARIO") {
        const membershipsData = await obtenerMembresias(
          loginData.access_token
        );

        setMemberships(membershipsData);

        if (membershipsData.length > 0) {
          const primeraMembresia = membershipsData[0];

          const clienteData = await obtenerCliente(
            primeraMembresia.cliente_id,
            loginData.access_token
          );

          setCliente(clienteData);
        }
      }

      setMessage("");
    } catch {
      setMessage("No se pudo conectar con el backend");
    }
  }

  // ------------------------------------------------
  // PANEL PRINCIPAL
  // ------------------------------------------------

  if (user && enPanel) {
    return (
      <AppLayout
        user={user}
        memberships={memberships}
        cliente={cliente}
      />
    );
  }

  // ------------------------------------------------
  // USUARIO AUTENTICADO
  // ------------------------------------------------

  if (user) {
    return (
      <main
        style={{
          maxWidth: "600px",
          margin: "80px auto",
          fontFamily: "Arial, sans-serif",
        }}
      >
        <h1>DATOS CONSULTORA</h1>
        <h2>Intelligence Platform</h2>

        <hr />

        <h3>Usuario autenticado ✅</h3>

        <p>
          <strong>Email:</strong> {user.email}
        </p>

        <p>
          <strong>Tipo:</strong> {user.tipo}
        </p>

        <p>
          <strong>Activo:</strong>{" "}
          {user.activo ? "Sí" : "No"}
        </p>

        {user.tipo === "USUARIO" && (
          <>
            <hr />

            <h3>Entorno de trabajo</h3>

            {memberships.length === 0 ? (
              <p>El usuario no tiene membresías activas.</p>
            ) : cliente ? (
              <>
                <p>
                  <strong>Cliente activo:</strong>{" "}
                  {cliente.nombre}
                </p>

                <p>
                  <strong>Rol:</strong>{" "}
                  {memberships[0].rol}
                </p>

                {cliente.descripcion && (
                  <p>
                    <strong>Descripción:</strong>{" "}
                    {cliente.descripcion}
                  </p>
                )}
              </>
            ) : (
              <p>Cargando cliente...</p>
            )}
          </>
        )}

        {user.tipo === "ADMIN_PLATAFORMA" && (
          <>
            <hr />
            <h3>Entorno de plataforma</h3>
            <p>Acceso global de administración.</p>
          </>
        )}

        <button
          type="button"
          onClick={() => setEnPanel(true)}
          style={{
            padding: "10px 18px",
            marginTop: "10px",
          }}
        >
          Entrar al panel
        </button>
      </main>
    );
  }

  // ------------------------------------------------
  // LOGIN
  // ------------------------------------------------

  return (
    <LoginPage
      username={username}
      password={password}
      message={message}
      onUsernameChange={setUsername}
      onPasswordChange={setPassword}
      onSubmit={handleLogin}
    />
  );
}

export default App;