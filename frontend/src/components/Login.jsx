import React, { useState } from "react";
import { api } from "../api";
import { LogIn, UserPlus, AlertCircle, Loader } from "lucide-react";

export default function Login({ onLoginSuccess }) {
  const [isRegister, setIsRegister] = useState(false);
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    setSuccess("");
    setLoading(true);

    if (isRegister) {
      if (password !== confirmPassword) {
        setError("Passwords do not match.");
        setLoading(false);
        return;
      }
      try {
        await api.register(username, password);
        setSuccess("Account created successfully! Please log in.");
        setIsRegister(false);
        setPassword("");
        setConfirmPassword("");
      } catch (err) {
        setError(err.message || "Registration failed. Try a different username.");
      } finally {
        setLoading(false);
      }
    } else {
      try {
        await api.login(username, password);
        onLoginSuccess();
      } catch (err) {
        setError(err.message || "Invalid username or password.");
      } finally {
        setLoading(false);
      }
    }
  };

  return (
    <div style={styles.container}>
      <div style={styles.backgroundGlow} />
      
      <div className="glass-card animate-fade-in" style={styles.card}>
        <div style={styles.logoContainer}>
          <div style={styles.logoGlow} />
          <h1 style={styles.logoText}>QuickTrade</h1>
          <p style={styles.subtitle}>Microservices Simulation Sandbox</p>
        </div>

        {/* Tab Toggle */}
        <div style={styles.tabContainer}>
          <button
            style={{
              ...styles.tabButton,
              borderBottomColor: !isRegister ? "var(--color-brand)" : "transparent",
              color: !isRegister ? "var(--text-primary)" : "var(--text-secondary)",
            }}
            onClick={() => {
              setIsRegister(false);
              setError("");
              setSuccess("");
            }}
          >
            <LogIn size={16} /> Sign In
          </button>
          <button
            style={{
              ...styles.tabButton,
              borderBottomColor: isRegister ? "var(--color-brand)" : "transparent",
              color: isRegister ? "var(--text-primary)" : "var(--text-secondary)",
            }}
            onClick={() => {
              setIsRegister(true);
              setError("");
              setSuccess("");
            }}
          >
            <UserPlus size={16} /> Register
          </button>
        </div>

        {/* Message banners */}
        {error && (
          <div style={styles.errorBanner}>
            <AlertCircle size={16} />
            <span>{error}</span>
          </div>
        )}
        {success && (
          <div style={styles.successBanner}>
            <span>{success}</span>
          </div>
        )}

        <form onSubmit={handleSubmit} style={styles.form}>
          <div style={styles.inputGroup}>
            <label style={styles.label}>Username</label>
            <input
              type="text"
              className="form-input"
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              placeholder="Enter your username"
              required
              disabled={loading}
            />
          </div>

          <div style={styles.inputGroup}>
            <label style={styles.label}>Password</label>
            <input
              type="password"
              className="form-input"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="Enter your password"
              required
              disabled={loading}
            />
          </div>

          {isRegister && (
            <div style={styles.inputGroup}>
              <label style={styles.label}>Confirm Password</label>
              <input
                type="password"
                className="form-input"
                value={confirmPassword}
                onChange={(e) => setConfirmPassword(e.target.value)}
                placeholder="Retype password"
                required={isRegister}
                disabled={loading}
              />
            </div>
          )}

          <button
            type="submit"
            className="btn btn-primary"
            style={styles.submitBtn}
            disabled={loading || !username || !password}
          >
            {loading ? (
              <Loader size={18} className="animate-spin" style={{ animation: "spin 1s linear infinite" }} />
            ) : isRegister ? (
              "Create Account"
            ) : (
              "Sign In"
            )}
          </button>
        </form>
      </div>
    </div>
  );
}

// Inline styles for high-fidelity aesthetics
const styles = {
  container: {
    display: "flex",
    alignItems: "center",
    justifyContent: "center",
    minHeight: "100vh",
    position: "relative",
    overflow: "hidden",
  },
  backgroundGlow: {
    position: "absolute",
    width: "400px",
    height: "400px",
    borderRadius: "50%",
    background: "radial-gradient(circle, rgba(59,130,246,0.12) 0%, rgba(0,0,0,0) 70%)",
    top: "30%",
    left: "50%",
    transform: "translate(-50%, -50%)",
    zIndex: 0,
  },
  card: {
    width: "100%",
    maxWidth: "420px",
    zIndex: 1,
    padding: "2.5rem 2rem",
  },
  logoContainer: {
    textAlign: "center",
    marginBottom: "2rem",
    position: "relative",
  },
  logoGlow: {
    position: "absolute",
    top: "-10px",
    left: "50%",
    transform: "translateX(-50%)",
    width: "80px",
    height: "20px",
    background: "rgba(59, 130, 246, 0.4)",
    filter: "blur(20px)",
    borderRadius: "10px",
  },
  logoText: {
    fontFamily: "var(--font-display)",
    fontSize: "2.2rem",
    fontWeight: 800,
    letterSpacing: "-0.03em",
    background: "linear-gradient(to right, #60a5fa, #3b82f6)",
    WebkitBackgroundClip: "text",
    WebkitTextFillColor: "transparent",
  },
  subtitle: {
    fontSize: "0.8rem",
    color: "var(--text-muted)",
    marginTop: "0.25rem",
    letterSpacing: "0.05em",
    textTransform: "uppercase",
  },
  tabContainer: {
    display: "flex",
    borderBottom: "1px solid var(--border-light)",
    marginBottom: "1.5rem",
  },
  tabButton: {
    flex: 1,
    padding: "0.75rem 0",
    background: "none",
    border: "none",
    borderBottom: "2px solid transparent",
    cursor: "pointer",
    fontSize: "0.95rem",
    fontWeight: 500,
    display: "flex",
    alignItems: "center",
    justifyContent: "center",
    gap: "0.5rem",
    transition: "all 0.2s ease",
  },
  form: {
    display: "flex",
    flexDirection: "column",
    gap: "1.25rem",
  },
  inputGroup: {
    display: "flex",
    flexDirection: "column",
    gap: "0.35rem",
  },
  label: {
    fontSize: "0.85rem",
    color: "var(--text-secondary)",
    fontWeight: 500,
  },
  submitBtn: {
    width: "100%",
    marginTop: "0.5rem",
  },
  errorBanner: {
    backgroundColor: "rgba(244, 63, 94, 0.1)",
    border: "1px solid rgba(244, 63, 94, 0.2)",
    color: "var(--color-danger)",
    padding: "0.75rem",
    borderRadius: "8px",
    fontSize: "0.85rem",
    display: "flex",
    alignItems: "center",
    gap: "0.5rem",
    marginBottom: "1.25rem",
    lineHeight: "1.3",
  },
  successBanner: {
    backgroundColor: "rgba(16, 185, 129, 0.1)",
    border: "1px solid rgba(16, 185, 129, 0.2)",
    color: "var(--color-success)",
    padding: "0.75rem",
    borderRadius: "8px",
    fontSize: "0.85rem",
    textAlign: "center",
    marginBottom: "1.25rem",
  },
};
