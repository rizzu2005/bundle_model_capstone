import React from "react";
import { createRoot } from "react-dom/client";
import App from "./App.jsx";
import ReviewerAccess from "./ReviewerAccess.jsx";
import "./styles.css";

createRoot(document.getElementById("root")).render(
  <React.StrictMode>
    <ReviewerAccess>{(session) => <App {...session} />}</ReviewerAccess>
  </React.StrictMode>,
);
