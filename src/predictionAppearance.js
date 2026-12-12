export function predictionAppearance(status, ...values) {
  const valid = ["Untung", "Rugi", "Impas"].includes(status) && values.some(Number.isFinite);
  return {
    status: valid ? status : undefined,
    tone: valid && status === "Untung" ? "profit" : valid && status === "Rugi" ? "loss" : "neutral",
  };
}
