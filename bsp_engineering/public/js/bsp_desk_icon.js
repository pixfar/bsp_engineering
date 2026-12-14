// BSP Engineering Desktop Icon uses link_type=External with a relative
// /desk/... route. Frappe turns that into an absolute http URL and sets
// target=_blank. Keep same-tab desk navigation instead.
frappe.provide("bsp_engineering");

(function () {
	const LABEL = "BSP Engineering";
	const ROUTE = "/desk/bsp-engineering";

	function open_bsp_workspace(event) {
		if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey || event.button !== 0) {
			return;
		}
		event.preventDefault();
		event.stopImmediatePropagation();
		frappe.set_route(ROUTE);
	}

	function retarget_bsp_icons() {
		document.querySelectorAll(`a.desktop-icon[data-id="${LABEL}"]`).forEach((el) => {
			el.removeAttribute("target");
			el.setAttribute("href", ROUTE);
		});
	}

	$(document).on("click", `a.desktop-icon[data-id="${LABEL}"]`, open_bsp_workspace);

	$(document).ready(() => {
		retarget_bsp_icons();
		const desktop = frappe.pages && frappe.pages.desktop;
		if (desktop && desktop.desktop_page && desktop.desktop_page.wrapper) {
			const observer = new MutationObserver(retarget_bsp_icons);
			observer.observe(desktop.desktop_page.wrapper.get(0) || desktop.desktop_page.wrapper, {
				childList: true,
				subtree: true,
			});
		}
	});
})();
