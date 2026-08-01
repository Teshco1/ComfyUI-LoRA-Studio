const PROMPT_BUILDER_TYPE = "LoraStudioPromptBuilder";
const USER_PROMPT_WIDGET = "user_prompt";

function detectNodeType(node) {
    return (
        node?.comfyClass ||
        node?.type ||
        node?.constructor?.comfyClass ||
        ""
    );
}

export function findPromptBuilderNodes(app) {
    const nodes = app?.graph?._nodes || [];

    return nodes.filter(
        (node) => detectNodeType(node) === PROMPT_BUILDER_TYPE
    );
}

export function getPromptBuilderLabel(node, index) {
    const title = String(node?.title || "").trim();

    if (title && title !== "LoRA Prompt Builder") {
        return title;
    }

    return `LoRA Prompt Builder #${index + 1}`;
}

export function sendPromptToBuilder(node, promptText) {
    if (!node) {
        throw new Error("Prompt Builder node bulunamadı.");
    }

    const widget = node.widgets?.find(
        (item) => item.name === USER_PROMPT_WIDGET
    );

    if (!widget) {
        throw new Error(
            `"${USER_PROMPT_WIDGET}" widget bulunamadı.`
        );
    }

    widget.value = String(promptText || "");

    if (typeof widget.callback === "function") {
        widget.callback(widget.value);
    }

    node.setDirtyCanvas?.(true, true);
}
