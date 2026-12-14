const spa_config_url = "<???spa_config_json???>"

async function load_config(tryCache=false) {
    if (!useCache) return await fetch(spa_config_url);
    return await cacheFirst(spa_config_url);
}

