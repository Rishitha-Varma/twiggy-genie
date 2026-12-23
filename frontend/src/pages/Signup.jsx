import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { UtensilsCrossed } from "lucide-react";

import { useAuth } from "../context/AuthContext";
import { getErrorMessage } from "../services/api";

import "../styles/Auth.css";

const cities = [
  "Bengaluru",
  "Mumbai",
  "Delhi",
  "Hyderabad",
  "Pune",
  "Chennai"
];

const allergens = [
  "dairy",
  "egg",
  "gluten",
  "peanut",
  "shellfish",
  "soy",
  "tree_nut"
];

function Signup() {

  const navigate = useNavigate();
  const { signup } = useAuth();

  const [form, setForm] = useState({
    name: "",
    email: "",
    password: "",
    city: "Bengaluru",
    address: "",
    diet: "veg",
    allergens: [],
    budget: 500
  });

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const handleChange = (e) => {
    const { name, value } = e.target;

    setForm({
      ...form,
      [name]: name === "budget"
        ? Number(value)
        : value
    });
  };

  const toggleAllergen = (allergen) => {
    setForm((previous) => ({
      ...previous,

      allergens: previous.allergens.includes(allergen)
        ? previous.allergens.filter(
            (item) => item !== allergen
          )
        : [...previous.allergens, allergen]
    }));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();

    setLoading(true);
    setError("");

    try {
      await signup(form);
      navigate("/genie");
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="auth-container">

      <div className="auth-card signup-card">

        <div className="auth-logo">
          <UtensilsCrossed size={36} />
        </div>

        <h1>Twiggy Genie</h1>
        <h2>Create Account</h2>

        <p className="auth-subtitle">
          Personalize your food ordering experience
        </p>

        {error && (
          <div className="auth-error">{error}</div>
        )}

        <form onSubmit={handleSubmit}>

          <label>Full Name</label>

          <input
            name="name"
            value={form.name}
            onChange={handleChange}
            placeholder="Enter your name"
            required
          />

          <label>Email Address</label>

          <input
            type="email"
            name="email"
            value={form.email}
            onChange={handleChange}
            placeholder="Enter your email"
            required
          />

          <label>Password</label>

          <input
            type="password"
            name="password"
            value={form.password}
            onChange={handleChange}
            placeholder="Minimum 6 characters"
            minLength={6}
            required
          />

          <label>City</label>

          <select
            name="city"
            value={form.city}
            onChange={handleChange}
          >
            {cities.map((city) => (
              <option key={city} value={city}>
                {city}
              </option>
            ))}
          </select>

          <label>Delivery Address</label>

          <textarea
            name="address"
            value={form.address}
            onChange={handleChange}
            placeholder="Enter your delivery address"
            rows={3}
            required
          />

          <label>Dietary Preference</label>

          <select
            name="diet"
            value={form.diet}
            onChange={handleChange}
          >
            <option value="veg">Vegetarian</option>
            <option value="nonveg">Non-Vegetarian</option>
            <option value="jain">Jain</option>
            <option value="eggetarian">Eggetarian</option>
          </select>

          <label>Food Allergies</label>

          <div className="allergen-grid">

            {allergens.map((allergen) => (
              <label
                className="allergen-option"
                key={allergen}
              >
                <input
                  type="checkbox"
                  checked={
                    form.allergens.includes(allergen)
                  }
                  onChange={() =>
                    toggleAllergen(allergen)
                  }
                />

                {allergen.replace("_", " ")}
              </label>
            ))}

          </div>

          <label>Default Budget (₹)</label>

          <input
            type="number"
            name="budget"
            min="1"
            value={form.budget}
            onChange={handleChange}
            required
          />

          <button
            type="submit"
            className="auth-button"
            disabled={loading}
          >
            {loading
              ? "Creating Account..."
              : "Create Account"}
          </button>

        </form>

        <p className="auth-link">
          Already have an account?{" "}
          <Link to="/login">Login</Link>
        </p>

      </div>

    </div>
  );
}

export default Signup;