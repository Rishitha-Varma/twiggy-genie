import { useState } from "react";
import { SendHorizontal } from "lucide-react";

function ChatInput({ onSend, disabled }) {

  const [message, setMessage] = useState("");

  const handleSubmit = (e) => {

    e.preventDefault();

    const text = message.trim();

    if (!text || disabled) {
      return;
    }

    setMessage("");
    onSend(text);
  };

  const handleKeyDown = (e) => {

    if (
      e.key === "Enter" &&
      !e.shiftKey &&
      !e.nativeEvent.isComposing
    ) {

      e.preventDefault();
      handleSubmit(e);

    }
  };

  return (
    <div className="chat-input-container">

      <form
        className="chat-input-form"
        onSubmit={handleSubmit}
      >

        <textarea
          placeholder="Ask Genie to find or order food..."
          value={message}
          onChange={(e) => setMessage(e.target.value)}
          onKeyDown={handleKeyDown}
          disabled={disabled}
          rows={1}
          maxLength={2000}
        />

        <button
          type="submit"
          className="send-button"
          aria-label="Send message"
          disabled={disabled || !message.trim()}
        >

          <SendHorizontal size={22} />

        </button>

      </form>

      <p className="chat-input-hint">
        Genie respects your dietary preferences,
        allergies and budget.
      </p>

    </div>
  );
}

export default ChatInput;