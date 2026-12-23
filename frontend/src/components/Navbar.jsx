import {
  NavLink,
  useNavigate
} from "react-router-dom";

import {
  UtensilsCrossed,
  MessageCircle,
  UserRound,
  ShoppingBag,
  LogOut
} from "lucide-react";

import { useAuth } from "../context/AuthContext";

import "../styles/Navbar.css";

function Navbar() {

  const { user, logout } = useAuth();

  const navigate = useNavigate();

  const handleLogout = () => {

    logout();

    navigate("/login");

  };


  return (
    <nav className="navbar">

      <NavLink
        to="/genie"
        className="navbar-brand"
      >

        <UtensilsCrossed size={27} />

        <span>Twiggy Genie</span>

      </NavLink>

      <div className="navbar-links">

        <NavLink
          to="/genie"
          className="nav-link"
        >

          <MessageCircle size={19} />

          Genie

        </NavLink>

        <NavLink
          to="/orders"
          className="nav-link"
        >

          <ShoppingBag size={19} />

          My Orders

        </NavLink>

        <NavLink
          to="/profile"
          className="nav-link"
        >

          <UserRound size={19} />

          Profile

        </NavLink>

      </div>

      <div className="navbar-user">

        <span className="navbar-username">
          Hi, {user?.name}
        </span>

        <button
          className="logout-button"
          onClick={handleLogout}
        >

          <LogOut size={18} />

          Logout

        </button>

      </div>

    </nav>
  );
}

export default Navbar;