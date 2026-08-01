import { app } from "../../scripts/app.js";

import {
    openBrowser,
    updateNodeAssetList,
} from "./browser.js";

import {
    refreshLibrary,
} from "./api.js";


const NODE_TYPE = "LoraStudioAssetLoader";

console.log("[LoRA Studio] v0.4.1 extension loaded");


function ensureStylesheet() {
    const id = "lora-studio-v041-styles";

    if (document.getElementById(id)) {
        return;
    }

    const link = document.createElement("link");

    link.id = id;
    link.rel = "stylesheet";
    link.href = new URL(
        "./styles.css",
        import.meta.url
    ).href;

    document.head.appendChild(link);
}


ensureStylesheet();


app.registerExtension({
    name: "LoRAStudio.v0.4.1",

    async beforeRegisterNodeDef(
        nodeType,
        nodeData
    ) {
        const detectedName =
            nodeData?.name ||
            nodeType?.comfyClass ||
            nodeType?.type;

        if (detectedName !== NODE_TYPE) {
            return;
        }

        const originalOnNodeCreated =
            nodeType.prototype.onNodeCreated;

        nodeType.prototype.onNodeCreated =
            function () {
                const result =
                    originalOnNodeCreated?.apply(
                        this,
                        arguments
                    );

                const node = this;

                node.addWidget(
                    "button",
                    "Open LoRA Browser",
                    null,
                    () => {
                        openBrowser({
                            app,
                            node,
                        });
                    }
                );

                const refreshButton = node.addWidget(
                    "button",
                    "Refresh Library",
                    null,
                    async () => {
                        refreshButton.name =
                            "Refreshing...";

                        try {
                            const refreshResult =
                                await refreshLibrary();

                            await updateNodeAssetList(node);

                            refreshButton.name =
                                `Refreshed (${refreshResult?.count ?? "?"})`;
                        } catch (error) {
                            console.error(
                                "[LoRA Studio]",
                                error
                            );

                            refreshButton.name =
                                "Refresh Failed";
                        }

                        node.setDirtyCanvas?.(true, true);

                        setTimeout(() => {
                            refreshButton.name =
                                "Refresh Library";

                            node.setDirtyCanvas?.(
                                true,
                                true
                            );
                        }, 1500);
                    }
                );

                updateNodeAssetList(node).catch(
                    (error) => {
                        console.warn(
                            "[LoRA Studio] initial update:",
                            error
                        );
                    }
                );

                return result;
            };
    },
});
