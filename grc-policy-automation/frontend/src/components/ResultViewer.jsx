import React from "react";

function Results({ data }) {
  return (
    <div style={{ marginTop: "20px" }}>
      <h2>✅ Analysis Result</h2>
      <pre
        style={{
          background: "#f4f4f4",
          padding: "10px",
          borderRadius: "5px",
          maxHeight: "400px",
          overflowY: "auto",
        }}
      >
        {JSON.stringify(data, null, 2)}
      </pre>
    </div>
  );
}

export default Results;
