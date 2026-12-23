import { useState, useEffect } from "react";

import {
  UserRound,
  MapPin,
  Wallet,
  ShieldCheck,
  Save
} from "lucide-react";

import Navbar from "../components/Navbar";

import { useAuth } from "../context/AuthContext";

import {
  getProfile,
  updateProfile,
  getErrorMessage
} from "../services/api";

import "../styles/Profile.css";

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

function Profile() {

  const { updateUser } = useAuth();

  const [form, setForm] = useState({
    name: "",
    email: "",
    city: "",
    address: "",
    diet: "veg",
    allergens: [],
    budget: 500
  });

  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  useEffect(() => {

    let active = true;

    const loadProfile = async () => {

      try {

        const data = await getProfile();

        if (active) {
          setForm({
            name: data.name || "",
            email: data.email || "",
            city: data.city || "Bengaluru",
            address: data.address || "",
            diet: data.diet || "veg",
            allergens: data.allergens || [],
            budget: data.budget || 500
          });
        }

      } catch (err) {

        if (active) {
          setError(getErrorMessage(err));
        }

      } finally {

        if (active) {
          setLoading(false);
        }

      }
    };

    loadProfile();

    return () => {
      active = false;
    };

  }, []);

  const handleChange = (e) => {

    const { name, value } = e.target;

    setForm((previous) => ({
      ...previous,
      [name]: name === "budget"
        ? Number(value)
        : value
    }));

    setSuccess("");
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

    setSuccess("");
  };

  const handleSubmit = async (e) => {

    e.preventDefault();

    setSaving(true);
    setError("");
    setSuccess("");

    try {

      const data = await updateProfile({
        name: form.name,
        city: form.city,
        address: form.address,
        diet: form.diet,
        allergens: form.allergens,
        budget: form.budget
      });

      updateUser(data.user);

      setSuccess("Profile updated successfully!");

    } catch (err) {

      setError(getErrorMessage(err));

    } finally {

      setSaving(false);

    }
  };

  return (
    <>

      <Navbar />

      <div className="profile-container">

        <div className="profile-header">

          <div className="profile-avatar">
            <UserRound size={40} />
          </div>

          <h1>My Profile</h1>

          <p>
            Manage your personal details and food preferences.
          </p>

        </div>

        {loading ? (

          <div className="profile-loading">
            Loading profile...
          </div>

        ) : (

          <form
            className="profile-form"
            onSubmit={handleSubmit}
          >

            {error && (
              <div className="profile-error">
                {error}
              </div>
            )}

            {success && (
              <div className="profile-success">
                {success}
              </div>
            )}

            <section className="profile-section">

              <h2>
                <UserRound size={22} />
                Personal Information
              </h2>

              <label>Full Name</label>

              <input
                name="name"
                value={form.name}
                onChange={handleChange}
                required
              />

              <label>Email Address</label>

              <input
                type="email"
                value={form.email}
                disabled
              />

            </section>

            <section className="profile-section">

              <h2>
                <MapPin size={22} />
                Delivery Information
              </h2>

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
                rows={3}
                required
              />

            </section>

            <section className="profile-section">

              <h2>
                <ShieldCheck size={22} />
                Food Preferences
              </h2>

              <label>Dietary Preference</label>

              <select
                name="diet"
                value={form.diet}
                onChange={handleChange}
              >

                <option value="veg">
                  Vegetarian
                </option>

                <option value="nonveg">
                  Non-Vegetarian
                </option>

                <option value="jain">
                  Jain
                </option>

                <option value="eggetarian">
                  Eggetarian
                </option>

              </select>

              <label>Food Allergies</label>

              <p className="profile-hint">
                Genie will avoid recommending dishes
                containing your selected allergens.
              </p>

              <div className="profile-allergens">

                {allergens.map((allergen) => (

                  <label
                    key={allergen}
                    className="allergen-item"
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

            </section>

            <section className="profile-section">

              <h2>
                <Wallet size={22} />
                Budget Preferences
              </h2>

              <label>Default Order Budget (₹)</label>

              <input
                type="number"
                name="budget"
                min="1"
                value={form.budget}
                onChange={handleChange}
                required
              />

              <p className="profile-hint">
                Genie uses this budget when recommending
                meals and requests approval before placing
                orders that exceed it.
              </p>

            </section>

            <button
              type="submit"
              className="save-profile-button"
              disabled={saving}
            >

              <Save size={20} />

              {saving
                ? "Saving..."
                : "Save Changes"}

            </button>

          </form>

        )}

      </div>

    </>
  );
}

export default Profile;