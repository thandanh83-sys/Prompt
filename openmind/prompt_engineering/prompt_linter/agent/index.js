import { fileURLToPath } from "node:url";
import { PythonRuntimeAdapter } from "../../../core_systems/python_runtime_adapter/index.js";

const componentDirectory = fileURLToPath(new URL("..", import.meta.url));

async function invoke(operation, payload = {}) {
  if (!payload || typeof payload !== "object" || Array.isArray(payload)) {
    throw new TypeError("Prompt Linter payload must be an object");
  }
  return PythonRuntimeAdapter.invoke({
    componentDirectory,
    bridgePath: "bridge.py",
    payload: { ...payload, operation }
  });
}

export const PromptLinterAgent = {
  agentInfo: {
    id:"agent:prompt-linter",
    key: "prompt-linter",
    name: "Prompt Linter Agent",
    capabilities: {
      "classify-prompt": "classifyPrompt",
      "prepare-prompt-evaluation": "prepareEvaluation",
      "finalize-prompt-evaluation": "finalizeEvaluation",
      "list-prompt-error-rules": "listErrorRules"
    },
    canRead: ["caller-provided-prompt", "caller-provided-evaluation-report"],
    canDelegate: [],
    intentPatterns: {
      "classify-prompt": ["classify prompt", "phân loại prompt", "nhận diện loại prompt"],
      "prepare-prompt-evaluation": ["prepare prompt evaluation", "chuẩn bị đánh giá prompt", "tạo hợp đồng đánh giá prompt"],
      "finalize-prompt-evaluation": ["finalize prompt evaluation", "kiểm định báo cáo prompt", "tính điểm prompt"],
      "list-prompt-error-rules": ["prompt error rules", "quy tắc lỗi prompt", "danh mục lỗi prompt"]
    }
  },

  classifyPrompt(payload = {}) {
    return invoke("classify_prompt", payload);
  },

  prepareEvaluation(payload = {}) {
    return invoke("prepare_evaluation", payload);
  },

  finalizeEvaluation(payload = {}) {
    return invoke("finalize_evaluation", payload);
  },

  listErrorRules() {
    return invoke("list_error_rules");
  }
};

export default PromptLinterAgent;
