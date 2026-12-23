import {
  CheckCircle2,
  PackageCheck,
  Clock,
  MapPin,
  Truck
} from "lucide-react";

import "../styles/Order.css";

function OrderSuccess({ order, onTrack, disabled }) {

  if (!order?.order_id) {
    return null;
  }

  return (
    <div className="order-success">

      <div className="success-icon">

        <CheckCircle2 size={48} />

      </div>

      <h2>Order Placed Successfully!</h2>

      <p className="success-subtitle">
        Your food order has been placed.
      </p>

      <div className="order-success-details">

        <div className="success-detail">

          <PackageCheck size={20} />

          <div>

            <small>Order ID</small>

            <strong>{order.order_id}</strong>

          </div>

        </div>

        <div className="success-detail">

          <CheckCircle2 size={20} />

          <div>

            <small>Order Status</small>

            <strong>{order.status}</strong>

          </div>

        </div>

        <div className="success-detail">

          <Clock size={20} />

          <div>

            <small>Estimated Delivery</small>

            <strong>
              {order.eta_minutes ?? "—"} minutes
            </strong>

          </div>

        </div>

        <div className="success-detail">

          <MapPin size={20} />

          <div>

            <small>Delivery Address</small>

            <strong>
              {order.delivery_address || "—"}
            </strong>

          </div>

        </div>

      </div>

      <div className="success-total">

        <span>Total Amount</span>

        <strong>₹{order.total}</strong>

      </div>

      <button
        className="track-order-button"
        onClick={() => onTrack(order.order_id)}
        disabled={disabled}
      >

        <Truck size={20} />

        Track Order

      </button>

    </div>
  );
}

export default OrderSuccess;