/**
 * Public identity for the single native OpenMind model.
 * "Mộc" is the human-facing assistant name; the stable model ID is kept for
 * checkpoint and worker compatibility.
 */
export const OPENMIND_ASSISTANT_NAME = "Mộc";
export const OPENMIND_MODEL_ID = "openmind-om0";

const MODEL_ALIASES = new Map([
  ["openmind-om0", OPENMIND_MODEL_ID],
  ["om-0", OPENMIND_MODEL_ID],
  ["moc", OPENMIND_MODEL_ID],
  ["mộc", OPENMIND_MODEL_ID]
]);

export function resolveOpenMindModelId(value) {
  if (typeof value !== "string" || !value.trim()) return OPENMIND_MODEL_ID;
  const normalized = value.trim().toLocaleLowerCase("vi-VN");
  const modelId = MODEL_ALIASES.get(normalized);
  if (!modelId) {
    throw new Error("Only the locally installed OpenMind OM-0 model (Mộc) is supported by the native runtime.");
  }
  return modelId;
}
