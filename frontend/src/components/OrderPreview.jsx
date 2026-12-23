import {
  ClipboardCheck,
  AlertTriangle,
  CheckCircle2,
  XCircle,
  Clock,
  MapPin,
  ShieldCheck
} from "lucide-react";

import "../styles/Order.css";

function OrderPreview({
  cart,
  user,
  secondConfirmation,
  disabled,
  onConfirm,
  onReject
}) {

  const items = cart?.items || [];
  const total = cart?.total || 0;
  const budget = cart?.budget || user?.budget || 0;

  const overBudget = total > budget;
  const highValue = total > 2000;

  return (
    <div className="order-preview">

      <div className="order-preview-header">

        <ClipboardCheck size={25} />

        <div>

          <h3>
            {secondConfirmation
              ? "Additional Confirmation Required"
              : "Review Your Order"}
          </h3>

          <p>
            Please review your order before confirming.
          </p>

        </div>

      </div>

      <div className="order-preview-items">

        {items.map((item) => (

          <div
            className="preview-item"
            key={item.dish_id}
          >

            <div>

              <strong>{item.dish_name}</strong>

              <p>
                {item.quantity} × ₹{item.unit_price}
              </p>

            </div>

            <strong>₹{item.subtotal}</strong>

          </div>

        ))}

      </div>

      <div className="preview-information">

        <div className="preview-info-row">

          <MapPin size={18} />

          <div>

            <small>Delivery Address</small>

            <p>
              {user?.address || user?.city}
            </p>

          </div>

        </div>

        <div className="preview-info-row">

          <Clock size={18} />

          <div>

            <small>Estimated Delivery</small>

            <p>
              {cart?.eta_minutes ?? "—"} minutes
            </p>

          </div>

        </div>

      </div>

      <div className="preview-price">

        <span>Your Budget</span>

        <strong>₹{budget}</strong>

      </div>

      <div className="preview-total">

        <span>Order Total</span>

        <strong>₹{total}</strong>

      </div>

      {overBudget && (

        <div className="order-warning">

          <AlertTriangle size={20} />

          <div>

            <strong>Budget Exceeded</strong>

            <p>
              This order exceeds your budget by
              ₹{total - budget}.
            </p>

            <p>
              Confirming means you approve this
              additional amount.
            </p>

          </div>

        </div>

      )}

      {highValue && (

        <div className="order-warning">

          <AlertTriangle size={20} />

          <div>

            <strong>High-Value Order</strong>

            <p>
              Orders above ₹2000 require two
              separate confirmations.
            </p>

          </div>

        </div>

      )}

      {secondConfirmation && (

        <div className="second-confirmation">

          <ShieldCheck size={23} />

          <div>

            <strong>Final Approval</strong>

            <p>
              Please confirm again to authorize
              this high-value order.
            </p>

          </div>

        </div>

      )}

      <div className="confirmation-actions">

        <button
          className="confirm-order-button"
          onClick={onConfirm}
          disabled={disabled || items.length === 0}
        >

          <CheckCircle2 size={19} />

          {secondConfirmation
            ? "Confirm Again"
            : overBudget
            ? "Approve Budget & Confirm"
            : "Confirm Order"}

        </button>

        <button
          className="reject-order-button"
          onClick={onReject}
          disabled={disabled}
        >

          <XCircle size={19} />

          Reject

        </button>

      </div>

      <p className="confirmation-note">

        <ShieldCheck size={14} />

        Your order is validated by the backend
        before placement.

      </p>

    </div>
  );
}

export default OrderPreview;