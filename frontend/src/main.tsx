import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import "@fontsource-variable/anek-latin/wght.css";
import "@fontsource-variable/literata/wght.css";
import "@fontsource/mukta/latin-400.css";
import "@fontsource/mukta/latin-600.css";
import "@fontsource/mukta/devanagari-400.css";
import "@fontsource/mukta/devanagari-600.css";
import { App } from "./App";
import { installWorker } from "./lib/offline";
import { followTheme } from "./lib/theme";
import "./styles/base.css";
import "./styles/screens.css";

followTheme();
createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <App />
  </StrictMode>,
);
installWorker();
