import type { SyntheticEvent } from "react";

type LoginPageProps = {
  username: string;
  password: string;
  message: string;
  onUsernameChange: (value: string) => void;
  onPasswordChange: (value: string) => void;
  onSubmit: (event: SyntheticEvent<HTMLFormElement>) => void;
};

export function LoginPage({
  username,
  password,
  message,
  onUsernameChange,
  onPasswordChange,
  onSubmit,
}: LoginPageProps) {
  return (
    <main
      style={{
        maxWidth: "420px",
        margin: "80px auto",
        fontFamily: "Arial, sans-serif",
      }}
    >
      <h1>DATOS CONSULTORA</h1>
      <h2>Intelligence Platform</h2>

      <form onSubmit={onSubmit}>
        <div style={{ marginBottom: "16px" }}>
          <label>
            Usuario
            <br />
            <input
              type="email"
              value={username}
              onChange={(event) =>
                onUsernameChange(event.target.value)
              }
              style={{
                width: "100%",
                padding: "10px",
                marginTop: "6px",
              }}
              required
            />
          </label>
        </div>

        <div style={{ marginBottom: "16px" }}>
          <label>
            Contraseña
            <br />
            <input
              type="password"
              value={password}
              onChange={(event) =>
                onPasswordChange(event.target.value)
              }
              style={{
                width: "100%",
                padding: "10px",
                marginTop: "6px",
              }}
              required
            />
          </label>
        </div>

        <button
          type="submit"
          style={{
            padding: "10px 18px",
          }}
        >
          Ingresar
        </button>
      </form>

      <p>{message}</p>
    </main>
  );
}