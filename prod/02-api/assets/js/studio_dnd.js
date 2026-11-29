(() => {
    const instances = new Map();
    const selector = "[data-sortable]";

    function send(store, data) {
        window.dash_clientside.set_props(store, {data: {...data, event: Date.now()}});
    }

    function selectPlacement(element) {
        send("studio-content-drop", {position: Number(element.dataset.position), definition: element.dataset.definition});
    }

    function restoreSource({item, clone}) {
        // Sortable moves the original node and leaves a clone. Keep React's original node.
        if (clone?.parentNode) clone.replaceWith(item);
        else item.remove();
    }

    function attach(element) {
        const kind = element.dataset.sortable;
        const options = {animation: 120, draggable: ">[data-key]", forceFallback: true, fallbackOnBody: true};
        if (kind === "library" || kind === "insight") {
            options.group = {name: kind === "library" ? "studio-blocks" : "studio-placement", pull: "clone", put: false};
            options.sort = false;
            options.handle = ".studio-drag-handle";
            if (kind === "insight") {
                options.onEnd = ({originalEvent}) => {
                    if (!originalEvent) return;
                    // Read the release point after the dragged node has returned to its tray.
                    const point = originalEvent.changedTouches?.[0] || originalEvent;
                    const target = document.elementFromPoint(point.clientX, point.clientY)
                        ?.closest('[data-sortable="placement"]');
                    if (target) selectPlacement(target);
                };
            }
        } else if (kind === "blocks") {
            options.group = {name: "studio-blocks", put: ["studio-blocks"], pull: false};
            options.handle = ".studio-drag-handle";
            options.onAdd = event => {
                const add = event.item.dataset.key;
                restoreSource(event);
                send("studio-insight-drop", {add, position: event.newDraggableIndex});
            };
            options.onUpdate = ({item, from, oldDraggableIndex}) => {
                const children = Array.from(from.children).filter(child => child.hasAttribute("data-key"));
                const order = children.map(child => child.dataset.key);
                // Restore the node so React can apply the new order against its original DOM.
                item.remove();
                from.insertBefore(item, children.filter(child => child !== item)[oldDraggableIndex] || null);
                send("studio-insight-drop", {order});
            };
        } else if (kind === "placement") {
            options.group = {name: "studio-placement", put: ["studio-placement"], pull: false};
            options.sort = false;
            options.onAdd = restoreSource;
        } else {
            return;
        }
        instances.set(element, window.Sortable.create(element, options));
        element.classList.add("studio-sortable-ready");
    }

    function refresh() {
        for (const [element, instance] of instances) {
            if (!element.isConnected) {
                instance.destroy();
                instances.delete(element);
            }
        }
        for (const element of document.querySelectorAll(selector)) {
            if (!instances.has(element)) attach(element);
        }
    }

    function observe() {
        if (!window.Sortable) return;
        let queued = false;
        new MutationObserver(records => {
            const containsSortable = node => node.nodeType === Node.ELEMENT_NODE &&
                (node.matches(selector) || node.querySelector(selector));
            if (queued || !records.some(record =>
                [...record.addedNodes, ...record.removedNodes].some(containsSortable))) return;
            queued = true;
            queueMicrotask(() => {
                queued = false;
                refresh();
            });
        }).observe(document.body, {childList: true, subtree: true});
        refresh();
    }

    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", observe, {once: true});
    } else {
        observe();
    }
})();
