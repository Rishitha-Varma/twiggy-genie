import {
  useState,
  useEffect,
  useRef
} from "react";

import {
  Bot,
  Sparkles,
  RotateCcw,
  MapPin,
  Wallet,
  ShieldCheck,
  UtensilsCrossed,
  LoaderCircle
} from "lucide-react";

import { useNavigate } from "react-router-dom";

import Navbar from "../components/Navbar";
import ChatMessage from "../components/ChatMessage";
import ChatInput from "../components/ChatInput";
import CartPanel from "../components/CartPanel";
import OrderPreview from "../components/OrderPreview";
import OrderSuccess from "../components/OrderSuccess";
import StreamingStatus from "../components/StreamingStatus";

import useCart from "../hooks/useCart";
import { useAuth } from "../context/AuthContext";

import {
  createChatSession,
  streamMessage,
  resetChatSession,
  getErrorMessage,
  getCart
} from "../services/api";

import "../styles/Genie.css";

const suggestions = [
  "Find vegetarian food under ₹300",
  "Recommend a spicy dinner",
  "Find food that arrives within 30 minutes",
  "Show my cart",
  "Checkout my cart",
  "Track my order"
];

function getTime() {

  return new Date().toLocaleTimeString([], {
    hour: "2-digit",
    minute: "2-digit"
  });

}

