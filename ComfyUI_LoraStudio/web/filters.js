function normalize(value) {
    return String(value ?? "")
        .trim()
        .toLocaleLowerCase();
}

export function filterAssets(
    assets,
    {
        query = "",
        favoritesOnly = false,
        minimumRating = 0,
    } = {}
) {
    const normalizedQuery = normalize(query);

    return assets.filter((asset) => {
        if (favoritesOnly && !asset.favorite) {
            return false;
        }

        if ((Number(asset.rating) || 0) < minimumRating) {
            return false;
        }

        if (!normalizedQuery) {
            return true;
        }

        const searchable = [
            asset.name,
            asset.filename,
            asset.path,
            asset.trigger_text,
        ]
            .filter(Boolean)
            .join(" ")
            .toLocaleLowerCase();

        return searchable.includes(normalizedQuery);
    });
}
