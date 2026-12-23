import {
  LoaderCircle,
  Bot,
  Wrench,
  CheckCircle2,
  XCircle
} from "lucide-react";

import "../styles/Streaming.css";

function StreamingStatus({
  status,
  toolCalls = [],
  content
}) {

  return (
    <div className="streaming-container">

      <div className="streaming-header">

        <div className="streaming-avatar">
          <Bot size={23} />
        </div>

        <strong>Genie</strong>

        <LoaderCircle
          size={17}
          className="streaming-spinner"
        />

      </div>

      <div className="streaming-status">

        {status || "Genie is thinking..."}

      </div>

      {toolCalls.length > 0 && (

        <div className="streaming-tools">

          <h4>

            <Wrench size={16} />

            MCP Tool Executions

          </h4>

          {toolCalls.map((call, index) => (

            <div
              key={index}
              className="streaming-tool"
            >

              {call.result?.success === false ? (

                <XCircle
                  size={18}
                  color="#dc2626"
                />

              ) : call.result?.success === true ? (

                <CheckCircle2
                  size={18}
                  color="#16a34a"
                />

              ) : (

                <Wrench size={18} />

              )}

              <span>
                {call.tool || call.name}
              </span>

              <small>

                {typeof call.duration_seconds === "number"
                  ? `${call.duration_seconds.toFixed(2)}s`
                  : "Returned"}

              </small>

            </div>

          ))}

        </div>

      )}

      {content && (

        <div className="streaming-text">

          {content}

          <span className="streaming-cursor">
            ▍
          </span>

        </div>

      )}

    </div>
  );
}

export default StreamingStatus;