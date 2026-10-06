// frontend\src\pages\RegistroPage.tsx

import { useState } from "react";
import type { SyntheticEvent } from "react";

type RegistroPageProps = {
  message: string;
  onSubmit: (data: {
    email: string;
    password: string;
    nombres: string;
    apellido: string;
    cliente_nombre: string;
    cliente_descripcion: string;
  }) => Promise<void>;
  onVolverLogin: () => void;
};

export function RegistroPage({
  message,
  onSubmit,
  onVolverLogin,
}: RegistroPageProps) {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [nombres, setNombres] = useState("");
  const [apellido, setApellido] = useState("");
  const [clienteNombre, setClienteNombre] = useState("");
  const [clienteDescripcion, setClienteDescripcion] =
    useState("");

  async function handleSubmit(
    event: SyntheticEvent<HTMLFormElement>
  ) {
    event.preventDefault();

    await onSubmit({
      email,
      password,
      nombres,
      apellido,
      cliente_nombre: clienteNombre,
      cliente_descripcion: clienteDescripcion,
    });
  }

  return (
    <main
      style={{
        maxWidth: "480px",
        margin: "60px auto",
        fontFamily: "Arial, sans-serif",
      }}
    >
      <h1>DATOS CONSULTORA</h1>
      <h2>Crear cuenta</h2>

      <p>
        Creá tu cuenta y el espacio de trabajo de tu
        organización.
      </p>

      <form onSubmit={handleSubmit}>
        <h3>Tus datos</h3>

        <label>
          Nombre *
          <br />
          <input
            type="text"
            value={nombres}
            onChange={(event) =>
              setNombres(event.target.value)
            }
            required
          />
        </label>

        <br />
        <br />

        <label>
          Apellido
          <br />
          <input
            type="text"
            value={apellido}
            onChange={(event) =>
              setApellido(event.target.value)
            }
          />
        </label>

        <br />
        <br />

        <label>
          Email *
          <br />
          <input
            type="email"
            value={email}
            onChange={(event) =>
              setEmail(event.target.value)
            }
            required
          />
        </label>

        <br />
        <br />

        <label>
          Contraseña *
          <br />
          <input
            type="password"
            value={password}
            onChange={(event) =>
              setPassword(event.target.value)
            }
            minLength={8}
            required
          />
        </label>

        <p>
          La contraseña debe tener al menos 8 caracteres.
        </p>

        <hr />

        <h3>Organización</h3>

        <label>
          Nombre / Razón social *
          <br />
          <input
            type="text"
            value={clienteNombre}
            onChange={(event) =>
              setClienteNombre(event.target.value)
            }
            minLength={2}
            required
          />
        </label>

        <br />
        <br />

        <label>
          Descripción
          <br />
          <textarea
            value={clienteDescripcion}
            onChange={(event) =>
              setClienteDescripcion(event.target.value)
            }
            rows={3}
          />
        </label>

        <br />
        <br />

        <button type="submit">
          Crear cuenta
        </button>
      </form>

      {message && <p>{message}</p>}

      <hr />

      <p>¿Ya tenés una cuenta?</p>

      <button
        type="button"
        onClick={onVolverLogin}
      >
        Volver a iniciar sesión
      </button>
    </main>
  );
}