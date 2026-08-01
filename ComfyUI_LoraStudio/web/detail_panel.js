import {
    fetchAsset,
    updateAsset,
} from "./api.js";

import {
    findPromptBuilderNodes,
    getPromptBuilderLabel,
    sendPromptToBuilder,
} from "./prompt.js";

import {
    renderPreview,
    scanLocalPreviews,
} from "./preview.js";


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


function parseKeywordList(asset) {
    const values = asset?.keywords?.user;

    return Array.isArray(values)
        ? values.map((value) => String(value))
        : [];
}


function renderStars(container, rating, onChange) {
    container.innerHTML = "";

    const current = Math.max(
        0,
        Math.min(5, Number(rating) || 0)
    );

    for (let value = 1; value <= 5; value += 1) {
        const star = createElement(
            "button",
            "lora-studio-star",
            value <= current ? "★" : "☆"
        );

        star.type = "button";
        star.title = `${value}/5`;

        star.addEventListener("click", () => {
            onChange(value);
        });

        container.appendChild(star);
    }
}


export function createDetailPanel({
    app,
    onSelectAsset,
    onAssetUpdated,
}) {
    const root = createElement(
        "aside",
        "lora-studio-detail"
    );

    root.appendChild(
        createElement(
            "div",
            "lora-studio-detail-empty",
            "Detayları görmek için soldan bir LoRA seçin."
        )
    );

    let currentAsset = null;
    let draftRating = 0;
    let draftFavorite = false;

    async function showAsset(name) {
        root.innerHTML = "";

        root.appendChild(
            createElement(
                "div",
                "lora-studio-detail-empty",
                "LoRA ayrıntıları yükleniyor..."
            )
        );

        try {
            currentAsset = await fetchAsset(name);
        } catch (error) {
            root.innerHTML = "";

            root.appendChild(
                createElement(
                    "div",
                    "lora-studio-detail-empty",
                    `Ayrıntılar yüklenemedi: ${error.message}`
                )
            );

            return;
        }

        draftRating = Number(currentAsset.rating) || 0;
        draftFavorite = Boolean(currentAsset.favorite);

        root.innerHTML = "";

        const header = createElement(
            "div",
            "lora-studio-detail-header"
        );

        const headingWrap = createElement("div");

        headingWrap.append(
            createElement(
                "div",
                "lora-studio-detail-title",
                currentAsset.name || "-"
            ),
            createElement(
                "div",
                "lora-studio-detail-path",
                currentAsset.path ||
                currentAsset.filename ||
                "-"
            )
        );

        const favoriteButton = createElement(
            "button",
            "lora-studio-favorite-button"
        );

        favoriteButton.type = "button";

        function updateFavoriteButton() {
            favoriteButton.textContent =
                draftFavorite ? "★ Favori" : "☆ Favori";

            favoriteButton.classList.toggle(
                "is-active",
                draftFavorite
            );
        }

        updateFavoriteButton();

        favoriteButton.addEventListener("click", () => {
            draftFavorite = !draftFavorite;
            updateFavoriteButton();
        });

        header.append(headingWrap, favoriteButton);

        const previewSection = createElement(
            "section",
            "lora-studio-preview-section"
        );

        const previewToolbar = createElement(
            "div",
            "lora-studio-preview-toolbar"
        );

        previewToolbar.appendChild(
            createElement(
                "div",
                "lora-studio-section-title",
                "Preview"
            )
        );

        const scanButton = createElement(
            "button",
            "lora-studio-button",
            "Yerel Preview Tara"
        );

        scanButton.type = "button";
        previewToolbar.appendChild(scanButton);

        const previewContainer = createElement(
            "div",
            "lora-studio-preview-container"
        );

        previewSection.append(
            previewToolbar,
            previewContainer
        );

        renderPreview(
            previewContainer,
            currentAsset
        );

        scanButton.addEventListener(
            "click",
            async () => {
                scanButton.disabled = true;
                scanButton.textContent = "Taranıyor...";

                try {
                    const result =
                        await scanLocalPreviews();

                    currentAsset = await fetchAsset(
                        currentAsset.name
                    );

                    renderPreview(
                        previewContainer,
                        currentAsset
                    );

                    onAssetUpdated?.(currentAsset);

                    scanButton.textContent =
                        `Bulundu: ${result.found}`;
                } catch (error) {
                    scanButton.textContent = "Tarama Hatası";
                    alert(error.message);
                } finally {
                    setTimeout(() => {
                        scanButton.disabled = false;
                        scanButton.textContent =
                            "Yerel Preview Tara";
                    }, 1500);
                }
            }
        );

        const triggerSection = createElement(
            "section",
            "lora-studio-detail-section"
        );

        triggerSection.append(
            createElement(
                "div",
                "lora-studio-section-title",
                "Trigger Words"
            ),
            createElement(
                "div",
                "lora-studio-trigger-box",
                currentAsset.trigger_text || "-"
            )
        );

        const ratingSection = createElement(
            "section",
            "lora-studio-detail-section"
        );

        ratingSection.appendChild(
            createElement(
                "div",
                "lora-studio-section-title",
                "Puan"
            )
        );

        const stars = createElement(
            "div",
            "lora-studio-stars"
        );

        const redrawStars = () => {
            renderStars(
                stars,
                draftRating,
                (value) => {
                    draftRating = value;
                    redrawStars();
                }
            );
        };

        redrawStars();
        ratingSection.appendChild(stars);

        const notesSection = createElement(
            "section",
            "lora-studio-detail-section"
        );

        notesSection.appendChild(
            createElement(
                "div",
                "lora-studio-section-title",
                "Notlar"
            )
        );

        const notes = createElement(
            "textarea",
            "lora-studio-textarea"
        );

        notes.placeholder = "Bu LoRA için notlar...";
        notes.value = currentAsset.notes || "";
        notesSection.appendChild(notes);

        const keywordSection = createElement(
            "section",
            "lora-studio-detail-section"
        );

        keywordSection.appendChild(
            createElement(
                "div",
                "lora-studio-section-title",
                "Kullanıcı Keywords"
            )
        );

        const keywordList = createElement(
            "div",
            "lora-studio-keyword-list"
        );

        const keywordRow = createElement(
            "div",
            "lora-studio-inline-row"
        );

        const keywordInput = createElement(
            "input",
            "lora-studio-input"
        );

        keywordInput.placeholder = "Yeni keyword";

        const addKeywordButton = createElement(
            "button",
            "lora-studio-button",
            "Ekle"
        );

        addKeywordButton.type = "button";

        function drawKeywords() {
            keywordList.innerHTML = "";

            const keywords = parseKeywordList(currentAsset);

            if (!keywords.length) {
                keywordList.appendChild(
                    createElement(
                        "div",
                        "lora-studio-muted",
                        "Keyword yok."
                    )
                );

                return;
            }

            for (const keyword of keywords) {
                const chip = createElement(
                    "button",
                    "lora-studio-keyword-chip",
                    `${keyword} ×`
                );

                chip.type = "button";
                chip.title = "Sil";

                chip.addEventListener(
                    "click",
                    async () => {
                        try {
                            const result = await updateAsset({
                                name: currentAsset.name,
                                remove_keyword: keyword,
                            });

                            currentAsset = result.asset;
                            drawKeywords();
                            onAssetUpdated?.(currentAsset);
                        } catch (error) {
                            alert(error.message);
                        }
                    }
                );

                keywordList.appendChild(chip);
            }
        }

        addKeywordButton.addEventListener(
            "click",
            async () => {
                const keyword = keywordInput.value.trim();

                if (!keyword) {
                    return;
                }

                try {
                    const result = await updateAsset({
                        name: currentAsset.name,
                        add_keyword: keyword,
                    });

                    currentAsset = result.asset;
                    keywordInput.value = "";
                    drawKeywords();
                    onAssetUpdated?.(currentAsset);
                } catch (error) {
                    alert(error.message);
                }
            }
        );

        keywordRow.append(
            keywordInput,
            addKeywordButton
        );

        keywordSection.append(
            keywordList,
            keywordRow
        );

        drawKeywords();

        const promptSection = createElement(
            "section",
            "lora-studio-detail-section"
        );

        promptSection.appendChild(
            createElement(
                "div",
                "lora-studio-section-title",
                "Quick Prompt"
            )
        );

        const promptText = createElement(
            "textarea",
            "lora-studio-textarea"
        );

        promptText.placeholder =
            "Trigger dışında ek pozitif prompt...";

        const builderSelect = createElement(
            "select",
            "lora-studio-input"
        );

        const promptBuilders = findPromptBuilderNodes(app);

        if (!promptBuilders.length) {
            const option = createElement(
                "option",
                "",
                "Workflow'da Prompt Builder yok"
            );

            option.value = "";
            builderSelect.appendChild(option);
            builderSelect.disabled = true;
        } else {
            promptBuilders.forEach((node, index) => {
                const option = createElement(
                    "option",
                    "",
                    getPromptBuilderLabel(node, index)
                );

                option.value = String(index);
                builderSelect.appendChild(option);
            });
        }

        const sendPromptButton = createElement(
            "button",
            "lora-studio-button",
            "Prompt Builder'a Gönder"
        );

        sendPromptButton.type = "button";
        sendPromptButton.disabled = !promptBuilders.length;

        sendPromptButton.addEventListener(
            "click",
            () => {
                const index = Number(builderSelect.value);
                const target = promptBuilders[index];

                try {
                    sendPromptToBuilder(
                        target,
                        promptText.value
                    );

                    sendPromptButton.textContent =
                        "Gönderildi";

                    setTimeout(() => {
                        sendPromptButton.textContent =
                            "Prompt Builder'a Gönder";
                    }, 1300);
                } catch (error) {
                    alert(error.message);
                }
            }
        );

        promptSection.append(
            promptText,
            builderSelect,
            sendPromptButton
        );

        const actions = createElement(
            "div",
            "lora-studio-detail-actions"
        );

        const saveButton = createElement(
            "button",
            "lora-studio-button",
            "Detayları Kaydet"
        );

        saveButton.type = "button";

        const selectButton = createElement(
            "button",
            "lora-studio-button lora-studio-primary",
            "LoRA'yı Seç"
        );

        selectButton.type = "button";

        saveButton.addEventListener(
            "click",
            async () => {
                saveButton.disabled = true;
                saveButton.textContent = "Kaydediliyor...";

                try {
                    const result = await updateAsset({
                        name: currentAsset.name,
                        notes: notes.value,
                        rating: draftRating,
                        favorite: draftFavorite,
                    });

                    currentAsset = result.asset;
                    onAssetUpdated?.(currentAsset);
                    saveButton.textContent = "Kaydedildi";
                } catch (error) {
                    saveButton.textContent = "Hata";
                    alert(error.message);
                } finally {
                    setTimeout(() => {
                        saveButton.disabled = false;
                        saveButton.textContent =
                            "Detayları Kaydet";
                    }, 1300);
                }
            }
        );

        selectButton.addEventListener(
            "click",
            () => {
                onSelectAsset?.(currentAsset.name);
            }
        );

        actions.append(saveButton, selectButton);

        root.append(
            header,
            previewSection,
            triggerSection,
            ratingSection,
            notesSection,
            keywordSection,
            promptSection,
            actions
        );
    }

    return {
        element: root,
        showAsset,
        getCurrentAsset: () => currentAsset,
    };
}
