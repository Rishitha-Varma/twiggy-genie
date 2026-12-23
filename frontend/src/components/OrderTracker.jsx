import {
  ClipboardCheck,
  CheckCircle2,
  ChefHat,
  Truck,
  PackageCheck,
  XCircle
} from "lucide-react";

import "../styles/Orders.css";

const stages = [
  {
    status: "PLACED",
    label: "Order Placed",
    description: "Your order has been received.",
    icon: ClipboardCheck
  },
  {
    status: "ACCEPTED",
    label: "Order Accepted",
    description: "The restaurant accepted your order.",
    icon: CheckCircle2
  },
  {
    status: "PREPARING",
    label: "Preparing Food",
    description: "Your food is being prepared.",
    icon: ChefHat
  },
  {
    status: "OUT_FOR_DELIVERY",
    label: "Out for Delivery",
    description: "Your food is on the way.",
    icon: Truck
  },
  {
    status: "DELIVERED",
    label: "Delivered",
    description: "Your order has been delivered.",
    icon: PackageCheck
  }
];

function OrderTracker({ status }) {

  if (status === "CANCELLED") {

    return (
      <div className="cancelled-tracker">

        <XCircle size={30} />

        <div>
          <h3>Order Cancelled</h3>
          <p>This order has been cancelled.</p>
        </div>

      </div>
    );
  }

  const currentIndex = stages.findIndex(
    (stage) => stage.status === status
  );

  return (
    <div className="order-tracker">

      <h3 className="tracker-title">
        Order Progress
      </h3>

      {stages.map((stage, index) => {

        const Icon = stage.icon;

        const completed = index < currentIndex;
        const current = index === currentIndex;

        return (
          <div
            key={stage.status}
            className={`tracker-step ${
              completed
                ? "tracker-completed"
                : current
                ? "tracker-current"
                : "tracker-pending"
            }`}
          >

            <div className="tracker-icon">

              {completed
                ? <CheckCircle2 size={21} />
                : <Icon size={21} />
              }

            </div>

            <div className="tracker-content">

              <h4>{stage.label}</h4>

              <p>{stage.description}</p>

              {current && (
                <span className="current-stage-badge">
                  Current Status
                </span>
              )}

            </div>

          </div>
        );

      })}

    </div>
  );
}

export default OrderTracker;