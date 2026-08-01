import {
    requestJson,
} from "./api.js";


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


export async function scanLocalPreviews() {
    return await requestJson(
        "/lorastudio/previews/scan",
        {
            method: "POST",
        }
    );
}


export function buildPreviewUrl(
    asset,
    cacheBust = false,
) {
    if (!asset?.preview_url) {
        return null;
    }

    if (!cacheBust) {
        return asset.preview_url;
    }

    const separator = asset.preview_url.includes("?")
        ? "&"
        : "?";

    return (
        asset.preview_url
        + separator
        + `v=${Date.now()}`
    );
}


export function renderPreview(
    container,
    asset,
) {
    container.innerHTML = "";

    const previewUrl = buildPreviewUrl(
        asset,
        true,
    );

    if (!previewUrl) {
        const placeholder = createElement(
            "div",
            "lora-studio-preview-empty"
        );

        placeholder.innerHTML = `
            <div class="lora-studio-preview-icon">▧</div>
            <div>Yerel preview bulunamadı</div>
            <small>
                LoRA ile aynı klasöre aynı isimli PNG/JPG/WEBP koyun.
            </small>
        `;

        container.appendChild(placeholder);
        return;
    }

    const image = document.createElement("img");

    image.className = "lora-studio-preview-image";
    image.alt = `${asset.name || "LoRA"} preview`;
    image.loading = "lazy";
    image.src = previewUrl;

    image.addEventListener("error", () => {
        container.innerHTML = "";

        container.appendChild(
            createElement(
                "div",
                "lora-studio-preview-empty",
                "Preview dosyası okunamadı."
            )
        );
    });

    image.addEventListener("click", () => {
        const fullScreen = createElement(
            "div",
            "lora-studio-preview-fullscreen"
        );

        const fullImage =
            document.createElement("img");

        fullImage.src = previewUrl;
        fullImage.alt = image.alt;

        fullScreen.appendChild(fullImage);

        fullScreen.addEventListener(
            "click",
            () => fullScreen.remove()
        );

        document.body.appendChild(fullScreen);
    });

    container.appendChild(image);
}
