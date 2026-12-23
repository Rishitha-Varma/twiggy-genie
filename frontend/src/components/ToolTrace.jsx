import { useState } from "react";

import {
  Wrench,
  ChevronDown,
  ChevronRight,
  CheckCircle2,
  XCircle,
  Clock,
  Code2
} from "lucide-react";

import "../styles/ToolTrace.css";

const toolNames = {
  search_restaurants: "Search Restaurants",
  search_dishes: "Search Dishes",
  get_menu: "Get Restaurant Menu",
  get_user_profile: "Get User Preferences",
  add_to_cart: "Add Item to Cart",
  view_cart: "View Shopping Cart",
  update_cart: "Update Cart Quantity",
  remove_from_cart: "Remove Cart Item",
  clear_cart: "Clear Shopping Cart",
  preview_order: "Preview Order",
  place_order: "Place Order",
  track_order: "Track Order",
  cancel_order: "Cancel Order"
};

function ToolItem({ call, index }) {

  const [expanded, setExpanded] = useState(false);

  const toolName = call.tool || call.name || "unknown";

  const result = call.result;

  const failed =
    result?.success === false ||
    result?.isError === true ||
    call.error != null;

  const successful = result?.success === true && !failed;

  const duration = call.duration_seconds;

  return (
    <div className="tool-item">

      <button
        className="tool-item-header"
        onClick={() => setExpanded(!expanded)}
        aria-expanded={expanded}
      >

        <div className="tool-item-left">

          {expanded
            ? <ChevronDown size={16} />
            : <ChevronRight size={16} />
          }

          <div className="tool-status">

            {failed ? (

              <XCircle
                size={19}
                className="tool-failure-icon"
              />

            ) : successful ? (

              <CheckCircle2
                size={19}
                className="tool-success-icon"
              />

            ) : (

              <Wrench size={19} />

            )}

          </div>

          <div className="tool-name">

            <strong>
              {toolNames[toolName] || toolName}
            </strong>

            <small>
              {toolName}
            </small>

          </div>

        </div>

        <div className="tool-item-right">

          <span
            className={`tool-badge ${
              failed
                ? "tool-failed"
                : successful
                ? "tool-success"
                : "tool-completed"
            }`}
          >

            {failed
              ? "Failed"
              : successful
              ? "Success"
              : "Returned"}

          </span>

          {typeof duration === "number" && (

            <span className="tool-duration">

              <Clock size={13} />

              {duration.toFixed(2)}s

            </span>

          )}

        </div>

      </button>

      {expanded && (

        <div className="tool-details">

          <div className="tool-detail-section">

            <h4>
              <Code2 size={16} />
              Input Arguments
            </h4>

            <pre>
              {JSON.stringify(
                call.arguments || {},
                null,
                2
              )}
            </pre>

          </div>

          <div className="tool-detail-section">

            <h4>
              <Code2 size={16} />
              Tool Result
            </h4>

            <pre>
              {JSON.stringify(
                result ?? call.error ?? null,
                null,
                2
              )}
            </pre>

          </div>

          <div className="tool-execution-number">
            Tool execution #{index + 1}
          </div>

        </div>

      )}

    </div>
  );
}

function ToolTrace({ toolCalls = [] }) {

  const [expanded, setExpanded] = useState(false);

  if (!toolCalls.length) {
    return null;
  }

  return (
    <div className="tool-trace">

      <button
        className="tool-trace-header"
        onClick={() => setExpanded(!expanded)}
        aria-expanded={expanded}
      >

        <div className="tool-trace-title">

          <Wrench size={18} />

          <span>MCP Tool Executions</span>

          <span className="tool-count">
            {toolCalls.length}
          </span>

        </div>

        {expanded
          ? <ChevronDown size={18} />
          : <ChevronRight size={18} />
        }

      </button>

      {expanded && (

        <div className="tool-trace-list">

          {toolCalls.map((call, index) => (

            <ToolItem
              key={index}
              call={call}
              index={index}
            />

          ))}

        </div>

      )}

    </div>
  );
}

export default ToolTrace;