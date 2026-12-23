import {
  Wrench,
  Timer,
  Cpu,
  ArrowDown,
  ArrowUp
} from "lucide-react";

import "../styles/ToolTrace.css";

function ExecutionMetrics({ metrics }) {

  if (
    !metrics ||
    Object.keys(metrics).length === 0
  ) {
    return null;
  }

  const latency = metrics.latency_seconds;

  return (
    <div className="execution-metrics">

      <div
        className="metric-item"
        title="Number of MCP tool calls"
      >

        <Wrench size={14} />

        <span>
          {metrics.tool_call_count ?? 0} tools
        </span>

      </div>

      <div
        className="metric-item"
        title="Total response latency"
      >

        <Timer size={14} />

        <span>
          {typeof latency === "number"
            ? `${latency.toFixed(2)}s`
            : "—"}
        </span>

      </div>

      <div
        className="metric-item"
        title="Total LLM token usage"
      >

        <Cpu size={14} />

        <span>
          {metrics.total_tokens ?? 0} tokens
        </span>

      </div>

      <div
        className="metric-item"
        title="Input tokens"
      >

        <ArrowDown size={14} />

        <span>
          {metrics.input_tokens ?? 0} input
        </span>

      </div>

      <div
        className="metric-item"
        title="Output tokens"
      >

        <ArrowUp size={14} />

        <span>
          {metrics.output_tokens ?? 0} output
        </span>

      </div>

    </div>
  );
}

export default ExecutionMetrics;