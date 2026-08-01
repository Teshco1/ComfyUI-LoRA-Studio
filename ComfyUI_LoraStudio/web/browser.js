import {
    fetchAssets,
    refreshLibrary,
} from "./api.js";

import {
    filterAssets,
} from "./filters.js";

import {
    createDetailPanel,
} from "./detail_panel.js";


const ASSET_WIDGET_NAME = "asset_name";

let browserOverlay = null;
let browserAssets = [];
let selectedNode = null;


function createElement(tag, className = "", text = "") {
    const element = document.createElement(tag);

    if (className) {
        element.className = className;
    }

    if (text) {
        element.textContent = text;
    }

    return element;
}


function getWidget(node, widgetName) {
    return node.widgets?.find(
        (widget) => widget.name === widgetName
    );
}


export function updateComboWidget(widget, names) {
    if (!widget) {
        return;
    }

    const values = names.length
        ? names
        : ["LoRA bulunamadi"];

    const oldValue = widget.value;

    widget.options = widget.options || {};
    widget.options.values = values;

    widget.value = values.includes(oldValue)
        ? oldValue
        : values[0];

    if (typeof widget.callback === "function") {
        widget.callback(widget.value);
    }
}


export async function updateNodeAssetList(node) {
    const assetWidget = getWidget(
        node,
        ASSET_WIDGET_NAME
    );

    if (!assetWidget) {
        throw new Error(
            `Widget bulunamadi: ${ASSET_WIDGET_NAME}`
        );
    }

    const assets = await fetchAssets();

    const names = assets
        .map((asset) => asset.name)
        .filter(Boolean)
        .sort((a, b) =>
            a.localeCompare(
                b,
                undefined,
                { sensitivity: "base" }
            )
        );

    updateComboWidget(assetWidget, names);
    node.setDirtyCanvas?.(true, true);

    return assets;
}


export function closeBrowser() {
    browserOverlay?.remove();

    browserOverlay = null;
    browserAssets = [];
    selectedNode = null;
}


function selectAsset(assetName) {
    if (!selectedNode || !assetName) {
        return;
    }

    const widget = getWidget(
        selectedNode,
        ASSET_WIDGET_NAME
    );

    if (!widget) {
        return;
    }

    widget.value = assetName;

    if (typeof widget.callback === "function") {
        widget.callback(assetName);
    }

    selectedNode.setDirtyCanvas?.(true, true);
    closeBrowser();
}


function patchAssetSummary(updatedAsset) {
    const index = browserAssets.findIndex(
        (asset) => asset.name === updatedAsset.name
    );

    if (index < 0) {
        return;
    }

    browserAssets[index] = {
        ...browserAssets[index],
        ...updatedAsset,
        trigger_text:
            updatedAsset.trigger_text ??
            browserAssets[index].trigger_text,
    };
}


