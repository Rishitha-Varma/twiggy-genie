import { Bot, UserRound } from "lucide-react";
import ReactMarkdown from "react-markdown";

import ToolTrace from "./ToolTrace";
import ExecutionMetrics from "./ExecutionMetrics";

function ChatMessage({ message }) {

  const isUser = message.role === "user";

  return (
    <div
      className={`chat-message ${
        isUser
          ? "user-message"
          : "assistant-message"
      }`}
    >

      <div className="message-avatar">

        {isUser
          ? <UserRound size={21} />
          : <Bot size={23} />
        }

      </div>

      <div className="message-body">

        <div className="message-name">

          {isUser ? "You" : "Genie"}

        </div>

        <div className="message-content">

          {isUser ? (

            <p>{message.content}</p>

          ) : (

            <ReactMarkdown>
              {message.content}
            </ReactMarkdown>

          )}

        </div>

        {/* MCP Tool Execution Details */}

        {!isUser && (

          <ToolTrace
            toolCalls={message.toolCalls || []}
          />

        )}

        {/* Execution Metrics */}

        {!isUser && (

          <ExecutionMetrics
            metrics={message.metrics}
          />

        )}

        {message.time && (

          <div className="message-time">
            {message.time}
          </div>

        )}

      </div>

    </div>
  );
}

export default ChatMessage;