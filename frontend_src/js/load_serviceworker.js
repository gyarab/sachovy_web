const serviceWorker_actual_version = 0;
const serviceWorker_version_cookie = "serviceWorker_cached_version=";

function msghandler(event) {
    if (event.data === "canload") load_contents();
}
function load_contents() {
    //TODO
}

function cacheNotUsed() {
    //TODO: ALERT USER
    console.warn("Cacahe is not used.");
    load_contents();
}

async function updateController(updateViaCache) {
    navigator.serviceWorker.register("<???serviceworker_js???>", {scope: "/", updateViaCache: updateViaCache});
    document.cookie = serviceWorker_version_cookie + serviceWorker_actual_version;
    navigator.serviceWorker.addEventListener("message", msghandler);
    navigator.serviceWorker.startMessages();
}

let updateViaCache = "all";
let cacheUsed = true;

if ("serviceWorker" in navigator) {
    try {
        if (navigator.serviceWorker.controller == null) updateViaCache = "none";
        else {
            let cached_version = document.cookie.split("; ").find((row) => row.startsWith(serviceWorker_version_cookie));
            if (cached_version != undefined) {
                if (Number(cached_version) < serviceWorker_actual_version) updateViaCache = "none";
            }
        }
    } catch (err) {
        console.error(err);
        cacheUsed = false;
    }
} else {
    cacheUsed = false;
    console.warn("Service workers are not available.");
}

if (cacheUsed) updateController(updateViaCache);
else cacheNotUsed();
