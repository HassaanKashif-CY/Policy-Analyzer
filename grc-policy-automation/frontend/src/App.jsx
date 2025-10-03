import React from "react";
import UploadPolicy from "./components/UploadPolicy";
import Results from "./components/Results";

function App() {
  const [analysisResult, setAnalysisResult] = React.useState(null);

  return (
    <div style={{ padding: "20px", fontFamily: "Arial, sans-serif" }}>
      <h1>📑 GRC Policy Automation</h1>
      <UploadPolicy setAnalysisResult={setAnalysisResult} />
      {analysisResult && <Results data={analysisResult} />}
    </div>
  );
}

export default App;
