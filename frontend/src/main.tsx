import "./index.css";

import { QueryClientProvider } from "@tanstack/react-query";
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";

import { client } from "@/api/queries";
import { followBackButton } from "@/app/back";
import { openSession } from "@/app/session";

import { App } from "./App";

const show = () =>
  createRoot(document.getElementById("root")!).render(
    <StrictMode>
      <QueryClientProvider client={client}>
        <App />
      </QueryClientProvider>
    </StrictMode>,
  );

followBackButton();
void openSession().then(show);
