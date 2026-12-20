import { useState } from "react";
import { useNavigate } from "react-router-dom";
import "./Auth.css";
const API_BASE_URL = "http://127.0.0.1:8000/api/v1";
function Auth() {
  const navigate = useNavigate();

  const [isLogin, setIsLogin] = useState(true);

  const [loginData, setLoginData] = useState({
    email: "",
    password: "",
  });

  const [registerData, setRegisterData] = useState({
    full_name: "",
    email: "",
    password: "",
    phone: "",
    role: "CLAIMANT",
  });

  const handleLoginChange = (event) => {
    setLoginData({
      ...loginData,
      [event.target.name]: event.target.value,
    });
  };

  const handleRegisterChange = (event) => {
    setRegisterData({
      ...registerData,
      [event.target.name]: event.target.value,
    });
  };

const handleLogin = async (event) => {
  event.preventDefault();

  try {
    const response = await fetch(
      `${API_BASE_URL}/auth/login`,
      {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify(loginData),
      }
    );

    const data = await response.json();

    if (!response.ok) {
      alert(data.detail || "Login failed");
      return;
    }

    console.log("Login response:", data);

    localStorage.setItem("access_token", data.access_token);

    localStorage.setItem(
      "user",
      JSON.stringify(data.user)
    );

    alert("Login successful!");

    navigate(data.user?.role === "CLAIMS_OFFICER" ? "/officer" : data.user?.role === "CLAIM_MANAGER" ? "/manager" : "/dashboard");

  } catch (error) {
    console.error("Login error:", error);
    alert("Unable to connect to the server.");
  }
};

  const handleRegister = async (event) => {
  event.preventDefault();

  try {
    const response = await fetch(
      `${API_BASE_URL}/auth/register`,
      {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify(registerData),
      }
    );

    const data = await response.json();

    if (!response.ok) {
      alert(data.detail || "Registration failed");
      return;
    }

    alert("Registration successful! You can now login.");

    setRegisterData({
      full_name: "",
      email: "",
      password: "",
      phone: "",
      role: "CLAIMANT",
    });

    setIsLogin(true);

  } catch (error) {
    console.error("Registration error:", error);
    alert("Unable to connect to the server.");
  }
};

  return (
    <div className="auth-page">

      <div className="auth-container">

        <div className="auth-left">
          <h1>ClaimFlow</h1>

          <h2>
            Healthcare Claims,
            <br />
            made simpler.
          </h2>

          <p>
            Securely submit, manage and track your
            health insurance claims in one place.
          </p>

          <button
            className="back-home-button"
            onClick={() => navigate("/")}
          >
            ← Back to Home
          </button>
        </div>

        <div className="auth-right">

          <div className="auth-form-container">

            <div className="auth-tabs">

              <button
                className={isLogin ? "active-tab" : ""}
                onClick={() => setIsLogin(true)}
              >
                LOGIN
              </button>

              <button
                className={!isLogin ? "active-tab" : ""}
                onClick={() => setIsLogin(false)}
              >
                REGISTER
              </button>

            </div>

            {isLogin ? (

              <form onSubmit={handleLogin}>

                <h2>Welcome Back</h2>

                <p className="form-subtitle">
                  Login to manage your claims
                </p>

                <label>Email</label>

                <input
                  type="email"
                  name="email"
                  placeholder="Enter your email"
                  value={loginData.email}
                  onChange={handleLoginChange}
                  required
                />

                <label>Password</label>

                <input
                  type="password"
                  name="password"
                  placeholder="Enter your password"
                  value={loginData.password}
                  onChange={handleLoginChange}
                  required
                />

                <button
                  type="submit"
                  className="auth-submit"
                >
                  LOGIN
                </button>

                <p className="switch-text">
                  Don't have an account?{" "}
                  <span onClick={() => setIsLogin(false)}>
                    Register
                  </span>
                </p>

              </form>

            ) : (

              <form onSubmit={handleRegister}>

                <h2>Create Account</h2>

                <p className="form-subtitle">
                  Register to access ClaimFlow
                </p>

                <label>Full Name</label>

                <input
                  type="text"
                  name="full_name"
                  placeholder="Enter your full name"
                  value={registerData.full_name}
                  onChange={handleRegisterChange}
                  required
                />

                <label>Email</label>

                <input
                  type="email"
                  name="email"
                  placeholder="Enter your email"
                  value={registerData.email}
                  onChange={handleRegisterChange}
                  required
                />

                <label>Password</label>

                <input
                  type="password"
                  name="password"
                  placeholder="Minimum 8 characters"
                  value={registerData.password}
                  onChange={handleRegisterChange}
                  required
                />

                <label>Phone</label>

                <input
                  type="tel"
                  name="phone"
                  placeholder="Enter your phone number"
                  value={registerData.phone}
                  onChange={handleRegisterChange}
                />

                <label>Register as</label>

                <select
                  name="role"
                  value={registerData.role}
                  onChange={handleRegisterChange}
                  className="auth-role-select"
                >
                  <option value="CLAIMANT">Claimant</option>
                  <option value="CLAIMS_OFFICER">Claims Officer</option>
                  <option value="CLAIM_MANAGER">Claim Manager</option>
                </select>

                <button
                  type="submit"
                  className="auth-submit"
                >
                  REGISTER
                </button>

                <p className="switch-text">
                  Already have an account?{" "}
                  <span onClick={() => setIsLogin(true)}>
                    Login
                  </span>
                </p>

              </form>

            )}

          </div>

        </div>

      </div>

    </div>
  );
}

export default Auth;