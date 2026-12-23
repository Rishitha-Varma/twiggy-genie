import {
  useState,
  useEffect,
  useCallback,
  useRef
} from "react";

import {
  ShoppingBag,
  Package,
  Clock,
  MapPin,
  RefreshCw,
  ChevronDown,
  ChevronUp,
  XCircle,
  LoaderCircle
} from "lucide-react";

import {
  useNavigate,
  useSearchParams
} from "react-router-dom";

import Navbar from "../components/Navbar";
import OrderTracker from "../components/OrderTracker";

import {
  getOrders,
  trackOrder,
  cancelOrder,
  getErrorMessage
} from "../services/api";

import "../styles/Orders.css";

const terminalStatuses = [
  "DELIVERED",
  "CANCELLED"
];

function Orders() {

  const navigate = useNavigate();

  const [searchParams] = useSearchParams();

  const selectedOrderId = searchParams.get("id");

  const [orders, setOrders] = useState([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  const [expandedOrder, setExpandedOrder] =
    useState(selectedOrderId);

  const [cancelling, setCancelling] = useState(null);

  const [filter, setFilter] = useState("all");

  const busyRef = useRef(false);

  // Fetch orders from backend

  const fetchOrders = useCallback(async (
    showLoading = false
  ) => {

    if (busyRef.current) {
      return;
    }

    busyRef.current = true;

    if (showLoading) {
      setLoading(true);
    }

    setRefreshing(true);

    try {

      const data = await getOrders();

      const orderList = data.orders || [];

      // Refresh the status of active orders

      const updatedOrders = await Promise.all(

        orderList.map(async (order) => {

          if (
            terminalStatuses.includes(order.status)
          ) {
            return order;
          }

          try {

            const updated = await trackOrder(
              order.order_id
            );

            return {
              ...order,
              ...updated
            };

          } catch {

            return order;

          }

        })

      );

      setOrders(updatedOrders);
      setError("");

    } catch (err) {

      setError(getErrorMessage(err));

    } finally {

      setLoading(false);
      setRefreshing(false);

      busyRef.current = false;

    }

  }, []);

  // Initial load and automatic polling

  useEffect(() => {

    fetchOrders(true);

    const interval = setInterval(() => {

      fetchOrders();

    }, 5000);

    return () => {

      clearInterval(interval);

    };

  }, [fetchOrders]);

  // Cancel order

  const handleCancel = async (orderId) => {

    if (busyRef.current || cancelling) {
      return;
    }

    const confirmed = window.confirm(
      `Are you sure you want to cancel order ${orderId}?`
    );

    if (!confirmed) {
      return;
    }

    busyRef.current = true;

    setCancelling(orderId);
    setError("");
    setSuccess("");

    try {

      await cancelOrder(orderId);

      setOrders((previous) =>
        previous.map((order) =>

          order.order_id === orderId
            ? {
                ...order,
                status: "CANCELLED"
              }
            : order

        )
      );

      setSuccess(
        `Order ${orderId} cancelled successfully.`
      );

    } catch (err) {

      setError(getErrorMessage(err));

    } finally {

      setCancelling(null);

      busyRef.current = false;

    }

  };

  // Filter orders

  const filteredOrders = orders.filter((order) => {

    if (filter === "active") {

      return !terminalStatuses.includes(
        order.status
      );

    }

    if (filter === "delivered") {
      return order.status === "DELIVERED";
    }

    if (filter === "cancelled") {
      return order.status === "CANCELLED";
    }

    return true;

  });

  const activeCount = orders.filter(
    (order) =>
      !terminalStatuses.includes(order.status)
  ).length;

  const deliveredCount = orders.filter(
    (order) => order.status === "DELIVERED"
  ).length;

  const cancelledCount = orders.filter(
    (order) => order.status === "CANCELLED"
  ).length;

  return (
    <>

      <Navbar />

      <div className="orders-container">

        {/* Page Header */}

        <div className="orders-page-header">

          <div>

            <h1>
              <ShoppingBag size={30} />
              My Orders
            </h1>

            <p>
              View your order history and track
              your food deliveries.
            </p>

          </div>

          <button
            className="orders-refresh-button"
            onClick={() => fetchOrders()}
            disabled={refreshing || cancelling !== null}
          >

            <RefreshCw
              size={18}
              className={
                refreshing ? "orders-spinning" : ""
              }
            />

            Refresh

          </button>

        </div>

        {/* Statistics */}

        <div className="orders-statistics">

          <div className="order-stat">

            <span>Total Orders</span>

            <strong>{orders.length}</strong>

          </div>

          <div className="order-stat">

            <span>Active Orders</span>

            <strong className="orange-text">
              {activeCount}
            </strong>

          </div>

          <div className="order-stat">

            <span>Delivered</span>

            <strong className="green-text">
              {deliveredCount}
            </strong>

          </div>

          <div className="order-stat">

            <span>Cancelled</span>

            <strong className="red-text">
              {cancelledCount}
            </strong>

          </div>

        </div>

        {/* Filters */}

        <div className="order-filters">

          {[
            ["all", "All Orders"],
            ["active", "Active"],
            ["delivered", "Delivered"],
            ["cancelled", "Cancelled"]
          ].map(([value, label]) => (

            <button
              key={value}
              className={
                filter === value
                  ? "filter-active"
                  : ""
              }
              onClick={() => setFilter(value)}
            >

              {label}

            </button>

          ))}

        </div>

        {error && (

          <div className="orders-error">
            {error}
          </div>

        )}

        {success && (

          <div className="orders-success">
            {success}
          </div>

        )}

        {/* Loading */}

        {loading ? (

          <div className="orders-loading">

            <LoaderCircle
              size={40}
              className="orders-spinning"
            />

            <p>Loading your orders...</p>

          </div>

        ) : filteredOrders.length === 0 ? (

          <div className="no-orders">

            <ShoppingBag size={65} />

            <h2>No orders found</h2>

            <p>
              Ask Genie to help you order
              your favourite food.
            </p>

            <button
              onClick={() => navigate("/genie")}
            >

              Start Ordering

            </button>

          </div>

        ) : (

          <div className="orders-list">

            {filteredOrders.map((order) => {

              const expanded =
                expandedOrder === order.order_id;

              const canCancel = [
                "PLACED",
                "ACCEPTED"
              ].includes(order.status);

              return (
                <div
                  className="order-history-card"
                  key={order.order_id}
                >

                  {/* Order Header */}

                  <div className="history-card-header">

                    <div className="history-order-icon">
                      <Package size={27} />
                    </div>

                    <div className="history-order-info">

                      <h3>
                        {order.restaurant_name ||
                          "Twiggy Restaurant"}
                      </h3>

                      <p>{order.order_id}</p>

                    </div>

                    <span
                      className={`order-status-badge status-${order.status.toLowerCase()}`}
                    >

                      {order.status.replaceAll("_", " ")}

                    </span>

                  </div>

                  {/* Food Items */}

                  <div className="history-items">

                    {(order.items || []).map((item) => (

                      <div
                        key={item.dish_id}
                        className="history-item"
                      >

                        <span>
                          {item.dish_name} × {item.quantity}
                        </span>

                        <strong>
                          ₹{item.subtotal}
                        </strong>

                      </div>

                    ))}

                  </div>

                  {/* Delivery Details */}

                  <div className="history-delivery">

                    <div>

                      <MapPin size={17} />

                      <span>
                        {order.delivery_address || "—"}
                      </span>

                    </div>

                    <div>

                      <Clock size={17} />

                      <span>

                        {order.status === "DELIVERED"
                          ? "Delivered"
                          : order.status === "CANCELLED"
                          ? "Cancelled"
                          : `Estimated delivery: ${
                              order.eta_minutes ?? "—"
                            } min`}

                      </span>

                    </div>

                  </div>

                  {/* Order Total */}

                  <div className="history-total">

                    <span>Total Amount</span>

                    <strong>₹{order.total}</strong>

                  </div>

                  {/* Actions */}

                  <div className="history-actions">

                    <button
                      className="history-track-button"
                      onClick={() =>
                        setExpandedOrder(
                          expanded
                            ? null
                            : order.order_id
                        )
                      }
                    >

                      {expanded
                        ? "Hide Tracking"
                        : "Track Order"}

                      {expanded
                        ? <ChevronUp size={17} />
                        : <ChevronDown size={17} />
                      }

                    </button>

                    {canCancel && (

                      <button
                        className="history-cancel-button"
                        disabled={
                          cancelling !== null ||
                          refreshing
                        }
                        onClick={() =>
                          handleCancel(order.order_id)
                        }
                      >

                        <XCircle size={17} />

                        {cancelling === order.order_id
                          ? "Cancelling..."
                          : "Cancel Order"}

                      </button>

                    )}

                  </div>

                  {/* Order Tracker */}

                  {expanded && (

                    <OrderTracker
                      status={order.status}
                    />

                  )}

                </div>
              );

            })}

          </div>

        )}

        <div className="live-update-note">

          <span className="live-update-dot" />

          Order status automatically refreshes
          every 5 seconds.

        </div>

      </div>

    </>
  );
}

export default Orders;