import { BrowserRouter, Routes, Route } from "react-router-dom";

import Home from "./pages/Home";
import About from "./pages/About";
import Contact from "./pages/Contact";
import Auth from "./pages/Auth";
import Dashboard from "./pages/Dashboard";
import Claims from "./pages/Claims";
import ClaimForm from "./pages/ClaimForm";
import ClaimDetails from "./pages/ClaimDetails";
import OfficerApp from "./officer/App";

function App() {
  return (
    <BrowserRouter>

      <Routes>

        <Route path="/" element={<Home />} />

        <Route path="/about" element={<About />} />

        <Route path="/contact" element={<Contact />} />

        <Route path="/auth" element={<Auth />} />

        <Route path="/dashboard" element={<Dashboard />} />

        <Route path="/claims" element={<Claims />} />

        <Route path="/claims/new" element={<ClaimForm />} />

        <Route path="/claims/:claimId" element={<ClaimDetails />} />
        <Route path="/officer" element={<OfficerApp />} />

      </Routes>

    </BrowserRouter>
  );
}

export default App;