export async function openBrowser({
    app,
    node,
}) {
    closeBrowser();

    selectedNode = node;

    browserOverlay = createElement(
        "div",
        "lora-studio-overlay"
    );

    const windowElement = createElement(
        "div",
        "lora-studio-window"
    );

    const header = createElement(
        "header",
        "lora-studio-header"
    );

    const title = createElement(
        "div",
        "lora-studio-title",
        "LoRA Studio Browser"
    );

    const search = createElement(
        "input",
        "lora-studio-search"
    );

    search.type = "search";
    search.placeholder =
        "İsim, klasör veya trigger ara...";

    const favoriteFilter = createElement(
        "label",
        "lora-studio-filter-toggle"
    );

    const favoriteCheckbox =
        document.createElement("input");

    favoriteCheckbox.type = "checkbox";

    favoriteFilter.append(
        favoriteCheckbox,
        document.createTextNode(" Favoriler")
    );

    const ratingFilter = createElement(
        "select",
        "lora-studio-filter-select"
    );

    for (const [value, label] of [
        ["0", "Tüm puanlar"],
        ["4", "4+ puan"],
        ["5", "5 puan"],
    ]) {
        const option = createElement(
            "option",
            "",
            label
        );

        option.value = value;
        ratingFilter.appendChild(option);
    }

    const refreshButton = createElement(
        "button",
        "lora-studio-button",
        "Refresh"
    );

    const closeButton = createElement(
        "button",
        "lora-studio-button lora-studio-close",
        "×"
    );

    header.append(
        title,
        search,
        favoriteFilter,
        ratingFilter,
        refreshButton,
        closeButton
    );

    const status = createElement(
        "div",
        "lora-studio-status",
        "LoRA listesi yükleniyor..."
    );

    const body = createElement(
        "div",
        "lora-studio-body"
    );

    const list = createElement(
        "div",
        "lora-studio-list"
    );

    const detail = createDetailPanel({
        app,
        onSelectAsset: selectAsset,
        onAssetUpdated: (updatedAsset) => {
            patchAssetSummary(updatedAsset);
            renderList();
        },
    });

    body.append(list, detail.element);

    windowElement.append(
        header,
        status,
        body
    );

    browserOverlay.appendChild(windowElement);
    document.body.appendChild(browserOverlay);

    function renderList() {
        const filtered = filterAssets(
            browserAssets,
            {
                query: search.value,
                favoritesOnly:
                    favoriteCheckbox.checked,
                minimumRating:
                    Number(ratingFilter.value) || 0,
            }
        );

        list.innerHTML = "";

        status.textContent =
            `${filtered.length} / ` +
            `${browserAssets.length} LoRA gösteriliyor`;

        if (!filtered.length) {
            list.appendChild(
                createElement(
                    "div",
                    "lora-studio-empty",
                    "Eşleşen LoRA bulunamadı."
                )
            );

            return;
        }

        const assetWidget = getWidget(
            selectedNode,
            ASSET_WIDGET_NAME
        );

        const currentValue = assetWidget?.value;

        for (const asset of filtered) {
            const card = createElement(
                "button",
                "lora-studio-card"
            );

            card.type = "button";

            if (asset.name === currentValue) {
                card.classList.add(
                    "lora-studio-card-selected"
                );
            }

            const name = createElement(
                "div",
                "lora-studio-card-name",
                asset.name || "-"
            );

            const path = createElement(
                "div",
                "lora-studio-card-path",
                asset.path ||
                asset.filename ||
                "-"
            );

            const trigger = createElement(
                "div",
                "lora-studio-card-trigger",
                asset.trigger_text
                    ? `Trigger: ${asset.trigger_text}`
                    : "Trigger: -"
            );

            const info = createElement(
                "div",
                "lora-studio-card-info",
                `${asset.favorite ? "★" : "☆"} ` +
                `${Number(asset.rating) || 0}/5`
            );

            card.append(
                name,
                path,
                trigger,
                info
            );

            card.addEventListener(
                "click",
                () => {
                    list
                        .querySelectorAll(
                            ".lora-studio-card-selected"
                        )
                        .forEach((item) => {
                            item.classList.remove(
                                "lora-studio-card-selected"
                            );
                        });

                    card.classList.add(
                        "lora-studio-card-selected"
                    );

                    detail.showAsset(asset.name);
                }
            );

            card.addEventListener(
                "dblclick",
                () => {
                    selectAsset(asset.name);
                }
            );

            list.appendChild(card);
        }
    }

    closeButton.addEventListener(
        "click",
        closeBrowser
    );

    browserOverlay.addEventListener(
        "click",
        (event) => {
            if (event.target === browserOverlay) {
                closeBrowser();
            }
        }
    );

    search.addEventListener(
        "input",
        renderList
    );

    favoriteCheckbox.addEventListener(
        "change",
        renderList
    );

    ratingFilter.addEventListener(
        "change",
        renderList
    );

    refreshButton.addEventListener(
        "click",
        async () => {
            refreshButton.disabled = true;
            refreshButton.textContent =
                "Refreshing...";

            try {
                await refreshLibrary();

                browserAssets = await fetchAssets();

                await updateNodeAssetList(node);

                renderList();

                refreshButton.textContent =
                    "Refreshed";
            } catch (error) {
                console.error(
                    "[LoRA Studio] refresh:",
                    error
                );

                refreshButton.textContent =
                    "Refresh Failed";
            } finally {
                setTimeout(() => {
                    refreshButton.disabled = false;
                    refreshButton.textContent =
                        "Refresh";
                }, 1300);
            }
        }
    );

    try {
        browserAssets = await fetchAssets();

        renderList();
        search.focus();
    } catch (error) {
        status.textContent =
            `Liste yüklenemedi: ${error.message}`;
    }
}
