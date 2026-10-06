// frontend\src\App.tsx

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
import { registrar } from "./api/registro";

import { LoginPage } from "./pages/LoginPage";
import { RegistroPage } from "./pages/RegistroPage";
import { AppLayout } from "./layouts/AppLayout";


function App() {
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [message, setMessage] = useState("");

  const [user, setUser] =
    useState<MeResponse | null>(null);

  const [memberships, setMemberships] =
    useState<Membresia[]>([]);

  const [cliente, setCliente] =
    useState<Cliente | null>(null);

  const [enPanel, setEnPanel] = useState(false);

  const [modoAcceso, setModoAcceso] =
    useState<"login" | "registro">("login");


  // ------------------------------------------------
  // CARGAR ENTORNO AUTENTICADO
  // ------------------------------------------------

  async function cargarEntorno(
    token: string
  ) {
    const meData = await obtenerUsuario(token);

    setUser(meData);

    if (meData.tipo === "USUARIO") {
      const membershipsData =
        await obtenerMembresias(token);

      setMemberships(membershipsData);

      if (membershipsData.length > 0) {
        const primeraMembresia =
          membershipsData[0];

        const clienteData =
          await obtenerCliente(
            primeraMembresia.cliente_id,
            token
          );

        setCliente(clienteData);
      } else {
        setCliente(null);
      }
    }
  }


  // ------------------------------------------------
  // LOGIN
  // ------------------------------------------------

  async function handleLogin(
    event: SyntheticEvent<HTMLFormElement>
  ) {
    event.preventDefault();

    setMessage("Ingresando...");

    try {
      const loginData = await login(
        username,
        password
      );

      localStorage.setItem(
        "access_token",
        loginData.access_token
      );

      await cargarEntorno(
        loginData.access_token
      );

      setMessage("");

    } catch (error) {
      localStorage.removeItem("access_token");

      setMessage(
        error instanceof Error
          ? error.message
          : "No se pudo conectar con el backend"
      );
    }
  }


  // ------------------------------------------------
  // REGISTRO
  // ------------------------------------------------

  async function handleRegistro(data: {
    email: string;
    password: string;
    nombres: string;
    apellido: string;
    cliente_nombre: string;
    cliente_descripcion: string;
  }) {
    setMessage("Creando cuenta...");

    try {
      const registroData = await registrar({
        email: data.email,
        password: data.password,
        nombres: data.nombres,

        apellido:
          data.apellido.trim() || null,

        cliente_nombre:
          data.cliente_nombre,

        cliente_descripcion:
          data.cliente_descripcion.trim() || null,
      });

      localStorage.setItem(
        "access_token",
        registroData.access_token
      );

      /*
       * No necesitamos volver a consultar el backend
       * para obtener estos tres datos:
       * /auth/registro ya los devuelve.
       */

      setUser(registroData.usuario);

      setMemberships([
        registroData.membresia,
      ]);

      setCliente(
        registroData.cliente
      );

      setMessage("");

    } catch (error) {
      localStorage.removeItem("access_token");

      setMessage(
        error instanceof Error
          ? error.message
          : "No se pudo completar el registro."
      );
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
          <strong>Email:</strong>{" "}
          {user.email}
        </p>

        <p>
          <strong>Tipo:</strong>{" "}
          {user.tipo}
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
              <p>
                El usuario no tiene membresías activas.
              </p>
            ) : cliente ? (
              <>
                <p>
                  <strong>
                    Cliente activo:
                  </strong>{" "}
                  {cliente.nombre}
                </p>

                <p>
                  <strong>Rol:</strong>{" "}
                  {memberships[0].rol}
                </p>

                {cliente.descripcion && (
                  <p>
                    <strong>
                      Descripción:
                    </strong>{" "}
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
            <p>
              Acceso global de administración.
            </p>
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
  // REGISTRO
  // ------------------------------------------------

  if (modoAcceso === "registro") {
    return (
      <RegistroPage
        message={message}
        onSubmit={handleRegistro}
        onVolverLogin={() => {
          setMessage("");
          setModoAcceso("login");
        }}
      />
    );
  }


  // ------------------------------------------------
  // LOGIN
  // ------------------------------------------------

  return (
    <>
      <LoginPage
        username={username}
        password={password}
        message={message}
        onUsernameChange={setUsername}
        onPasswordChange={setPassword}
        onSubmit={handleLogin}
      />

      <div
        style={{
          maxWidth: "420px",
          margin: "-60px auto 0",
          fontFamily: "Arial, sans-serif",
        }}
      >
        <p>¿Todavía no tenés una cuenta?</p>

        <button
          type="button"
          onClick={() => {
            setMessage("");
            setModoAcceso("registro");
          }}
        >
          Crear cuenta
        </button>
      </div>
    </>
  );
}

export default App;