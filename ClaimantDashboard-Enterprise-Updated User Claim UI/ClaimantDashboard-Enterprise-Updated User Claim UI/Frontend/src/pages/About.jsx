import { useNavigate } from "react-router-dom";
import "./About.css";

function About() {
  const navigate = useNavigate();

  return (
    <div className="about-page">

      {/* NAVBAR */}

      <nav className="inner-nav">

        <div className="brand">
          <div className="brand-icon">♡</div>

          <div>
            <h2>ClaimFlow</h2>
            <p>Health Insurance Claim Management</p>
          </div>
        </div>

        <div className="nav-links">

          <button onClick={() => navigate("/")}>
            HOME
          </button>

          <button className="current-page">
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

        </div>

      </nav>


      {/* HERO */}

      <section className="about-hero">

        <div>

          <p className="about-label">
            ABOUT CLAIMFLOW
          </p>

          <h1>
            Building a healthier
            <span> tomorrow.</span>
          </h1>

          <p>
            ClaimFlow is designed to make health insurance
            claim management simpler, clearer and more
            accessible for everyone.
          </p>

          <button onClick={() => navigate("/auth")}>
            Get Started →
          </button>

        </div>

        <div className="about-hero-art">

          <div className="about-heart">
            ♥
          </div>

          <div className="about-circle-text">
            Care
            <br />
            Trust
            <br />
            Support
          </div>

        </div>

      </section>


      {/* MISSION */}

      <section className="values-section">

        <div className="value-card">
          <div>🎯</div>
          <h3>Our Mission</h3>
          <p>
            Make the health insurance claim journey
            easier to understand and manage.
          </p>
        </div>

        <div className="value-card">
          <div>🌱</div>
          <h3>Our Vision</h3>
          <p>
            Create a transparent and user-friendly
            digital claims experience.
          </p>
        </div>

        <div className="value-card">
          <div>💙</div>
          <h3>Our Values</h3>
          <p>
            Trust, transparency, simplicity and
            people-first service.
          </p>
        </div>

        <div className="value-card">
          <div>✨</div>
          <h3>Our Impact</h3>
          <p>
            Helping users spend less time navigating
            claims and more time focusing on health.
          </p>
        </div>

      </section>


      {/* WHY CLAIMFLOW */}

      <section className="why-section">

        <div className="why-visual">

          <div className="shield">
            🛡
          </div>

          <div className="orbit orbit-one"></div>
          <div className="orbit orbit-two"></div>

        </div>

        <div className="why-content">

          <p>WHY CLAIMFLOW?</p>

          <h2>
            Technology with a
            <span> human touch.</span>
          </h2>

          <p className="why-description">
            Health insurance can feel complicated.
            ClaimFlow brings the important information,
            claim updates and actions together in one
            simple experience.
          </p>

          <div className="check-list">

            <span>✓ Easy claim submission</span>
            <span>✓ Transparent claim tracking</span>
            <span>✓ Secure user authentication</span>
            <span>✓ Clear communication</span>
            <span>✓ Simple user experience</span>

          </div>

        </div>

      </section>


      {/* CTA */}

      <section className="about-cta">

        <h2>
          Better care starts with
          <span> better experiences.</span>
        </h2>

        <p>
          Let ClaimFlow simplify your claim journey.
        </p>

        <button onClick={() => navigate("/auth")}>
          Start Your Journey →
        </button>

      </section>


      <footer className="home-footer">

        <div className="footer-brand">
          <h3>♡ ClaimFlow</h3>
          <p>Health Insurance Claim Management</p>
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

export default About;