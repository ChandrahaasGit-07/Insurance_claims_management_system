import { useNavigate } from "react-router-dom";
import "./Contact.css";

function Contact() {
  const navigate = useNavigate();

  const handleSubmit = (event) => {
    event.preventDefault();

    alert(
      "Thank you for contacting ClaimFlow. Our support team will get back to you."
    );
  };

  return (
    <div className="contact-page">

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

          <button onClick={() => navigate("/about")}>
            ABOUT US
          </button>

          <button className="current-page">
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


      {/* CONTACT HERO */}

      <section className="contact-hero">

        <div>

          <p>GET IN TOUCH</p>

          <h1>
            We're here
            <span> to help you.</span>
          </h1>

          <p className="contact-description">
            Have questions about your claim?
            Need support? Our team is here to help
            make your ClaimFlow experience easier.
          </p>

        </div>

        <div className="contact-art">

          <div className="stethoscope">
            ♡
          </div>

          <span>
            Care.
            <br />
            Support.
            <br />
            Together.
          </span>

        </div>

      </section>


      {/* CONTACT CARDS */}

      <section className="contact-cards">

        <div className="contact-card">
          <div>☎</div>
          <h3>Call Us</h3>
          <p>+91 98765 43210</p>
          <span>Mon – Fri, 9 AM – 6 PM</span>
        </div>

        <div className="contact-card">
          <div>✉</div>
          <h3>Email Us</h3>
          <p>support@claimflow.com</p>
          <span>We respond within 24 hours</span>
        </div>

        <div className="contact-card">
          <div>⌖</div>
          <h3>Visit Us</h3>
          <p>Hyderabad, India</p>
          <span>For in-person support</span>
        </div>

      </section>


      {/* FORM */}

      <section className="contact-main">

        <div className="contact-message">

          <p>NEED ASSISTANCE?</p>

          <h2>
            Send us a
            <span> message.</span>
          </h2>

          <p>
            Whether you have a question about a claim,
            need help navigating the platform, or simply
            want to learn more, we're happy to help.
          </p>

          <div className="support-points">
            <span>✓ Claim assistance</span>
            <span>✓ Technical support</span>
            <span>✓ General enquiries</span>
          </div>

        </div>


        <form
          className="contact-form"
          onSubmit={handleSubmit}
        >

          <label>Your Name</label>

          <input
            type="text"
            placeholder="Enter your name"
            required
          />

          <label>Your Email</label>

          <input
            type="email"
            placeholder="Enter your email"
            required
          />

          <label>Subject</label>

          <input
            type="text"
            placeholder="What can we help with?"
            required
          />

          <label>Your Message</label>

          <textarea
            placeholder="Write your message..."
            rows="5"
            required
          />

          <button type="submit">
            Send Message →
          </button>

        </form>

      </section>


      {/* FAQ */}

      <section className="faq-section">

        <p>QUICK HELP</p>

        <h2>
          Frequently Asked
          <span> Questions.</span>
        </h2>

        <div className="faq-grid">

          <div>
            <h3>How do I submit a claim?</h3>
            <p>
              Login to your ClaimFlow account and
              select Create Claim from your dashboard.
            </p>
          </div>

          <div>
            <h3>How can I track my claim?</h3>
            <p>
              Your dashboard will provide updates
              about the current status of your claim.
            </p>
          </div>

          <div>
            <h3>How do I contact support?</h3>
            <p>
              Use the contact form above or reach
              out through our support channels.
            </p>
          </div>

        </div>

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

export default Contact;