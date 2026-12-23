import {
  ShoppingCart,
  Plus,
  Minus,
  Trash2,
  Clock,
  Wallet,
  AlertTriangle,
  RefreshCw,
  ShoppingBag,
  ArrowRight
} from "lucide-react";

import "../styles/Cart.css";

function CartPanel({
  cart,
  loading,
  error,
  disabled,
  onRefresh,
  onQuantityChange,
  onRemove,
  onClear,
  onCheckout
}) {

  const items = cart?.items || [];

  const total = cart?.total || 0;
  const budget = cart?.budget || 0;

  const overBudget = total > budget;

  const busy = loading || disabled;

  return (
    <aside className="cart-panel">

      {/* Cart Header */}

      <div className="cart-header">

        <div className="cart-heading">

          <ShoppingCart size={24} />

          <h2>My Cart</h2>

          <span className="cart-count">
            {cart?.total_items || 0}
          </span>

        </div>

        <button
          className="cart-refresh"
          onClick={onRefresh}
          disabled={busy}
          title="Refresh cart"
          aria-label="Refresh cart"
        >
          <RefreshCw
            size={18}
            className={loading ? "cart-spinning" : ""}
          />
        </button>

      </div>

      {error && (
        <div className="cart-error">
          {error}
        </div>
      )}

      {/* Empty Cart */}

      {items.length === 0 ? (

        <div className="empty-cart">

          <div className="empty-cart-icon">
            <ShoppingBag size={45} />
          </div>

          <h3>
            {loading ? "Loading cart..." : "Your cart is empty"}
          </h3>

          <p>
            Ask Genie to find delicious food
            and add items to your cart.
          </p>

        </div>

      ) : (

        <>

          {/* Restaurant Name */}

          <div className="cart-restaurant">

            <ShoppingBag size={17} />

            <span>
              {items[0]?.restaurant_name}
            </span>

          </div>

          {/* Cart Items */}

          <div className="cart-items">

            {items.map((item) => (

              <div
                className="cart-item"
                key={item.dish_id}
              >

                <div className="cart-item-top">

                  <div>

                    <h3>{item.dish_name}</h3>

                    <p>
                      ₹{item.unit_price} each
                    </p>

                  </div>

                  <button
                    className="remove-item-button"
                    onClick={() =>
                      onRemove(item.dish_id)
                    }
                    disabled={busy}
                    aria-label={`Remove ${item.dish_name}`}
                  >
                    <Trash2 size={17} />
                  </button>

                </div>

                <div className="cart-item-bottom">

                  <div className="quantity-control">

                    <button
                      onClick={() =>
                        onQuantityChange(
                          item.dish_id,
                          item.quantity - 1
                        )
                      }
                      disabled={busy}
                      aria-label="Decrease quantity"
                    >
                      <Minus size={15} />
                    </button>

                    <span>{item.quantity}</span>

                    <button
                      onClick={() =>
                        onQuantityChange(
                          item.dish_id,
                          item.quantity + 1
                        )
                      }
                      disabled={
                        busy || item.quantity >= 100
                      }
                      aria-label="Increase quantity"
                    >
                      <Plus size={15} />
                    </button>

                  </div>

                  <strong>
                    ₹{item.subtotal}
                  </strong>

                </div>

              </div>

            ))}

          </div>

          {/* Cart Summary */}

          <div className="cart-summary">

            <div className="summary-row">

              <span>Subtotal</span>

              <strong>₹{total}</strong>

            </div>

            <div className="summary-row">

              <span>
                <Wallet size={16} />
                Your Budget
              </span>

              <strong>₹{budget}</strong>

            </div>

            <div className="summary-row">

              <span>
                <Clock size={16} />
                Estimated Delivery
              </span>

              <strong>
                {cart?.eta_minutes ?? "—"} min
              </strong>

            </div>

            {/* Budget Indicator */}

            <div className="budget-progress">

              <div className="budget-label">

                <span>Budget Used</span>

                <strong>
                  {budget > 0
                    ? Math.round((total / budget) * 100)
                    : 0}%
                </strong>

              </div>

              <div className="budget-track">

                <div
                  className={`budget-fill ${
                    overBudget ? "over-budget" : ""
                  }`}
                  style={{
                    width: `${
                      budget > 0
                        ? Math.min(
                            (total / budget) * 100,
                            100
                          )
                        : 0
                    }%`
                  }}
                />

              </div>

            </div>

            {/* Budget Warning */}

            {overBudget && (

              <div className="budget-warning">

                <AlertTriangle size={19} />

                <span>
                  Your cart exceeds your budget
                  by ₹{total - budget}.
                  Approval is required.
                </span>

              </div>

            )}

            {/* High Value Order Warning */}

            {cart?.requires_extra_confirmation && (

              <div className="budget-warning">

                <AlertTriangle size={19} />

                <span>
                  Orders above ₹2000 require
                  additional confirmation.
                </span>

              </div>

            )}

            <div className="cart-total">

              <span>Total</span>

              <strong>₹{total}</strong>

            </div>

            <button
              className="checkout-button"
              onClick={onCheckout}
              disabled={busy}
            >

              Proceed to Checkout

              <ArrowRight size={19} />

            </button>

            <button
              className="clear-cart-button"
              onClick={onClear}
              disabled={busy}
            >

              <Trash2 size={16} />

              Clear Cart

            </button>

            <p className="checkout-note">
              Genie will show an order preview and
              request your confirmation before ordering.
            </p>

          </div>

        </>

      )}

    </aside>
  );
}

export default CartPanel;