function Genie() {

  const navigate = useNavigate();

  const { user } = useAuth();

  // Shopping cart

  const {
    cart,
    cartLoading,
    cartError,
    refreshCart,
    changeQuantity,
    removeItem,
    emptyCart
  } = useCart();

  // Chat states

  const [sessionId, setSessionId] = useState(null);
  const [messages, setMessages] = useState([]);

  const [loading, setLoading] = useState(false);
  const [initializing, setInitializing] = useState(true);
  const [error, setError] = useState("");

  // Order confirmation states

  const [
    awaitingConfirmation,
    setAwaitingConfirmation
  ] = useState(false);

  const [
    awaitingSecondConfirmation,
    setAwaitingSecondConfirmation
  ] = useState(false);

  const [previewCart, setPreviewCart] = useState(null);

  // Streaming states

  const [streamingText, setStreamingText] =
    useState("");

  const [streamingTools, setStreamingTools] =
    useState([]);

  const [streamingStatus, setStreamingStatus] =
    useState("");

  // References

  const bottomRef = useRef(null);
  const sessionPromiseRef = useRef(null);
  const busyRef = useRef(false);

  // Create a chat session

  useEffect(() => {

    let active = true;

    const initializeChat = async () => {

      try {

        if (!sessionPromiseRef.current) {

          sessionPromiseRef.current =
            createChatSession();

        }

        const data =
          await sessionPromiseRef.current;

        if (active) {

          setSessionId(data.session_id);

          setMessages([
            {
              role: "assistant",

              content:
                `Hello ${user?.name || "there"}! ` +
                "I'm Genie, your AI food ordering " +
                "assistant. 🍽️\n\n" +
                "Tell me what you would like to eat, " +
                "and I'll help you find the right meal " +
                "based on your preferences and budget.",

              time: getTime()
            }
          ]);

        }

      } catch (err) {

        sessionPromiseRef.current = null;

        if (active) {

          setError(getErrorMessage(err));

        }

      } finally {

        if (active) {

          setInitializing(false);

        }

      }

    };

    initializeChat();

    return () => {

      active = false;

    };

  }, [user?.name]);

  // Automatically scroll to the latest message

  useEffect(() => {

    bottomRef.current?.scrollIntoView({
      behavior: "smooth"
    });

  }, [
    messages,
    loading,
    streamingText,
    streamingTools,
    awaitingConfirmation,
    previewCart
  ]);

  // Send a streaming message to Genie

  const handleSend = async (text) => {

    if (
      !text.trim() ||
      !sessionId ||
      busyRef.current ||
      cartLoading
    ) {
      return;
    }

    busyRef.current = true;

    setError("");
    setLoading(true);

    setStreamingText("");
    setStreamingTools([]);
    setStreamingStatus("Connecting to Genie...");

    // Display user message

    setMessages((previous) => [

      ...previous,

      {
        role: "user",
        content: text,
        time: getTime()
      }

    ]);

    try {

      const result = await streamMessage(

        sessionId,
        text,

        (eventType, data) => {

          switch (eventType) {

  case "start":

    setStreamingStatus("Request received");

    break;

  case "status":

    setStreamingStatus(
      data.message || "Processing..."
    );

    break;

  case "heartbeat":

    // Keep the current tool or streaming status.

    break;

  case "tool_start":

    setStreamingStatus(
      `Executing MCP tool: ${data.tool}`
    );

    break;

  case "tool":

    setStreamingTools((previous) => [
      ...previous,
      data
    ]);

    setStreamingStatus(
      `Completed MCP tool: ${data.tool || data.name}`
    );

    break;

  case "text":

    setStreamingText((previous) =>
      previous + (data.content || "")
    );

    setStreamingStatus(
      "Genie is responding..."
    );

    break;

  case "text_reset":

    setStreamingText("");

    break;

  case "complete":

    setStreamingStatus("Completed");

    break;

  default:

    break;

}

        }

      );

      // Display final assistant response

      setMessages((previous) => [

        ...previous,

        {
          role: "assistant",

          content: result.response,

          toolCalls: result.tool_calls || [],

          metrics: result.metrics || {},

          awaitingConfirmation:
            result.awaiting_confirmation,

          awaitingSecondConfirmation:
            result.awaiting_second_confirmation,

          order: result.order,

          time: getTime()
        }

      ]);

      // Update confirmation states

      setAwaitingConfirmation(
        Boolean(result.awaiting_confirmation)
      );

      setAwaitingSecondConfirmation(
        Boolean(result.awaiting_second_confirmation)
      );

      // Store order preview

      if (result.awaiting_confirmation) {

        if (!result.awaiting_second_confirmation) {

          setPreviewCart(null);

          const currentCart = await getCart();

          setPreviewCart(currentCart);

        }

      } else {

        setPreviewCart(null);

      }

    } catch (err) {

      setError(
        (err.message || getErrorMessage(err)) +
        " Check your cart and orders before retrying."
      );

      setAwaitingConfirmation(false);
      setAwaitingSecondConfirmation(false);
      setPreviewCart(null);

    } finally {

      // Refresh shopping cart

      await refreshCart();

      // Clear temporary streaming states

      setStreamingText("");
      setStreamingTools([]);
      setStreamingStatus("");

      setLoading(false);

      busyRef.current = false;

    }

  };

  // Reset conversation

  const handleReset = async () => {

    if (
      !sessionId ||
      busyRef.current ||
      cartLoading
    ) {
      return;
    }

    busyRef.current = true;

    setLoading(true);
    setError("");

    setStreamingText("");
    setStreamingTools([]);
    setStreamingStatus("Resetting conversation...");

    try {

      await resetChatSession(sessionId);

      setAwaitingConfirmation(false);
      setAwaitingSecondConfirmation(false);
      setPreviewCart(null);

      setMessages([

        {
          role: "assistant",

          content:
            "Conversation reset successfully! " +
            "What would you like to eat today?",

          time: getTime()
        }

      ]);

    } catch (err) {

      setError(getErrorMessage(err));

    } finally {

      setStreamingText("");
      setStreamingTools([]);
      setStreamingStatus("");

      setLoading(false);

      busyRef.current = false;

    }

  };

  // Confirm order

  const handleConfirmOrder = () => {

    if (
      !awaitingConfirmation ||
      !previewCart ||
      loading ||
      cartLoading
    ) {
      return;
    }

    handleSend("yes");

  };

  // Reject order

  const handleRejectOrder = () => {

    if (
      !awaitingConfirmation ||
      loading ||
      cartLoading
    ) {
      return;
    }

    handleSend("no");

  };

  // Navigate to order tracking page

  const handleTrackOrder = (orderId) => {

    navigate(
      `/orders?id=${encodeURIComponent(orderId)}`
    );

  };

  return (
    <>

      <Navbar />

      <div className="genie-layout">

        {/* Left Sidebar */}

        <aside className="genie-sidebar">

          <div className="sidebar-brand">

            <div className="sidebar-logo">

              <UtensilsCrossed size={30} />

            </div>

            <h2>Twiggy Genie</h2>

            <p>Your AI Food Assistant</p>

          </div>

          {/* User Preferences */}

          <div className="preference-card">

            <h3>Your Preferences</h3>

            <div className="preference-item">

              <MapPin size={19} />

              <div>

                <small>Location</small>

                <strong>{user?.city}</strong>

              </div>

            </div>

            <div className="preference-item">

              <UtensilsCrossed size={19} />

              <div>

                <small>Diet</small>

                <strong>{user?.diet}</strong>

              </div>

            </div>

            <div className="preference-item">

              <Wallet size={19} />

              <div>

                <small>Budget</small>

                <strong>₹{user?.budget}</strong>

              </div>

            </div>

            <div className="preference-item">

              <ShieldCheck size={19} />

              <div>

                <small>Allergies</small>

                <strong>

                  {user?.allergens?.join(", ") ||
                    "None"}

                </strong>

              </div>

            </div>

          </div>

          {/* Suggested Prompts */}

          <div className="suggestions-section">

            <h3>

              <Sparkles size={18} />

              Try Asking

            </h3>

            {suggestions.map((suggestion) => (

              <button

                key={suggestion}

                className="suggestion-button"

                disabled={
                  loading ||
                  initializing ||
                  cartLoading ||
                  awaitingConfirmation ||
                  !sessionId
                }

                onClick={() =>
                  handleSend(suggestion)
                }

              >

                {suggestion}

              </button>

            ))}

          </div>

          <div className="sidebar-footer">

            Powered by Groq AI and MCP

          </div>

        </aside>

        {/* Main Chat Area */}

        <main className="chat-panel">

          {/* Chat Header */}

          <div className="chat-header">

            <div className="chat-header-info">

              <div className="chat-header-avatar">

                <Bot size={28} />

              </div>

              <div>

                <h2>Genie AI</h2>

                <div className="connection-status">

                  <span

                    className={
                      sessionId
                        ? "online-dot"
                        : "offline-dot"
                    }

                  />

                  {initializing
                    ? "Connecting..."
                    : sessionId
                    ? "Connected"
                    : "Disconnected"}

                </div>

              </div>

            </div>

            <button

              className="reset-button"

              onClick={handleReset}

              disabled={
                loading ||
                cartLoading ||
                !sessionId
              }

            >

              <RotateCcw size={18} />

              New Chat

            </button>

          </div>

          {/* Error Message */}

          {error && (

            <div className="chat-error">

              {error}

              {!sessionId && (

                <button

                  onClick={() =>
                    window.location.reload()
                  }

                >

                  Retry

                </button>

              )}

            </div>

          )}

          {/* Chat Messages */}

          <div className="chat-messages">

            {initializing ? (

              <div className="initializing-message">

                <LoaderCircle

                  className="spinner"

                  size={35}

                />

                <p>Connecting to Genie...</p>

              </div>

            ) : (

              messages.map((message, index) => (

                <div key={index}>

                  <ChatMessage message={message} />

                  {/* Successful Order Card */}

                  {message.order?.order_id &&
                    message.order.status === "PLACED" && (

                      <OrderSuccess

                        order={message.order}

                        onTrack={handleTrackOrder}

                        disabled={
                          loading ||
                          cartLoading
                        }

                      />

                    )}

                </div>

              ))

            )}

            {/* Streaming Status and Tool Events */}

            {loading && (

              <StreamingStatus

                status={streamingStatus}

                toolCalls={streamingTools}

                content={streamingText}

              />

            )}

            {/* Order Preview and Confirmation */}

            {awaitingConfirmation && previewCart && (

              <OrderPreview

                cart={previewCart}

                user={user}

                secondConfirmation={
                  awaitingSecondConfirmation
                }

                disabled={
                  loading ||
                  cartLoading
                }

                onConfirm={handleConfirmOrder}

                onReject={handleRejectOrder}

              />

            )}

            {/* Preview recovery if cart fetch failed */}

            {awaitingConfirmation && !previewCart &&
              !loading && (

                <div className="chat-error">

                  Order preview could not be loaded.
                  Reject the preview or start a new chat
                  before trying again.

                  <button
                    onClick={handleRejectOrder}
                    disabled={cartLoading}
                  >
                    Reject Preview
                  </button>

                </div>

              )}

            <div ref={bottomRef} />

          </div>

          {/* Chat Input */}

          <ChatInput

            onSend={handleSend}

            disabled={
              loading ||
              initializing ||
              cartLoading ||
              !sessionId
            }

          />

        </main>

        {/* Right Shopping Cart Panel */}

        <CartPanel

          cart={cart}

          loading={cartLoading}

          error={cartError}

          disabled={
            loading ||
            initializing ||
            awaitingConfirmation ||
            !sessionId
          }

          onRefresh={refreshCart}

          onQuantityChange={changeQuantity}

          onRemove={removeItem}

          onClear={emptyCart}

          onCheckout={() =>
            handleSend("Checkout my cart")
          }

        />

      </div>

    </>
  );

}

export default Genie;