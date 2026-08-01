import { api } from "../../scripts/api.js";

export async function requestJson(path, options = {}) {
    const response = await api.fetchApi(path, options);

    let payload = null;

    try {
        payload = await response.json();
    } catch {
        throw new Error(`Invalid JSON response: ${response.status}`);
    }

    if (!response.ok || !payload?.success) {
        throw new Error(
            payload?.error ||
            payload?.details ||
            `Request failed: ${response.status}`
        );
    }

    return payload.data;
}

export async function fetchAssets() {
    const data = await requestJson("/lorastudio/assets");

    return Array.isArray(data?.assets)
        ? data.assets
        : [];
}

export async function fetchAsset(name) {
    return await requestJson(
        `/lorastudio/asset?name=${encodeURIComponent(name)}`
    );
}

export async function refreshLibrary() {
    return await requestJson(
        "/lorastudio/refresh",
        {
            method: "POST",
        }
    );
}

export async function updateAsset(payload) {
    return await requestJson(
        "/lorastudio/update",
        {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
            },
            body: JSON.stringify(payload),
        }
    );
}
