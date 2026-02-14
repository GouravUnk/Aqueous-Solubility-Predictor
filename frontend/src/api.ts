import axios from "axios";
import type { DatasetSocketMessage } from "./types";

const API_BASE_URL = "http://127.0.0.1:8000";

const api = axios.create({ baseURL: API_BASE_URL });


export const runPredictionSync = async (file: File): Promise<Blob> => {
  const formData = new FormData();
  formData.append("file", file);
  const response = await api.post("/predict_solubility_multiprocessing", formData, {
    headers: { "Content-Type": "multipart/form-data" },
    responseType: "blob",
  });
  return response.data;
};

export const runPredictionAsync = async (file: File): Promise<Blob> => {
  const formData = new FormData();
  formData.append("file", file);
  const response = await api.post("/predict_solubility_asyncio", formData, {
    headers: { "Content-Type": "multipart/form-data" },
    responseType: "blob",
  });
  return response.data;
};

export const datasetWebSocketUrl = (): string => {
  const url = new URL(API_BASE_URL);
  url.protocol = url.protocol === "https:" ? "wss:" : "ws:";
  url.pathname = "/ws/dataset-updates";
  return url.toString();
};

export const connectDatasetUpdates = (
  handlers: {
    onOpen?: () => void;
    onClose?: () => void;
    onError?: () => void;
    onMessage: (message: DatasetSocketMessage) => void;
  },
): WebSocket => {
  const socket = new WebSocket(datasetWebSocketUrl());

  socket.onopen = () => handlers.onOpen?.();
  socket.onclose = () => handlers.onClose?.();
  socket.onerror = () => handlers.onError?.();
  socket.onmessage = (event: MessageEvent) => {
    try {
      const payload = JSON.parse(event.data) as DatasetSocketMessage;
      if (payload.event === "dataset_snapshot" || payload.event === "dataset_updated") {
        handlers.onMessage(payload);
      }
    } catch (error) {
      console.error("Invalid websocket payload:", error);
    }
  };

  return socket;
};
