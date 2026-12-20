import { useNavigate } from "react-router-dom";
import "./Home.css";

function Home() {
  const navigate = useNavigate();

  return (
    <div className="home-page">

      {/* NAVBAR */}
      <nav className="home-nav">

        <div className="brand">
          <div className="brand-icon">♡</div>

          <div>
            <h2>ClaimFlow</h2>
            <p>Health Insurance Claim Management</p>
          </div>
        </div>

        <div className="nav-links">
          <button onClick={() => navigate("/about")}>
            ABOUT US
          </button>

          <button onClick={() => navigate("/contact")}>
            CONTACT US
          </button>

          <button
            className="nav-outline"
            onClick={() => navigate("/auth")}
          >
            LOGIN / REGISTER
          </button>

          <button
            className="nav-primary"
            onClick={() => navigate("/auth")}
          >
            CREATE CLAIM
          </button>
        </div>

      </nav>


      {/* HERO */}
      <section className="hero-section">

        <div className="hero-content">

          <p className="eyebrow">
            YOUR HEALTH. OUR PRIORITY.
          </p>

          <h1>
            Because a healthier
            <span> tomorrow matters.</span>
          </h1>

          <p className="hero-description">
            ClaimFlow makes health insurance simple, transparent
            and stress-free — so you can focus on what truly matters.
          </p>

          <div className="hero-buttons">

            <button
              className="primary-button"
              onClick={() => navigate("/auth")}
            >
              Get Started Today →
            </button>

            <button
              className="secondary-button"
              onClick={() => navigate("/about")}
            >
              Learn More
            </button>

          </div>

        </div>


        {/* HEALTHCARE VISUAL */}
        <div className="hero-visual">

          <div className="hero-circle"></div>

          <div className="health-illustration">

            <div className="family-card">

              <div className="family-icon">
                ♥
              </div>

              <h3>
                Your Health
              </h3>

              <p>
                Deserves better care.
              </p>

            </div>

            <div className="floating-card card-one">
              🛡
              <span>Trusted Support</span>
            </div>

            <div className="floating-card card-two">
              📄
              <span>Easy Claims</span>
            </div>

            <div className="floating-card card-three">
              ✓
              <span>Fast Updates</span>
            </div>

          </div>

        </div>

      </section>


      {/* BENEFITS */}
      <section className="benefits-section">

        <div className="benefit">
          <div className="benefit-icon">🛡</div>
          <h3>Secure & Reliable</h3>
          <p>
            Your information stays protected.
          </p>
        </div>

        <div className="benefit">
          <div className="benefit-icon">⚡</div>
          <h3>Quick Processing</h3>
          <p>
            Keep track of your claim journey.
          </p>
        </div>

        <div className="benefit">
          <div className="benefit-icon">👥</div>
          <h3>User Friendly</h3>
          <p>
            Simple and easy to navigate.
          </p>
        </div>

        <div className="benefit">
          <div className="benefit-icon">📋</div>
          <h3>Easy Claims</h3>
          <p>
            Submit and manage claims easily.
          </p>
        </div>

      </section>


      {/* HOW IT WORKS */}
      <section className="how-section">

        <div className="section-heading">
          <p>HOW IT WORKS</p>
          <h2>
            Healthcare claims,
            <span> made simple.</span>
          </h2>

          <span>
            From submission to resolution, ClaimFlow keeps you informed.
          </span>
        </div>


        <div className="steps">

          <div className="step">
            <div className="step-number">01</div>
            <div className="step-icon">👤</div>
            <h3>Register</h3>
            <p>
              Create your secure ClaimFlow account.
            </p>
          </div>

          <div className="step-line"></div>

          <div className="step">
            <div className="step-number">02</div>
            <div className="step-icon">📄</div>
            <h3>Submit Claim</h3>
            <p>
              Provide your claim details and documents.
            </p>
          </div>

          <div className="step-line"></div>

          <div className="step">
            <div className="step-number">03</div>
            <div className="step-icon">🔍</div>
            <h3>Track Status</h3>
            <p>
              Follow your claim throughout the process.
            </p>
          </div>

          <div className="step-line"></div>

          <div className="step">
            <div className="step-number">04</div>
            <div className="step-icon">✓</div>
            <h3>Resolution</h3>
            <p>
              Receive updates about your claim decision.
            </p>
          </div>

        </div>

      </section>


      {/* CTA */}
      <section className="home-cta">

        <div>
          <p>BECAUSE YOUR HEALTH MATTERS</p>

          <h2>
            Focus on getting better.
            <br />
            We'll handle the claims.
          </h2>

          <span>
            A simpler and more transparent way to manage
            your health insurance claims.
          </span>

          <button onClick={() => navigate("/auth")}>
            Join ClaimFlow →
          </button>
        </div>

        <div className="cta-visual">
          <div className="heart-large">♥</div>
          <p>Care today.</p>
          <strong>Brighter tomorrow.</strong>
        </div>

      </section>


      {/* FOOTER */}
      <footer className="home-footer">

        <div className="footer-brand">
          <h3>♡ ClaimFlow</h3>
          <p>Health Insurance Claim Management</p>
        </div>

        <div className="footer-links">
          <button onClick={() => navigate("/")}>
            Home
          </button>

          <button onClick={() => navigate("/about")}>
            About
          </button>

          <button onClick={() => navigate("/contact")}>
            Contact
          </button>
        </div>

        <div className="footer-tagline">
          Better Care.
          <br />
          Brighter Tomorrows.
        </div>

      </footer>

    </div>
  );
}

export default Home;