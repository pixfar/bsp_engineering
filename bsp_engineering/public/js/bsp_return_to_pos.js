// Persistent "Return to POS" control on every Desk page so users can leave
// ERPNext/BSP reports and land back on POS Awesome without hunting Apps.
frappe.provide("bsp_engineering");

(function () {
	const POS_ROUTE = "/app/posapp/overview";
	const BTN_ID = "bsp-return-to-pos";

	function on_pos_app() {
		return (window.location.pathname || "").includes("/posapp");
	}

	function button_html() {
		return $(`<a id="${BTN_ID}" class="bsp-return-to-pos" href="${POS_ROUTE}" title="${__(
			"Return to POS"
		)}">
			<span class="bsp-return-to-pos__icon">${frappe.utils.icon("shopping-bag", "sm")}</span>
			<span class="bsp-return-to-pos__label">${__("Return to POS")}</span>
		</a>`);
	}

	function mount_target() {
		// Sticky bottom of the left sidebar stays visible on every desk page
		// while the report list scrolls. Fallbacks cover collapsed / empty shells.
		const $bottom = $(".body-sidebar-bottom").first();
		if ($bottom.length) return { parent: $bottom, mode: "sidebar", place: "prepend" };

		const $items = $(".body-sidebar .sidebar-items").first();
		if ($items.length) return { parent: $items, mode: "sidebar", place: "prepend" };

		const $actions = $(".page-head .page-head-actions, .page-actions").first();
		if ($actions.length) return { parent: $actions, mode: "actions", place: "prepend" };

		return null;
	}

	function inject() {
		if (on_pos_app()) {
			$(`#${BTN_ID}`).remove();
			return;
		}
		if (document.getElementById(BTN_ID)) return;

		const target = mount_target();
		if (!target) return;

		const $btn = button_html();
		if (target.mode === "sidebar") {
			$btn.addClass("bsp-return-to-pos--sidebar");
			target.parent.prepend($btn);
		} else {
			$btn.addClass("bsp-return-to-pos--actions btn btn-primary btn-sm");
			target.parent.prepend($btn);
		}
	}

	function watch() {
		inject();
		const root = document.querySelector(".body-sidebar-container") || document.body;
		if (!root || root._bsp_return_to_pos_watched) return;
		root._bsp_return_to_pos_watched = true;
		const observer = new MutationObserver(() => {
			if (!document.getElementById(BTN_ID)) inject();
		});
		observer.observe(root, { childList: true, subtree: true });
	}

	$(document).on("click", `#${BTN_ID}`, function (event) {
		if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey || event.button !== 0) {
			return;
		}
		// Full navigation: POS Awesome is outside the desk SPA.
		event.preventDefault();
		window.location.assign(POS_ROUTE);
	});

	$(document).ready(watch);
	$(document).on("page-change", inject);
})();
